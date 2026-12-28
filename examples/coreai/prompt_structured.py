# Structured outputs using client.responses.parse and Pydantic.
import json
from typing import Literal

from pydantic import BaseModel, Field

from fake_llm import FakeServer, openai_client, text_reply


class SupportTicket(BaseModel):
    category: Literal["shipping", "billing", "bug", "other"]
    urgency: Literal["low", "medium", "high"]
    summary: str = Field(description="One short sentence.")
    needs_refund: bool


fake_json = json.dumps({
    "category": "billing",
    "urgency": "high",
    "summary": "Customer was charged twice for order 402.",
    "needs_refund": True,
})

server = FakeServer([text_reply(fake_json)])
client = openai_client(server)  # real code: client = OpenAI()

reply = client.responses.parse(
    model="gpt-6-luna",
    instructions="Extract support ticket fields from the message.",
    input="Order 402 billed me twice! Please refund one charge.",
    text_format=SupportTicket,
)

# Show the JSON schema the SDK built and sent to the provider.
sent_format = server.requests[0]["text"]["format"]
print("Schema type:", sent_format["type"])
print("Strict mode:", sent_format["strict"])
print("Schema name:", sent_format["name"])

# Access the validated Pydantic object directly.
ticket = reply.output_parsed
print("Category:", ticket.category)
print("Urgency:", ticket.urgency)
print("Summary:", ticket.summary)
print("Needs refund:", ticket.needs_refund)
