# Tracing: record what one request did (inputs, retrieved text,
# tool calls, output, tokens, latency) as a JSON line, then use
# the saved trace to find out why one answer was bad.
import sys, pathlib
parent_dir = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir / "coreai"))
from fake_llm import (FakeServer, openai_client,
                       text_reply)

import json
import re
import tempfile
import time

DOCS = [
    {"id": "returns", "text":
        "Items can be returned within 30 days with a receipt."},
    {"id": "refunds", "text":
        "Refunds go to the original card in 5 to 7 business days."},
    {"id": "shipping", "text":
        "Standard shipping takes 3 to 5 days for online orders."},
]

STOP = {"a", "an", "the", "is", "are", "do", "does", "how", "i",
        "my", "can", "to", "in", "of", "on", "when", "what", "it",
        "we", "you", "be", "this", "for"}


def search_policies(query, k=1):
    # A simple search: count shared words. Note that it does not
    # match "return" with "returned". That is the bug we will find.
    q_words = {w for w in re.findall(r"[a-z0-9]+", query.lower())
               if w not in STOP}
    scored = []
    for doc in DOCS:
        d_words = set(re.findall(r"[a-z0-9]+", doc["text"].lower()))
        scored.append((len(q_words & d_words), doc))
    scored.sort(key=lambda pair: -pair[0])
    return [doc for _, doc in scored[:k]]


class Trace:
    # One request's record. It is saved as one JSON line at the end.
    def __init__(self, request_id, question):
        self.data = {
            "request_id": request_id,
            "input": question,
            "tool_calls": [],
            "retrieved": [],
            "output": "",
            "input_tokens": 0,
            "output_tokens": 0,
            "latency_ms": 0.0,
        }
        self.start = time.perf_counter()  # the clock starts here

    def add_tool_call(self, name, arguments, result):
        self.data["tool_calls"].append(
            {"name": name, "arguments": arguments,
             "result": result})

    def add_retrieved(self, doc_id, text):
        self.data["retrieved"].append(
            {"doc_id": doc_id, "text": text})

    def finish(self, output, input_tokens, output_tokens):
        self.data["output"] = output
        self.data["input_tokens"] = input_tokens
        self.data["output_tokens"] = output_tokens
        elapsed = time.perf_counter() - self.start
        self.data["latency_ms"] = round(elapsed * 1000, 2)

    def save(self, path):
        # Append one line of JSON to the trace file.
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(self.data) + "\n")


# The fake provider's scripted answers. Each reply also says how
# many tokens it used, as a real API response would.
def fake_model(body):
    text = json.dumps(body["input"])
    if "Can I return shoes bought online?" in text:
        return text_reply("No, returns are not accepted.",
                          input_tokens=812, output_tokens=9)
    return text_reply("Refunds take 5 to 7 business days.",
                      input_tokens=640, output_tokens=10)


server = FakeServer(fake_model)
client = openai_client(server)  # real code: client = OpenAI()


def answer(trace, question):
    # The app: search, then ask the model. Every step is recorded.
    hits = search_policies(question, k=1)
    trace.add_tool_call("search_policies", {"query": question},
                        [h["id"] for h in hits])
    for h in hits:
        trace.add_retrieved(h["id"], h["text"])
    context = " ".join(h["text"] for h in hits)

    # Real code: the same call, with the real model name.
    reply = client.responses.create(
        model="gpt-6-luna",
        instructions="Answer only from the context.",
        input="Context: " + context + "\nQuestion: " + question,
    )
    text = reply.output_text
    trace.finish(text, reply.usage.input_tokens,
                 reply.usage.output_tokens)
    return text


def diagnose(saved, right_doc):
    # Look at the saved trace and say which step went wrong.
    sent = [r["doc_id"] for r in saved["retrieved"]]
    if right_doc not in sent:
        return "retrieval: the right doc was never sent"
    return "generation: the right doc was sent, check the prompt"


def main():
    folder = pathlib.Path(tempfile.mkdtemp(prefix="evals_trace_"))
    trace_path = folder / "traces.jsonl"

    questions = [
        "How long do refunds take?",
        "Can I return shoes bought online?",
    ]
    for n, question in enumerate(questions, 1):
        trace = Trace("req-" + str(n), question)
        output = answer(trace, question)
        trace.save(trace_path)
        print("req-" + str(n), "answered:", output)

    # Later, read the saved traces and find the bad answer.
    with open(trace_path, encoding="utf-8") as f:
        traces = [json.loads(line) for line in f]
    bad = [t for t in traces if "not accepted" in t["output"]][0]

    print("")
    print("Debugging", bad["request_id"])
    print("input:", bad["input"])
    print("tool call:", bad["tool_calls"][0]["name"],
          "returned", bad["tool_calls"][0]["result"])
    print("retrieved ids:", [r["doc_id"] for r in bad["retrieved"]])
    print("tokens in/out:", bad["input_tokens"],
          bad["output_tokens"])
    print("latency recorded:", bad["latency_ms"] >= 0)
    print("output:", bad["output"])
    print("diagnosis:", diagnose(bad, "returns"))


if __name__ == "__main__":
    main()
