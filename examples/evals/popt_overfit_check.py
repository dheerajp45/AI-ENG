# Why train / validation / test splits prevent prompt overfitting.
# In real code, remove the fake_llm import and FakeServer,
# and write: client = OpenAI()
import pathlib
import sys

sys.path.insert(
    0, str(pathlib.Path(__file__).parent.parent / "coreai")
)
from fake_llm import FakeServer, openai_client, text_reply

TRAIN = [
    ("Card charged twice today", "billing"),
    ("Card declined on checkout", "billing"),
    ("Export button crashes app", "bug"),
    ("Export fails on large file", "bug"),
]

VAL = [
    ("Need a VAT invoice copy", "billing"),
    ("Refund missing from April", "billing"),
    ("Login page shows 500 error", "bug"),
    ("Dark mode toggle requested", "feature"),
]

TEST = [
    ("Wrong tax on annual plan", "billing"),
    ("Save button wipes my notes", "bug"),
    ("Add CSV download to table", "feature"),
    ("Billed after cancelling", "billing"),
]


def scripted_model(body):
    inst = body.get("instructions", "").lower()
    ticket = body.get("input", "").lower()

    # Overfit prompt relies on brittle surface keywords from train.
    if "if 'card' say billing" in inst:
        if "card" in ticket:
            return text_reply("billing")
        if "export" in ticket:
            return text_reply("bug")
        return text_reply("feature")

    # General prompt handles meaning across unseen wording.
    if any(w in ticket for w in (
        "card", "vat", "invoice", "refund", "tax", "billed"
    )):
        return text_reply("billing")
    if any(w in ticket for w in (
        "crash", "fails", "500", "wipes"
    )):
        return text_reply("bug")
    return text_reply("feature")


def score_split(client, inst, split):
    hits = 0
    for text, gold in split:
        resp = client.responses.create(
            model="gpt-6-luna",
            instructions=inst,
            input=text,
        )
        if resp.output_text.strip().lower() == gold:
            hits += 1
    return round(hits / len(split), 3)


server = FakeServer(scripted_model)
client = openai_client(server)  # real code: client = OpenAI()

prompts = {
    "overfit_rules": (
        "If 'card' say billing. If 'export' say bug."
    ),
    "general_rules": (
        "Classify into billing, bug, or feature by intent."
    ),
}

print("candidate      | train | val   | test")
print("---------------+-------+-------+------")
for name, inst in prompts.items():
    tr = score_split(client, inst, TRAIN)
    va = score_split(client, inst, VAL)
    te = score_split(client, inst, TEST)
    print(f"{name:14} | {tr:<5} | {va:<5} | {te:<5}")
