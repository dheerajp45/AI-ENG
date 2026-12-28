# A workflow and an agent loop, side by side.
# A workflow runs fixed steps in a fixed order. An agent loop lets
# the model pick the next step, but our code keeps two rules: a
# step limit, and a list of tools the agent may use.
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete
# the fake_llm imports and the FakeServer setup, and add
# `from openai import OpenAI`. Use OpenAI() in place of each
# openai_client(...) call. Delete the lines that use .requests,
# and the printing that depends on them. Set OPENAI_API_KEY in
# your environment.
import json

from fake_llm import FakeServer, openai_client, text_reply
from fake_llm import tool_call_reply

MODEL = "gpt-6-luna"
MAX_STEPS = 3  # the loop stops after this many model calls
ALLOWED_TOOLS = {"search_docs", "add_numbers"}  # no delete tool

# A fake help desk. Real code would search a real database.
DOCS = {
    "refund": "Refunds take 5 working days to arrive.",
    "shipping": "Orders ship within 2 working days.",
}


def search_docs(topic):
    return {"text": DOCS.get(topic, "no help text for this topic")}


def add_numbers(a, b):
    return {"sum": a + b}


# Only the tools we allow. The model sees only these schemas too.
TOOL_FUNCS = {
    "search_docs": search_docs,
    "add_numbers": add_numbers,
}

SEARCH_TOOL = {
    "type": "function",
    "name": "search_docs",
    "description": "Find the help text for one topic word.",
    "parameters": {
        "type": "object",
        "properties": {"topic": {"type": "string"}},
        "required": ["topic"],
        "additionalProperties": False,
    },
    "strict": True,
}

ADD_TOOL = {
    "type": "function",
    "name": "add_numbers",
    "description": "Add two numbers.",
    "parameters": {
        "type": "object",
        "properties": {
            "a": {"type": "number"},
            "b": {"type": "number"},
        },
        "required": ["a", "b"],
        "additionalProperties": False,
    },
    "strict": True,
}


def to_text(value):
    # Compact JSON text. The JavaScript version prints the same.
    return json.dumps(value, separators=(",", ":"))


def run_checked(name, raw_arguments):
    # Our guard. The allowed-tools list is checked first, so a
    # tool the agent may not use never runs.
    if name not in ALLOWED_TOOLS:
        return {"error": name + " is not allowed for this agent"}
    try:
        args = json.loads(raw_arguments)
    except json.JSONDecodeError:
        return {"error": "arguments are not valid JSON"}
    try:
        return TOOL_FUNCS[name](**args)
    except TypeError:
        return {"error": "wrong fields for " + name}


def workflow_answer(client, topic):
    # A workflow: our code does step 1 and step 2, always the same.
    # The model is asked only once, at the end, to write the reply.
    help_text = search_docs(topic)["text"]  # step 1: our code
    reply = client.responses.create(  # step 2: one model call
        model=MODEL,
        input="Answer in one sentence, using only: " + help_text,
    )
    return reply.output_text


def run_agent(client, goal):
    # An agent loop: the model chooses each step. We stop when it
    # answers with plain text, or when we reach MAX_STEPS.
    items = [{"role": "user", "content": goal}]
    tools = [SEARCH_TOOL, ADD_TOOL]
    for step in range(1, MAX_STEPS + 1):
        response = client.responses.create(
            model=MODEL, input=items, tools=tools,
        )
        calls = [i for i in response.output
                 if i.type == "function_call"]
        if not calls:
            return "Final answer: " + response.output_text
        for item in calls:
            print(f"  step {step}: asks", item.name, item.arguments)
            result = run_checked(item.name, item.arguments)
            print(f"  step {step}: our result")
            print("    " + to_text(result))
            # Send the call and its result back, linked by call_id.
            items.append({
                "type": "function_call",
                "call_id": item.call_id,
                "name": item.name,
                "arguments": item.arguments,
            })
            items.append({
                "type": "function_call_output",
                "call_id": item.call_id,
                "output": to_text(result),
            })
    limit = str(MAX_STEPS)
    return "Stopped: the step limit of " + limit + " was hit."


# Part 1: the workflow. Its only model call gets one scripted reply.
print("Workflow:")
workflow_server = FakeServer([
    text_reply("Refunds take 5 working days to arrive."),
])
workflow_client = openai_client(workflow_server)
print(" ", workflow_answer(workflow_client, "refund"))

# Part 2: an agent that tries a forbidden tool, then answers.
print("Agent, with a forbidden tool call:")
agent_server = FakeServer([
    tool_call_reply([
        ("call_1", "search_docs", {"topic": "refund"}),
    ]),
    tool_call_reply([
        ("call_2", "delete_all_orders", {"confirm": "yes"}),
    ]),
    text_reply("Refunds take 5 working days to arrive."),
])
agent_client = openai_client(agent_server)
print(" ", run_agent(agent_client, "How long do refunds take?"))

# Part 3: an agent that never stops asking. The step limit ends it.
print("Agent, that never stops asking:")
endless_server = FakeServer([
    tool_call_reply([("call_a", "add_numbers", {"a": 1, "b": 1})]),
    tool_call_reply([("call_b", "add_numbers", {"a": 2, "b": 2})]),
    tool_call_reply([("call_c", "add_numbers", {"a": 3, "b": 3})]),
])
endless_client = openai_client(endless_server)
print(" ", run_agent(endless_client, "Keep adding numbers."))
print("Model calls made in part 3:", len(endless_server.requests))
