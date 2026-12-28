# Map-reduce summary: split a long report, summarise each part,
# combine the summaries, and check that key facts survived.
import tiktoken
from fake_llm import FakeServer, openai_client, text_reply

ENC = tiktoken.get_encoding("o200k_base")


def split_chunks(paragraphs, max_per_chunk=2):
    # Group paragraphs into small chunks.
    chunks = []
    for i in range(0, len(paragraphs), max_per_chunk):
        chunks.append("\n\n".join(paragraphs[i:i + max_per_chunk]))
    return chunks


def main():
    paragraphs = [
        "On 14 October at 09:12, checkout slowed down for users.",
        "Logs showed error ERR-504 from the payment gateway.",
        "Priya checked the queue and found 3,000 stuck jobs.",
        "Restarting two workers cleared the backlog by 09:40.",
    ]
    key_facts = ["14 October", "ERR-504", "Priya"]

    chunks = split_chunks(paragraphs, max_per_chunk=2)
    server = FakeServer([
        text_reply("On 14 October, checkout hit error ERR-504."),
        text_reply("Priya cleared 3,000 stuck jobs by 09:40."),
        text_reply(
            "On 14 October, error ERR-504 stalled checkout. "
            "Priya cleared 3,000 stuck jobs by 09:40."
        ),
    ])
    client = openai_client(server)  # real code: client = OpenAI()

    # Map: summarise each chunk on its own.
    part_summaries = []
    for idx, chunk in enumerate(chunks, start=1):
        reply = client.responses.create(
            model="gpt-6-luna",
            instructions="Summarise this section in one sentence.",
            input=chunk,
        )
        part_summaries.append(reply.output_text)
        print(f"Part {idx} summary:", reply.output_text)

    # Reduce: combine the part summaries into one final summary.
    combined_input = "\n".join(part_summaries)
    final_reply = client.responses.create(
        model="gpt-6-luna",
        instructions="Combine into two short sentences.",
        input=combined_input,
    )
    final_summary = final_reply.output_text
    print("Final summary:", final_summary)

    # Rough substring check that key facts survived compression.
    # Always read the summary too, as wording can change.
    orig_tokens = len(ENC.encode("\n".join(paragraphs)))
    final_tokens = len(ENC.encode(final_summary))
    print(f"Tokens: {orig_tokens} -> {final_tokens}")
    for fact in key_facts:
        status = "PASS" if fact in final_summary else "MISSING"
        print(f"Fact '{fact}': {status}")


if __name__ == "__main__":
    main()
