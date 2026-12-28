# Your first call to a model, with the OpenAI Responses API.
# The fake provider answers, so no key or internet is needed.
from fake_llm import FakeServer, openai_client, text_reply

# The answer the pretend model will give. It is written in advance.
answer = "A token is a small piece of text, often part of a word."
server = FakeServer([
    text_reply(answer, input_tokens=34, output_tokens=12),
])
client = openai_client(server)  # real code: client = OpenAI()

# Chat messages: one system message and one user message.
messages = [
    {"role": "system", "content": "Answer in one short sentence."},
    {"role": "user", "content": "What is a token?"},
]

reply = client.responses.create(
    model="gpt-6-luna",    # a small, cheap model
    input=messages,
    max_output_tokens=60,  # stop after 60 output tokens at most
)

# The text of the answer.
print("Answer:", reply.output_text)

# How many tokens this request used.
print("Input tokens:", reply.usage.input_tokens)
print("Output tokens:", reply.usage.output_tokens)
print("Total tokens:", reply.usage.total_tokens)

# The JSON body the SDK really sent over the network.
sent = server.requests[0]
print("Model sent:", sent["model"])
roles = [m["role"] for m in sent["input"]]
print("Roles sent:", ", ".join(roles))
print("Max output tokens sent:", sent["max_output_tokens"])
