# Build a chat-format JSONL dataset, catch bad rows, split it,
# and count tokens with tiktoken.
import json
import random

import tiktoken

SYSTEM = (
    "You write short, warm replies for Fern Bakery. "
    "Use two sentences and end with: Fern Bakery"
)


def chat(user, assistant):
    # One training example: system, user, then the answer.
    return {
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
            {"role": "assistant", "content": assistant},
        ]
    }


row_open = chat(
    "When do you open on Saturday?",
    "We open at 8 am on Saturday and close at 2 pm. "
    "Come early for warm croissants. Fern Bakery",
)
bad_role = chat(
    "Can you cater a party for 20 people?",
    "Yes, we cater parties of 10 or more with two days' notice. "
    "Call us to plan the menu. Fern Bakery",
)
bad_role["messages"][0]["role"] = "chef"

# The raw file: nine good rows, one duplicate and two mistakes.
RAW_ROWS = [
    chat(
        "Do you have gluten-free bread?",
        "Yes, we bake gluten-free loaves each morning. "
        "Please order one day ahead. Fern Bakery",
    ),
    row_open,
    chat(
        "Can I order a birthday cake?",
        "Yes, please order cakes three days before the party. "
        "We will call to confirm the design. Fern Bakery",
    ),
    bad_role,
    chat(
        "Do you deliver?",
        "We deliver within 5 km for a small fee. "
        "Order before 11 am for same-day delivery. Fern Bakery",
    ),
    chat(
        "Are there vegan options?",
        "Yes, we make vegan banana bread and oat cookies daily. "
        "Ask us about today's tray. Fern Bakery",
    ),
    chat("Do you sell coffee?", ""),
    chat(
        "Do you have sourdough today?",
        "We bake sourdough every morning and sell it "
        "until it runs out. Ask us to slice it for free. "
        "Fern Bakery",
    ),
    row_open,
    chat(
        "Do you have birthday candles?",
        "Yes, we keep candles and gift boxes behind the counter. "
        "Just ask a baker for help. Fern Bakery",
    ),
    chat(
        "Are you open on New Year's Day?",
        "We are closed on New Year's Day and open again "
        "on 2 January. Happy holidays from all of us. "
        "Fern Bakery",
    ),
    chat(
        "Can I bring my dog inside?",
        "Well-behaved dogs are welcome in our outdoor "
        "seating area. Water bowls are by the door. "
        "Fern Bakery",
    ),
]

ALLOWED_ROLES = {"system", "user", "assistant"}


def validate(rows):
    # Check every row and return (good rows, problem messages).
    good = []
    problems = []
    seen = {}
    for number, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            problems.append(f"Row {number}: not a JSON object")
            continue
        messages = row.get("messages")
        if not isinstance(messages, list) or not messages:
            problems.append(f"Row {number}: no messages list")
            continue
        bad = False
        for message in messages:
            role = message.get("role")
            content = message.get("content")
            if role not in ALLOWED_ROLES:
                problems.append(
                    f"Row {number}: role {role!r} is not allowed"
                )
                bad = True
                break
            if not isinstance(content, str) or not content.strip():
                problems.append(
                    f"Row {number}: {role} text is empty"
                )
                bad = True
                break
        if bad:
            continue
        if messages[-1]["role"] != "assistant":
            problems.append(
                f"Row {number}: must end with an assistant message"
            )
            continue
        key = json.dumps(messages, sort_keys=True)
        if key in seen:
            problems.append(
                f"Row {number}: duplicate of row {seen[key]}"
            )
            continue
        seen[key] = number
        good.append(row)
    return good, problems


def split(rows, test_size, seed=7):
    # Shuffle a copy, then hold out a small test set.
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    return shuffled[test_size:], shuffled[:test_size]


def token_count(row, encoder):
    # Count message text only. Chat formats add a few special
    # tokens per message, so real counts are slightly higher.
    total = 0
    for message in row["messages"]:
        total += len(encoder.encode(message["content"]))
    return total


good, problems = validate(RAW_ROWS)
print(f"Rows read: {len(RAW_ROWS)}")
for problem in problems:
    print(problem)
print(f"Valid unique rows: {len(good)}")

train, test = split(good, test_size=2)
print(f"\nSplit (seed 7): train={len(train)}, test={len(test)}")
for row in test:
    print(f"  test question: {row['messages'][1]['content']}")

# JSONL: one JSON object per line, ready for a fine-tuning tool.
jsonl_lines = [json.dumps(row, ensure_ascii=False) for row in train]
print(f"\nTrain JSONL lines: {len(jsonl_lines)}")
parsed = [json.loads(line) for line in jsonl_lines]
print("Each line parses back:", all(parsed))

encoder = tiktoken.get_encoding("o200k_base")
train_tokens = [token_count(row, encoder) for row in train]
test_tokens = [token_count(row, encoder) for row in test]
all_tokens = train_tokens + test_tokens
mean = round(sum(all_tokens) / len(all_tokens), 1)
print(f"\nContent tokens (o200k_base): total={sum(all_tokens)}")
print(f"Average per example: {mean}")
print(f"Longest example: {max(all_tokens)} tokens")
print(f"Train tokens: {sum(train_tokens)}")
print(f"Test tokens: {sum(test_tokens)}")
