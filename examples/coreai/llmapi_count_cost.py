# Count tokens before sending, then work out what a call costs.
# Also: the same question sent with the Anthropic Messages API.
import tiktoken

from fake_llm import (FakeServer, anthropic_client, claude_reply,
                      openai_client, text_reply)

# EXAMPLE prices in dollars per 1 million tokens.
# These are not current prices. Check the pricing page.
EXAMPLE_PRICES = {
    "gpt-6-luna": {"input": 0.10, "output": 0.50},
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50},
}


def cost_dollars(model, input_tokens, output_tokens):
    # Each kind of token has its own price per million tokens.
    price = EXAMPLE_PRICES[model]
    money = (input_tokens * price["input"]
             + output_tokens * price["output"])
    return money / 1_000_000


prompt = "Explain what a context window is in two sentences."

# Count the prompt's tokens on our own computer, first.
# o200k_base is one tokenizer. The count is an estimate, because
# the provider adds a few tokens of its own around your text.
enc = tiktoken.get_encoding("o200k_base")
print("Estimated prompt tokens:", len(enc.encode(prompt)))

# An OpenAI-style call, with a fake answer written in advance.
answer = ("A context window is the most text a model can see. "
          "It is measured in tokens.")
server = FakeServer([
    text_reply(answer, input_tokens=41, output_tokens=24),
])
client = openai_client(server)  # real code: client = OpenAI()
reply = client.responses.create(
    model="gpt-6-luna", input=prompt, max_output_tokens=200)

used = reply.usage
print("Real input tokens:", used.input_tokens)
print("Real output tokens:", used.output_tokens)
one = cost_dollars("gpt-6-luna", used.input_tokens,
                   used.output_tokens)
print(f"Cost of one call ($): {one:.6f}")
print(f"Cost of 100,000 such calls ($): {one * 100_000:.2f}")

# The same question with the Anthropic Messages API.
# Real code: client = anthropic.Anthropic()
claude_answer = "A context window is the text a model reads at once"
claude_answer += "."
claude_server = FakeServer([
    claude_reply(claude_answer, input_tokens=38, output_tokens=15),
])
claude = anthropic_client(claude_server)
msg = claude.messages.create(
    model="claude-haiku-5-5",
    max_tokens=200,  # Anthropic requires this limit
    messages=[{"role": "user", "content": prompt}],
)
print("Claude answer:", msg.content[0].text)
print("Claude input tokens:", msg.usage.input_tokens)
print("Claude output tokens:", msg.usage.output_tokens)
two = cost_dollars("claude-haiku-5-5", msg.usage.input_tokens,
                   msg.usage.output_tokens)
print(f"Claude cost of one call ($): {two:.6f}")
