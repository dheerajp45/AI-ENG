# Small retrieval evaluation: compute recall@1 and recall@2
# over a labelled test set of questions.
import numpy as np
from sentence_transformers import SentenceTransformer

CHUNKS = [
    ("pto", "Full-time staff get 20 paid vacation days a year."),
    ("pto", "Up to 5 unused vacation days carry over to January."),
    ("remote", "Staff may work from home up to 3 days a week."),
    ("travel", "Book economy flights for trips under six hours."),
    ("travel", "Meal costs up to 60 dollars a day are repaid."),
]

TEST_SET = [
    ("How many days off do employees receive?", "pto"),
    ("Can I work remotely on Fridays?", "remote"),
    ("What is the daily food budget on a trip?", "travel"),
    ("Which flight class should I pick for short trips?", "travel"),
]

embedder = SentenceTransformer("all-MiniLM-L6-v2")
vectors = embedder.encode(
    [text for _, text in CHUNKS],
    normalize_embeddings=True,
)
vectors = np.asarray(vectors, dtype="float32")


def top_k_docs(query, k):
    q_vec = embedder.encode([query], normalize_embeddings=True)[0]
    scores = vectors @ q_vec
    order = np.argsort(scores)[::-1][:k]
    return [CHUNKS[i][0] for i in order]


hits_at_1 = 0
hits_at_2 = 0

for question, expected_doc in TEST_SET:
    top2 = top_k_docs(question, k=2)
    got_1 = expected_doc in top2[:1]
    got_2 = expected_doc in top2
    hits_at_1 += int(got_1)
    hits_at_2 += int(got_2)
    print(f"Q: {question}")
    print(f"  expected={expected_doc} | top2={top2} | @1={got_1}")

n = len(TEST_SET)
print(f"\nrecall@1 = {round(hits_at_1 / n, 3)}")
print(f"recall@2 = {round(hits_at_2 / n, 3)}")
