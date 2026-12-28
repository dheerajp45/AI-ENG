# Model routing: easy questions go to a cheap model, hard ones to
# a strong model. We compare two plans on the same 20 questions:
#   A. send everything to the strong model (the baseline)
#   B. use the router
# The fake models are scripted, so the quality numbers show how to
# MEASURE a change. They are not a test of real models.
import math
import pathlib
import re
import sys

COREAI = pathlib.Path(__file__).parent.parent / "coreai"
sys.path.insert(0, str(COREAI))
from fake_llm import FakeServer, openai_client, text_reply

CHEAP = "gpt-6-luna"
STRONG = "gpt-6.3-astra"

# Example prices in US dollars per 1 million (input, output) tokens.
# These are NOT real prices. Check the pricing page.
PRICES = {CHEAP: (0.50, 2.00), STRONG: (3.00, 15.00)}

# Simulated speed: (fixed delay ms, ms per output token).
SPEED = {CHEAP: (120, 6), STRONG: (400, 15)}

# Words that suggest a question needs careful thought.
HARD_WORDS = {
    "compare", "why", "explain", "design", "debug", "tradeoff",
}

# (question, keyword a good answer mentions, is it really hard?)
# The "stealth" hard question has no trigger word and is short,
# so the router will get it wrong. We keep it to be honest.
DATASET = [
    ("What is a token?", "piece", False),
    ("What is an embedding?", "vector", False),
    ("What is streaming?", "chunks", False),
    ("What does TTFT stand for?", "first", False),
    ("What is a rate limit?", "requests", False),
    ("What is a cache hit?", "saved", False),
    ("What is an eval?", "test", False),
    ("What is RAG?", "retrieval", False),
    ("What is a context window?", "tokens", False),
    ("What is a p50 latency?", "median", False),
    ("What is a fallback model?", "backup", False),
    ("What is batching?", "group", False),
    ("Compare RAG and fine-tuning for a support bot.",
     "retrieval", True),
    ("Why does p95 latency rise under heavy load?", "queue", True),
    ("Explain how a circuit breaker protects a service.",
     "failures", True),
    ("Design a cache for a chatbot with many users.",
     "invalidation", True),
    ("Debug this: my streaming reply stops halfway.",
     "timeout", True),
    ("Explain the tradeoff between a bigger context window and "
     "cost when a long chat holds many documents.",
     "latency", True),
    ("A user uploads a 40 page PDF and asks three questions. "
     "Which steps should run first?", "chunking", True),
    ("Which is faster when traffic doubles, scaling up or "
     "batching?", "replicas", True),
]

ITEMS = {q: (keyword, hard) for q, keyword, hard in DATASET}


def fake_provider(body):
    # The scripted answers. The cheap model gets every hard
    # question wrong. The strong model gets them all right.
    keyword, hard = ITEMS[body["input"]]
    words = len(body["input"].split())
    if body["model"] == CHEAP and hard:
        answer = "I think it is probably fine."
    else:
        answer = f"The answer covers {keyword} clearly."
        if hard:
            # Hard questions get longer answers, so they are slower.
            answer += (" It explains each step in order, with a"
                       " short example for the reader to follow.")
    return text_reply(answer, input_tokens=30 + 4 * words)


server = FakeServer(fake_provider)
client = openai_client(server, max_retries=0)


def normalise(text):
    text = re.sub(r"[^a-z0-9 ]", "", text.lower())
    return " ".join(text.split())


def is_hard(question):
    # The router's rule: long, or contains a hard word.
    words = normalise(question).split()
    return len(words) > 12 or any(w in HARD_WORDS for w in words)


def run_plan(name, pick_model):
    rows = []
    for question, keyword, hard in DATASET:
        model = pick_model(question)
        # Real code: client.responses.create(model=model, input=...)
        reply = client.responses.create(model=model, input=question)
        tokens_in = reply.usage.input_tokens
        tokens_out = reply.usage.output_tokens
        price_in, price_out = PRICES[model]
        cost = (tokens_in * price_in + tokens_out * price_out) / 1e6
        base, per_token = SPEED[model]
        ms = base + per_token * tokens_out
        rows.append({
            "model": model,
            "cost": cost,
            "ms": ms,
            "good": keyword in reply.output_text,
            "hard": hard,
        })
    return rows


def p95(values):
    # Nearest-rank: the item at position ceil(0.95 * n).
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1]


def summary(name, rows):
    n = len(rows)
    cost = sum(r["cost"] for r in rows) * 1000 / n
    avg_ms = sum(r["ms"] for r in rows) / n
    quality = 100 * sum(r["good"] for r in rows) / n
    return {
        "name": name,
        "cost": round(cost, 4),
        "avg_ms": round(avg_ms, 1),
        "p95_ms": p95([r["ms"] for r in rows]),
        "quality": round(quality, 1),
    }


baseline_rows = run_plan("all strong", lambda q: STRONG)
router_rows = run_plan(
    "router", lambda q: STRONG if is_hard(q) else CHEAP
)

# Show where the router sent each question, and the mistakes.
to_cheap = sum(r["model"] == CHEAP for r in router_rows)
print("routed to cheap:", to_cheap)
misses = [q for (q, _, hard), r in zip(DATASET, router_rows)
          if hard and r["model"] == CHEAP]
print("hard questions sent to cheap:", len(misses))
for q in misses:
    print("  -", q)
print()

rows = [summary("A. all strong", baseline_rows),
        summary("B. router", router_rows)]
print(f"{'plan':<16}{'$/1000 req':>12}{'avg ms':>9}"
      f"{'p95 ms':>9}{'quality %':>11}")
for s in rows:
    print(f"{s['name']:<16}{s['cost']:>12}{s['avg_ms']:>9}"
          f"{s['p95_ms']:>9}{s['quality']:>11}")

a, b = rows
print()
print("cost change %:",
      round(100 * (b["cost"] - a["cost"]) / a["cost"], 1))
print("p95 change ms:", b["p95_ms"] - a["p95_ms"])
print("quality change points:",
      round(b["quality"] - a["quality"], 1))
