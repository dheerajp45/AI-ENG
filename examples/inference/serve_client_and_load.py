# Part 1: Calling a self-hosted OpenAI-compatible server by
# changing base_url (uses the offline fake server here).
# Part 2: Finding the saturation point in load-test results.
import pathlib
import sys

import httpx
import openai

sys.path.insert(
    0, str(pathlib.Path(__file__).parent.parent / "coreai")
)
from fake_llm import FAKE_KEY, FakeServer, stream_events, text_reply


def call_self_hosted_demo():
    server = FakeServer([
        text_reply("Paged attention stores KV cache in blocks."),
        stream_events(["Continuous ", "batching ", "cuts wait."]),
    ])

    # Real self-hosted code (e.g. vLLM on port 8000):
    # client = openai.OpenAI(
    #     base_url="http://localhost:8000/v1",
    #     api_key="not-needed",
    # )
    # Real code also drops FakeServer and the fake_llm import.
    client = openai.OpenAI(
        api_key=FAKE_KEY,
        base_url="http://localhost:8000/v1",
        http_client=httpx.Client(
            transport=httpx.MockTransport(server.handle)
        ),
    )

    print("Target base_url:", client.base_url)
    reply = client.responses.create(
        model="Qwen/Qwen2.5-7B-Instruct",
        input="What is paged attention in one sentence?",
    )
    print("Reply:", reply.output_text)

    print("Streamed:", end=" ")
    stream = client.responses.create(
        model="Qwen/Qwen2.5-7B-Instruct",
        input="Why use continuous batching?",
        stream=True,
    )
    for event in stream:
        if event.type == "response.output_text.delta":
            print(event.delta, end="", flush=True)
    print("\n")


def find_saturation(rows, ttft_limit_ms=500):
    # Example load-test rows: (concurrency, tok/s, ttft_p95_ms)
    best_conc = rows[0][0]
    best_tps = rows[0][1]
    saturated_at = None

    print("Conc | Tok/s | TTFT p95 (ms) | Status")
    print("-" * 44)
    for conc, tps, ttft in rows:
        gain = (tps - best_tps) / best_tps if best_tps else 1.0
        too_slow = ttft > ttft_limit_ms
        stalled = conc > rows[0][0] and gain < 0.05
        if too_slow or stalled:
            status = "SATURATED"
            if saturated_at is None:
                saturated_at = conc
        else:
            status = "scaling"
            best_conc = conc
            best_tps = tps
        print(f"{conc:>4} | {tps:>5} | {ttft:>13} | {status}")

    print()
    print(
        f"Best healthy concurrency: {best_conc} "
        f"({best_tps} tok/s)"
    )
    print("Saturation starts at concurrency:", saturated_at)


call_self_hosted_demo()

# Clearly labelled example benchmark numbers (not a real GPU run)
example_load_rows = [
    (1, 55, 90),
    (4, 195, 130),
    (8, 340, 210),
    (16, 460, 390),
    (32, 475, 840),
    (64, 440, 1950),
]
find_saturation(example_load_rows, ttft_limit_ms=500)
