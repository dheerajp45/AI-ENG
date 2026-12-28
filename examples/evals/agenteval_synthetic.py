# Plan coverage dimensions, generate synthetic test cases with
# a model, filter bad cases with rules, and tag as "silver".
import json
import pathlib
import sys

sys.path.insert(
    0, str(pathlib.Path(__file__).parent.parent / "coreai")
)
from fake_llm import FakeServer, openai_client, text_reply

INTENTS = ["refund", "shipping"]
DIFFICULTIES = ["easy", "hard"]
LANGUAGES = ["en", "es"]

# Scripted replies from our pretend generator model, including
# flawed cases (short, label leak, duplicate) to filter out.
SCRIPTED = [
    {"question": "My mug arrived cracked, can I get a refund?"},
    {"question": "Help?"},  # too short
    {"question": "My order was wrong, expected_intent: refund."},
    {"question": "El paquete llego roto, quiero un reembolso."},
    {"question": "Where is my package right now?"},
    {"question": "Where is my package right now?"},  # duplicate
    {"question": "Customs held my box for ten days, what next?"},
    {"question": "Mi envio lleva una semana detenido en aduana."},
]

server = FakeServer([text_reply(json.dumps(x)) for x in SCRIPTED])
client = openai_client(server)  # real code: client = OpenAI()

# 1. Plan coverage grid: intent x difficulty x language.
plan = [
    (intent, diff, lang)
    for intent in INTENTS
    for diff in DIFFICULTIES
    for lang in LANGUAGES
]
print("Planned cells:", len(plan))

# 2. Generate candidate cases, dropping broken JSON replies.
candidates = []
for intent, diff, lang in plan:
    prompt = (
        f"Write 1 {diff} {lang} support question for {intent}. "
        'Return JSON: {"question": "..."}'
    )
    res = client.responses.create(model="gpt-6-luna", input=prompt)
    try:
        data = json.loads(res.output_text)
        question = str(data["question"])
    except (json.JSONDecodeError, KeyError, TypeError):
        print("Dropped (bad JSON):", res.output_text)
        continue
    candidates.append({
        "question": question,
        "intent": intent,
        "difficulty": diff,
        "language": lang,
    })

# 3. Filter aggressively and mark survivors as "silver".
seen = set()
silver = []
leak_markers = ("expected_intent", "label:", "return json")
for item in candidates:
    q = item["question"].strip()
    norm = q.lower()
    if len(q) < 12:
        print("Dropped (too short):", q)
    elif any(marker in norm for marker in leak_markers):
        print("Dropped (leaks label or prompt):", q)
    elif norm in seen:
        print("Dropped (duplicate):", q)
    else:
        seen.add(norm)
        item["tier"] = "silver"
        item["needs_review"] = True
        silver.append(item)

print("Kept silver cases:", len(silver))
for row in silver:
    lang = row["language"]
    diff = row["difficulty"]
    print(f"  {lang} {diff} -> {row['question']}")
