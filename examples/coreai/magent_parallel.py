# Three specialists answer independent parts of one question at the
# same time. A lead agent then writes the final answer.
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete
# the fake_llm imports and the FakeServer setup, and add
# `from openai import OpenAI`. Use OpenAI() in place of each
# openai_client(...) call. Delete the lines that use .requests,
# and the printing that depends on them. Set OPENAI_API_KEY in
# your environment.
import asyncio
import json
import time

from fake_llm import (
    FakeServer,
    openai_client,
    text_reply,
    tool_call_reply,
)

MODEL = "gpt-6-luna"  # a model name from the models page
FAN_OUT = 2  # at most 2 specialists running at the same time

# Example prices only, in dollars per 1 million tokens. They are
# here to practise the math. Check the pricing page for today:
# https://developers.openai.com/api/docs/pricing
PRICE_IN = 0.10
PRICE_OUT = 0.50

QUESTION = (
    "We are a team of six and we drop things a lot. What do the "
    "Starter and Pro plans cost, how fast is shipping, and is a "
    "cracked screen covered?"
)

# The private notes each specialist searches. No specialist
# sees the notes that belong to another specialist.
NOTES = {
    "pricing": (
        "Starter costs $12 a month for one seat. Pro costs $29 "
        "a month for up to ten seats. Yearly billing saves two "
        "months."
    ),
    "shipping": (
        "Orders leave the warehouse in 1 working day. Standard "
        "shipping is free and takes 3 to 5 working days. "
        "Express shipping costs $9 extra and takes 1 to 2 "
        "working days."
    ),
    "warranty": (
        "Every plan includes a 12-month hardware warranty. A "
        "cracked screen is not covered. Accidental damage cover "
        "costs $4 a month per seat and must be added within "
        "30 days."
    ),
}

# The finding each specialist sends back when its work is done.
FINDINGS = {
    "pricing": (
        "Starter costs $12 a month for one seat. Pro costs $29 "
        "a month for up to ten seats, and yearly billing saves "
        "two months."
    ),
    "shipping": (
        "Standard shipping is free and takes 3 to 5 working "
        "days. Express shipping costs $9 extra and takes 1 to 2 "
        "working days."
    ),
    "warranty": (
        "A cracked screen is not covered. Accidental damage "
        "cover costs $4 a month per seat and must be added "
        "within 30 days."
    ),
}

PRICING_PROMPT = """
You are the pricing specialist for a small software shop.
Answer only questions about plan prices.
Use search_notes to check the pricing notes, then reply
with one or two short sentences of facts.
"""

SHIPPING_PROMPT = """
You are the shipping specialist for a small software shop.
Answer only questions about delivery times and costs.
Use search_notes to check the shipping notes, then reply
with one or two short sentences of facts.
"""

WARRANTY_PROMPT = """
You are the warranty specialist for a small software shop.
Answer only questions about hardware cover.
Use search_notes to check the warranty notes, then reply
with one or two short sentences of facts.
"""

# "delay" stands in for how long a specialist takes to think.
# The three values only keep the printed order the same on
# every run. They are not part of a real multi-agent design.
SPECS = [
    {
        "name": "pricing",
        "prompt": PRICING_PROMPT,
        "task": "What do the plans cost for a team of six?",
        "delay": 0.02,
    },
    {
        "name": "shipping",
        "prompt": SHIPPING_PROMPT,
        "task": "How fast is shipping, and what does it cost?",
        "delay": 0.4,
    },
    {
        "name": "warranty",
        "prompt": WARRANTY_PROMPT,
        "task": "Is a cracked screen covered?",
        "delay": 0.02,
    },
]

SEARCH_TOOL = {
    "type": "function",
    "name": "search_notes",
    "description": "Search the internal notes for a topic.",
    "parameters": {
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
        "additionalProperties": False,
    },
    "strict": True,
}

LEAD_PROMPT = """
You are the lead agent for a small software shop.
You do not answer product questions from memory.
You receive findings from three specialists and write one
short reply to the customer using only those findings.
"""

LEAD_ANSWER = (
    "For a team of six, choose the Pro plan at $29 a month. "
    "Starter is $12 a month for one seat, and yearly billing "
    "saves two months. Standard shipping is free and takes 3 to "
    "5 working days; express shipping costs $9 extra and takes "
    "1 to 2 working days. A cracked screen is not covered, but "
    "you can add accidental damage cover for $4 a month per "
    "seat within 30 days."
)

# The one-agent baseline reads every note in one prompt.
SINGLE_PROMPT = f"""
You are the product assistant for a small software shop.
Answer the customer's question using only these notes.
If the notes do not cover something, say so.

Pricing: {NOTES["pricing"]}
Shipping: {NOTES["shipping"]}
Warranty: {NOTES["warranty"]}
"""

# Scripted token counts for the pretend provider. Each
# specialist makes two calls: first a tool call, then a finding.
USAGE = {
    "pricing": [(138, 12), (222, 36)],
    "shipping": [(140, 12), (234, 34)],
    "warranty": [(132, 12), (226, 34)],
}
LEAD_USAGE = (200, 54)
SINGLE_USAGE = (204, 58)


