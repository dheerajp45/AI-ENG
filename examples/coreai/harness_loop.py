import json
from fake_llm import (
    FakeServer, openai_client, text_reply, tool_call_reply,
)

# Example prices per 1M tokens (check the pricing page for real
# rates). Used here only to show how a cost budget works.
INPUT_PRICE_PER_M = 0.10
OUTPUT_PRICE_PER_M = 0.50

NOTES = {"roadmap.txt": "Ship harness v1. Check budgets."}
FILES = {}
TODOS = []


def read_note(name):
    return {"text": NOTES.get(name, "not found")}


def write_file(path, text):
    FILES[path] = text
    return {"saved": path, "chars": len(text)}


def delete_file(path):
    return {"deleted": path}


def update_todo(items):
    TODOS.clear()
    TODOS.extend(items)
    return {"count": len(TODOS)}


REGISTRY = {
    "read_note": read_note,
    "write_file": write_file,
    "delete_file": delete_file,
    "update_todo": update_todo,
}

# Permission mode per tool: "allow", "ask", or "deny".
PERMISSIONS = {
    "read_note": "allow",
    "update_todo": "allow",
    "write_file": "ask",
    "delete_file": "deny",
}

TOOLS = [
    {
        "type": "function", "name": "read_note",
        "description": "Read a note by filename.",
        "parameters": {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"], "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function", "name": "write_file",
        "description": "Save text to a workspace file.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "text": {"type": "string"},
            },
            "required": ["path", "text"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function", "name": "delete_file",
        "description": "Delete a workspace file.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"], "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function", "name": "update_todo",
        "description": "Replace the current todo list.",
        "parameters": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array", "items": {"type": "string"},
                }
            },
            "required": ["items"], "additionalProperties": False,
        },
        "strict": True,
    },
]


def ask_human(name, args):
    # Pretend a person clicked Approve for normal files.
    print(f"  [ask] Approve {name}({args})? -> yes")
    return True


def pre_hook(name, args):
    # Deterministic rule in code: never touch .env files.
    if name == "write_file" and ".env" in args.get("path", ""):
        return False, "Blocked by pre_hook: .env is protected"
    return True, ""


def post_hook(name, result):
    # Log a short preview after every tool runs.
    preview = json.dumps(result)[:50]
    print(f"  [post_hook] {name} -> {preview}")


def run_tool(name, args):
    if name not in REGISTRY:
        return {"error": f"Unknown tool: {name}"}
    mode = PERMISSIONS.get(name, "deny")
    if mode == "deny":
        return {"error": f"Denied by permission rule: {name}"}
    if mode == "ask" and not ask_human(name, args):
        return {"error": f"User declined: {name}"}
    ok, reason = pre_hook(name, args)
    if not ok:
        return {"error": reason}
    result = REGISTRY[name](**args)
    post_hook(name, result)
    return result


def call_cost(usage):
    in_cost = usage.input_tokens * INPUT_PRICE_PER_M / 1_000_000
    out_cost = usage.output_tokens * OUTPUT_PRICE_PER_M / 1_000_000
    return in_cost + out_cost


def run_harness(client, goal, max_steps=6, max_cost=0.01):
    items = [
        {"role": "system", "content": "Work step by step."},
        {"role": "user", "content": goal},
    ]
    total_cost = 0.0
    for step in range(1, max_steps + 1):
        if total_cost >= max_cost:
            return f"Stopped: cost budget ${max_cost} reached."
        print(f"Step {step}:")
        resp = client.responses.create(
            model="gpt-6-luna", input=items, tools=TOOLS,
        )
        total_cost += call_cost(resp.usage)
        calls = [
            o for o in resp.output if o.type == "function_call"
        ]
        if not calls:
            print(f"Done. Cost: ${round(total_cost, 6)}")
            return resp.output_text
        for c in calls:
            args = json.loads(c.arguments)
            res = run_tool(c.name, args)
            if "error" in res:
                print(f"  [blocked] {c.name}: {res['error']}")
            items.append({
                "type": "function_call", "call_id": c.call_id,
                "name": c.name, "arguments": c.arguments,
            })
            items.append({
                "type": "function_call_output",
                "call_id": c.call_id,
                "output": json.dumps(res),
            })
    return f"Stopped: step limit {max_steps} reached."


server = FakeServer([
    tool_call_reply([
        ("c1", "update_todo", {"items": [
            "[in_progress] Read roadmap", "[pending] Write summary",
        ]}),
        ("c2", "read_note", {"name": "roadmap.txt"}),
    ], input_tokens=120, output_tokens=30),
    tool_call_reply([
        ("c3", "write_file", {
            "path": "summary.txt", "text": "Ship harness v1.",
        }),
        ("c4", "write_file", {
            "path": ".env", "text": "SECRET=123",
        }),
        ("c5", "delete_file", {"path": "roadmap.txt"}),
    ], input_tokens=200, output_tokens=45),
    tool_call_reply([
        ("c6", "update_todo", {"items": [
            "[done] Read roadmap", "[done] Write summary",
        ]}),
    ], input_tokens=240, output_tokens=20),
    text_reply(
        "Saved summary.txt. Blocked actions were skipped.",
        input_tokens=260, output_tokens=15,
    ),
])

client = openai_client(server)  # real code: client = OpenAI()
answer = run_harness(client, "Read roadmap and save summary.txt")
print("Answer:", answer)
print("Todos:", TODOS)
print("Saved files:", FILES)
