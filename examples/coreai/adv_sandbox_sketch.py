# A subprocess sketch with a timeout and an almost empty
# environment. Use this ONLY to learn the idea with code you
# wrote yourself. Never run model-written code on your real
# computer this way: a subprocess still shares your OS, files,
# and network. Real sandboxes use containers or microVMs.
#
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete
# the fake_llm imports and FakeServer setup, then use
# client = OpenAI() with OPENAI_API_KEY set.
import json
import os
import subprocess
import sys
import tempfile

from fake_llm import (
    FakeServer,
    openai_client,
    text_reply,
    tool_call_reply,
)

MODEL = "gpt-6-luna"  # a model name from the models page

RUN_PYTHON_TOOL = {
    "type": "function",
    "name": "run_python",
    "description": "Run a short Python snippet and return stdout.",
    "parameters": {
        "type": "object",
        "properties": {"code": {"type": "string"}},
        "required": ["code"],
        "additionalProperties": False,
    },
    "strict": True,
}


def run_in_subprocess(code, timeout_s=2):
    # Give the child an almost empty environment (not clearing
    # os.environ here), so DEMO_SECRET_KEY is not passed down.
    clean_env = {"PYTHONNOUSERSITE": "1"}
    with tempfile.TemporaryDirectory() as tmpdir:
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", code],
                cwd=tmpdir,
                env=clean_env,
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
            return {
                "exit_code": proc.returncode,
                "stdout": proc.stdout.strip()[:300],
                "stderr": proc.stderr.strip()[:200],
            }
        except subprocess.TimeoutExpired:
            return {
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Killed after {timeout_s}s timeout.",
            }


# Pretend our app holds a secret key in its environment.
os.environ["DEMO_SECRET_KEY"] = "top-secret-value"

# 1. Agent asks to run a calculation in Python.
calc_code = (
    "total = round(1000 * (1.05 ** 3), 2)\n"
    "print('Balance after 3 years:', total)"
)
server = FakeServer([
    tool_call_reply([
        ("call_1", "run_python", {"code": calc_code}),
    ]),
    text_reply("After 3 years at 5%, $1,000 grows to $1,157.63."),
])
client = openai_client(server)  # real code: client = OpenAI()

messages = [{"role": "user", "content": "1000 at 5% for 3 years?"}]
first = client.responses.create(
    model=MODEL, input=messages, tools=[RUN_PYTHON_TOOL],
)

follow_up = list(messages)
for item in first.output:
    if item.type != "function_call":
        continue
    args = json.loads(item.arguments)
    result = run_in_subprocess(args["code"])
    print("Tool output:", json.dumps(result))
    follow_up.append({
        "type": "function_call",
        "call_id": item.call_id,
        "name": item.name,
        "arguments": item.arguments,
    })
    follow_up.append({
        "type": "function_call_output",
        "call_id": item.call_id,
        "output": json.dumps(result),
    })

final = client.responses.create(
    model=MODEL, input=follow_up, tools=[RUN_PYTHON_TOOL],
)
print("Agent answer:", final.output_text)

# 2. Check the timeout and stripped environment limits.
print("\nSafety check 1 (infinite loop):")
print(" ", run_in_subprocess("while True: pass", timeout_s=1))

print("Safety check 2 (reading host env secret):")
secret_probe = "import os; print(os.environ.get('DEMO_SECRET_KEY'))"
print(" ", run_in_subprocess(secret_probe))
