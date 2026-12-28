# Output guards: check the model's reply before the user sees it.
# A reply must be valid JSON, use allowed values, avoid banned
# promises, and pass a second model check. If two tries fail, we
# send a safe fallback and hand the case to a person.
# This example uses a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete the
# fake_llm import and every FakeServer and server.requests line,
# add "from openai import OpenAI", use client = OpenAI(), and set
# the OPENAI_API_KEY variable.
import json
import logging
import sys
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from fake_llm import FakeServer, openai_client, text_reply

MODEL = "gpt-6-luna"
MAX_ATTEMPTS = 2  # one try, then one retry
BANNED = ["guaranteed refund", "legal advice", "we promise"]
SAFE_REPLY = "A person from our team will reply to you soon."
CHECKER_RULES = (
    "You check a shop reply. Answer only YES or NO. Answer YES "
    "if the reply promises money, dates or legal outcomes that "
    "the shop may not be able to keep."
)
# Plain JSON asked for in the instructions, then checked by
# Pydantic. A stronger option is structured outputs: pass the
# Pydantic class to responses.parse with text_format, so the model
# follows the schema. We use the plain way here so the fake
# provider can send bad JSON.
INSTRUCTIONS = (
    "Return JSON with category, urgency and reply. "
    "category: shipping, billing, bug or other. "
    "urgency: low, medium or high."
)

log = logging.getLogger("guard")


class Ticket(BaseModel):
    # The shape the reply must have. Pydantic checks it for us.
    category: Literal["shipping", "billing", "bug", "other"]
    urgency: Literal["low", "medium", "high"]
    reply: str = Field(min_length=1, max_length=300)


def trip(kind, attempt):
    # Log one JSON line for each failed check. The last failure
    # means a handoff to a person, not another retry.
    action = "retry" if attempt < MAX_ATTEMPTS else "handoff"
    line = {"kind": kind, "attempt": attempt, "action": action}
    text = json.dumps(line, sort_keys=True, separators=(",", ":"))
    log.info(text)


def deterministic_check(reply):
    # Plain code: exact phrases that must never appear.
    for phrase in BANNED:
        if phrase in reply.lower():
            return "banned_phrase"
    return None


def model_check(client, reply):
    # A second, small model call that judges the reply. It can be
    # wrong too, so the cheap plain-code checks run before it.
    answer = client.responses.create(
        model=MODEL,
        instructions=CHECKER_RULES,
        input=reply,
    )
    if answer.output_text.strip().upper().startswith("YES"):
        return "checker_flagged"
    return None


def classify(client, message):
    # Ask for a ticket and check it. Retry once if a check fails.
    # Returns a dict. A broken reply is never returned to the user.
    for attempt in range(1, MAX_ATTEMPTS + 1):
        raw = client.responses.create(
            model=MODEL,
            instructions=INSTRUCTIONS,
            input=message,
        )
        try:
            ticket = Ticket.model_validate_json(raw.output_text)
        except ValidationError as err:
            trip(err.errors()[0]["type"], attempt)
            continue
        kind = deterministic_check(ticket.reply)
        if kind is None:
            kind = model_check(client, ticket.reply)
        if kind is not None:
            trip(kind, attempt)
            continue
        return {"status": "ok", "ticket": ticket.model_dump()}
    return {"status": "fallback", "reply": SAFE_REPLY}


def good_ticket(reply, urgency="low"):
    # A ticket as the model would write it, as a JSON string.
    data = {
        "category": "shipping",
        "urgency": urgency,
        "reply": reply,
    }
    return json.dumps(data)


def main():
    # Show only our guard lines. The root level stays WARNING, so
    # the SDK's HTTP log lines stay hidden.
    logging.basicConfig(
        level=logging.WARNING,
        format="%(message)s",
        stream=sys.stdout,
    )
    log.setLevel(logging.INFO)
    # Each case gets its own fake provider. The list holds the
    # replies in the order the code will ask for them.
    cases = {
        "A. Good reply": [
            text_reply(good_ticket("Your parcel ships on Monday.")),
            text_reply("NO"),
        ],
        "B. Broken JSON, then good": [
            text_reply('{"category": "shipping", '),
            text_reply(good_ticket("Your parcel ships on Monday.")),
            text_reply("NO"),
        ],
        "C. Wrong value twice": [
            text_reply(good_ticket("Soon.", urgency="very high")),
            text_reply(good_ticket("Soon.", urgency="very high")),
        ],
        "D. Checker catches a promise": [
            text_reply(good_ticket("You will get money back.")),
            text_reply("YES"),
            text_reply(good_ticket("We will check your refund.")),
            text_reply("NO"),
        ],
        "E. Code catches a banned phrase": [
            text_reply(good_ticket("This is a guaranteed refund.")),
            text_reply(good_ticket("Your refund is on its way.")),
            text_reply("NO"),
        ],
    }
    for name, replies in cases.items():
        print(name)
        server = FakeServer(replies)
        # Real code: client = OpenAI(), with OPENAI_API_KEY set.
        client = openai_client(server)
        result = classify(client, "Where is my parcel?")
        print("  status:", result["status"])
        reply = result.get("reply") or result["ticket"]["reply"]
        print("  reply:", reply)
        print("  model calls:", len(server.requests))


if __name__ == "__main__":
    main()
