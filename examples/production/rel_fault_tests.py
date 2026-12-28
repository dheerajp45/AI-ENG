import contextlib
import io
import pathlib
import tempfile

import pytest

HERE = pathlib.Path(__file__).parent

TESTS = """
import random
import httpx
import openai

from fake_llm import (
    FakeServer, error_reply, openai_client, text_reply
)
from rel_retry_fallback import (
    ask_resilient, call_with_retries, retry_delay
)
from rel_circuit_breaker import (
    CircuitBreaker, ClientBugError, FakeClock
)
from rel_idempotency_dlq import CreditLedger


def test_timeout_triggers_backup():
    def timeout(_body):
        raise httpx.ReadTimeout("slow")

    primary = openai_client(FakeServer(timeout), max_retries=0)
    backup = openai_client(
        FakeServer([text_reply("backup ok")]), max_retries=0
    )
    ans = ask_resilient(
        "hi", primary, backup, {},
        lambda _s: None, random.Random(1), lambda: 0.0,
    )
    assert ans == "backup ok"


def test_429_honours_and_caps_retry_after():
    waits = []
    srv = FakeServer([
        error_reply(429, "limit", retry_after=99),
        text_reply("ok"),
    ])
    client = openai_client(srv, max_retries=0)
    ans = call_with_retries(
        client, "gpt-6.1-sol", "hi",
        waits.append, random.Random(1),
    )
    assert ans == "ok"
    assert waits == [8.0]


def test_http_date_retry_after_falls_back():
    err = type("E", (), {
        "response": type("R", (), {
            "headers": {"retry-after": "Wed, 21 Oct 2026 07:28:00"}
        })()
    })()
    delay = retry_delay(0, err, random.Random(1))
    assert 1.0 <= delay <= 1.5


def test_400_does_not_retry_or_fallback():
    srv = FakeServer([error_reply(400, "bad input")])
    backup = openai_client(
        FakeServer([text_reply("unused")]), max_retries=0
    )
    client = openai_client(srv, max_retries=0)
    try:
        ask_resilient(
            "hi", client, backup, {},
            lambda _s: None, random.Random(1), lambda: 0.0,
        )
        assert False, "expected BadRequestError"
    except openai.BadRequestError:
        assert len(srv.requests) == 1


def test_circuit_breaker_ignores_client_bugs():
    clock = FakeClock()
    cb = CircuitBreaker(
        failure_threshold=2, reset_timeout=10, clock=clock
    )
    for _ in range(3):
        try:
            cb.call(lambda: (_ for _ in ()).throw(ClientBugError()))
        except ClientBugError:
            pass
    assert cb.state == "closed"


def test_idempotency_prevents_double_charge():
    ledger = CreditLedger(start_balance=20)
    ledger.charge("u1", 5, "k-1")
    r2 = ledger.charge("u1", 5, "k-1")
    assert r2["replayed"] is True
    assert ledger.balance == 15
"""


def main():
    coreai = HERE.parent / "coreai"
    header = (
        "import sys\n"
        f"sys.path[:0] = [{str(HERE)!r}, {str(coreai)!r}]\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        test_file = pathlib.Path(tmp) / "test_faults.py"
        test_file.write_text(header + TESTS, encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = pytest.main(
                [str(test_file), "-v", "--no-header"]
            )
        for line in buf.getvalue().splitlines():
            if "::test_" in line:
                name = line.split("::", 1)[1].split(" [")[0]
                print(f"test_faults.py::{name}")
        print("pytest exit code:", code)


if __name__ == "__main__":
    main()
