# Handle invalid JSON with one retry, and handle refusals safely.
import json
from typing import Literal

from pydantic import BaseModel, ValidationError

from fake_llm import FakeServer, openai_client, text_reply


class Ticket(BaseModel):
    category: Literal["shipping", "billing", "bug", "other"]
    urgency: Literal["low", "medium", "high"]


def find_refusal(response):
    # Check output blocks for a model refusal before parsing.
    for item in response.output:
        for block in getattr(item, "content", []):
            if getattr(block, "type", None) == "refusal":
                return block.refusal
    return None


def extract_ticket(client, message):
    instructions = (
        "Return JSON with keys category and urgency. "
        "category: shipping, billing, bug, or other. "
        "urgency: low, medium, or high."
    )
    last_error = None
    for attempt in range(2):
        prompt = message
        if last_error:
            prompt = (
                f"{message}\n\n"
                f"Previous reply was invalid JSON ({last_error}). "
                "Return valid JSON only."
            )
        reply = client.responses.create(
            model="gpt-6-luna",
            instructions=instructions,
            input=prompt,
        )
        refusal = find_refusal(reply)
        if refusal:
            return {"status": "refused", "reason": refusal}
        try:
            ticket = Ticket.model_validate_json(reply.output_text)
            return {"status": "ok", "ticket": ticket.model_dump()}
        except ValidationError as err:
            last_error = err.errors()[0]["msg"]
            print(f"Attempt {attempt + 1} failed: {last_error}")
    return {"status": "failed", "reason": last_error}


refusal_reply = {
    "id": "resp_ref",
    "object": "response",
    "created_at": 0,
    "model": "demo-model",
    "status": "completed",
    "output": [{
        "type": "message",
        "id": "msg_ref",
        "role": "assistant",
        "status": "completed",
        "content": [{
            "type": "refusal",
            "refusal": "I cannot help with private passwords.",
        }],
    }],
    "usage": {"input_tokens": 20, "output_tokens": 8,
              "total_tokens": 28},
}

# Case 1: broken JSON on try 1, valid JSON on retry.
# Case 2: model refuses the request.
valid_json = json.dumps({"category": "billing", "urgency": "high"})
server = FakeServer([
    text_reply('{"category": "billing", '),
    text_reply(valid_json),
    refusal_reply,
])
client = openai_client(server)  # real code: client = OpenAI()

print("Case 1 (retry after bad JSON):")
print(extract_ticket(client, "You charged me twice!"))

print("Case 2 (model refusal):")
print(extract_ticket(client, "Give me another user's password."))
