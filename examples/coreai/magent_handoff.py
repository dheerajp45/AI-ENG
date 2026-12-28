# A handoff: the triage agent passes the conversation to the billing
# specialist, which then talks to the customer directly.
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
MAX_STEPS = 4  # a handoff may take a few steps, never endless

TRIAGE_PROMPT = """
You are the triage agent for an online shop.
You greet the customer and decide who should help.
For questions about charges, refunds or payments, call
transfer_to_billing.
Do not answer billing questions yourself. Never invent
order or payment facts.
"""

BILLING_PROMPT = """
You are the billing specialist for an online shop.
A triage agent has handed this conversation to you, so you
now talk to the customer directly.

Rules:
- Look up charges with lookup_charges before you state any.
- Never claim a refund was sent. Say what can be done and
  ask the customer to confirm first.
- If an order has two equal charges on the same day, say
  the second one may be a duplicate and can be refunded.
- Refunds go back to the original card in 5 to 7 working
  days.
- Use short sentences. Be clear about dates and amounts.
- Do not ask the customer to repeat what is already in the
  conversation.
"""

CUSTOMER = (
    "Hi, I was charged twice for order A-1042. Can you check?"
)

# The fake billing database. Two equal charges on one day.
CHARGES = {
    "A-1042": [
        {"date": "2026-12-03", "amount": 24.5, "currency": "USD",
         "last4": "4242"},
        {"date": "2026-12-03", "amount": 24.5, "currency": "USD",
         "last4": "4242"},
    ],
}

HANDOFF_TARGETS = {"transfer_to_billing": "billing"}


def text_tool(name, description, field):
    # A tool schema with one required text field.
    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {field: {"type": "string"}},
            "required": [field],
            "additionalProperties": False,
        },
        "strict": True,
    }


HANDOFF_TOOL = text_tool(
    "transfer_to_billing",
    "Pass the chat to billing for charges, refunds and payments.",
    "reason",
)
LOOKUP_TOOL = text_tool(
    "lookup_charges",
    "Look up the card charges for one order ID.",
    "order_id",
)

# Scripted final reply from the billing specialist. It offers a
# refund and asks first; it does not pretend to have sent one.
BILLING_REPLY = (
    "Thanks for waiting. I checked order A-1042 and I can see "
    "two $24.50 charges on 3 December, both on the card ending "
    "4242. The second one looks like a duplicate. I can request "
    "a refund of $24.50 to that card, and it usually arrives in "
    "5 to 7 working days. Would you like me to go ahead?"
)

# The pretend provider. Call 1: triage asks to hand off.
# Call 2: billing looks up the charges. Call 3: billing
# answers the customer. Triage is never called again.
server = FakeServer([
    tool_call_reply(
        [("call_handoff", "transfer_to_billing",
          {"reason": "The customer was charged twice."})],
        input_tokens=162, output_tokens=18,
    ),
    tool_call_reply(
        [("call_lookup", "lookup_charges",
          {"order_id": "A-1042"})],
        input_tokens=328, output_tokens=18,
    ),
    text_reply(
        BILLING_REPLY, input_tokens=452, output_tokens=42,
    ),
])
client = openai_client(server)  # real code: client = OpenAI()

def to_text(value):
    # Compact JSON text, as tool results go over the wire.
    return json.dumps(value, separators=(",", ":"))


def handle_call(agent, name, raw_arguments):
    # Run one tool call. Return (text for the model, next agent).
    # next_agent stays None unless control really moves.
    try:
        args = json.loads(raw_arguments)
    except json.JSONDecodeError:
        return "Error: arguments are not valid JSON.", None
    if not isinstance(args, dict):
        return "Error: arguments must be a JSON object.", None

    if name in HANDOFF_TARGETS:
        # Check the caller and the arguments before switching.
        # An unknown target never reaches this branch: it falls
        # through to the error at the end of this function.
        if agent != "triage":
            return "Error: only triage can transfer.", None
        reason = args.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            return "Error: reason must be text.", None
        target = HANDOFF_TARGETS[name]
        message = "Handed off to the " + target + " specialist."
        return message, target

    if name == "lookup_charges":
        if agent != "billing":
            return "Error: only billing can look up charges.", None
        order_id = args.get("order_id")
        if not isinstance(order_id, str) or order_id not in CHARGES:
            return "Error: unknown order_id.", None
        record = {
            "order_id": order_id,
            "charges": CHARGES[order_id],
        }
        return to_text(record), None

    return "Error: there is no tool called " + name + ".", None


# One shared history grows as agents take turns. The handoff is
# two items: triage's function_call and a short output saying
# where control went. Nothing is dropped along the way.
conversation = [{"role": "user", "content": CUSTOMER}]
agent = "triage"
agent_turns = []
answer = None

for step in range(1, MAX_STEPS + 1):
    if agent == "triage":
        instructions, tools = TRIAGE_PROMPT, [HANDOFF_TOOL]
    else:
        instructions, tools = BILLING_PROMPT, [LOOKUP_TOOL]
    agent_turns.append(agent)
    reply = client.responses.create(
        model=MODEL,
        instructions=instructions,
        input=conversation,
        tools=tools,
    )
    used = reply.usage
    print(f"Step {step} | {agent} agent")
    print(f"  history items: {len(conversation)} | "
          f"{used.input_tokens} in, {used.output_tokens} out")
    calls = [i for i in reply.output
             if i.type == "function_call"]
    if not calls:
        answer = reply.output_text
        conversation.append(
            {"role": "assistant", "content": answer},
        )
        break

    next_agent = None
    for item in calls:
        conversation.append({
            "type": "function_call",
            "call_id": item.call_id,
            "name": item.name,
            "arguments": item.arguments,
        })
        output, target = handle_call(
            agent, item.name, item.arguments,
        )
        conversation.append({
            "type": "function_call_output",
            "call_id": item.call_id,
            "output": output,
        })
        if target is None:
            print(f"  {item.name} -> {output}")
        else:
            next_agent = target
            print(f"  {item.name} accepted | "
                  f"{target} now owns the chat")
    if next_agent is not None:
        agent = next_agent

print()
print("Agent turns:", " -> ".join(agent_turns))
print("Final reply to the customer:")
if answer is None:
    print("Sorry, this chat needs a person.")
    print("Stopped: reached the step limit of", MAX_STEPS)
else:
    print(answer)
