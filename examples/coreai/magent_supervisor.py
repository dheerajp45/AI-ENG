# The supervisor pattern: one lead agent calls two specialists as
# tools.
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete
# the fake_llm imports and the FakeServer setup, and add
# `from openai import OpenAI`. Use OpenAI() in place of each
# openai_client(...) call. Delete the lines that use .requests,
# and the printing that depends on them. Set OPENAI_API_KEY in
# your environment.
import json

from fake_llm import (
    FakeServer,
    openai_client,
    text_reply,
    tool_call_reply,
)

MODEL = "gpt-6-luna"  # a model name from the models page
MAX_STEPS = 4  # safety limit for the supervisor loop

LEAD_PROMPT = """
You are the lead support agent for an online shop.
You stay in charge of the customer conversation.
For card charges, duplicate payments or refund timing,
call ask_billing.
For damaged or wrong items, replacements or returns,
call ask_returns.
Give each specialist only the task it needs.
When the results come back, write one short reply to the
customer. Do not invent facts that a specialist did not give.
"""

BILLING_PROMPT = """
You are the billing specialist for an online shop.
You check card charges and refunds.

Policy notes:
- Use the order number in the task, never a guess.
- Refunds go back to the original payment method.
- Card refunds take 5 to 7 working days to appear.
- Never say a refund has been sent if it has not.
- Say what can be done and what you still need.
- Reply in at most three short sentences.
- Give facts only. The lead agent writes the reply.
"""

RETURNS_PROMPT = """
You are the returns specialist for an online shop.
You handle damaged items, replacements and returns.

Policy notes:
- Items are covered for 30 days after delivery.
- A damaged item can be replaced or refunded.
- Keep the order number and a short reason for the claim.
- Never promise a pickup time you cannot see in the system.
- Reply in at most three short sentences.
- Give facts only. The lead agent writes the reply.
"""

BILLING_TASK = (
    "Customer question for order A-1042: the customer says "
    "the $24.50 coffee grinder charge appears twice on the "
    "card. Can one charge be refunded?"
)
RETURNS_TASK = (
    "Customer question for order A-1042: the coffee grinder "
    "arrived with a cracked lid. What can the customer do?"
)
QUESTION = (
    "Hi, my coffee grinder arrived with a cracked lid. I think "
    "I was also charged twice for order A-1042. Can you help?"
)


def tool_schema(name, description):
    # One specialist exposed as a tool the lead agent can call.
    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
            },
            "required": ["question"],
            "additionalProperties": False,
        },
        "strict": True,
    }


SUPERVISOR_TOOLS = [
    tool_schema(
        "ask_billing",
        "Use for card charges, duplicate payments and "
        "refund timing.",
    ),
    tool_schema(
        "ask_returns",
        "Use for damaged or wrong items, replacements "
        "and returns.",
    ),
]

SPECIALISTS = {
    "ask_billing": ("billing", BILLING_PROMPT),
    "ask_returns": ("returns", RETURNS_PROMPT),
}

# Scripted answers for the pretend provider.
BILLING_ANSWER = (
    "Order A-1042 shows two $24.50 charges on 3 December. "
    "The second looks like a duplicate. It can be refunded "
    "to the original card in 5 to 7 working days once the "
    "customer confirms."
)
RETURNS_ANSWER = (
    "The coffee grinder is covered for 30 days after "
    "delivery. A cracked lid is covered, so the customer can "
    "choose a replacement or a refund. Keep order number "
    "A-1042 for the claim."
)
FINAL_ANSWER = (
    "I checked order A-1042 for you. It shows two $24.50 "
    "charges on 3 December, and the second one can be "
    "refunded to your card in 5 to 7 working days once you "
    "confirm. The grinder arrived with a cracked lid, which "
    "is covered for 30 days, so you can choose a replacement "
    "or a refund for it. Would you like me to start either "
    "one?"
)

# The pretend provider. Call 1: the lead asks both
# specialists. Calls 2 and 3: the specialists answer.
# Call 4: the lead writes the final reply.
server = FakeServer([
    tool_call_reply(
        [
            ("call_billing", "ask_billing",
             {"question": BILLING_TASK}),
            ("call_returns", "ask_returns",
             {"question": RETURNS_TASK}),
        ],
        input_tokens=272, output_tokens=24,
    ),
    text_reply(
        BILLING_ANSWER, input_tokens=164, output_tokens=30,
    ),
    text_reply(
        RETURNS_ANSWER, input_tokens=140, output_tokens=26,
    ),
    text_reply(
        FINAL_ANSWER, input_tokens=520, output_tokens=48,
    ),
])
client = openai_client(server)  # real code: client = OpenAI()

def to_text(value):
    # Compact JSON text, the way results go over the wire.
    return json.dumps(value, separators=(",", ":"))


def ask_specialist(name, question):
    # A specialist is one model call with its own instructions.
    # Its window holds the task only, not the customer chat.
    label, prompt = SPECIALISTS[name]
    reply = client.responses.create(
        model=MODEL,
        instructions=prompt,
        input=[{"role": "user", "content": question}],
    )
    used = reply.usage
    print(f"  {label}: 1 task message in its window")
    print(f"  {label}: {used.input_tokens} in, "
          f"{used.output_tokens} out")
    return reply.output_text, used.input_tokens, used.output_tokens


def run_specialist_call(item):
    # Check the lead's request, then ask the named specialist.
    # Returns (result for the lead, tokens in, tokens out).
    if item.name not in SPECIALISTS:
        error = "unknown specialist: " + item.name
        return {"error": error}, 0, 0
    try:
        args = json.loads(item.arguments)
        question = args["question"]
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be text")
    except (json.JSONDecodeError, KeyError, TypeError,
            ValueError) as exc:
        error = "could not read the task: " + str(exc)
        return {"error": error}, 0, 0
    text, tok_in, tok_out = ask_specialist(item.name, question)
    return {"answer": text}, tok_in, tok_out


messages = [{"role": "user", "content": QUESTION}]
sup_in = 0
sup_out = 0
spec_in = 0
spec_out = 0
answer = "Sorry, the supervisor ran out of steps."

for step in range(1, MAX_STEPS + 1):
    reply = client.responses.create(
        model=MODEL,
        instructions=LEAD_PROMPT,
        input=messages,
        tools=SUPERVISOR_TOOLS,
    )
    used = reply.usage
    sup_in += used.input_tokens
    sup_out += used.output_tokens
    print(f"Supervisor call {step} | items in window: "
          f"{len(messages)}")
    print(f"  {used.input_tokens} in, {used.output_tokens} out")
    calls = [i for i in reply.output
             if i.type == "function_call"]
    if not calls:
        answer = reply.output_text
        break
    for item in calls:
        print(f"  lead calls {item.name}")
        messages.append({
            "type": "function_call",
            "call_id": item.call_id,
            "name": item.name,
            "arguments": item.arguments,
        })
        result, tok_in, tok_out = run_specialist_call(item)
        spec_in += tok_in
        spec_out += tok_out
        if "error" in result:
            print("  problem:", result["error"])
        messages.append({
            "type": "function_call_output",
            "call_id": item.call_id,
            "output": to_text(result),
        })

print()
print("Last item in the lead's window:")
print(" ", to_text(messages[-1]))
print("Supervisor answer:")
print(" ", answer)
print("Token totals:")
print(f"  supervisor: {sup_in} in, {sup_out} out")
print(f"  specialists: {spec_in} in, {spec_out} out")
total_in = sup_in + spec_in
total_out = sup_out + spec_out
print(f"  all calls: {total_in} in, {total_out} out "
      f"({total_in + total_out} tokens)")
