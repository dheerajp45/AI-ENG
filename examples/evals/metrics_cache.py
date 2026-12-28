# Two caches in front of a (fake) model:
# 1. an exact cache: the same question text -> the saved answer
# 2. a semantic cache: a similar question -> the saved answer
# Then we count hits, misses and the money the hits saved.
import hashlib
import pathlib
import re
import sys

# The first run downloads the small model (needs the internet).

import numpy as np
from sentence_transformers import SentenceTransformer

COREAI = pathlib.Path(__file__).parent.parent / "coreai"
sys.path.insert(0, str(COREAI))
from fake_llm import FakeServer, openai_client, text_reply

# Example prices in US dollars per 1 million tokens.
# These are NOT real prices. Check the pricing page.
PRICE_INPUT_PER_M = 0.50
PRICE_OUTPUT_PER_M = 2.00
MODEL = "gpt-6-luna"

# How close two questions must be (cosine similarity) to count
# as the same question. Tune this on your own data.
THRESHOLD = 0.80

QUESTIONS = [
    "What is a token?",
    "What is a token?",
    "what is a token ?",
    "Can you explain what a token is?",
    "What does temperature mean?",
    "How does temperature change an answer?",
    "What is a vector database?",
    "Tell me what a vector database is.",
    "How do I make a cup of tea?",
    "What is the capital of France?",
    "What is prompt caching?",
    "Explain prompt caching to me.",
]

# The fake model always answers the same short text, and it
# counts the tokens. The answer is not important here.
server = FakeServer(lambda body: text_reply(
    "A short answer.",
    input_tokens=30 + 4 * len(body["input"].split()),
    output_tokens=25,
))
client = openai_client(server, max_retries=0)


def cache_key(text):
    # A fingerprint of the normalised text.
    return hashlib.sha256(normalise(text).encode()).hexdigest()


def cost_of(tokens_in, tokens_out):
    return (tokens_in * PRICE_INPUT_PER_M
            + tokens_out * PRICE_OUTPUT_PER_M) / 1_000_000


def normalise(text):
    # Lower case, no punctuation, single spaces. Then
    # "what is a token ?" and "What is a token?" match.
    text = re.sub(r"[^a-z0-9 ]", "", text.lower())
    return " ".join(text.split())


class Cache:
    def __init__(self):
        self.exact = {}      # hash of normalised text -> answer
        self.texts = []      # questions stored for semantic search
        self.vectors = []    # their embeddings, unit length
        self.answers = []    # their answers
        self.model = SentenceTransformer(
            "sentence-transformers/all-MiniLM-L6-v2"
        )
        self.hits = {"exact": 0, "semantic": 0}
        self.misses = 0
        self.saved = 0.0

    def embed(self, text):
        vector = self.model.encode(text)
        # Unit length, so a dot product is the cosine similarity.
        return vector / np.linalg.norm(vector)

    def lookup(self, question):
        key = cache_key(question)
        if key in self.exact:
            self.hits["exact"] += 1
            return "exact", self.exact[key]
        if self.vectors:
            scores = np.array(self.vectors) @ self.embed(question)
            best = int(np.argmax(scores))
            if scores[best] >= THRESHOLD:
                self.hits["semantic"] += 1
                return "semantic", self.answers[best]
        self.misses += 1
        return None, None

    def store(self, question, answer):
        key = cache_key(question)
        self.exact[key] = answer
        self.texts.append(question)
        self.vectors.append(self.embed(question))
        self.answers.append(answer)


cache = Cache()
calls = 0
model_cost = 0.0

for question in QUESTIONS:
    kind, answer = cache.lookup(question)
    if kind is None:
        # Real code: client.responses.create(model=MODEL, input=...)
        reply = client.responses.create(model=MODEL, input=question)
        calls += 1
        cost = cost_of(reply.usage.input_tokens,
                       reply.usage.output_tokens)
        model_cost += cost
        cache.store(question, reply.output_text)
        print(f"{'MISS':<10}{question}")
    else:
        # A hit costs nothing. It saves one model call.
        print(f"{kind.upper():<10}{question}")

# The cost of a hit is the cost of the call it avoided. We can
# estimate it from the answer length we stored, so use the average
# cost of the real calls for each hit.
average_cost = model_cost / calls
hits = cache.hits["exact"] + cache.hits["semantic"]
total = len(QUESTIONS)

print()
print("questions:", total)
print("model calls:", calls)
print("exact hits:", cache.hits["exact"])
print("semantic hits:", cache.hits["semantic"])
print("hit rate:", round(hits / total, 3))
print("model cost $:", round(model_cost, 6))
print("saved by hits $:", round(average_cost * hits, 6))
without = model_cost + average_cost * hits
print("cost without cache $:", round(without, 6))
