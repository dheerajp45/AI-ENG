# Tiny knowledge graph: local vs global search vs vector search.
import numpy as np
from sentence_transformers import SentenceTransformer
from fake_llm import FakeServer, openai_client, text_reply

NOTES = [
    ("n0", "Project Atlas depends on AuthService."),
    ("n1", "AuthService uses TokenDB for session keys."),
    ("n2", "TokenDB is maintained by the Security team."),
    ("n3", "Project Beacon also depends on AuthService."),
    ("n4", "BillingApp uses LedgerDB, maintained by Finance."),
]

# Knowledge graph stored as entity -> list of (relation, target).
GRAPH = {
    "Project Atlas": [("depends_on", "AuthService")],
    "Project Beacon": [("depends_on", "AuthService")],
    "AuthService": [("uses", "TokenDB")],
    "TokenDB": [("maintained_by", "Security team")],
    "BillingApp": [("uses", "LedgerDB")],
    "LedgerDB": [("maintained_by", "Finance")],
}

# Real code: client = OpenAI()
server = FakeServer([
    text_reply("Security team maintains TokenDB used by Atlas."),
    text_reply("AuthService is the main shared hub (2 projects)."),
])
client = openai_client(server)
embedder = SentenceTransformer("all-MiniLM-L6-v2")
vecs = embedder.encode(
    [t for _, t in NOTES], normalize_embeddings=True
)


def vector_top2(query):
    q_vec = embedder.encode([query], normalize_embeddings=True)[0]
    scores = vecs @ q_vec
    top = np.argsort(scores)[::-1][:2]
    return [NOTES[i] for i in top]


def graph_walk(start, max_hops=3):
    # Breadth-first walk to collect connected facts.
    facts, seen, queue = [], {start}, [(start, 0)]
    while queue:
        node, depth = queue.pop(0)
        if depth >= max_hops:
            continue
        for rel, target in GRAPH.get(node, []):
            facts.append(f"{node} --{rel}--> {target}")
            if target not in seen:
                seen.add(target)
                queue.append((target, depth + 1))
    return facts


# 1. Local / relational question across 3 hops.
local_q = "Which team maintains the database Project Atlas uses?"
print("Local Q:", local_q)
print("Vector top-2:", vector_top2(local_q))
local_facts = graph_walk("Project Atlas")
print("Graph walk:", local_facts)
ans_local = client.responses.create(
    model="gpt-6-luna",
    input=f"Facts: {local_facts}\nQ: {local_q}",
).output_text
print("Graph local answer:", ans_local)

# 2. Global / summary question across the whole corpus.
global_q = "What is the main shared dependency across projects?"
in_degree = {}
for src, edges in GRAPH.items():
    for _, dst in edges:
        in_degree[dst] = in_degree.get(dst, 0) + 1
summary = f"Most referenced nodes: {in_degree}"
print("Global Q:", global_q)
print("Incoming counts:", in_degree)
ans_global = client.responses.create(
    model="gpt-6-luna",
    input=f"Corpus summary: {summary}\nQ: {global_q}",
).output_text
print("Graph global answer:", ans_global)
