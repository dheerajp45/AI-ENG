# Three ways to search the same small set of texts:
#   1. keyword search (BM25, written by hand here)
#   2. semantic search (a real embedding model, on this computer)
#   3. hybrid search (both lists joined with reciprocal rank
#      fusion), then a simple re-ranking step on the top results.
# The model runs locally. No key; internet only on the first run.
import math
import re

import numpy as np
from sentence_transformers import SentenceTransformer

DOCS = [
    "Our bike repair shop fixes flat tyres fast.",
    "I lost my bike near the train station.",
    "The bicycle is missing since yesterday.",
    "Opening hours: Monday to Friday, 9 to 17.",
    "Mango and rice are popular in summer dishes.",
    "Reset your password from the login page.",
    "Refunds are possible within 30 days of purchase.",
    "Shipping takes five to seven working days.",
    "Our shop is closed on public holidays.",
    "Gift cards never expire and cannot be refunded.",
]

QUERIES = [
    "my bicycle went missing",
    "password reset",
    "is the shop open on holidays",
]


def tokenize(text):
    # Split text into lowercase words. Punctuation is dropped.
    return re.findall(r"[a-z0-9]+", text.lower())


def bm25_scores(query, docs, k1=1.5, b=0.75):
    # BM25: a keyword score. A word counts more when it is rare
    # across all docs (idf), and a repeat counts less each time
    # (k1). Long docs are scaled down a little (b).
    doc_words = [tokenize(d) for d in docs]
    n_docs = len(docs)
    avg_len = sum(len(w) for w in doc_words) / n_docs
    scores = []
    for words in doc_words:
        total = 0.0
        for term in set(tokenize(query)):
            hits = sum(1 for w in doc_words if term in w)
            if hits == 0 or term not in words:
                continue
            idf = math.log((n_docs - hits + 0.5) / (hits + 0.5) + 1)
            f = words.count(term)
            length_part = 1 - b + b * len(words) / avg_len
            total += idf * f * (k1 + 1) / (f + k1 * length_part)
        scores.append(total)
    return scores


def cosine_scores(matrix, query):
    # Cosine similarity for every row: dot product over lengths.
    dots = matrix @ query
    lengths = np.linalg.norm(matrix, axis=1) * np.linalg.norm(query)
    scores = np.zeros(len(matrix))
    np.divide(dots, lengths, out=scores, where=lengths > 0)
    return scores


def order_by_score(scores):
    # Doc numbers from best to worst. Zero scores are left out.
    ranked = sorted(range(len(scores)), key=lambda i: -scores[i])
    return [i for i in ranked if scores[i] > 0]


def reciprocal_rank_fusion(rankings, k=60):
    # Each list gives a doc 1 / (k + rank). Add them up.
    # A doc near the top of several lists ends up on top.
    total = {}
    for ranking in rankings:
        for position, doc in enumerate(ranking, start=1):
            total[doc] = total.get(doc, 0) + 1 / (k + position)
    return sorted(total, key=lambda d: -total[d])


def rerank(query, candidates, sem_scores):
    # A simple re-ranker: share of query words found in the doc,
    # plus the semantic score. Real systems often use a
    # cross-encoder model here, which reads query and doc together.
    query_words = set(tokenize(query))
    scored = []
    for doc in candidates:
        found = len(query_words & set(tokenize(DOCS[doc])))
        share = found / len(query_words)
        scored.append((share + sem_scores[doc], doc))
    return [doc for _, doc in sorted(scored, reverse=True)]


# Step 1: embed every doc once, with a real local model.
model = SentenceTransformer("all-MiniLM-L6-v2")
doc_matrix = np.array(model.encode(DOCS), dtype=float)
print("Docs embedded:", doc_matrix.shape[0],
      "x", doc_matrix.shape[1], "numbers")


def show(title, doc_numbers, scores=None):
    print("  " + title)
    for rank, doc in enumerate(doc_numbers[:3], start=1):
        text = DOCS[doc]
        if scores is not None:
            print(f"    {rank}. {scores[doc]:.3f} {text}")
        else:
            print(f"    {rank}. {text}")


for query in QUERIES:
    print()
    print("Query:", query)
    # Keyword search.
    bm25 = bm25_scores(query, DOCS)
    keyword = order_by_score(bm25)
    show("Keyword (BM25):", keyword, bm25)
    # Semantic search: embed the query, compare with the docs.
    q_vec = np.array(model.encode([query])[0], dtype=float)
    sem = cosine_scores(doc_matrix, q_vec)
    semantic = order_by_score(sem)
    show("Semantic:", semantic, sem)
    # Hybrid: join the two lists, then re-rank the top 5.
    fused = reciprocal_rank_fusion([keyword, semantic])
    show("Hybrid (RRF):", fused)
    top5 = rerank(query, fused[:5], sem)
    show("Hybrid + re-rank:", top5)
