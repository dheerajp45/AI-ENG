# An MCP client. It starts mcp_server.py as a child process, lists
# the server's tools, and hands them to a model. When the model asks
# for a tool, the client checks consent first if the tool can change
# data. The tool result goes back to the model as data.
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code: delete the
# fake_llm imports, the fake_model function, the FakeServer line
# and the last lines that read fake.requests. Add
# `from openai import OpenAI`, replace `ai = openai_client(fake)`
# with `ai = OpenAI()`, and set OPENAI_API_KEY in your environment.
import asyncio
import json
import sys
import textwrap
from pathlib import Path

from mcp import Client, MCPError, StdioServerParameters

from fake_llm import FakeServer, openai_client, text_reply
from fake_llm import tool_call_reply

MODEL = "gpt-6-luna"
SERVER_FILE = Path(__file__).with_name("mcp_server.py")
# Tools we reviewed and know are read-only. We decide this here,
# and do not trust the server's own annotations.
READ_ONLY = {"search_orders", "get_order"}


def openai_tools(mcp_tools):
    # Change each MCP tool into the shape the Responses API wants.
    # strict is False, because our schemas do not say
    # additionalProperties: false.
    return [{
        "type": "function",
        "name": t.name,
        "description": t.description,
        "parameters": t.input_schema,
        "strict": False,
    } for t in mcp_tools]


def show(args):
    # Print each argument on its own line, so lines stay short.
    for key, value in args.items():
        print(f"    {key} = {value}")


def ask_person(name, args):
    # Scripted: the person says no. A real app shows a dialog with
    # the exact name and arguments, and waits for a click.
    print(f"  consent asked for {name}:")
    show(args)
    print("  answer: no")
    return False


async def run_tool(mcp, name, args):
    if name not in READ_ONLY and not ask_person(name, args):
        return "The person did not approve this. Do not retry it."
    try:
        result = await mcp.call_tool(name, args)
    except MCPError as error:  # the call did not go through
        return f"Protocol error: {error}"
    text = result.content[0].text
    return ("Tool error: " + text) if result.is_error else text


def fake_model(body):
    # Scripted steps. Each tool result seen so far is one step.
    results = [i for i in body["input"]
               if isinstance(i, dict)
               and i.get("type") == "function_call_output"]
    if len(results) == 0:
        return tool_call_reply([
            ("call_1", "search_orders",
             {"status": "open", "limit": 3}),
        ])
    if len(results) == 1:
        return tool_call_reply([("call_2", "refund_order", {
            "order_id": "A100",
            "amount_cents": 500,
            "idempotency_key": "refund-A100-1",
        })])
    found = json.loads(results[0]["output"])["items"]
    ids = [i["id"] for i in found]
    answer = f"Open orders: {', '.join(ids)}."
    if "did not approve" in results[1]["output"]:
        answer += " I did not refund A100. The person said no."
    return text_reply(answer)


async def main():
    # stdio: the client starts the server and owns its pipes.
    params = StdioServerParameters(
        command=sys.executable, args=[str(SERVER_FILE)]
    )
    async with Client(params) as mcp:
        listed = await mcp.list_tools()
        print("Server tools:", [t.name for t in listed.tools])

        fake = FakeServer(fake_model)
        ai = openai_client(fake)
        # real code: ai = OpenAI()
        history = [{
            "role": "user",
            "content": "Show 3 open orders, then refund A100 $5.",
        }]
        for _ in range(5):
            # real code: ai.responses.create(...) is the same call
            reply = ai.responses.create(
                model=MODEL,
                input=history,
                tools=openai_tools(listed.tools),
            )
            calls = [o for o in reply.output
                     if o.type == "function_call"]
            if not calls:
                text = "Answer: " + reply.output_text
                print(textwrap.fill(text, 68))
                break
            history += list(reply.output)
            for call in calls:
                args = json.loads(call.arguments)
                print(f"Model asked for: {call.name}")
                show(args)
                output = await run_tool(mcp, call.name, args)
                history.append({
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": output,
                })

    # What went over the wire: the tool list the model saw.
    first = fake.requests[0]
    print("Tools sent to the model:")
    for tool in first["tools"]:
        print("  ", tool["name"])
    props = first["tools"][0]["parameters"]["properties"]
    print("First tool takes:", ", ".join(sorted(props)))


asyncio.run(main())
