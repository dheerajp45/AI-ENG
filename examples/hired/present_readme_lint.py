# present_readme_lint.py
# Check a README text for the five sections every portfolio
# project needs. Plain Python, no packages to install.

# Each required section and the heading words that count.
REQUIRED = {
    "problem": ["problem", "why", "motivation"],
    "demo": ["demo", "example", "try it"],
    "architecture diagram": ["architecture", "diagram"],
    "setup": ["setup", "install", "getting started"],
    "metrics": ["metrics", "results", "benchmark"],
}

# A made-up README. It has a diagram heading but no image.
README = """\
# Ticket Helper

## Why this exists
Support agents lose time on repeat questions.

## Architecture
The app has three parts: a web page, an API and a database.

## Install
pip install -r requirements.txt

## Results
Median reply time went down a lot.
"""


def headings(text):
    # A heading is a line that starts with one or more "#".
    found = []
    for line in text.splitlines():
        if line.startswith("#"):
            found.append(line.lstrip("#").strip().lower())
    return found


def check(text):
    # Return one (section, found) pair per required section.
    titles = headings(text)
    results = []
    for section, words in REQUIRED.items():
        found = any(w in t for t in titles for w in words)
        if section == "architecture diagram":
            # A heading is not enough: a diagram must be shown.
            found = found and ("![" in text or "```mermaid" in text)
        results.append((section, found))
    return results


if __name__ == "__main__":
    # Only run the demo when this file is run directly,
    # so a test can import check() without printing.
    for section, found in check(README):
        mark = "ok" if found else "MISSING"
        print(f"[{mark}] {section}")

    count = sum(1 for _, found in check(README) if found)
    print(f"{count} of {len(REQUIRED)} sections found")
