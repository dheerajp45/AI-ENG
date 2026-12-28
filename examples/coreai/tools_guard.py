# A guard that blocks a risky action until a person approves it.
# The model can ask for a refund. Our code decides what happens,
# and every check is done again in our code.
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete
# the fake_llm imports, the FakeServer setup and any line that
# reads server.requests. Then use client = OpenAI(), with the
# OPENAI_API_KEY environment variable set.
import json

from fake_llm import FakeServer, openai_client, text_reply
from fake_llm import tool_call_reply

MODEL = "gpt-6-luna"
NEEDS_APPROVAL_OVER = 50  # refunds above this need a person

# A fake order table: order id -> amount paid, in dollars.
ORDERS = {"A100": 30, "B200": 120}

REFUND_TOOL = {
    "type": "function",
    "name": "refund_order",
    "description": "Refund part or all of one order.",
    "parameters": {
        "type": "object",
        "properties": {
            "order_id": {"type": "string"},
            "amount_usd": {"type": "number"},
        },
        "required": ["order_id", "amount_usd"],
        "additionalProperties": False,
    },
    "strict": True,
}

# Pretend human answers, used in order. Real code shows the request
# to a staff member, saves it, and waits for their click.
HUMAN_ANSWERS = [False, True]


def to_text(value):
    # Compact JSON text. The JavaScript version prints the same.
    return json.dumps(value, separators=(",", ":"))


def failed(reason):
    return {"status": "error", "reason": reason}


def ask_human(order_id, amount):
    answer = HUMAN_ANSWERS.pop(0)
    print(f"  Approval asked: refund {amount} on {order_id}?")
    print(f"  Person answered: {'yes' if answer else 'no'}")
    return answer


def refund(order_id, amount_usd):
    # The guard. Every check is done by our code, not by the model.
    if order_id not in ORDERS:
        return failed("unknown order")
    if not isinstance(amount_usd, (int, float)) or amount_usd <= 0:
        return failed("amount must be above 0")
    if amount_usd > ORDERS[order_id]:
        return failed("more than the order cost")
    if amount_usd > NEEDS_APPROVAL_OVER:
        if not ask_human(order_id, amount_usd):
            return {
                "status": "blocked",
                "reason": "a person said no",
            }
    return {
        "status": "refunded",
        "order_id": order_id,
        "amount_usd": amount_usd,
    }


def run_call(name, raw_arguments):
    # Route one tool call to the right function. Bad JSON becomes
    # an error result, not a crash.
    if name != "refund_order":
        return failed("unknown tool")
    try:
        args = json.loads(raw_arguments)
    except json.JSONDecodeError:
        return failed("arguments are not valid JSON")
    if not isinstance(args, dict):
        return failed("arguments must be an object")
    return refund(args.get("order_id"), args.get("amount_usd"))


QUESTION = "Please refund $20 on A100, $80 and $60 on B200, "
QUESTION += "and $999 on A100."

# The pretend provider asks for four refunds in one reply.
server = FakeServer([
    tool_call_reply([
        ("r1", "refund_order",
         {"order_id": "A100", "amount_usd": 20}),
        ("r2", "refund_order",
         {"order_id": "B200", "amount_usd": 80}),
        ("r3", "refund_order",
         {"order_id": "B200", "amount_usd": 60}),
        ("r4", "refund_order",
         {"order_id": "A100", "amount_usd": 999}),
    ]),
    text_reply(
        "Refunded: $20 on A100 and $60 on B200. Blocked: $80."
    ),
])
client = openai_client(server)  # real code: client = OpenAI()

first = client.responses.create(
    model=MODEL, input=QUESTION, tools=[REFUND_TOOL],
)

# Run the calls one by one, so each approval happens in turn.
follow_up = [{"role": "user", "content": QUESTION}]
results = []
for item in first.output:
    if item.type == "reasoning":
        follow_up.append(item)  # reasoning models need it back
    if item.type != "function_call":
        continue
    try:
        args_text = to_text(json.loads(item.arguments))
    except json.JSONDecodeError:
        args_text = "(not valid JSON)"
    print(f"Model asked: {item.name} {args_text}")
    outcome = run_call(item.name, item.arguments)
    results.append((item.call_id, outcome))
    reason = outcome.get("reason", "ok")
    print(f"  Result: {outcome['status']} ({reason})")
    follow_up.append({
        "type": "function_call",
        "call_id": item.call_id,
        "name": item.name,
        "arguments": item.arguments,
    })

for call_id, outcome in results:
    follow_up.append({
        "type": "function_call_output",
        "call_id": call_id,
        "output": to_text(outcome),
    })

final = client.responses.create(
    model=MODEL, input=follow_up, tools=[REFUND_TOOL],
)
print("Final answer:", final.output_text)
