class FakeClock:
    # A clock we control by hand so tests run instantly.
    def __init__(self, start=0.0):
        self.now = start

    def advance(self, seconds):
        self.now += seconds

    def __call__(self):
        return self.now


class ProviderError(Exception):
    # Transient failure (timeout, 429, 5xx) that trips breaker.
    pass


class ClientBugError(Exception):
    # Caller error (400, 401) that must NOT trip the breaker.
    pass


class CircuitBreaker:
    # Protects a failing dependency: closed -> open -> half_open.
    def __init__(self, failure_threshold=3, reset_timeout=30.0,
                 clock=None):
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.clock = clock or (lambda: 0.0)
        self.state = "closed"
        self.failures = 0
        self.opened_at = 0.0

    def call(self, fn):
        if self.state == "open":
            elapsed = self.clock() - self.opened_at
            if elapsed < self.reset_timeout:
                raise RuntimeError("circuit is open")
            # Enough time passed: let one probe call through.
            self.state = "half_open"

        try:
            result = fn()
        except ClientBugError:
            # Do not blame the provider for our own 400/401 bug.
            raise
        except Exception:
            self._record_failure()
            raise
        self._record_success()
        return result

    def _record_failure(self):
        self.failures += 1
        if self.state == "half_open":
            self.state = "open"
            self.opened_at = self.clock()
        elif self.failures >= self.failure_threshold:
            self.state = "open"
            self.opened_at = self.clock()

    def _record_success(self):
        self.failures = 0
        self.state = "closed"


def main():
    clock = FakeClock()
    breaker = CircuitBreaker(
        failure_threshold=3, reset_timeout=30.0, clock=clock
    )
    downstream_calls = 0
    mode = "provider_down"

    def call_model():
        nonlocal downstream_calls
        downstream_calls += 1
        if mode == "client_bug":
            raise ClientBugError("400 bad prompt")
        if mode == "provider_down":
            raise ProviderError("503 provider down")
        return "ok"

    # 1. A 400 client bug does not trip the breaker.
    mode = "client_bug"
    try:
        breaker.call(call_model)
    except ClientBugError as err:
        print(f"t=0s bug: {err} | state={breaker.state}")

    # 2. Three provider failures trip closed -> open.
    mode = "provider_down"
    for i in range(4):
        try:
            breaker.call(call_model)
        except Exception as err:
            print(
                f"t={int(clock())}s call {i + 1}: {err} "
                f"| state={breaker.state}"
            )

    print("Downstream calls so far:", downstream_calls)

    # 3. Advance 30s -> half_open, probe fails -> back to open.
    clock.advance(30)
    try:
        breaker.call(call_model)
    except Exception as err:
        print(
            f"t={int(clock())}s probe failed: {err} "
            f"| state={breaker.state}"
        )

    # 4. Advance 30s -> half_open, provider healed -> closed.
    clock.advance(30)
    mode = "ok"
    res = breaker.call(call_model)
    print(
        f"t={int(clock())}s probe result: {res} "
        f"| state={breaker.state}"
    )


if __name__ == "__main__":
    main()
