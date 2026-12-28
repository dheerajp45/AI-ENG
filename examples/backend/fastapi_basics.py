# Example 1: Endpoints, params, Pydantic models, and /docs.
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, field_validator

app = FastAPI(title="AI Helper API")


class AskRequest(BaseModel):
    # Field() sets rules and defaults for incoming JSON.
    question: str = Field(min_length=3, max_length=200)
    max_tokens: int = Field(default=50, ge=10, le=500)

    @field_validator("question")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Question is too short.")
        return cleaned


class TokenUsage(BaseModel):
    input_tokens: int
    output_tokens: int
    total_tokens: int


class AskResponse(BaseModel):
    # Only these fields return; internal ones stay hidden.
    question: str
    answer: str
    usage: TokenUsage


# Path parameter {model_id} + optional query parameter detail.
@app.get("/models/{model_id}")
def get_model(model_id: str, detail: bool = False):
    info = {"model_id": model_id, "status": "ready"}
    if detail:
        info["note"] = "Fast stub model for learning."
    return info


@app.post("/ask", response_model=AskResponse)
def ask_question(body: AskRequest):
    # Pretend an AI model answered the question.
    answer = f"Short answer to: {body.question}"
    in_tok = len(body.question.split())
    out_tok = min(len(answer.split()), body.max_tokens)
    return {
        "question": body.question,
        "answer": answer,
        "usage": {
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "total_tokens": in_tok + out_tok,
        },
        # Hidden because AskResponse does not list it.
        "internal_cost_cents": 0.02,
    }


# TestClient calls the app in memory without starting a server.
client = TestClient(app)

r1 = client.get("/models/mini?detail=true")
print("GET /models/mini:", r1.status_code, r1.json())

r2 = client.post("/ask", json={"question": " What is an API? "})
print("POST /ask valid:", r2.status_code, r2.json())

r3 = client.post("/ask", json={"question": "hi"})
msg = r3.json()["detail"][0]["msg"]
print("POST /ask short:", r3.status_code, msg)

r4 = client.get("/docs")
print("GET /docs status:", r4.status_code)
