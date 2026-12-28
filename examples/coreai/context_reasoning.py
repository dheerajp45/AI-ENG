# Reasoning model request: set effort, inspect what goes over
# the wire, and read hidden reasoning tokens from usage.
from fake_llm import FakeServer, openai_client, text_reply


def reasoning_reply(text, in_tok, out_tok, reason_tok):
    # Add output_tokens_details.reasoning_tokens to the reply.
    body = text_reply(
        text, input_tokens=in_tok, output_tokens=out_tok
    )
    body["usage"]["output_tokens_details"] = {
        "reasoning_tokens": reason_tok
    }
    return body


def example_cost(in_tok, out_tok):
    # Example prices only ($8/1M in, $40/1M out) -- check pricing.
    return (in_tok * 8.0 + out_tok * 40.0) / 1_000_000


def main():
    prompt = (
        "Plan a zero-downtime database column rename "
        "across three services."
    )
    server = FakeServer([
        reasoning_reply(
            "Add new column, dual-write, backfill, switch reads.",
            in_tok=80,
            out_tok=180,
            reason_tok=90,
        ),
        reasoning_reply(
            "1) Add new column. 2) Dual-write. 3) Backfill. "
            "4) Switch reads. 5) Drop old column next deploy.",
            in_tok=80,
            out_tok=640,
            reason_tok=520,
        ),
    ])
    client = openai_client(server)  # real code: client = OpenAI()

    for idx, effort in enumerate(["low", "high"]):
        reply = client.responses.create(
            model="gpt-6.3-astra",
            reasoning={"effort": effort},
            input=prompt,
        )
        sent_effort = server.requests[idx]["reasoning"]
        usage = reply.usage
        r_tokens = usage.output_tokens_details.reasoning_tokens
        visible = usage.output_tokens - r_tokens
        cost = example_cost(usage.input_tokens, usage.output_tokens)
        print(f"Effort sent: {sent_effort}")
        print(
            f"  Tokens -> input: {usage.input_tokens}, "
            f"reasoning: {r_tokens}, visible: {visible}"
        )
        print(f"  Example cost (illustrative): ${round(cost, 6)}")
        print(f"  Answer: {reply.output_text}")


if __name__ == "__main__":
    main()
