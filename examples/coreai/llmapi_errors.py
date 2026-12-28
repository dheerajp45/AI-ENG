# Errors, retries and timeouts when calling a model.
import openai

from fake_llm import (FakeServer, error_reply, openai_client,
                      text_reply)

# Case 1: a 400 error means the request itself is wrong.
# The SDK does not retry it, because the same request would fail.
server = FakeServer([error_reply(400, "input is missing")])
client = openai_client(server, max_retries=2)
try:
    client.responses.create(model="gpt-6-luna", input="")
except openai.BadRequestError as err:
    print("Case 1 status:", err.status_code)
    print("Case 1 message:", err.body["message"])
    print("Case 1 calls made:", len(server.requests))

# Case 2: a 429 means "too many requests, slow down".
# With retries on, the SDK waits and tries again, and succeeds.
server = FakeServer([
    error_reply(429, "slow down", retry_after=0),
    text_reply("Done after one retry."),
])
client = openai_client(server, max_retries=2)
reply = client.responses.create(model="gpt-6-luna", input="Hi")
print("Case 2 answer:", reply.output_text)
print("Case 2 calls made:", len(server.requests))

# Case 3: the same 429 with retries turned off. Now we decide.
server = FakeServer([error_reply(429, "slow down", retry_after=0)])
client = openai_client(server, max_retries=0)
try:
    client.responses.create(model="gpt-6-luna", input="Hi")
except openai.RateLimitError as err:
    print("Case 3 status:", err.status_code)
    print("Case 3 calls made:", len(server.requests))

# Case 4: a timeout is how long we wait for one try.
# Real code: OpenAI(timeout=20.0, max_retries=2)
server = FakeServer([text_reply("Hi back.")])
client = openai_client(server, max_retries=2)
patient = client.with_options(timeout=20.0)
print("Case 4: each try waits at most 20 seconds.")
reply = patient.responses.create(model="gpt-6-luna", input="Hi")
print("Case 4 answer:", reply.output_text)
