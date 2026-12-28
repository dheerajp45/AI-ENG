from fake_llm import FakeServer, openai_client, text_reply

# Rough token estimate (~1.3 tokens per word) to keep the demo
# dependency-free. Real apps use a tokenizer like tiktoken.
TOKEN_BUDGET = 60


def est_tokens(messages):
    words = sum(len(m["content"].split()) for m in messages)
    return int(round(words * 1.3))


def compact_history(client, messages, keep_last=2):
    system_msgs = [m for m in messages if m["role"] == "system"]
    chat = [m for m in messages if m["role"] != "system"]
    if len(chat) <= keep_last:
        return messages
    old_part = chat[:-keep_last]
    recent = chat[-keep_last:]
    transcript = "\n".join(
        f"{m['role']}: {m['content']}" for m in old_part
    )
    resp = client.responses.create(
        model="gpt-6-luna",
        input=[
            {"role": "system",
             "content": "Summarise decisions and open tasks."},
            {"role": "user", "content": transcript},
        ],
    )
    note = {"role": "assistant",
            "content": "[Summary] " + resp.output_text}
    return system_msgs + [note] + recent


# Scripted replies: first a normal reply, then a compaction
# summary, then the next turn's reply.
server = FakeServer([
    text_reply(
        "Checked order A100: it shipped yesterday and arrives "
        "Friday. Next, verify the refund policy for late "
        "deliveries in the billing guide."
    ),
    text_reply(
        "Order A100 shipped, arrives Friday. Still need to check "
        "late-delivery refund rule."
    ),
    text_reply(
        "Late deliveries over 3 days qualify for a 10% credit."
    ),
])

client = openai_client(server)  # real code: client = OpenAI()

history = [
    {"role": "system", "content": "You are a support agent."},
    {"role": "user",
     "content": "Customer asks about order A100 and refund rules "
                "because the parcel was delayed by a snowstorm "
                "for four days."},
]

# Turn 1: model answers and grows the history.
r1 = client.responses.create(model="gpt-6-luna", input=history)
history.append({"role": "assistant", "content": r1.output_text})

# Turn 2: user asks a follow-up, pushing us over TOKEN_BUDGET.
history.append({
    "role": "user",
    "content": (
        "What does the billing guide say about 4-day delays?"
    ),
})

before = est_tokens(history)
print(f"Tokens before compaction: {before} (budget {TOKEN_BUDGET})")

if before > TOKEN_BUDGET:
    history = compact_history(client, history, keep_last=1)
    after = est_tokens(history)
    print(f"Tokens after compaction:  {after}")
    print("Compacted note:", history[1]["content"])

# Turn 2 actually runs with the compacted history.
r2 = client.responses.create(model="gpt-6-luna", input=history)
print("Final reply:", r2.output_text)
sent = len(server.requests[-1]["input"])
print("Messages sent in final call:", sent)
