# Example 3: Streaming tokens and CORS middleware.
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

app = FastAPI()

# Allow a frontend running on localhost:3000 to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


async def fake_token_stream(question: str):
    # Yield one word at a time, like an LLM streaming an answer.
    words = [
        "FastAPI", "validates", "data", "and", "streams", "fast."
    ]
    yield f"data: Question: {question}\n\n"
    for word in words:
        await asyncio.sleep(0.01)
        yield f"data: {word}\n\n"


@app.get("/stream")
async def stream_answer(question: str = "Why FastAPI?"):
    return StreamingResponse(
        fake_token_stream(question),
        media_type="text/event-stream",
    )


client = TestClient(app)

# Check that CORS allows the frontend origin.
r1 = client.get(
    "/stream",
    params={"question": "What is FastAPI?"},
    headers={"Origin": "http://localhost:3000"},
)
print("Status:", r1.status_code)
cors = r1.headers.get("access-control-allow-origin")
print("CORS header:", cors)
print("Streamed body:")
print(r1.text.strip())
