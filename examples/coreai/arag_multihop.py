# Query decomposition + multi-hop retrieval.
import numpy as np
from sentence_transformers import SentenceTransformer
from fake_llm import FakeServer, openai_client, text_reply

DOCS = [
    ("doc_a", "Maya Lin designed and built the Search API."),
    ("doc_b", "Maya Lin reports to VP David Okafor."),
    ("doc_c", "Liam Chen built the Billing Service."),
    ("doc_d", "The Search API runs on port 8080."),
]

# Scripted replies: 1) decompose, 2) hop-1 extract, 3) final.
# Real code: client = OpenAI()
server = FakeServer([
    text_reply(
        "1. Who built the Search API?\n2. Who is {x}'s manager?"
    ),
    text_reply("Maya Lin"),
    text_reply("David Okafor manages Maya Lin (Search API)."),
])
client = openai_client(server)
embedder = SentenceTransformer("all-MiniLM-L6-v2")
doc_vecs = embedder.encode(
    [t for _, t in DOCS], normalize_embeddings=True
)


def top_chunk(query):
    q_vec = embedder.encode([query], normalize_embeddings=True)[0]
    scores = doc_vecs @ q_vec
    idx = int(np.argmax(scores))
    return DOCS[idx][0], DOCS[idx][1], round(float(scores[idx]), 3)


question = "Who manages the engineer who built the Search API?"
print("Question:", question)

# Step 1: decompose the complex question into two hops.
decomp = client.responses.create(
    model="gpt-6-luna",
    input=f"Split into 2 steps: {question}",
).output_text
print("Plan:\n" + decomp)

# Step 2: Hop 1 retrieves the builder of Search API.
hop1_q = "Who built the Search API?"
id1, text1, s1 = top_chunk(hop1_q)
print(f"Hop 1 [{id1} score={s1}]: {text1}")

person = client.responses.create(
    model="gpt-6-luna",
    input=f"Context: {text1}\nQuestion: {hop1_q}",
).output_text

# Step 3: Hop 2 uses the first answer to search for the manager.
hop2_q = f"Who is {person}'s manager?"
id2, text2, s2 = top_chunk(hop2_q)
print(f"Hop 2 [{id2} score={s2}]: {text2}")

# Step 4: combine both retrieved chunks for the final answer.
final = client.responses.create(
    model="gpt-6-luna",
    input=f"Context:\n{text1}\n{text2}\nQuestion: {question}",
).output_text
print("Final answer:", final)
