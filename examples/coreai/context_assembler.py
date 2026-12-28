# Context assembler: keep what matters, stay inside a token
# budget. Uses tiktoken for real counts and fake_llm for the
# compaction summary call.
import tiktoken
from fake_llm import FakeServer, openai_client, text_reply

ENC = tiktoken.get_encoding("o200k_base")


def count_tokens(messages):
    # Count tokens across a list of message dicts.
    total = 0
    for msg in messages:
        total += len(ENC.encode(msg["content"])) + 4
    return total


def prune_stale_tools(messages, keep_last=1):
    # Replace old tool outputs with a short note.
    tool_indices = [
        i for i, m in enumerate(messages) if m["role"] == "tool"
    ]
    cutoff = max(0, len(tool_indices) - keep_last)
    stale = set(tool_indices[:cutoff])
    cleaned = []
    for i, msg in enumerate(messages):
        if i in stale:
            cleaned.append({
                "role": "tool",
                "content": "[old tool output pruned]",
            })
        else:
            cleaned.append(msg)
    return cleaned


def assemble_context(
    client, system_msg, pinned_notes, history, question, budget
):
    # 1. Drop stale tool outputs first (free, no AI call).
    pruned = prune_stale_tools(history, keep_last=1)
    pruned_tokens = count_tokens(
        [system_msg, pinned_notes] + pruned + [question]
    )
    fixed = [system_msg, pinned_notes, question]
    fixed_tokens = count_tokens(fixed)

    # 2. If history still exceeds budget, compact oldest turns.
    keep_recent = 2
    old_turns = pruned[:-keep_recent]
    recent_turns = pruned[-keep_recent:]

    if fixed_tokens + count_tokens(pruned) > budget and old_turns:
        joined = "\n".join(
            f"{m['role']}: {m['content']}" for m in old_turns
        )
        reply = client.responses.create(
            model="gpt-6-luna",
            instructions="Summarise in two short sentences.",
            input=joined,
        )
        summary_msg = {
            "role": "assistant",
            "content": "Summary so far: " + reply.output_text,
        }
        assembled = (
            [system_msg, pinned_notes, summary_msg]
            + recent_turns
            + [question]
        )
    else:
        assembled = [system_msg, pinned_notes] + pruned + [question]
    return pruned_tokens, assembled


def main():
    summary_text = (
        "User asked about order #4821 shipping delay. "
        "Checked logs; parcel left warehouse on Tuesday."
    )
    server = FakeServer([text_reply(summary_text)])
    client = openai_client(server)  # real code: client = OpenAI()

    system_msg = {
        "role": "system",
        "content": "You are a concise support helper.",
    }
    pinned_notes = {
        "role": "system",
        "content": "Pinned notes: VIP user; order #4821.",
    }
    long_log = "DEBUG line ok. " * 45
    history = [
        {"role": "user", "content": "Where is my order #4821?"},
        {"role": "tool", "content": long_log},
        {"role": "assistant", "content": "It left on Tuesday."},
        {"role": "user", "content": "Can I change the address?"},
        {"role": "tool", "content": "Rule: no address change."},
        {"role": "assistant", "content": "Let me explain rules."},
    ]
    question = {"role": "user", "content": "What happens next?"}

    before = [system_msg, pinned_notes] + history + [question]
    before_tokens = count_tokens(before)

    budget = 85
    pruned_tokens, after = assemble_context(
        client, system_msg, pinned_notes, history, question, budget
    )
    after_tokens = count_tokens(after)

    print("Budget:", budget, "tokens")
    print("Tokens before:", before_tokens)
    print("Tokens after pruning:", pruned_tokens)
    print("Tokens after compaction:", after_tokens)
    print("Messages kept:", len(after))
    for msg in after:
        preview = msg["content"][:48].replace("\n", " ")
        print(f"  [{msg['role']}] {preview}")


if __name__ == "__main__":
    main()
