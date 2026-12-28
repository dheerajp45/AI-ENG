# RAG evals: retrieval metrics (recall@k, precision@k) that score
# the search step, and a simple faithfulness check that scores
# whether the answer is backed by the retrieved text.
import sys, pathlib
parent_dir = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir / "coreai"))
from fake_llm import (FakeServer, openai_client,
                       text_reply)

import re

DOCS = {
    "returns": "Items can be returned within 30 days "
               "with a receipt.",
    "refunds": "Refunds go to the original card "
               "in 5 to 7 business days.",
    "shipping": "Standard shipping takes 3 to 5 days in the UK.",
    "hours": "Our shop is open 9am to 5pm, Monday to Friday.",
    "warranty": "Electronics have a 1 year warranty from purchase.",
}

# A labelled test set: the question and the doc ids that answer it.
TEST_SET = [
    ("How long do refunds take?", {"refunds"}),
    ("Can I get my money back?", {"refunds"}),
    ("When is the shop open?", {"hours"}),
]

# Small words that do not help to match a question to a doc.
STOP = {"a", "an", "the", "is", "are", "do", "does", "how", "i",
        "my", "can", "to", "in", "of", "on", "when", "what", "it",
        "our", "we", "you", "be", "and", "for", "this"}


def words(text):
    # Lower-case words, without the small words.
    found = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in found if w not in STOP}


def search(question, k):
    # A simple retriever: count the words shared with each doc.
    # Ties keep the order of DOCS.
    q_words = words(question)
    scored = []
    for doc_id, text in DOCS.items():
        score = len(q_words & words(text))
        scored.append((score, doc_id))
    scored.sort(key=lambda pair: -pair[0])  # stable: keeps ties
    return [doc_id for _, doc_id in scored[:k]]


def recall_at_k(retrieved, relevant):
    # Share of the right docs that appear in the top k.
    hits = len(set(retrieved) & relevant)
    return hits / len(relevant)


def precision_at_k(retrieved, relevant):
    # Share of the top k that are right.
    hits = len(set(retrieved) & relevant)
    return hits / len(retrieved)


def is_supported(sentence, context, min_share=0.6):
    # A sentence is supported if enough of its words appear in
    # the retrieved context. This is a simple check; real tools
    # ask an LLM to check each claim.
    sent_words = words(sentence)
    if not sent_words:
        return True
    shared = sent_words & words(context)
    return len(shared) / len(sent_words) >= min_share


def faithfulness(answer, context):
    # Split the answer into sentences, then count the
    # supported ones.
    sentences = re.split(r"(?<=[.!?])\s+", answer.strip())
    ok = sum(1 for s in sentences if is_supported(s, context))
    return ok / len(sentences)


# The answers come from a fake provider, written in advance.
# The second answer invents a fact that is not in any document.
ANSWERS = iter([
    "Refunds go to the original card in 5 to 7 business days.",
    "Yes, refunds are paid in gold coins within 2 days.",
    "Our shop is open 9am to 5pm, Monday to Friday.",
])
server = FakeServer(lambda body: text_reply(next(ANSWERS)))
client = openai_client(server)  # real code: client = OpenAI()


def answer_from_context(question, context):
    # Real code: the same call, with the real model name.
    reply = client.responses.create(
        model="gpt-6-luna",
        instructions="Answer only from the context.",
        input="Context: " + context + "\nQuestion: " + question,
    )
    return reply.output_text


def main():
    k = 2
    print("question | recall@1 | recall@2 | precision@2 | faithful")
    recalls, precisions, faiths = [], [], []
    for question, relevant in TEST_SET:
        top_docs = search(question, k)
        context = " ".join(DOCS[d] for d in top_docs)
        answer = answer_from_context(question, context)

        r1 = recall_at_k(search(question, 1), relevant)
        r2 = recall_at_k(top_docs, relevant)
        p2 = precision_at_k(top_docs, relevant)
        f = faithfulness(answer, context)
        recalls.append(r2)
        precisions.append(p2)
        faiths.append(f)
        print(question, "|", round(r1, 3), "|", round(r2, 3),
              "|", round(p2, 3), "|", round(f, 3))
        print("  answer:", answer)

    n = len(TEST_SET)
    print("mean recall@2:", round(sum(recalls) / n, 3))
    print("mean precision@2:", round(sum(precisions) / n, 3))
    print("mean faithfulness:", round(sum(faiths) / n, 3))


if __name__ == "__main__":
    main()
