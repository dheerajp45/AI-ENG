# Per-key quotas with tiered token buckets, on a fake clock.
# A token bucket holds up to `size` tokens. Each request takes
# some out. The bucket refills slowly over time. If it is too
# empty, we say how many seconds the caller should wait.
# We count LLM tokens, not requests, because one long prompt can
# cost far more than many short ones. Request-based limits are in
# examples/backend/prod_ratelimit.py. A fake clock keeps runs same.


class FakeClock:
    # A clock you move by hand, so results never change.
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class TokenBucket:
    def __init__(self, size, refill_per_sec, clock):
        self.size = size
        self.refill = refill_per_sec
        self.clock = clock
        self.level = float(size)  # starts full
        self.last = clock()

    def take(self, cost):
        # First add what time has earned, never above the size.
        now = self.clock()
        earned = (now - self.last) * self.refill
        self.level = min(self.size, self.level + earned)
        self.last = now
        if cost <= self.level:
            self.level -= cost
            return True, 0.0
        # Not enough tokens: how long until the bucket has enough?
        wait = (cost - self.level) / self.refill
        return False, round(wait, 2)


# Tiers: (burst size in tokens, refill per second, monthly tokens).
# These are example numbers for the lesson, not real plan limits.
TIERS = {
    "free": (2_000, 100.0, 20_000),
    "pro": (50_000, 1_000.0, 2_000_000),
    "enterprise": (500_000, 10_000.0, 100_000_000),
}


class KeyQuota:
    def __init__(self, tier, clock):
        size, refill, self.monthly_limit = TIERS[tier]
        self.bucket = TokenBucket(size, refill, clock)
        self.month_used = 0

    def check(self, tokens):
        # Monthly cap first: it does not refill within the minute.
        if self.month_used + tokens > self.monthly_limit:
            return "denied: monthly quota used up"
        ok, wait = self.bucket.take(tokens)
        if not ok:
            return "denied: slow down, retry in " + str(wait) + " s"
        self.month_used += tokens
        return "allowed"


if __name__ == "__main__":
    clock = FakeClock()
    keys = {
        "key-free-1": KeyQuota("free", clock),
        "key-pro-7": KeyQuota("pro", clock),
    }
    # (time in seconds, key, tokens this request will use)
    script = [
        (0.0, "key-free-1", 1500),
        (0.5, "key-free-1", 1500),   # too soon: bucket is low
        (12.0, "key-free-1", 1500),  # enough time has passed
        (0.0, "key-pro-7", 20000),
        (0.0, "key-pro-7", 40000),   # more than the bucket has
        (10.0, "key-pro-7", 40000),  # now the bucket is full again
    ]
    for when, name, tokens in script:
        clock.now = when
        result = keys[name].check(tokens)
        print(f"t={when:>5.1f}  {name:<11} {tokens:>6}  {result}")

    # Long-run monthly cap: one 1,500-token request per minute.
    for step in range(1, 16):
        clock.now = 12.0 + 60.0 * step
        result = keys["key-free-1"].check(1500)
        if result.startswith("denied: monthly"):
            print("monthly cap refused loop request", step)
            break
    used = keys["key-free-1"].month_used
    print("free key used this month:", used)
