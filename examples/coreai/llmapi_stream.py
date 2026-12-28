# Streaming: show each piece of the answer as it arrives.
# The fake provider sends its answer in small pieces, in advance.
from fake_llm import FakeServer, openai_client, stream_events

pieces = ["Tokens ", "are ", "small ", "pieces ", "of text."]
server = FakeServer([stream_events(pieces, input_tokens=18)])
client = openai_client(server)  # real code: client = OpenAI()

stream = client.responses.create(
    model="gpt-6-luna",
    input="What is a token?",
    stream=True,  # ask for the answer piece by piece
)

count = 0
for event in stream:
    # Each new piece of text comes in this kind of event.
    if event.type == "response.output_text.delta":
        print(event.delta, end="", flush=True)
        count += 1
    # The last event says that the answer is finished.
    elif event.type == "response.completed":
        print()
        print("Pieces received:", count)
        print("Input tokens:", event.response.usage.input_tokens)
        print("Output tokens:", event.response.usage.output_tokens)
