# Just-in-time retrieval vs pre-loading, plus an external
# notes file that survives between sessions.
import json
import os
import tempfile
import tiktoken
from fake_llm import (
    FakeServer,
    openai_client,
    text_reply,
    tool_call_reply,
)

ENC = tiktoken.get_encoding("o200k_base")

# The tool definition tells the model that read_doc exists.
READ_DOC = {
    "type": "function",
    "name": "read_doc",
    "description": "Read one policy file.",
    "parameters": {
        "type": "object",
        "properties": {
            "name": {
                "type": "string",
                "enum": [
                    "shipping.txt",
                    "refunds.txt",
                    "warranty.txt",
                    "hours.txt",
                ],
            },
        },
        "required": ["name"],
        "additionalProperties": False,
    },
    "strict": True,
}


def count_text(text):
    return len(ENC.encode(text))


def setup_workspace(folder):
    # Create four policy files and a saved notes file.
    docs = {
        "shipping.txt": (
            "Standard shipping takes 3 to 5 business days. "
            + "Orders ship from our central warehouse. " * 20
        ),
        "refunds.txt": (
            "VIP customers get a full refund within 30 days "
            "even without the original box."
        ),
        "warranty.txt": (
            "Electronics carry a 12-month repair warranty. "
            + "Batteries are covered for 6 months. " * 20
        ),
        "hours.txt": (
            "Support is open Monday to Friday, 9 to 5. "
            + "Closed on public holidays. " * 20
        ),
    }
    for name, body in docs.items():
        with open(os.path.join(folder, name), "w") as f:
            f.write(body)

    notes_path = os.path.join(folder, "notes.txt")
    with open(notes_path, "w") as f:
        f.write("Customer tier: VIP\nPrefers: short email\n")
    return docs, notes_path


def main():
    with tempfile.TemporaryDirectory() as folder:
        docs, notes_path = setup_workspace(folder)
        question = "Can I get a refund without the box?"

        # Approach A: pre-load every document into the prompt.
        all_docs = "\n".join(
            f"[{name}] {body}" for name, body in docs.items()
        )
        preload_tokens = count_text(all_docs + question)

        # Approach B: read saved notes, then fetch 1 doc JIT.
        with open(notes_path) as f:
            saved_notes = f.read()

        server = FakeServer([
            tool_call_reply(
                [("c1", "read_doc", {"name": "refunds.txt"})]
            ),
            text_reply(
                "Yes. As a VIP, you get a full refund within "
                "30 days without the original box."
            ),
        ])
        client = openai_client(server)  # real: client = OpenAI()

        # Turn 1: model sees only notes + question, asks for doc.
        user_msg = f"Notes:\n{saved_notes}\nQuestion: {question}"
        r1 = client.responses.create(
            model="gpt-6-luna",
            instructions="Use read_doc to check policy files.",
            tools=[READ_DOC],
            input=user_msg,
        )
        call = next(
            i for i in r1.output if i.type == "function_call"
        )
        args = json.loads(call.arguments)
        doc_name = args["name"]
        with open(os.path.join(folder, doc_name)) as f:
            doc_text = f.read()

        # Turn 2: send the question, the call and its result.
        r2 = client.responses.create(
            model="gpt-6-luna",
            tools=[READ_DOC],
            input=[
                {"role": "user", "content": user_msg},
                {
                    "type": "function_call",
                    "call_id": call.call_id,
                    "name": call.name,
                    "arguments": call.arguments,
                },
                {
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": doc_text,
                },
            ],
        )
        jit_tokens = count_text(user_msg + doc_text)

        # Save a new fact to external notes for the next session.
        with open(notes_path, "a") as f:
            f.write("Last topic: 30-day VIP refund policy\n")

        print("Pre-load tokens:", preload_tokens)
        print("Just-in-time tokens:", jit_tokens)
        print("Tool requested:", call.name, call.arguments)
        print("Answer:", r2.output_text)
        with open(notes_path) as f:
            print("Saved notes lines:", len(f.readlines()))


if __name__ == "__main__":
    main()
