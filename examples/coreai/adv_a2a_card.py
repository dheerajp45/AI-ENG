# Build and validate an A2A Agent Card, a JSON-RPC SendMessage
# request, and an A2A Task in Python with Pydantic (no network).
import json
from typing import Literal

from pydantic import BaseModel, ValidationError


# 1. A2A Agent Card models (simplified from the A2A spec)
class AgentInterface(BaseModel):
    url: str
    protocolBinding: Literal["JSONRPC", "HTTP+JSON", "GRPC"]
    protocolVersion: str = "1.0"


class AgentCapabilities(BaseModel):
    streaming: bool = False
    pushNotifications: bool = False


class AgentSkill(BaseModel):
    id: str
    name: str
    description: str
    tags: list[str]


class AgentCard(BaseModel):
    name: str
    description: str
    version: str
    supportedInterfaces: list[AgentInterface]
    capabilities: AgentCapabilities
    defaultInputModes: list[str]
    defaultOutputModes: list[str]
    skills: list[AgentSkill]


# 2. JSON-RPC 2.0 SendMessage request and Task models
class TextPart(BaseModel):
    text: str


class A2AMessage(BaseModel):
    messageId: str
    role: Literal["ROLE_USER", "ROLE_AGENT"]
    parts: list[TextPart]


class SendMessageParams(BaseModel):
    message: A2AMessage


class JsonRpcSendRequest(BaseModel):
    jsonrpc: Literal["2.0"] = "2.0"
    id: str
    method: Literal["SendMessage"] = "SendMessage"
    params: SendMessageParams


class TaskStatus(BaseModel):
    state: Literal[
        "TASK_STATE_WORKING",
        "TASK_STATE_INPUT_REQUIRED",
        "TASK_STATE_COMPLETED",
        "TASK_STATE_FAILED",
    ]


class Artifact(BaseModel):
    artifactId: str
    name: str
    parts: list[dict]


class A2ATask(BaseModel):
    id: str
    contextId: str
    status: TaskStatus
    artifacts: list[Artifact] = []


# Build an Agent Card (served at /.well-known/agent-card.json).
card = AgentCard(
    name="Invoice Checker Agent",
    description="Checks invoices against purchase orders.",
    version="1.0.0",
    supportedInterfaces=[
        AgentInterface(
            url="https://agents.example.com/a2a/v1",
            protocolBinding="JSONRPC",
        )
    ],
    capabilities=AgentCapabilities(streaming=False),
    defaultInputModes=["text/plain"],
    defaultOutputModes=["application/json"],
    skills=[
        AgentSkill(
            id="check-invoice",
            name="Check invoice",
            description="Verifies totals and line items.",
            tags=["invoices"],
        )
    ],
)
print("Agent Card JSON:")
print(card.model_dump_json(indent=2))

# Build a JSON-RPC request to delegate a task to that agent.
req = JsonRpcSendRequest(
    id="req-101",
    params=SendMessageParams(
        message=A2AMessage(
            messageId="msg-001",
            role="ROLE_USER",
            parts=[TextPart(text="Check invoice #88 vs PO #12.")],
        )
    ),
)
wire_json = req.model_dump_json()
print("\nValidated JSON-RPC request:")
print(json.dumps(json.loads(wire_json), indent=2))

# Simulate the remote agent creating and completing a Task.
task = A2ATask(
    id="task-501",
    contextId="ctx-900",
    status=TaskStatus(state="TASK_STATE_COMPLETED"),
    artifacts=[
        Artifact(
            artifactId="art-1",
            name="result.json",
            parts=[{"data": {"match": True}}],
        )
    ],
)
print("\nTask result:", task.model_dump_json())

# Bad requests (e.g. wrong jsonrpc version) fail validation cleanly.
print("\nInvalid request check:")
try:
    bad = {"jsonrpc": "1.0", "id": "bad"}
    JsonRpcSendRequest.model_validate(bad)
except ValidationError as err:
    print("Caught", err.error_count(), "validation errors.")