def fake_reply(body):
    # The pretend provider reads the request and picks a reply.
    # A lead call gets the final answer. A specialist call gets
    # a tool call first, then a finding once the note is back.
    instructions = body["instructions"]
    if "lead agent" in instructions:
        return text_reply(LEAD_ANSWER, *LEAD_USAGE)
    name = next(
        n for n in FINDINGS if n + " specialist" in instructions
    )
    has_note = any(
        item.get("type") == "function_call_output"
        for item in body["input"]
    )
    tok_in, tok_out = USAGE[name][1 if has_note else 0]
    if not has_note:
        return tool_call_reply(
            [("call_" + name, "search_notes",
              {"query": name + " notes"})],
            input_tokens=tok_in, output_tokens=tok_out,
        )
    return text_reply(
        FINDINGS[name],
        input_tokens=tok_in, output_tokens=tok_out,
    )


server = FakeServer(fake_reply)
client = openai_client(server)  # real code: client = OpenAI()


def run_agent(spec):
    # Each specialist has its own messages list, its own
    # instructions and its own tool. Nothing is shared with the
    # other specialists. This function blocks, so it will run
    # inside a worker thread.
    messages = [{"role": "user", "content": spec["task"]}]
    reply = client.responses.create(
        model=MODEL,
        instructions=spec["prompt"],
        input=messages,
        tools=[SEARCH_TOOL],
    )
    tok_in = reply.usage.input_tokens
    tok_out = reply.usage.output_tokens
    for item in reply.output:
        if item.type != "function_call":
            continue
        messages.append({
            "type": "function_call",
            "call_id": item.call_id,
            "name": item.name,
            "arguments": item.arguments,
        })
        output = NOTES[spec["name"]]
        try:
            args = json.loads(item.arguments)
            if not args.get("query"):
                output = "Error: search_notes needs a query."
        except (json.JSONDecodeError, AttributeError):
            output = "Error: arguments are not valid JSON."
        messages.append({
            "type": "function_call_output",
            "call_id": item.call_id,
            "output": output,
        })
    second = client.responses.create(
        model=MODEL,
        instructions=spec["prompt"],
        input=messages,
        tools=[SEARCH_TOOL],
    )
    tok_in += second.usage.input_tokens
    tok_out += second.usage.output_tokens
    time.sleep(spec["delay"])  # stands in for thinking time
    return second.output_text, tok_in, tok_out


running = 0  # how many specialists are working right now
peak = 0     # the most that were working at the same time


async def ask_one(spec, slots):
    # The semaphore makes a specialist wait until a slot is free,
    # so no more than FAN_OUT run at the same time.
    global running, peak
    async with slots:
        running += 1
        peak = max(peak, running)
        print("start ", spec["name"])
        answer, tok_in, tok_out = await asyncio.to_thread(
            run_agent, spec,
        )
        print("finish", spec["name"])
        running -= 1
    return spec["name"], answer, tok_in, tok_out


async def run_all(specs):
    # gather starts every specialist task at once. The semaphore
    # decides which ones may actually run. Results keep the
    # same order as SPECS.
    slots = asyncio.Semaphore(FAN_OUT)
    return await asyncio.gather(
        *(ask_one(spec, slots) for spec in specs)
    )


print(f"Parallel fan-out, at most {FAN_OUT} specialists at once")
results = asyncio.run(run_all(SPECS))
print(f"peak specialists running at once: {peak}")

print("Specialist findings:")
multi_in = 0
multi_out = 0
findings = {}
for name, answer, tok_in, tok_out in results:
    findings[name] = answer
    multi_in += tok_in
    multi_out += tok_out
    print(f"  {name}: {answer}")

# The lead gets the question and three short findings. It does
# not get the specialists' prompts, tool calls or notes.
lead_input = (
    "Customer question: " + QUESTION + "\n\n"
    "Finding from pricing: " + findings["pricing"] + "\n"
    "Finding from shipping: " + findings["shipping"] + "\n"
    "Finding from warranty: " + findings["warranty"]
)
lead = client.responses.create(
    model=MODEL,
    instructions=LEAD_PROMPT,
    input=[{"role": "user", "content": lead_input}],
)
multi_in += lead.usage.input_tokens
multi_out += lead.usage.output_tokens
multi_tokens = multi_in + multi_out
print(f"Four-agent run: {multi_in} in, {multi_out} out "
      f"({multi_tokens} tokens)")
print("Lead answer:")
print(" ", lead.output_text)

# Now the baseline: one agent, one call, all three notes.
single_server = FakeServer([
    text_reply(LEAD_ANSWER, *SINGLE_USAGE),
])
single_client = openai_client(single_server)
# real code: single_client = OpenAI()
single = single_client.responses.create(
    model=MODEL,
    instructions=SINGLE_PROMPT,
    input=[{"role": "user", "content": QUESTION}],
)
one_in = single.usage.input_tokens
one_out = single.usage.output_tokens
one_tokens = one_in + one_out
print()
print("One-agent baseline (same notes, one call)")
print(f"  {one_in} in, {one_out} out ({one_tokens} tokens)")
extra = multi_tokens - one_tokens
times = round(multi_tokens / one_tokens, 1)
print(f"Extra tokens for fanning out: {extra} "
      f"({times} times as many)")


def cost_per_1000(tok_in, tok_out):
    # Example prices only, in dollars. Check the pricing page.
    cost = tok_in * PRICE_IN / 1_000_000
    cost += tok_out * PRICE_OUT / 1_000_000
    return round(cost * 1000, 4)


print("Cost per 1,000 questions (example prices, check pricing)")
four = f"{cost_per_1000(multi_in, multi_out):.4f}"
one = f"{cost_per_1000(one_in, one_out):.4f}"
print(f"  four agents: ${four}")
print(f"  one agent:   ${one}")
