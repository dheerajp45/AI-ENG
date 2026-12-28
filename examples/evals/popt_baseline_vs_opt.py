# A tiny prompt optimiser in plain Python, using the OpenAI SDK
# pointed at our local FakeServer.
# In real code, remove the fake_llm import and FakeServer,
# and write: client = OpenAI()
import pathlib
import sys

import tiktoken

sys.path.insert(
    0, str(pathlib.Path(__file__).parent.parent / "coreai")
)
from fake_llm import FakeServer, openai_client, text_reply

LABELS = ("billing", "bug", "feature")
ENC = tiktoken.get_encoding("cl100k_base")

# 18 labelled tickets split into train (6), val (6), test (6).
TRAIN = [
    ("Charged twice on my April invoice", "billing"),
    ("App crashes when I click Export PDF", "bug"),
    ("Please add dark mode to settings", "feature"),
    ("Need a VAT receipt for order 412", "billing"),
    ("Login button spins forever on Safari", "bug"),
    ("Can we export reports as CSV?", "feature"),
]

VAL = [
    ("My card was billed after I cancelled", "billing"),
    ("Search bar returns a 500 error", "bug"),
    ("Would love keyboard shortcuts", "feature"),
    ("Refund still missing after 10 days", "billing"),
    ("Profile photo upload fails silently", "bug"),
    ("Add Slack alerts for new comments", "feature"),
]

TEST = [
    ("Wrong tax rate on our team plan", "billing"),
    ("Save draft button deletes my text", "bug"),
    ("Support SSO login with Okta", "feature"),
    ("Cannot update my billing email", "billing"),
    ("Table sorting breaks on empty rows", "bug"),
    ("Let users pin favourite dashboards", "feature"),
]


def scripted_model(body):
    # Simulate a small model whose accuracy depends on the prompt.
    inst = body.get("instructions", "").lower()
    text = body.get("input", "").lower()
    last_line = text.splitlines()[-1]

    has_labels = ", ".join(LABELS) in inst
    has_rule = "one word only" in inst
    has_demos = "examples:" in text

    if any(w in last_line for w in (
        "invoice", "vat", "card", "refund", "tax", "billing"
    )):
        truth = "billing"
    elif any(w in last_line for w in (
        "crash", "spins", "500", "fails", "deletes", "breaks"
    )):
        truth = "bug"
    else:
        truth = "feature"

    # Baseline without labels outputs "bug" or "general support".
    if not has_labels:
        if truth == "bug":
            return text_reply("bug")
        return text_reply("general support")
    if not has_rule and not has_demos:
        if truth == "feature":
            return text_reply("bug")
        return text_reply(f"Category: {truth}.")
    if has_rule and not has_demos:
        if "tax" in last_line or "refund" in last_line:
            return text_reply("bug")
        return text_reply(truth)
    return text_reply(truth)


def build_prompt(ticket, demos):
    if not demos:
        return f"Ticket: {ticket}"
    lines = ["Examples:"]
    for ex_text, ex_label in demos:
        lines.append(f"- {ex_text} -> {ex_label}")
    lines.append(f"Ticket: {ticket}")
    return "\n".join(lines)


def extra_input_tokens(inst, demos, base_inst):
    base_txt = base_inst + "\n" + build_prompt("", [])
    cur_txt = inst + "\n" + build_prompt("", demos)
    return len(ENC.encode(cur_txt)) - len(ENC.encode(base_txt))


def exact_match(pred, gold):
    return 1.0 if pred.strip().lower() == gold else 0.0


def evaluate(client, instruction, demos, split):
    score = 0.0
    for ticket, gold in split:
        resp = client.responses.create(
            model="gpt-6-luna",
            instructions=instruction,
            input=build_prompt(ticket, demos),
        )
        score += exact_match(resp.output_text, gold)
    return round(score / len(split), 3)


def bootstrap_demos(client, instruction, train_split, max_demos=3):
    # Keep one passing example per label from the train split.
    picked = []
    seen = set()
    for ticket, gold in train_split:
        if gold in seen:
            continue
        resp = client.responses.create(
            model="gpt-6-luna",
            instructions=instruction,
            input=build_prompt(ticket, []),
        )
        if exact_match(resp.output_text, gold) == 1.0:
            picked.append((ticket, gold))
            seen.add(gold)
        if len(picked) >= max_demos:
            break
    return picked


server = FakeServer(scripted_model)
client = openai_client(server)  # real code: client = OpenAI()

base_inst = "Classify this support ticket."
label_list = ", ".join(LABELS)
candidates = [
    f"Classify the ticket as: {label_list}.",
    (
        f"Classify the ticket into {label_list}. "
        "Reply with one word only."
    ),
]

rows = [("Baseline", base_inst, [])]
for inst in candidates:
    demos = bootstrap_demos(client, inst, TRAIN, max_demos=3)
    for demo_set in ([], demos):
        tr = evaluate(client, inst, demo_set, TRAIN)
        va = evaluate(client, inst, demo_set, VAL)
        print(
            f"demos={len(demo_set)} | train={tr} "
            f"| val={va} | inst={inst[:34]}..."
        )
    if inst == candidates[-1]:
        rows.append(("Tuned instruction only", inst, []))
        rows.append((f"Tuned + {len(demos)} demos", inst, demos))

print("\nVersion                | train | val   | test  | +tokens")
print("-----------------------+-------+-------+-------+--------")
for name, inst, demos in rows:
    tr = evaluate(client, inst, demos, TRAIN)
    va = evaluate(client, inst, demos, VAL)
    te = evaluate(client, inst, demos, TEST)
    tok = extra_input_tokens(inst, demos, base_inst)
    print(f"{name:22} | {tr:<5} | {va:<5} | {te:<5} | {tok}")
