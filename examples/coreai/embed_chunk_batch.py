# Chunking and batching: two jobs that come before
# any embedding call. We cut a long text into pieces,
# then send the pieces to the embeddings API in groups.
import hashlib
import re

from fake_llm import FakeServer, openai_client

# This is a pretend provider. Its answers are written in
# advance, so this file runs with no key and no internet.
# Real code: client = OpenAI(), with OPENAI_API_KEY set.

POLICY = (
    "Refunds are possible within 30 days of purchase. "
    "Send us your order number and a short reason. "
    "We check each request within two working days. "
    "Digital products can be refunded only if they were "
    "not downloaded. Shipping costs are not refunded. "
    "Gift cards cannot be refunded, but they never expire."
)


def chunk_words(text, size, overlap):
    # Cut the text into pieces of `size` words. Each new
    # piece starts `size - overlap` words after the last
    # one, so neighbouring pieces share some words.
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    words = text.split()
    step = size - overlap
    chunks = []
    start = 0
    while start < len(words):
        piece = words[start:start + size]
        chunks.append(" ".join(piece))
        if start + size >= len(words):
            break
        start += step
    return chunks


def batches(items, size):
    # Give back groups of `size` items. The last group
    # can be shorter if there are not enough items left.
    for i in range(0, len(items), size):
        yield items[i:i + size]


def toy_vector(text, dims=16):
    # A pretend embedding. Each word adds +1 or -1 to one
    # slot. Real models learn meaning. This only counts words.
    vec = [0.0] * dims
    for word in re.findall(r"[a-z]+", text.lower()):
        digest = hashlib.md5(word.encode("utf-8")).digest()
        slot = digest[0] % dims
        vec[slot] += 1.0 if digest[1] % 2 == 0 else -1.0
    return vec


def fake_embeddings_api(body):
    # The server side of the pretend embeddings API.
    # It reads the JSON body and returns one vector per input.
    texts = body["input"]
    data = []
    for i, text in enumerate(texts):
        data.append({
            "object": "embedding",
            "index": i,
            "embedding": toy_vector(text),
        })
    words = sum(len(t.split()) for t in texts)
    return {
        "object": "list",
        "data": data,
        "model": "demo-embedding",
        "usage": {"prompt_tokens": words, "total_tokens": words},
    }


server = FakeServer(fake_embeddings_api)
client = openai_client(server)

# Step 1: cut the text into chunks of 12 words, 3 shared.
chunks = chunk_words(POLICY, size=12, overlap=3)
print("Chunks:", len(chunks))
for n, chunk in enumerate(chunks, start=1):
    print(n, "starts with:", " ".join(chunk.split()[:3]))

shared = set(chunks[0].split()) & set(chunks[1].split())
print("Words shared by chunks 1 and 2:", len(shared))

# Step 2: send 4 chunks per request, not 1 per request.
BATCH_SIZE = 4
vectors = []
for group in batches(chunks, BATCH_SIZE):
    # Real code: client.embeddings.create(
    #     model="text-embedding-3-small", input=group)
    response = client.embeddings.create(
        model="text-embedding-3-small", input=group)
    for item in sorted(response.data, key=lambda d: d.index):
        vectors.append(item.embedding)

# Step 3: check what really went over the wire.
print("Requests sent:", len(server.requests))
for body in server.requests:
    print("  inputs in this request:", len(body["input"]))
print("Model name sent:", server.requests[0]["model"])
print("Vectors:", len(vectors), "with", len(vectors[0]), "numbers")
print("First vector, first 4 numbers:",
      [round(x, 3) for x in vectors[0][:4]])
