from openai import OpenAI

# The key is read from the OPENAI_API_KEY setting on your computer.
# Never write a key inside your code.
client = OpenAI()

response = client.responses.create(
    model="gpt-6-luna",
    # The system message:
    instructions="You are a teacher. Answer in two short sentences.",
    # The user message:
    input="What is a token?",
    # Thinking also counts towards this limit:
    max_output_tokens=2000,
)

print(response.output_text)
print("Input tokens:", response.usage.input_tokens)
print("Output tokens:", response.usage.output_tokens)
