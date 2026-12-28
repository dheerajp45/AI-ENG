# Example 2: Settings, Depends, async, errors, and router.
import asyncio
import os
from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    Header,
    HTTPException,
)
from fastapi.testclient import TestClient
from pydantic import BaseModel
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Reads from environment variables, or uses these defaults.
    app_name: str = "Mini AI Gateway"
    # No default: the app refuses to start without a key.
    api_key: str
    allowed_model: str = "mini"


def get_settings() -> Settings:
    return Settings()


def verify_key(
    x_api_key: str = Header(...),
    settings: Settings = Depends(get_settings),
) -> str:
    # Reject requests without the right key.
    if x_api_key != settings.api_key:
        raise HTTPException(
            status_code=401, detail="Bad API key"
        )
    return x_api_key


class ChatIn(BaseModel):
    model: str
    question: str


# APIRouter groups related endpoints under one prefix.
router = APIRouter(prefix="/v1")


@router.post("/chat")
async def chat(
    body: ChatIn,
    settings: Settings = Depends(get_settings),
    _key: str = Depends(verify_key),
):
    if body.model != settings.allowed_model:
        raise HTTPException(
            status_code=404, detail="Unknown model"
        )

    # Wait on an external AI service without blocking.
    await asyncio.sleep(0.01)
    words = body.question.split()
    return {
        "app": settings.app_name,
        "reply": (
            f"[{body.model}] Answered {len(words)} words."
        ),
    }


app = FastAPI()
app.include_router(router)

# Demo only: set the variable here so the file runs alone.
# For real, set API_KEY in your shell, never in the code.
os.environ["API_KEY"] = "demo-secret"

client = TestClient(app)

r1 = client.post(
    "/v1/chat",
    headers={"x-api-key": "wrong"},
    json={"model": "mini", "question": "Hello"},
)
print("Bad key:", r1.status_code, r1.json())

r2 = client.post(
    "/v1/chat",
    headers={"x-api-key": "demo-secret"},
    json={"model": "huge", "question": "Hello"},
)
print("Bad model:", r2.status_code, r2.json())

r3 = client.post(
    "/v1/chat",
    headers={"x-api-key": "demo-secret"},
    json={"model": "mini", "question": "How does FastAPI work?"},
)
print("Valid:", r3.status_code, r3.json())
