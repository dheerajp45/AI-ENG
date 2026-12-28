# Measure every model call: tokens, cost, latency, TTFT, outcome.
# The fake provider answers at once, so the latency and TTFT
# numbers are simulated with fixed values. Every run prints the
# same output.
import math
import pathlib
import sys

import openai

COREAI = pathlib.Path(__file__).parent.parent / "coreai"
sys.path.insert(0, str(COREAI))
from fake_llm import FakeServer, error_reply, openai_client
from fake_llm import text_reply

# Example prices in US dollars per 1 million tokens.
# These are NOT real prices. Check the pricing page.
PRICE_INPUT_PER_M = 0.50
PRICE_OUTPUT_PER_M = 2.00

MODEL = "gpt-6-luna"

PROMPTS = [
    "What is a token?", "What is an embedding?",
    "What is a context window?", "Why does temperature matter?",
    "What is RAG?", "What is a vector database?",
    "What does TTFT mean?", "What is prompt caching?",
    "What is a p95 latency?", "Why is an average misleading?",
    "What is model routing?", "What is streaming?",
    "What is a retry with backoff?", "What is a rate limit?",
    "What is a fallback?", "What is a circuit breaker?",
    "What is batching?", "What is an eval?",
    "What is LLM-as-judge?", "What is a cache hit?",
]

# Simulated timings in milliseconds, one pair per request:
# (total time, time to first token). Most are fast, the last
# two are slow. This is the "tail" that averages hide.
SIMULATED = [
    (310, 120), (290, 110), (335, 130), (302, 118),
    (318, 125), (297, 112), (325, 128), (311, 121),
    (306, 119), (288, 108), (340, 133), (299, 115),
    (315, 122), (304, 117), (322, 126), (295, 111),
    (331, 129), (309, 120), (980, 410), (1450, 720),
]

# Request number 8 (index 7) gets a pretend "too many requests".
RATE_LIMITED = 7

# Script the fake provider: one reply per request, in order.
replies = []
for i, prompt in enumerate(PROMPTS):
    if i == RATE_LIMITED:
        replies.append(error_reply(429, "Too many requests", 2))
    else:
        words = len(prompt.split())
        replies.append(text_reply(
            "A short answer.",
            input_tokens=30 + 4 * words,
            output_tokens=20 + 2 * words,
        ))
server = FakeServer(replies)


class Tracker:
    # Wraps each call and writes one record per request.
    def __init__(self, client):
        self.client = client
        self.records = []

    def ask(self, prompt, total_ms, ttft_ms):
        try:
            # Real code: client.responses.create(model=MODEL, ...)
            reply = self.client.responses.create(
                model=MODEL, input=prompt
            )
            outcome = "ok"
            tokens_in = reply.usage.input_tokens
            tokens_out = reply.usage.output_tokens
        except openai.RateLimitError:
            outcome = "rate_limited"
            tokens_in = 0
            tokens_out = 0
        cost = (tokens_in * PRICE_INPUT_PER_M
                + tokens_out * PRICE_OUTPUT_PER_M) / 1_000_000
        self.records.append({
            "outcome": outcome,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "cost": cost,
            "total_ms": total_ms,
            "ttft_ms": ttft_ms,
        })


def percentile(values, p):
    # Nearest-rank method: sort the values, then take the item
    # at position ceil(p / 100 * n). Simple and easy to check.
    ordered = sorted(values)
    rank = math.ceil(p / 100 * len(ordered))
    return ordered[rank - 1]


def report(records):
    totals = [r["total_ms"] for r in records]
    ttfts = [r["ttft_ms"] for r in records]
    n = len(records)
    ok = sum(1 for r in records if r["outcome"] == "ok")
    cost_total = sum(r["cost"] for r in records)
    print("requests:", n, "ok:", ok, "errors:", n - ok)
    print("tokens in:", sum(r["tokens_in"] for r in records))
    print("tokens out:", sum(r["tokens_out"] for r in records))
    print("average total ms:", round(sum(totals) / n, 1))
    print("p50 total ms:", percentile(totals, 50))
    print("p95 total ms:", percentile(totals, 95))
    print("p99 total ms:", percentile(totals, 99))
    print("average TTFT ms:", round(sum(ttfts) / n, 1))
    print("p95 TTFT ms:", percentile(ttfts, 95))
    print("cost per request $:", round(cost_total / n, 6))
    print("cost of this run $:", round(cost_total, 6))
    # Projection: the same cost per request, a million requests.
    print("projected for 1M requests $:",
          round(cost_total / n * 1_000_000, 2))


client = openai_client(server, max_retries=0)
tracker = Tracker(client)
for i, prompt in enumerate(PROMPTS):
    total_ms, ttft_ms = SIMULATED[i]
    tracker.ask(prompt, total_ms, ttft_ms)

report(tracker.records)

# The average looks fine. The p95 shows the slow requests.
avg = sum(r["total_ms"] for r in tracker.records) / len(PROMPTS)
p95 = percentile([r["total_ms"] for r in tracker.records], 95)
print("average vs p95 total ms:", round(avg), "vs", p95)

# What the SDK really sent for the first request (a peek).
first = server.requests[0]
print("first request model:", first["model"])
print("first request input:", first["input"])
