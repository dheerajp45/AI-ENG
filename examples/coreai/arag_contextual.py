# Contextual retrieval: prepend short context before indexing.
import math
import re
import numpy as np
from sentence_transformers import SentenceTransformer
from fake_llm import FakeServer, openai_client, text_reply

# Four short chunks that lost their document titles.
CHUNKS = [
    ("c0", "The service fee rose by 12% after the July switch."),
    ("c1", "The service fee stayed flat at 4% in autumn."),
    ("c2", "Cold backups move to archive tier after 90 days."),
    ("c3", "Priority tickets get a first reply in 2 hours."),
]

# Labelled test questions: (question, expected_chunk_id).
TESTS = [
    ("How much did the Orion Cloud fee rise in 2026?", "c0"),
    ("When do CloudStore backups move to archive tier?", "c2"),
    ("What is the Enterprise plan urgent reply time?", "c3"),
]

# Scripted LLM replies simulating chunk context generation.
# Real code: client = OpenAI()
server = FakeServer([
    text_reply("2026 Orion Cloud billing memo."),
    text_reply("2025 Orion Cloud billing memo."),
    text_reply("2026 CloudStore storage policy."),
    text_reply("2026 Enterprise plan support SLA."),
])
client = openai_client(server)


def add_context(chunk_id, text):
    # Ask the LLM to name the document and topic in 1 short line.
    prompt = f"Give a 5-word context for {chunk_id}: {text}"
    res = client.responses.create(model="gpt-6-luna", input=prompt)
    return f"{res.output_text} {text}"


def bm25_scores(query, docs):
    # Simple BM25-style keyword score over lowercase words.
    q_words = set(re.findall(r"\w+", query.lower()))
    doc_words = [re.findall(r"\w+", d.lower()) for d in docs]
    avg_len = sum(len(w) for w in doc_words) / len(doc_words)
    scores = []
    for words in doc_words:
        s = 0.0
        for w in q_words:
            tf = words.count(w)
            df = sum(1 for dw in doc_words if w in dw)
            if tf > 0:
                idf = math.log(
                    1 + (len(docs) - df + 0.5) / (df + 0.5)
                )
                norm = 0.25 + 0.75 * len(words) / avg_len
                s += idf * (tf * 2.5) / (tf + 1.5 * norm)
        scores.append(s)
    max_s = max(scores) or 1.0
    return [s / max_s for s in scores]


def recall_at_1(docs, embedder):
    doc_vecs = embedder.encode(docs, normalize_embeddings=True)
    hits = 0
    for q, expected_id in TESTS:
        q_vec = embedder.encode([q], normalize_embeddings=True)[0]
        vec_s = doc_vecs @ q_vec
        kw_s = bm25_scores(q, docs)
        # Hybrid score: 50% semantic vector + 50% BM25 keywords.
        combined = [
            0.5 * float(v) + 0.5 * k for v, k in zip(vec_s, kw_s)
        ]
        best_idx = int(np.argmax(combined))
        if CHUNKS[best_idx][0] == expected_id:
            hits += 1
    return round(hits / len(TESTS), 3)


embedder = SentenceTransformer("all-MiniLM-L6-v2")
plain_docs = [text for _, text in CHUNKS]
ctx_docs = [add_context(cid, text) for cid, text in CHUNKS]

print("Plain recall@1:", recall_at_1(plain_docs, embedder))
print("Contextual recall@1:", recall_at_1(ctx_docs, embedder))
print("Sample contextual chunk:", ctx_docs[0])
