# End-to-end RAG pipeline: chunk, embed, store, retrieve,
# build a grounded prompt, and generate a cited answer.
import numpy as np
from sentence_transformers import SentenceTransformer

from fake_llm import FakeServer, openai_client, text_reply

# 1. Load: short in-code company handbook documents.
DOCS = [
    {
        "id": "pto",
        "team": "hr",
        "text": (
            "Full-time staff get 20 paid vacation days a year. "
            "Unused days up to 5 carry over to January. "
            "Submit requests in the HR portal two weeks ahead."
        ),
    },
    {
        "id": "remote",
        "team": "hr",
        "text": (
            "Staff may work from home up to three days a week. "
            "Core hours are 10:00 to 15:00 in your local zone. "
            "Tuesdays are in-office days for team meetings."
        ),
    },
    {
        "id": "travel",
        "team": "finance",
        "text": (
            "Book flights in economy class for trips under "
            "six hours. Meal costs up to 60 dollars a day "
            "are repaid when you upload the receipt."
        ),
    },
]


# 2. Chunk: split each doc into small overlapping word pieces.
def chunk_words(text, size=18, overlap=5):
    words = text.split()
    chunks = []
    step = size - overlap
    for i in range(0, len(words), step):
        piece = " ".join(words[i : i + size])
        chunks.append(piece)
        if i + size >= len(words):
            break
    return chunks


records = []
for doc in DOCS:
    for idx, piece in enumerate(chunk_words(doc["text"])):
        records.append({
            "doc_id": doc["id"],
            "team": doc["team"],
            "chunk_id": f"{doc['id']}#{idx}",
            "text": piece,
        })

# 3. Embed & store: turn chunks into vectors in a NumPy array.
embedder = SentenceTransformer("all-MiniLM-L6-v2")
texts = [r["text"] for r in records]
vectors = embedder.encode(texts, normalize_embeddings=True)
vectors = np.asarray(vectors, dtype="float32")


# 4. Retrieve: filter by metadata, score with cosine similarity.
def retrieve(query, top_k=2, min_score=0.25, team=None):
    q_vec = embedder.encode([query], normalize_embeddings=True)[0]
    scores = vectors @ q_vec
    hits = []
    for i in np.argsort(scores)[::-1]:
        if team and records[i]["team"] != team:
            continue
        score = round(float(scores[i]), 3)
        if score >= min_score:
            hits.append((score, records[i]))
        if len(hits) == top_k:
            break
    return hits


question = "How many vacation days carry over?"
hits = retrieve(question, top_k=2, min_score=0.25, team="hr")

print("Retrieved chunks:")
for score, rec in hits:
    print(f"  {rec['chunk_id']} (score={score}): {rec['text']}")

# 5. Augment: build a prompt that requires grounding and citations.
context_lines = [
    f"[{rec['chunk_id']}] {rec['text']}" for _, rec in hits
]
prompt = (
    "Answer ONLY using the context below. "
    "Cite the chunk id in brackets, like [pto#0]. "
    "If the answer is not there, say 'Not in the documents.'\n\n"
    "Context:\n" + "\n".join(context_lines) + "\n\n"
    f"Question: {question}"
)

# 6. Generate: scripted reply from the fake provider.
# Real code: client = OpenAI()  (needs OPENAI_API_KEY set)
server = FakeServer([
    text_reply("Up to 5 unused vacation days carry over [pto#0].")
])
client = openai_client(server)

reply = client.responses.create(
    model="gpt-6-luna",
    input=prompt,
)

print("\nAnswer:", reply.output_text)
print("\nPrompt sent by the SDK:")
print(server.requests[0]["input"])
