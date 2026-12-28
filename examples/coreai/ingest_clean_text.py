# Example 2: Clean raw page text before it goes into a search index.
# Raw pages from a PDF reader still hold headers, footers, odd
# characters and words broken across lines. We fix all of that,
# and we find the repeated header and footer automatically.
import re

# Three raw pages, much like the output of Example 1.
RAW_PAGES = [
    (
        "ACME Help Center\n"
        "Return Policy\n"
        "Most items can be returned within 30 days.\n"
        "Items must be in their original packaging.\n"
        "Open boxes are  fine, but the return ship-\n"
        "ping label must be attached.\n"
        "Page 1 of 3"
    ),
    (
        "ACME Help Center\n"
        "Damaged items\n"
        "Report damage within 48 hours of delivery.\n"
        "Attach a photo of the item and the box.\n"
        "A well-\n"
        "known courier is not required for small items.\n"
        "Page 2 of 3"
    ),
    (
        "ACME Help Center\n"
        "Of\ufb01ce visits\n"
        "Please bring a printed receipt.\n"
        "Our re\ufb02ective vests are available at the desk.\n"
        "Ask for a free exchange within\xa030 days.\n"
        "Page 3 of 3"
    ),
]

# Ligatures are two letters printed as one shape. Bad PDFs keep
# them as special characters that a search for "fi" would miss.
REPLACEMENTS = {"\ufb01": "fi", "\ufb02": "fl", "\xa0": " "}

# Words with a real hyphen that may still land at a line break.
KEEP_HYPHEN = {"well-known"}

# A lowercase word, a hyphen, a line break, then the rest.
HYPHEN_BREAK = re.compile(r"([A-Za-z]+)-\n([a-z]+)")
SPACES = re.compile(r"[ \t]+")
DIGITS = re.compile(r"\d+")


def normalise(text: str) -> str:
    # Replace odd characters before we compare or print anything.
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    return text


def edge_key(line: str) -> str:
    # "Page 1 of 3" and "Page 2 of 3" give the same key.
    return DIGITS.sub("#", line.strip())


def find_boilerplate(pages: list[str]) -> set[str]:
    # Boilerplate is text that repeats in the same place on many
    # pages. Here we look only at the first and last line.
    seen: dict[str, set[int]] = {}
    for number, page in enumerate(pages):
        lines = [
            ln.strip() for ln in page.splitlines() if ln.strip()
        ]
        for line in {lines[0], lines[-1]}:
            seen.setdefault(edge_key(line), set()).add(number)
    # Keep the keys that showed up on two or more different pages.
    return {
        key for key, found_on in seen.items() if len(found_on) >= 2
    }


def join_hyphen(match: re.Match) -> str:
    left, right = match.group(1), match.group(2)
    joined = f"{left}-{right}"
    if joined.lower() in KEEP_HYPHEN:
        return joined  # a real hyphen, kept, minus the line break
    return left + right  # a word that was broken by the line end


def clean_page(text: str, boilerplate: set[str]) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    # Drop boilerplate lines from the top and the bottom edge.
    while lines and edge_key(lines[0]) in boilerplate:
        lines.pop(0)
    while lines and edge_key(lines[-1]) in boilerplate:
        lines.pop()
    text = "\n".join(lines)
    # Join words that were split across a line break.
    text = HYPHEN_BREAK.sub(join_hyphen, text)
    # Squash double spaces and stray tabs, line by line.
    lines = [
        SPACES.sub(" ", ln).strip() for ln in text.splitlines()
    ]
    return "\n".join(lines)


pages = [normalise(raw) for raw in RAW_PAGES]
boilerplate = find_boilerplate(pages)
cleaned = [clean_page(page, boilerplate) for page in pages]

words_before = sum(len(page.split()) for page in pages)
words_after = sum(len(page.split()) for page in cleaned)

# Print the result. The boilerplate keys are sorted so the output
# is the same on every run.
print("pages:", len(pages))
print("boilerplate on page edges:", ", ".join(sorted(boilerplate)))
print()
for number, text in enumerate(cleaned, start=1):
    print(f"--- page {number} ({len(text.split())} words) ---")
    print(text)
    print()
print(f"words before: {words_before}")
print(f"words after:  {words_after}")
