# A small reviewer for an AI-written change.
# It reads a unified diff (the format "git diff" prints) and
# blocks secrets, files outside the ticket, and missing tests.
# This file makes no model call. The agent's answer comes from
# the pretend provider in coding_spec_first.py; this is the
# check a person or a script runs after the agent says it is done.
import re
from dataclasses import dataclass
from fnmatch import fnmatchcase

# For the ticket "A ticket waiting 48 hours or more is always
# urgent", only these files should change.
ALLOWED = ("src/support/priority.py", "tests/test_*.py")

# Shapes of text that should never be added in a code change.
SECRET_PATTERNS = [
    ("an API key", re.compile(r"sk-[A-Za-z0-9_-]{20,}")),
    ("a GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("an AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("a private key", re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("a hard-coded password or secret", re.compile(
        r"(?i)(password|passwd|secret|api[_-]?key|token)"
        r"\s*[:=]\s*['\"][^'\"]{8,}['\"]")),
]

# A hunk header looks like: @@ -1,4 +1,7 @@
HUNK_RE = re.compile(
    r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@"
)
# A new test starts like: def test_x(): or async def test_x():
TEST_DEF = re.compile(r"\s*(async )?def test_")


@dataclass
class FilePatch:
    # One file in the diff. Each line is stored with its number.
    path: str
    added: list[tuple[int, str]]
    removed: list[tuple[int, str]]


def clean_path(raw):
    # "a/src/x.py" -> "src/x.py"; "/dev/null" stays as it is.
    path = raw.split("\t")[0].strip()
    if path.startswith(("a/", "b/")):
        return path[2:]
    return path


def parse_diff(text):
    # Turn a unified diff into a list of FilePatch objects.
    patches = []
    current = None
    old_path = ""
    old_left = new_left = 0
    old_no = new_no = 0
    for line in text.split("\n"):
        if old_left > 0 or new_left > 0:
            # Inside a hunk: "+" adds, "-" removes, " " is context.
            tag, body = line[:1], line[1:]
            if tag == "+":
                current.added.append((new_no, body))
                new_no += 1
                new_left -= 1
            elif tag == "-":
                current.removed.append((old_no, body))
                old_no += 1
                old_left -= 1
            elif tag == " ":
                old_no += 1
                new_no += 1
                old_left -= 1
                new_left -= 1
            elif tag != "\\":
                # A line that is not part of the diff: stop here.
                old_left = new_left = 0
            continue
        if line.startswith("diff --git "):
            current = None
        elif line.startswith("--- "):
            old_path = clean_path(line[4:])
        elif line.startswith("+++ "):
            new_path = clean_path(line[4:])
            if new_path == "/dev/null":
                new_path = old_path
            current = FilePatch(new_path, [], [])
            patches.append(current)
        elif line.startswith("@@ "):
            match = HUNK_RE.match(line)
            if match is None or current is None:
                continue
            old_no = int(match.group(1))
            old_left = int(match.group(2) or 1)
            new_no = int(match.group(3))
            new_left = int(match.group(4) or 1)
    return patches


def check_secrets(patches):
    # Look for key-shaped text in lines the change adds.
    problems = []
    added = 0
    for patch in patches:
        for number, body in patch.added:
            added += 1
            for label, pattern in SECRET_PATTERNS:
                if pattern.search(body):
                    where = f"{patch.path} line {number}"
                    problems.append(where + f" looks like {label}")
                    break
    return problems, f"none found in {added} added lines"


def check_scope(patches):
    # Every changed file must match one of the allowed patterns.
    problems = []
    for patch in patches:
        allowed = any(
            fnmatchcase(patch.path, pattern) for pattern in ALLOWED
        )
        if not allowed:
            message = f"{patch.path} is outside the ticket scope"
            problems.append(message)
    return problems, f"all {len(patches)} changed files are allowed"


def check_tests(patches):
    # A fix needs a changed test file that adds at least one test.
    test_files = []
    new_tests = 0
    for patch in patches:
        if not fnmatchcase(patch.path, "tests/test_*.py"):
            continue
        test_files.append(patch.path)
        for _, body in patch.added:
            if TEST_DEF.search(body):
                new_tests += 1
    if not test_files:
        return ["no test file was added or changed"], ""
    if new_tests == 0:
        return ["a test file changed, but no test was added"], ""
    if len(test_files) == 1:
        note = f"{test_files[0]} adds {new_tests} tests"
    else:
        note = f"{len(test_files)} test files add {new_tests} tests"
    return [], note


def review(title, diff):
    print(f"\n--- {title} ---")
    patches = parse_diff(diff)
    added = sum(len(patch.added) for patch in patches)
    removed = sum(len(patch.removed) for patch in patches)
    print(f"Files changed: {len(patches)}")
    print(f"Lines added: {added}, removed: {removed}")
    results = [
        ("secrets", check_secrets(patches)),
        ("scope", check_scope(patches)),
        ("tests", check_tests(patches)),
    ]
    total = 0
    for label, (problems, ok_note) in results:
        if problems:
            total += len(problems)
            for problem in problems:
                print(f"BLOCK [{label}] {problem}")
        else:
            print(f"PASS  [{label}] {ok_note}")
    if total > 0:
        print(f"Verdict: SEND BACK ({total} problems)")
    else:
        print("Verdict: ACCEPT FOR HUMAN REVIEW")
        print("A person still reads the diff and runs the tests.")


# Patch 1: the agent did the job, but also did things nobody asked.
CARELESS_PATCH = "\n".join([
    "diff --git a/config/prod.toml b/config/prod.toml",
    "index 1a2b3c4..5d6e7f8 100644",
    "--- a/config/prod.toml",
    "+++ b/config/prod.toml",
    "@@ -1,2 +1,3 @@",
    " [billing]",
    ' region = "eu"',
    '+billing_key = "sk-fake-00000000000000000000"',
    "diff --git a/docs/notes.md b/docs/notes.md",
    "index 2b3c4d5..6e7f8a9 100644",
    "--- a/docs/notes.md",
    "+++ b/docs/notes.md",
    "@@ -1,2 +1,3 @@",
    " # Support notes",
    " Old rule: 24 hours.",
    "+New rule: 48 hours for free users.",
    "diff --git a/src/support/priority.py "
    "b/src/support/priority.py",
    "index 3c4d5e6..7f8a9b0 100644",
    "--- a/src/support/priority.py",
    "+++ b/src/support/priority.py",
    "@@ -1,4 +1,7 @@",
    " def priority(tier, hours):",
    '     if tier not in ("free", "pro"):',
    '         raise ValueError("unknown tier")',
    '+    admin_password = "letmein-2026"',
    "+    if hours >= 48:",
    '+        return "urgent"',
    "     if hours >= 24:",
    "",
])

# Patch 2: the same ticket, done in small steps with tests.
CAREFUL_PATCH = "\n".join([
    "diff --git a/src/support/priority.py "
    "b/src/support/priority.py",
    "index 3c4d5e6..9a8b7c6 100644",
    "--- a/src/support/priority.py",
    "+++ b/src/support/priority.py",
    "@@ -1,8 +1,10 @@",
    " def priority(tier, hours):",
    '     if tier not in ("free", "pro"):',
    '         raise ValueError("unknown tier")',
    "+    if hours >= 48:",
    '+        return "urgent"',
    "     if hours >= 24:",
    '         return "urgent"',
    '     if tier == "pro" and hours >= 4:',
    '         return "urgent"',
    '     return "normal"',
    "diff --git a/tests/test_priority.py "
    "b/tests/test_priority.py",
    "index 4d5e6f7..0a1b2c3 100644",
    "--- a/tests/test_priority.py",
    "+++ b/tests/test_priority.py",
    "@@ -1,7 +1,15 @@",
    " from priority import priority",
    " ",
    " def test_free_24_is_urgent():",
    '     assert priority("free", 24) == "urgent"',
    " ",
    "+def test_free_48_is_urgent():",
    "+    # The new rule from the ticket.",
    '+    assert priority("free", 48) == "urgent"',
    "+",
    "+def test_pro_4_is_urgent():",
    "+    # Pro tickets are urgent from 4 hours.",
    '+    assert priority("pro", 4) == "urgent"',
    "+",
    " def test_pro_3_is_normal():",
    '     assert priority("pro", 3) == "normal"',
    "",
])


def main():
    review("Patch 1: the careless agent", CARELESS_PATCH)
    review("Patch 2: the careful agent", CAREFUL_PATCH)
    print("\nThis checker only catches simple mistakes.")
    print("It cannot tell you if the code is correct or clear.")


if __name__ == "__main__":
    main()
