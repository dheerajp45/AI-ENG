# Compare a strong prompt with a pretend fine-tuned copy on the
# same held-out cases. The fake provider scripts every reply.
from fake_llm import FakeServer, openai_client, text_reply

MODEL = "gpt-6-luna"
BASE_RULES = (
    "You sort bakery messages into exactly one label: "
    "REFUND, DELIVERY, ALLERGY, or HOURS. "
    "Reply with the label only. No other text."
)
TUNED_RULES = "Sort the message. Reply with one label only."

# Held-out cases: kept out of training so the score is fair.
TEST_CASES = [
    ("My loaf arrived squashed. I want my money back.", "REFUND"),
    ("Can I change the delivery address for tomorrow?", "DELIVERY"),
    ("Does the seeded loaf contain sesame?", "ALLERGY"),
    ("Are you open on Sunday morning?", "HOURS"),
    ("I was charged twice for one cake.", "REFUND"),
    ("My delivery never arrived and I want a refund.", "REFUND"),
    ("Do you bake anything without nuts?", "ALLERGY"),
    ("What time do you close on Friday?", "HOURS"),
]

# Replies written in advance. The second list is the "tuned" copy.
BASE_REPLIES = [
    "REFUND", "HOURS", "ALLERGY", "HOURS.",
    "REFUND", "REFUND", "ALLERGY", "HOURS",
]
TUNED_REPLIES = [
    "REFUND", "DELIVERY", "ALLERGY", "HOURS",
    "REFUND", "DELIVERY", "ALLERGY", "HOURS",
]


def ask(client, message, rules):
    # Send one real SDK request; return the trimmed reply text.
    reply = client.responses.create(
        model=MODEL,
        instructions=rules,
        input=message,
    )
    return reply.output_text.strip()


def run(rules, scripted):
    # A real tuned copy has its own model ID. Here both runs use
    # the same name because the fake server scripts each reply.
    server = FakeServer([text_reply(x) for x in scripted])
    client = openai_client(server)  # real code: client = OpenAI()
    got = [ask(client, message, rules) for message, _ in TEST_CASES]
    return got, server


base_got, base_server = run(BASE_RULES, BASE_REPLIES)
tuned_got, tuned_server = run(TUNED_RULES, TUNED_REPLIES)

model_sent = base_server.requests[0]["model"]
print(f"Model sent to fake provider: {model_sent}")
print(f"Rule characters: baseline={len(BASE_RULES)} "
      f"tuned={len(TUNED_RULES)}")
print()

for i, ((message, want), base, tuned) in enumerate(
    zip(TEST_CASES, base_got, tuned_got), start=1
):
    base_mark = "ok" if base == want else "no"
    tuned_mark = "ok" if tuned == want else "no"
    print(f"Case {i}: {message}")
    print(
        f"  want={want} | base={base} ({base_mark}) | "
        f"tuned={tuned} ({tuned_mark})"
    )

n = len(TEST_CASES)
base_right = sum(g == w for g, (_, w) in zip(base_got, TEST_CASES))
tuned_right = sum(
    g == w for g, (_, w) in zip(tuned_got, TEST_CASES)
)
base_rate = round(base_right / n, 3)
tuned_rate = round(tuned_right / n, 3)
change = tuned_right / n - base_right / n
print(f"\nHeld-out cases: {n}")
print(f"Baseline prompt: {base_right}/{n} = {base_rate}")
print(f"Fine-tuned copy: {tuned_right}/{n} = {tuned_rate}")
print(f"Change: {tuned_right - base_right:+d} case, {change:+.3f}")
print(f"Requests per run: {len(tuned_server.requests)}")
