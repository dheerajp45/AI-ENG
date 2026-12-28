# Level 1 evals: a small test dataset, a support bot,
# and plain assertions that pytest runs for us.
import sys, pathlib
parent_dir = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir / "coreai"))
from fake_llm import (FakeServer, openai_client,
                       text_reply)

import json
import tempfile

import pytest

# The test dataset. Each row is one test case. The bot's answer
# is filled in by the run, then the assertions check it.
CASES = [
    {"id": "refund", "question": "How long does a refund take?",
     "must_include": ["5 to 7"], "must_not_include": ["never"]},
    {"id": "password", "question": "How do I change my password?",
     "must_include": ["Settings"], "must_not_include": []},
    {"id": "hours", "question": "What are your opening hours?",
     "must_include": ["Monday"], "must_not_include": ["Sunday"]},
    {"id": "cancel", "question": "How do I cancel my plan?",
     "must_include": ["Billing"], "must_not_include": ["never"]},
]

# The bot's answers are written in advance. If the question
# contains one of these words, the fake provider gives that reply.
SCRIPT = {
    "refund": "Refunds take 5 to 7 business days.",
    "password": "Go to Account and click Forgot password.",
    "hours": "We are open 9am to 5pm, Monday to Friday.",
    "cancel": "Cancel any time under Billing. Nothing else to pay.",
}


def fake_bot(body):
    # Find the question inside the request and pick the reply.
    text = json.dumps(body.get("input", ""))
    for word, reply in SCRIPT.items():
        if word in text:
            return text_reply(reply)
    return text_reply("Sorry, I do not know.")


server = FakeServer(fake_bot)
client = openai_client(server)  # real code: client = OpenAI()


def ask_bot(question):
    # Real code: the same call, with the real model name.
    reply = client.responses.create(
        model="gpt-6-luna",
        instructions="You are a friendly support bot for Acme.",
        input=question,
    )
    return reply.output_text


# The test file that pytest will run. It reads the saved answers
# from the JSON lines file, so no bot call is needed for testing.
TEST_CODE = '''import json
import pathlib
import pytest

DATA = {data}
ROWS = [json.loads(line) for line in
        pathlib.Path(DATA).read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize("row", ROWS, ids=[r["id"] for r in ROWS])
def test_case(row):
    answer = row["answer"]
    for word in row["must_include"]:
        assert word in answer, "missing " + repr(word)
    for word in row["must_not_include"]:
        assert word not in answer, "should not say " + repr(word)
'''


class Collector:
    # A pytest plugin that records the result of each test.
    def __init__(self):
        self.outcomes = {}

    def pytest_runtest_logreport(self, report):
        if report.when == "call":
            # The id is the text inside the square brackets.
            name = report.nodeid.split("[")[1].rstrip("]")
            self.outcomes[name] = report.outcome


def run_pytest(folder):
    collector = Collector()
    # "-p no:terminal" turns off pytest's own printed report,
    # so we print our own short summary instead.
    code = pytest.main(
        ["-p", "no:terminal", "-p", "no:cacheprovider",
         "--rootdir", str(folder), str(folder)],
        plugins=[collector],
    )
    return int(code), collector.outcomes


def main():
    folder = pathlib.Path(tempfile.mkdtemp(prefix="evals_"))

    # Step 1: run the bot on every question and keep its answer.
    for case in CASES:
        case["answer"] = ask_bot(case["question"])

    # Step 2: save the dataset and answers as JSON lines.
    data_path = folder / "dataset.jsonl"
    with open(data_path, "w", encoding="utf-8") as f:
        for case in CASES:
            f.write(json.dumps(case) + "\n")
    print("Saved", len(CASES), "rows. First id:", CASES[0]["id"])

    # Step 3: write the test file and run it with pytest.
    test_path = folder / "test_bot.py"
    test_path.write_text(
        TEST_CODE.format(data=repr(str(data_path))),
        encoding="utf-8",
    )
    code, outcomes = run_pytest(folder)

    for case in CASES:
        outcome = outcomes[case["id"]]
        print(f"{case['id']:10s} {outcome}")
        if outcome == "failed":
            # Show the answer that failed, to help debugging.
            print("   bot said:", case["answer"])

    passed = sum(1 for o in outcomes.values() if o == "passed")
    total = len(outcomes)
    print("passed", passed, "of", total)
    print("pass rate", round(passed / total, 3))
    print("pytest exit code:", code)


if __name__ == "__main__":
    main()
