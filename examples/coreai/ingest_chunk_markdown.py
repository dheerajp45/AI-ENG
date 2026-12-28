# Example 3: Turn a markdown document into structure-aware chunks.
# A heading starts a new section. Inside a section, paragraphs are
# packed together up to a word limit. Lists, tables and sentences
# are never cut in half. Each chunk starts with its section path,
# so the chunk still makes sense when it is read on its own.
import re

MAX_WORDS = 40
SOURCE = "staff_handbook.md"

DOCUMENT = """# Staff Handbook

This handbook explains how we look after customers and how we
handle returns, exchanges and refunds in every shop.

## Opening the shop

Before the doors open, the duty manager must:

- unlock the back door and switch off the alarm
- check that the card machine is working
- count the cash in the till and write it down

## Returns

We accept returns within 30 days when the customer has a
receipt. Items must be clean and in their original packaging.

### Refunds

Refunds go back to the same card that paid for the item. The
money usually arrives within five working days. If the card has
expired, the customer can choose a bank transfer instead.

A refund above 200 pounds needs approval from the store
manager. Write the approval code on the receipt and keep a copy
in the refund folder.

### Exchanges

An exchange follows the same rules as a refund. If the new item
costs more, the customer pays the difference at the till.

## Delivery

Standard delivery takes three to five working days. Orders
placed before 2 pm are sent the same day. Large furniture is
delivered by a partner company, and the driver will call the
customer one hour before arrival.
If nobody is home, the driver leaves a card and tries again
the next working day. Express delivery is not available for
furniture or for orders sent to a post office box.

## Prices

| Item | Price | In stock |
| --- | --- | --- |
| Mug | 8 | yes |
| T-shirt | 15 | yes |
| Gift card | 25 | no |
"""

HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
WORD = re.compile(r"[A-Za-z0-9']+")  # a simple word counter
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def word_count(text: str) -> int:
    return len(WORD.findall(text))


def split_sections(markdown: str) -> list[tuple[str, str]]:
    # Walk the lines and collect one (section path, body) pair
    # each time a heading starts a new section.
    sections: list[tuple[str, str]] = []
    path: list[str] = []  # the chain of headings we are under
    body: list[str] = []
    in_fence = False  # true inside a ``` code block

    def flush() -> None:
        text = "\n".join(body).strip()
        if text and path:
            sections.append((" > ".join(path), text))
        body.clear()

    for line in markdown.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
        match = None if in_fence else HEADING.match(line)
        if match:
            flush()
            level = len(match.group(1))
            title = match.group(2).strip()
            # A level 2 heading replaces the old level 2 heading
            # and anything deeper under it.
            path = path[: level - 1] + [title]
        else:
            body.append(line)
    flush()
    return sections


def split_blocks(body: str) -> list[str]:
    # A blank line separates blocks: paragraphs, lists and tables.
    parts = re.split(r"\n\s*\n", body.strip())
    return [part.strip() for part in parts if part.strip()]


def is_whole_block(block: str) -> bool:
    # Lists and tables are kept in one piece, even when long.
    # Half a table is worse than a chunk that is a bit too big.
    first = block.lstrip()[0]
    return first in "-*|"


def split_long(block: str, limit: int) -> list[str]:
    # A long paragraph is cut between sentences only, never
    # inside a sentence.
    if word_count(block) <= limit or is_whole_block(block):
        return [block]
    pieces: list[str] = []
    current = ""
    for sentence in SENTENCE_END.split(block):
        candidate = f"{current} {sentence}".strip()
        if current and word_count(candidate) > limit:
            pieces.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


def chunk_section(body: str, limit: int = MAX_WORDS) -> list[str]:
    # Greedy packing: add the next block while the chunk stays
    # within the limit. Start a new chunk when it would not fit.
    blocks: list[str] = []
    for block in split_blocks(body):
        blocks.extend(split_long(block, limit))
    chunks: list[str] = []
    current: list[str] = []
    for block in blocks:
        candidate = "\n\n".join(current + [block])
        if current and word_count(candidate) > limit:
            chunks.append("\n\n".join(current))
            current = [block]
        else:
            current.append(block)
    if current:
        chunks.append("\n\n".join(current))
    return chunks


# Build one record per chunk. The section path goes at the top of
# the chunk text, so a reader (or a model) knows where it came
# from even when the chunk is shown alone.
records = []
for section, body in split_sections(DOCUMENT):
    for chunk in chunk_section(body):
        text = f"{section}\n\n{chunk}"
        records.append(
            {
                "source": SOURCE,
                "section": section,
                "chunk": len(records) + 1,
                "words": word_count(text),
                "text": text,
            }
        )

sizes = [rec["words"] for rec in records]
print("source:", SOURCE)
print("chunks:", len(records))
print("words per chunk: from", min(sizes), "to", max(sizes))
for rec in records:
    print()
    print(
        f"--- chunk {rec['chunk']} of {len(records)}: "
        f"{rec['section']} ({rec['words']} words) ---"
    )
    print(rec["text"])
