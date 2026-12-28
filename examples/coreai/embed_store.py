# A tiny vector store, written by hand. It keeps one numpy
# matrix (one row per vector) and one list of items (the text
# and the metadata for each row). Then it does top-k search,
# with an optional metadata filter.
import hashlib
import re

import numpy as np

from fake_llm import FakeServer, openai_client

# This is a pretend provider. Its answers are written in
# advance, so this file runs with no key and no internet.
# Real code: client = OpenAI(), with OPENAI_API_KEY set.

DIMS = 256  # numbers per vector in this pretend provider


def toy_vector(text, dims=DIMS):
    # A pretend embedding: each word adds +1 or -1 to one slot.
    # It only counts shared words. It does not know meaning.
    vec = [0.0] * dims
    for word in re.findall(r"[a-z]+", text.lower()):
        digest = hashlib.md5(word.encode("utf-8")).digest()
        slot = int.from_bytes(digest[:2], "big") % dims
        vec[slot] += 1.0 if digest[2] % 2 == 0 else -1.0
    return vec


def fake_embeddings_api(body):
    # The server side of the pretend embeddings API.
    texts = body["input"]
    data = [
        {"object": "embedding", "index": i,
         "embedding": toy_vector(t)}
        for i, t in enumerate(texts)
    ]
    words = sum(len(t.split()) for t in texts)
    return {
        "object": "list",
        "data": data,
        "model": "demo-embedding",
        "usage": {"prompt_tokens": words, "total_tokens": words},
    }


def batches(items, size):
    # Give back groups of `size` items, the last one may be shorter.
    for i in range(0, len(items), size):
        yield items[i:i + size]


def cosine_scores(matrix, query):
    # Cosine similarity for every row at once: the dot product
    # divided by the two lengths. 1 = same direction, 0 = unrelated.
    dots = matrix @ query
    lengths = np.linalg.norm(matrix, axis=1) * np.linalg.norm(query)
    scores = np.zeros(len(matrix))
    np.divide(dots, lengths, out=scores, where=lengths > 0)
    return scores


class TinyVectorStore:
    # `self.matrix[i]` is the vector for `self.items[i]`.

    def __init__(self, dims=DIMS):
        self.matrix = np.zeros((0, dims))
        self.items = []

    def add(self, vectors, items):
        # Add many rows at once. Each vector goes with one item.
        self.matrix = np.vstack([self.matrix, np.array(vectors)])
        self.items.extend(items)

    def search(self, query, k=2, where=None):
        # Return the k closest items, best first. `where` is a
        # dict such as {"topic": "shipping"}. Only items whose
        # metadata match are considered at all.
        q = np.array(query, dtype=float)
        scores = cosine_scores(self.matrix, q)
        allowed = [
            i for i, item in enumerate(self.items)
            if where is None or all(
                item["meta"].get(key) == value
                for key, value in where.items()
            )
        ]
        ranked = sorted(allowed, key=lambda i: -scores[i])
        best = ranked[:k]
        return [(float(scores[i]), self.items[i]) for i in best]


DOCS = [
    ("Refunds are possible within 30 days.", "billing"),
    ("Send your order number to ask for a refund.", "billing"),
    ("Gift cards cannot be refunded.", "billing"),
    ("Shipping takes five to seven working days.", "shipping"),
    ("Track your order with the link in the email.", "shipping"),
    ("We ship to most countries in the world.", "shipping"),
    ("Reset your password from the login page.", "account"),
    ("Change your email in the account settings.", "account"),
]

server = FakeServer(fake_embeddings_api)
client = openai_client(server)

# Step 1: embed the documents in batches of 3, then store them.
store = TinyVectorStore()
for group in batches(DOCS, 3):
    texts = [text for text, _ in group]
    # Real code: client.embeddings.create(
    #     model="text-embedding-3-small", input=texts)
    response = client.embeddings.create(
        model="text-embedding-3-small", input=texts)
    vectors = [d.embedding for d in
               sorted(response.data, key=lambda d: d.index)]
    items = [{"text": t, "meta": {"topic": topic}}
             for t, topic in group]
    store.add(vectors, items)

print("Stored items:", len(store.items))
print("Matrix shape:", store.matrix.shape)
print("Requests sent to the provider:", len(server.requests))


def embed_query(question):
    # Embed one question with the same model as the documents.
    response = client.embeddings.create(
        model="text-embedding-3-small", input=[question])
    return response.data[0].embedding


def show(title, results):
    print(title)
    for rank, (score, item) in enumerate(results, start=1):
        topic = item["meta"]["topic"]
        print(f"  {rank}. {score:.3f} [{topic}] {item['text']}")


# Step 2: top-k search with no filter.
question = "how do I get a refund for my order"
show("No filter, top 3:",
     store.search(embed_query(question), k=3))

# Step 3: the same question, but only the shipping items.
show("Filter topic=shipping, top 3:",
     store.search(embed_query(question), k=3,
                  where={"topic": "shipping"}))

# Step 4: how many requests were sent in total?
print("Requests sent in total:", len(server.requests))
