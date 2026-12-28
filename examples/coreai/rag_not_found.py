# Handling "not in the documents" safely using a similarity
# threshold, so the model is not asked to guess.
import numpy as np
from sentence_transformers import SentenceTransformer

from fake_llm import FakeServer, openai_client, text_reply

CHUNKS = [
    ("pto#0", "Full-time staff get 20 paid vacation days a year."),
    ("pto#1", "Submit vacation requests two weeks ahead."),
    ("remote#0", "Staff may work from home up to 3 days a week."),
]

embedder = SentenceTransformer("all-MiniLM-L6-v2")
vectors = embedder.encode(
    [text for _, text in CHUNKS],
    normalize_embeddings=True,
)
vectors = np.asarray(vectors, dtype="float32")


def retrieve(query, top_k=2, min_score=0.30):
    q_vec = embedder.encode([query], normalize_embeddings=True)[0]
    scores = vectors @ q_vec
    hits = []
    for i in np.argsort(scores)[::-1][:top_k]:
        score = round(float(scores[i]), 3)
        if score >= min_score:
            hits.append((score, CHUNKS[i][0], CHUNKS[i][1]))
    return hits, round(float(np.max(scores)), 3)


# Real code: client = OpenAI()  (needs OPENAI_API_KEY set)
server = FakeServer([
    text_reply("Full-time staff get 20 paid vacation days [pto#0].")
])
client = openai_client(server)


def answer_question(question):
    hits, best_score = retrieve(question)
    print(f"Q: {question}")
    print(f"Best similarity score: {best_score}")
    if not hits:
        print("A: Not found in the documents.\n")
        return

    context = "\n".join(f"[{cid}] {txt}" for _, cid, txt in hits)
    prompt = (
        "Answer ONLY from the context and cite [id]. "
        "Say 'Not found in the documents.' if missing.\n\n"
        f"{context}\n\nQuestion: {question}"
    )
    reply = client.responses.create(
        model="gpt-6-luna",
        input=prompt,
    )
    print(f"A: {reply.output_text}\n")


answer_question("How many paid vacation days do staff get?")
answer_question("What is the office Wi-Fi password?")
print("Total LLM calls made:", len(server.requests))
