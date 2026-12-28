# The full tool-calling loop, step by step, with one tool.
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete
# the fake_llm imports, the FakeServer setup and any line that
# reads server.requests. Then use client = OpenAI(), with the
# OPENAI_API_KEY environment variable set.
import json

from fake_llm import (
    FakeServer,
    openai_client,
    text_reply,
    tool_call_reply,
)

MODEL = "gpt-6-luna"  # a model name from the models page

# Step 1: describe the tool with a JSON schema. The model reads
# the name, the description and the schema, then decides when to
# ask for the tool. The model never runs the function itself.
WEATHER_TOOL = {
    "type": "function",
    "name": "get_weather",
    "description": "Get the current temperature in a city.",
    "parameters": {
        "type": "object",
        "properties": {
            "city": {"type": "string", "enum": ["paris", "cairo"]},
            "unit": {"type": "string", "enum": ["c", "f"]},
        },
        "required": ["city", "unit"],
        "additionalProperties": False,
    },
    "strict": True,
}

FAKE_TEMPS_C = {"paris": 14, "cairo": 31}


def to_text(value):
    # Compact JSON text. The JavaScript version prints the same.
    return json.dumps(value, separators=(",", ":"))


def get_weather(city, unit):
    # The real work happens in our code. A real app would call a
    # weather service here instead of a small table.
    temp = FAKE_TEMPS_C[city]
    if unit == "f":
        temp = temp * 9 / 5 + 32
    return {"city": city, "temp": round(temp, 1), "unit": unit}


def check_args(args):
    # Never trust the model. Check every field ourselves.
    problems = []
    if not isinstance(args, dict):
        return ["arguments must be a JSON object"]
    extra = set(args) - {"city", "unit"}
    if extra:
        names = ", ".join(sorted(extra))
        problems.append("unknown fields: " + names)
    if args.get("city") not in ("paris", "cairo"):
        problems.append("city must be paris or cairo")
    if args.get("unit") not in ("c", "f"):
        problems.append("unit must be c or f")
    return problems


def run_tool(name, raw_arguments):
    # Run one tool call. Always return a dict, even when it fails,
    # because that dict is what the model reads next.
    if name != "get_weather":
        return {"error": "there is no tool called " + name}
    try:
        args = json.loads(raw_arguments)
    except json.JSONDecodeError:
        return {"error": "arguments are not valid JSON"}
    problems = check_args(args)
    if problems:
        return {"error": "; ".join(problems)}
    return get_weather(args["city"], args["unit"])


# The pretend provider: first it asks for the tool, then answers.
server = FakeServer([
    tool_call_reply([
        ("call_1", "get_weather", {"city": "cairo", "unit": "c"}),
    ]),
    text_reply("It is 31 degrees in Cairo right now."),
])
client = openai_client(server)  # real code: client = OpenAI()

messages = [{"role": "user", "content": "How hot is it in Cairo?"}]

# Step 2: send the question and the tool menu to the model.
first = client.responses.create(
    model=MODEL, input=messages, tools=[WEATHER_TOOL],
)

# Step 3: run each function call the model asked for.
follow_up = list(messages)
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
    print(f"Model asked for: {item.name} {args_text}")
    # run_tool returns an error dict for bad input, so this never
    # crashes. The error is sent back to the model below.
    result = run_tool(item.name, item.arguments)
    results.append(result)
    # Step 4: send the call and its result back, with the same
    # call_id, so the model can match them up.
    follow_up.append({
        "type": "function_call",
        "call_id": item.call_id,
        "name": item.name,
        "arguments": item.arguments,
    })
    follow_up.append({
        "type": "function_call_output",
        "call_id": item.call_id,
        "output": to_text(result),
    })

print("Result from our code:", to_text(results[0]))

# Step 5: ask again. Now the model can read the tool result.
second = client.responses.create(
    model=MODEL, input=follow_up, tools=[WEATHER_TOOL],
)

# Show the last item that really went over the wire.
sent = server.requests[1]["input"][-1]
print("Last item sent:", to_text(sent))
print("Final answer:", second.output_text)

# Bad tool calls are caught by our checks, not by the model.
print("Checks on bad tool calls:")
bad_calls = [
    ("get_weather", '{"city": "london", "unit": "c"}'),
    ("get_weather", '{"city": "cairo"}'),
    ("get_weather", "not json"),
    ("send_email", "{}"),
]
for name, raw in bad_calls:
    print(f"  {name} -> {to_text(run_tool(name, raw))}")
