# Two simple rate limiters that keep their counts in memory.
# A rate limiter answers yes or no for each request from a key.
import math


class FakeClock:
    # A clock you move by hand. Demos use it, so results never
    # change from one run to the next.
    def __init__(self, start=0.0):
        self.now = start

    def __call__(self):
        # Calling the clock gives the time now, in seconds.
        return self.now

    def advance(self, seconds):
        self.now += seconds


class FixedWindowLimiter:
    # Counts requests in fixed slots of time, such as one minute.
    def __init__(self, limit, window_seconds, clock):
        self.limit = limit
        self.window_seconds = window_seconds
        self.clock = clock
        self.counts = {}  # key -> (window number, requests so far)

    def _current_window(self):
        # Window 0 is the first minute, window 1 the next.
        return int(self.clock() // self.window_seconds)

    def allow(self, key):
        window = self._current_window()
        saved_window, count = self.counts.get(key, (window, 0))
        if saved_window != window:
            count = 0  # a new window started, so count again
        if count >= self.limit:
            self.counts[key] = (window, count)
            return False
        self.counts[key] = (window, count + 1)
        return True

    def seconds_until_reset(self):
        # Seconds until the current window ends, rounded up.
        # Used for the Retry-After header.
        elapsed = self.clock() % self.window_seconds
        return math.ceil(self.window_seconds - elapsed)


class TokenBucket:
    # A bucket holds up to capacity tokens. Each request takes one.
    # Tokens drip back in at refill_per_second.
    def __init__(self, capacity, refill_per_second, clock):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.clock = clock
        self.state = {}  # key -> (tokens left, time of last check)

    def allow(self, key):
        now = self.clock()
        start = (float(self.capacity), now)
        tokens, last = self.state.get(key, start)
        # Add the tokens that dripped in since the last check.
        # The bucket never holds more than its capacity.
        refilled = tokens + (now - last) * self.refill_per_second
        tokens = min(self.capacity, refilled)
        if tokens >= 1:
            self.state[key] = (tokens - 1, now)
            return True
        self.state[key] = (tokens, now)
        return False


if __name__ == "__main__":
    clock = FakeClock()
    fixed = FixedWindowLimiter(limit=3, window_seconds=60,
                               clock=clock)
    print("Fixed window, second 0:",
          [fixed.allow("alice") for _ in range(4)])
    clock.advance(59)
    print("Fixed window, second 59:", fixed.allow("alice"))
    clock.advance(1)
    print("Fixed window, second 60 (new window):",
          fixed.allow("alice"))
    print("Bob has his own count:", fixed.allow("bob"))

    clock2 = FakeClock()
    bucket = TokenBucket(capacity=2, refill_per_second=1.0,
                         clock=clock2)
    first = [bucket.allow("alice") for _ in range(3)]
    print("Bucket, second 0:", first)
    clock2.advance(1.0)
    print("Bucket, one second later:", bucket.allow("alice"))
    print("Bucket, same moment again:", bucket.allow("alice"))
