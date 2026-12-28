# Shadow comparison: run a candidate silently alongside the live
# model on the same logged requests, then compare offline.
import pathlib
import sys

sys.path.insert(
    0, str(pathlib.Path(__file__).parent.parent / "coreai")
)
from fake_llm import FakeServer, openai_client, text_reply

# Logged user requests from production
requests = [
    {"id": "req_1", "q": "How do I reset my API key?",
     "must_include": "Settings"},
    {"id": "req_2", "q": "What is the refund window?",
     "must_include": "30 days"},
    {"id": "req_3", "q": "Can I export data as CSV?",
     "must_include": "Export"},
]

# Scripted replies interleaved: live then candidate per request.
# Real code uses: client = OpenAI() (with OPENAI_API_KEY set).
server = FakeServer([
    text_reply("Go to Settings and click Rotate Key."),
    text_reply("Open Settings -> Keys -> Rotate Key."),
    text_reply("Please contact support for refunds."),
    text_reply("You can request a refund within 30 days."),
    text_reply("Click Export in the top bar."),
    text_reply("Open Export -> Download CSV."),
])
client = openai_client(server)


def ask(model, prompt_prefix, question):
    reply = client.responses.create(
        model=model,
        input=f"{prompt_prefix}\nQuestion: {question}",
    )
    return reply.output_text


def passed(answer, keyword):
    return keyword.lower() in answer.lower()


live_wins = 0
cand_wins = 0
for r in requests:
    live_out = ask("gpt-6-luna", "Be brief.", r["q"])
    cand_out = ask("gpt-6-luna", "Be brief, cite policy.", r["q"])
    live_ok = passed(live_out, r["must_include"])
    cand_ok = passed(cand_out, r["must_include"])
    live_wins += int(live_ok)
    cand_wins += int(cand_ok)
    print(f"{r['id']}: live_ok={live_ok}, cand_ok={cand_ok}")

n = len(requests)
print(f"Live pass rate:      {round(live_wins / n, 3)}")
print(f"Candidate pass rate: {round(cand_wins / n, 3)}")
