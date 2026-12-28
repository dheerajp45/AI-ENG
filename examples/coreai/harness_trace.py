import json
import os
import tempfile
from fake_llm import (
    FakeServer, openai_client, text_reply, tool_call_reply,
)

# A tiny tool so the traced run has real tool output.
STOCK = {"hat": 4, "coat": 0}


def check_stock(item):
    return {"item": item, "qty": STOCK.get(item, 0)}


def write_event(fh, seq, kind, data):
    record = {"seq": seq, "kind": kind, **data}
    fh.write(json.dumps(record) + "\n")


def run_with_trace(client, question, log_path):
    items = [{"role": "user", "content": question}]
    seq = 0
    with open(log_path, "w", encoding="utf-8") as fh:
        for step in range(1, 5):
            resp = client.responses.create(
                model="gpt-6-luna", input=items,
            )
            calls = [
                o for o in resp.output if o.type == "function_call"
            ]
            seq += 1
            write_event(fh, seq, "model_call", {
                "step": step,
                "in_tok": resp.usage.input_tokens,
                "out_tok": resp.usage.output_tokens,
                "calls": [
                    {"name": c.name,
                     "args": json.loads(c.arguments)}
                    for c in calls
                ],
                "text": resp.output_text if not calls else "",
            })
            if not calls:
                return resp.output_text
            for c in calls:
                args = json.loads(c.arguments)
                res = check_stock(**args)
                seq += 1
                write_event(fh, seq, "tool_result", {
                    "step": step, "name": c.name,
                    "args": args, "result": res,
                })
                items.append({
                    "type": "function_call", "call_id": c.call_id,
                    "name": c.name, "arguments": c.arguments,
                })
                items.append({
                    "type": "function_call_output",
                    "call_id": c.call_id, "output": json.dumps(res),
                })
    return "Stopped at step limit."


def replay_trace(log_path):
    # Read the JSONL log and reconstruct the run with no LLM.
    total_in = 0
    total_out = 0
    final_text = ""
    with open(log_path, "r", encoding="utf-8") as fh:
        for line in fh:
            ev = json.loads(line)
            if ev["kind"] == "model_call":
                total_in += ev["in_tok"]
                total_out += ev["out_tok"]
                if ev["calls"]:
                    names = [c["name"] for c in ev["calls"]]
                    print(f"  step {ev['step']}: asked {names}")
                else:
                    final_text = ev["text"]
                    print(f"  step {ev['step']}: replied")
            elif ev["kind"] == "tool_result":
                print(f"  step {ev['step']}: {ev['name']} -> "
                      f"{ev['result']}")
    print(f"Replay totals: in={total_in}, out={total_out}")
    return final_text


server = FakeServer([
    tool_call_reply([
        ("c1", "check_stock", {"item": "hat"}),
    ], input_tokens=30, output_tokens=12),
    text_reply(
        "We have 4 hats in stock.",
        input_tokens=55, output_tokens=9,
    ),
])

client = openai_client(server)  # real code: client = OpenAI()

with tempfile.TemporaryDirectory() as tmp:
    log_file = os.path.join(tmp, "trace.jsonl")
    live_answer = run_with_trace(
        client, "Do we have hats?", log_file,
    )
    print("Live answer:", live_answer)
    print("Saved log: <temp>/trace.jsonl")
    print("Replaying from log (0 model calls):")
    replayed = replay_trace(log_file)
    print("Replay matches live:", replayed == live_answer)
