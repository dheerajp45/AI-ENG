# Several tool calls in one reply, run at the same time.
# Two work, one fails, and one is too slow. Each problem goes
# back to the model as a message, so the program does not crash.
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete
# the fake_llm imports, the FakeServer setup and any line that
# reads server.requests. Then use client = OpenAI(), with the
# OPENAI_API_KEY environment variable set.
import asyncio
import json

from fake_llm import FakeServer, openai_client, text_reply
from fake_llm import tool_call_reply

MODEL = "gpt-6-luna"
MAX_STEPS = 3           # at most 3 rounds of tool calls
TIMEOUT_SECONDS = 0.5   # a slower tool is stopped


# Four async tools. Each one pretends to wait for a slow service.
async def get_weather(city):
    await asyncio.sleep(0.2)
    return {"city": city, "temp_c": 12}


async def get_time(zone):
    await asyncio.sleep(0.2)
    return {"zone": zone, "time": "09:30"}


async def get_stock(symbol):
    await asyncio.sleep(0.2)
    # A tool can fail. The error text goes back to the model.
    raise RuntimeError("stock service is down")


async def slow_report(name):
    await asyncio.sleep(5)  # much longer than the timeout
    return {"report": name}


TOOLS = {
    "get_weather": get_weather,
    "get_time": get_time,
    "get_stock": get_stock,
    "slow_report": slow_report,
}

# The one field each tool expects.
TOOL_FIELDS = {
    "get_weather": "city",
    "get_time": "zone",
    "get_stock": "symbol",
    "slow_report": "name",
}


def tool_schema(name, description, prop):
    # The JSON schema for one tool that takes one text value.
    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {prop: {"type": "string"}},
            "required": [prop],
            "additionalProperties": False,
        },
        "strict": True,
    }


TOOL_SCHEMAS = [
    tool_schema(
        "get_weather", "Get the weather in a city.", "city",
    ),
    tool_schema("get_time", "Get the time in a zone.", "zone"),
    tool_schema("get_stock", "Get a stock price.", "symbol"),
    tool_schema("slow_report", "Make a long report.", "name"),
]

running = 0  # how many tools are running right now
peak = 0     # the most tools that ran at the same time


def to_text(value):
    # Compact JSON text. The JavaScript version prints the same.
    return json.dumps(value, separators=(",", ":"))


def check_args(name, args):
    # A short check before a tool runs: exactly the one expected
    # field, holding some non-empty text. Returns None if fine.
    field = TOOL_FIELDS.get(name)
    if field is None:
        return "no tool named " + name
    if not isinstance(args, dict) or list(args) != [field]:
        return "expected only the field " + field
    value = args[field]
    if not isinstance(value, str) or not value.strip():
        return field + " must be text"
    return None


async def run_one(call_id, name, args):
    # Run one tool call. This never raises: it always returns a
    # (call_id, dict) pair, so one failure cannot stop the others.
    global running, peak
    running += 1
    peak = max(peak, running)
    try:
        fn = TOOLS[name]
        result = await asyncio.wait_for(
            fn(**args), timeout=TIMEOUT_SECONDS,
        )
        return call_id, result
    except asyncio.TimeoutError:
        return call_id, {"error": name + " took too long"}
    except Exception as exc:
        return call_id, {"error": name + " failed: " + str(exc)}
    finally:
        running -= 1


def run_round(calls):
    # Start every call at once, then wait until all of them finish.
    # Results come back in the same order as the calls.
    global peak
    peak = 0

    async def everything():
        return await asyncio.gather(
            *(run_one(c, n, a) for c, n, a in calls)
        )

    return asyncio.run(everything())


def chat(client, question):
    # The harness loop: ask, run the tools, send results, repeat.
    messages = [{"role": "user", "content": question}]
    for step in range(1, MAX_STEPS + 1):
        response = client.responses.create(
            model=MODEL, input=messages, tools=TOOL_SCHEMAS,
        )
        calls = [
            i for i in response.output
            if i.type == "function_call"
        ]
        if not calls:
            return response.output_text  # no tools asked: done
        print(f"Round {step}: {len(calls)} tool call(s)")

        # Parse and check each call first. A call that fails a check
        # gets an error result and never runs.
        results = {}
        ready = []
        for c in calls:
            try:
                args = json.loads(c.arguments)
            except json.JSONDecodeError:
                results[c.call_id] = {
                    "error": "arguments are not valid JSON",
                }
                continue
            problem = check_args(c.name, args)
            if problem is not None:
                msg = c.name + ": " + problem
                results[c.call_id] = {"error": msg}
            else:
                ready.append((c.call_id, c.name, args))

        for call_id, result in run_round(ready):
            results[call_id] = result
        print(f"  most running at once: {peak}")

        # Reasoning models need their reasoning items sent back.
        messages.extend(
            i for i in response.output if i.type == "reasoning"
        )
        for c in calls:
            messages.append({
                "type": "function_call",
                "call_id": c.call_id,
                "name": c.name,
                "arguments": c.arguments,
            })
        for c in calls:
            result = results[c.call_id]
            print(f"  {c.call_id}: {to_text(result)}")
            messages.append({
                "type": "function_call_output",
                "call_id": c.call_id,
                "output": to_text(result),
            })
    print(f"Stopped: reached the limit of {MAX_STEPS} rounds.")
    return None


# Scenario 1: one reply asks for four tools at once.
print("Scenario 1: four tools in one reply")
server = FakeServer([
    tool_call_reply([
        ("c1", "get_weather", {"city": "Paris"}),
        ("c2", "get_time", {"zone": "Europe/Paris"}),
        ("c3", "get_stock", {"symbol": "ACME"}),
        ("c4", "slow_report", {"name": "sales"}),
    ]),
    text_reply(
        "Paris is 12 degrees and the time is 09:30. "
        "I could not get the stock price or the report."
    ),
])
client = openai_client(server)  # real code: client = OpenAI()
print("Answer:", chat(client, "Weather, time, stock and report?"))

# Scenario 2: a model that never stops asking for tools.
print()
print("Scenario 2: a model that keeps asking")
loop_call = [("loop", "get_time", {"zone": "UTC"})]
runaway = FakeServer(lambda body: tool_call_reply(loop_call))
print("Answer:", chat(openai_client(runaway), "What time is it?"))
