# Spec-driven development with a coding agent.
# Step 1: write the spec and the tests. Step 2: ask the agent
# for code that passes those tests. Our program runs pytest
# itself and counts the results, so the output is always fixed.
#
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete
# the fake_llm imports, the FakeServer setup and any line that
# reads server.requests. Then use client = OpenAI(), with the
# OPENAI_API_KEY environment variable set.
import contextlib
import io
import tempfile
from pathlib import Path

import pytest

from fake_llm import FakeServer, openai_client, text_reply

MODEL = "gpt-6-luna"

# Step 1: the behaviour we want, in plain words.
SPEC = """\
priority(tier, hours)
tier is "free" or "pro". hours is a whole number, 0 or more.
Return "urgent" if hours is 24 or more.
Return "urgent" if tier is "pro" and hours is 4 or more.
Otherwise return "normal".
Raise ValueError for any other tier or for hours below 0.
"""

# Step 2: the checks that decide whether the code is right.
TESTS = '''\
import pytest
from priority import priority

def test_free_tier_under_24_is_normal():
    assert priority("free", 23) == "normal"

def test_free_tier_at_24_is_urgent():
    assert priority("free", 24) == "urgent"

def test_pro_tier_under_4_is_normal():
    assert priority("pro", 3) == "normal"

def test_pro_tier_at_4_is_urgent():
    assert priority("pro", 4) == "urgent"

def test_unknown_tier_raises():
    with pytest.raises(ValueError):
        priority("gold", 1)

def test_negative_hours_raises():
    with pytest.raises(ValueError):
        priority("free", -1)
'''

# The answer our pretend agent gives. In real life the model
# writes this after reading the spec and the tests above.
IMPLEMENTATION = '''\
def priority(tier, hours):
    if tier not in ("free", "pro"):
        raise ValueError("unknown tier")
    if hours < 0:
        raise ValueError("hours must be 0 or more")
    if hours >= 24:
        return "urgent"
    if tier == "pro" and hours >= 4:
        return "urgent"
    return "normal"
'''


class Collector:
    # Count pytest results without printing times or temp paths.
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.load_errors = 0

    def pytest_runtest_logreport(self, report):
        # Called for each test phase: setup, call, teardown.
        if report.when == "call":
            if report.passed:
                self.passed += 1
            elif report.failed:
                self.failed += 1

    def pytest_collectreport(self, report):
        # A file that cannot be imported counts as a load error.
        if report.failed:
            self.load_errors += 1


def run_tests(folder):
    # Run pytest quietly and return the counts only.
    collector = Collector()
    noise = io.StringIO()
    with contextlib.redirect_stdout(noise):
        with contextlib.redirect_stderr(noise):
            pytest.main(
                [str(folder), "-q", "-p", "no:cacheprovider"],
                plugins=[collector],
            )
    return collector


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)

        (folder / "spec.txt").write_text(SPEC, encoding="utf-8")
        spec_lines = len(SPEC.splitlines())
        print(f"Step 1. Wrote spec.txt ({spec_lines} lines)")

        (folder / "test_priority.py").write_text(
            TESTS, encoding="utf-8"
        )
        checks = TESTS.count("def test_")
        print(f"Step 2. Wrote test_priority.py ({checks} tests)")

        print("Step 3. Run tests before any code:")
        before = run_tests(folder)
        print(f"   passed={before.passed} failed={before.failed} "
              f"load_errors={before.load_errors}")

        # Step 4: give the agent the spec and the tests, not a
        # vague wish like "make priority work".
        print("Step 4. Asked the agent with the spec and "
              "the tests.")
        prompt = (
            "Write priority.py so these tests pass.\n\n"
            "Spec:\n" + SPEC + "\nTests:\n" + TESTS
        )
        server = FakeServer([text_reply(IMPLEMENTATION)])
        # In real code this line is: client = OpenAI()
        client = openai_client(server)
        reply = client.responses.create(model=MODEL, input=prompt)
        code = reply.output_text.strip() + "\n"

        (folder / "priority.py").write_text(code, encoding="utf-8")
        lines = len(code.splitlines())
        print(f"Step 5. Saved the agent's reply ({lines} lines) "
              "as priority.py")

        print("Step 6. Run the same tests after the agent's code:")
        after = run_tests(folder)
        print(f"   passed={after.passed} failed={after.failed} "
              f"load_errors={after.load_errors}")

        all_good = (
            after.passed == checks
            and after.failed == 0
            and after.load_errors == 0
        )
        if all_good:
            print("All checks pass. A person still reads the diff.")
        else:
            print("Not done. Send the failures back to the agent.")


if __name__ == "__main__":
    main()
