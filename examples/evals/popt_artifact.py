# Save an optimised prompt as a versioned JSON artifact,
# then load and validate it with Pydantic before serving.
# In real code, remove the fake_llm import and FakeServer,
# and write: client = OpenAI()
import json
import pathlib
import sys
import tempfile

from pydantic import BaseModel

sys.path.insert(
    0, str(pathlib.Path(__file__).parent.parent / "coreai")
)
from fake_llm import FakeServer, openai_client, text_reply


class Demo(BaseModel):
    ticket: str
    label: str


class PromptArtifact(BaseModel):
    name: str
    version: str
    model: str
    metric_name: str
    val_score: float
    test_score: float
    instruction: str
    demos: list[Demo]


artifact = PromptArtifact(
    name="ticket_triage",
    version="v1.2.0",
    model="gpt-6-luna",
    metric_name="exact_match",
    val_score=1.0,
    test_score=1.0,
    instruction=(
        "Classify the ticket into billing, bug, feature. "
        "Reply with one word only."
    ),
    demos=[
        Demo(ticket="Charged twice on invoice", label="billing"),
        Demo(ticket="App crashes on Export PDF", label="bug"),
        Demo(ticket="Please add dark mode", label="feature"),
    ],
)

with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp) / "ticket_triage_v1.2.0.json"
    path.write_text(artifact.model_dump_json(indent=2))
    loaded = PromptArtifact.model_validate_json(path.read_text())

print("Saved and validated JSON artifact:")
print(json.dumps(loaded.model_dump(), indent=2))

# Run one smoke-test request with the loaded artifact.
server = FakeServer([text_reply("billing")])
client = openai_client(server)  # real code: client = OpenAI()

demo_lines = "\n".join(
    f"- {d.ticket} -> {d.label}" for d in loaded.demos
)
resp = client.responses.create(
    model=loaded.model,
    instructions=loaded.instruction,
    input=f"Examples:\n{demo_lines}\nTicket: Wrong tax on bill",
)
print(f"\nSmoke test ({loaded.version}): {resp.output_text}")
