import pathlib
import random
import sys

import httpx
import openai

sys.path.insert(
    0, str(pathlib.Path(__file__).parent.parent / "coreai")
)
from fake_llm import FakeServer, error_reply, openai_client
from fake_llm import text_reply

RETRYABLE_CODES = {429, 500, 502, 503, 504, 529}
MAX_WAIT = 8.0


def retry_delay(attempt, err, rng):
    # Honour numeric Retry-After, capped at MAX_WAIT.
    # Fall back to backoff if it is an HTTP date or missing.
    resp = getattr(err, "response", None)
    if resp is not None:
        header = resp.headers.get("retry-after")
        if header is not None:
            try:
                return min(MAX_WAIT, max(0.0, float(header)))
            except ValueError:
                pass
    base = min(MAX_WAIT, 1.0 * (2 ** attempt))
    return round(base + rng.uniform(0.0, 0.5), 2)


def call_with_retries(client, model, prompt, sleep_fn, rng):
    # Retry only transient errors; fail fast on 400/401/404.
    for attempt in range(3):
        try:
            reply = client.responses.create(
                model=model,
                input=prompt,
                timeout=2.0,
            )
            return reply.output_text
        except (
            openai.APITimeoutError, openai.APIConnectionError
        ) as err:
            reason = type(err).__name__
            exc = err
        except openai.APIStatusError as err:
            if err.status_code not in RETRYABLE_CODES:
                raise
            reason = f"status {err.status_code}"
            exc = err
        if attempt == 2:
            raise exc
        wait = retry_delay(attempt, exc, rng)
        print(f"  [{model}] {reason}, waiting {wait}s")
        sleep_fn(wait)


def is_client_bug(err):
    return (
        isinstance(err, openai.APIStatusError)
        and err.status_code not in RETRYABLE_CODES
    )


def ask_resilient(
    prompt, primary, backup, cache, sleep_fn, rng,
    now_fn, cache_ttl=60.0,
):
    # 1. Try primary model; never fall back on 400/401/404 bugs.
    try:
        ans = call_with_retries(
            primary, "gpt-6.1-sol", prompt, sleep_fn, rng
        )
        cache[prompt] = (ans, now_fn())
        return ans
    except Exception as err:
        if is_client_bug(err):
            print(f"Bug ({err.status_code}): not falling back")
            raise
        print(
            f"Primary failed ({type(err).__name__}), trying backup"
        )

    # 2. Fall back to a smaller secondary model.
    try:
        ans = call_with_retries(
            backup, "gpt-6-luna", prompt, sleep_fn, rng
        )
        cache[prompt] = (ans, now_fn())
        return ans
    except Exception as err:
        if is_client_bug(err):
            raise
        print("Backup failed too, checking cache")

    # 3. Use fresh cache (with a stale warning) or degrade.
    if prompt in cache:
        ans, saved_at = cache[prompt]
        if now_fn() - saved_at <= cache_ttl:
            return f"[cached, may be old] {ans}"
    return (
        "The AI helper is busy right now. "
        "Please try again in a minute."
    )


def main():
    waits = []
    fake_sleep = lambda s: waits.append(s)
    rng = random.Random(42)
    clock = [0.0]
    now_fn = lambda: clock[0]
    cache = {}

    # Case 1: 429 with Retry-After, then 500, then success.
    s1 = FakeServer([
        error_reply(429, "Rate limit", retry_after=3),
        error_reply(500, "Server hiccup"),
        text_reply("Reset your password on the login page."),
    ])
    c1 = openai_client(s1, max_retries=0)  # OpenAI(max_retries=0)
    c_ok = openai_client(FakeServer([]), max_retries=0)
    print("Case 1:", ask_resilient(
        "How do I reset?", c1, c_ok, cache,
        fake_sleep, rng, now_fn,
    ))
    print("Slept:", waits)

    # Case 2: Primary times out 3 times; backup succeeds.
    def always_timeout(_body):
        raise httpx.ReadTimeout("timed out")

    s_timeout = FakeServer(always_timeout)
    s_backup = FakeServer(
        [text_reply("Backup answer: click Help.")]
    )
    c_timeout = openai_client(s_timeout, max_retries=0)
    c_backup = openai_client(s_backup, max_retries=0)
    print("Case 2:", ask_resilient(
        "Where is Help?", c_timeout, c_backup,
        cache, fake_sleep, rng, now_fn,
    ))

    # Case 3: Both fail while cache is fresh -> cached answer.
    s_down = FakeServer(lambda _body: error_reply(503, "Down"))
    c_down = openai_client(s_down, max_retries=0)
    print("Case 3:", ask_resilient(
        "How do I reset?", c_down, c_down, cache,
        fake_sleep, rng, now_fn,
    ))

    # Case 4: Cache expires after TTL -> clear degraded message.
    clock[0] = 120.0
    print("Case 4:", ask_resilient(
        "How do I reset?", c_down, c_down, cache,
        fake_sleep, rng, now_fn,
    ))

    # Case 5: 400 Bad Request -> no retry and no fallback.
    s_bad = FakeServer([error_reply(400, "Bad prompt")])
    c_bad = openai_client(s_bad, max_retries=0)
    try:
        ask_resilient(
            "bad", c_bad, c_backup, cache,
            fake_sleep, rng, now_fn,
        )
    except openai.BadRequestError:
        print("Case 5: 400 raised, calls:", len(s_bad.requests))


if __name__ == "__main__":
    main()
