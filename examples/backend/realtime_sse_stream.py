from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

app = FastAPI()

# Fixed list of words to imitate tokens from an LLM.
TOKENS = ["FastAPI", "streams", "tokens", "one", "by", "one."]


async def token_generator():
    # Yield each word formatted as a Server-Sent Event.
    for token in TOKENS:
        yield f"data: {token}\n\n"
    # Tell the client that the answer is finished.
    yield "data: [DONE]\n\n"


@app.get("/chat/stream")
async def stream_chat():
    # StreamingResponse sends chunks as they are produced.
    return StreamingResponse(
        token_generator(),
        media_type="text/event-stream",
    )


if __name__ == "__main__":
    client = TestClient(app)
    # client.stream keeps the HTTP connection open to read chunks.
    with client.stream("GET", "/chat/stream") as response:
        print("Status:", response.status_code)
        print("Type:", response.headers["content-type"])
        for line in response.iter_lines():
            if line:
                print("Received:", line)
