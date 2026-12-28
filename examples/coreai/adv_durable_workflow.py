# A durable workflow with SQLite checkpoints, idempotency,
# and a human approval pause.
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete
# the fake_llm imports, FakeServer setup and server.requests line,
# then use client = OpenAI() with OPENAI_API_KEY set.
import json
import sqlite3
from pathlib import Path

from fake_llm import FakeServer, openai_client, text_reply

MODEL = "gpt-6-luna"  # a model name from the models page
MAX_STEPS = 5  # hard limit so a buggy loop cannot run forever
DB_FILE = Path("workflow.db")


def init_db(db_path):
    # Two tables: `runs` saves where the workflow stopped, and
    # `refund_ledger` prevents paying the same refund twice.
    conn = sqlite3.connect(db_path)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS runs ("
        "  run_id TEXT PRIMARY KEY,"
        "  step TEXT NOT NULL,"
        "  status TEXT NOT NULL,"
        "  data TEXT NOT NULL"
        ")"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS refund_ledger ("
        "  idem_key TEXT PRIMARY KEY,"
        "  amount REAL NOT NULL"
        ")"
    )
    conn.commit()
    return conn


def issue_refund(conn, idem_key, amount):
    # Idempotent tool: if `idem_key` is already in the ledger,
    # return the recorded result without paying a second time.
    row = conn.execute(
        "SELECT amount FROM refund_ledger WHERE idem_key = ?",
        (idem_key,),
    ).fetchone()
    if row is not None:
        print(f"  [refund] skipped duplicate key={idem_key}")
        return {"paid": False, "reason": "already_processed"}

    conn.execute(
        "INSERT INTO refund_ledger (idem_key, amount)"
        " VALUES (?, ?)",
        (idem_key, amount),
    )
    conn.commit()
    print(f"  [refund] paid ${amount:.2f} key={idem_key}")
    return {"paid": True, "amount": amount}


def save_checkpoint(conn, run_id, step, status, data):
    conn.execute(
        "INSERT OR REPLACE INTO runs (run_id, step, status, data)"
        " VALUES (?, ?, ?, ?)",
        (run_id, step, status, json.dumps(data)),
    )
    conn.commit()


def run_workflow(db_path, run_id, client, crash_after_draft=False):
    conn = init_db(db_path)
    row = conn.execute(
        "SELECT step, status, data FROM runs WHERE run_id = ?",
        (run_id,),
    ).fetchone()

    if row is None:
        step, status, data = "draft", "running", {}
    else:
        step, status, data = row[0], row[1], json.loads(row[2])

    steps_done = 0
    while steps_done < MAX_STEPS:
        steps_done += 1

        if step == "draft":
            # Step 1: ask the LLM to draft a short refund note.
            reply = client.responses.create(
                model=MODEL,
                input="Draft a 1-line refund note for order #42.",
            )
            data["note"] = reply.output_text
            data["amount"] = 75.00
            step = "approval"
            save_checkpoint(conn, run_id, step, "waiting", data)
            print("Step 1 (draft) saved:", data["note"])
            if crash_after_draft:
                conn.close()
                raise RuntimeError("Simulated power cut!")

        elif step == "approval":
            # Step 2: pause until a human marks status as approved.
            if status != "approved":
                print("Step 2 (approval): paused for human review.")
                conn.close()
                return "waiting_approval"
            step = "payout"
            save_checkpoint(conn, run_id, step, "running", data)

        elif step == "payout":
            # Step 3: run the side effect with an idempotency key.
            idem_key = f"{run_id}:payout"
            res = issue_refund(conn, idem_key, data["amount"])
            data["payout"] = res
            step = "done"
            save_checkpoint(conn, run_id, step, "completed", data)
            print("Step 3 (payout) finished.")
            conn.close()
            return "completed"

        else:
            conn.close()
            return status

    conn.close()
    raise RuntimeError("Exceeded MAX_STEPS")


server = FakeServer([
    text_reply("Refund $75.00 for damaged mug (order #42)."),
])
client = openai_client(server)  # real code: client = OpenAI()

DB_FILE.unlink(missing_ok=True)
try:
    db_file = str(DB_FILE)

    print("--- Run 1: crashes right after draft ---")
    try:
        run_workflow(
            db_file, "run-42", client, crash_after_draft=True
        )
    except RuntimeError as err:
        print("Crashed:", err)

    print("\n--- Run 2: resumes from checkpoint, pauses ---")
    state = run_workflow(db_file, "run-42", client)
    print("Workflow state:", state)
    print("LLM calls so far:", len(server.requests))

    print("\n--- Human approves in database ---")
    conn = init_db(db_file)
    conn.execute(
        "UPDATE runs SET status = 'approved' WHERE run_id = ?",
        ("run-42",),
    )
    conn.commit()
    conn.close()

    print("\n--- Run 3: resumes and pays once ---")
    state = run_workflow(db_file, "run-42", client)
    print("Workflow state:", state)

    print("\n--- Safety check: duplicate payout call ---")
    conn = init_db(db_file)
    issue_refund(conn, "run-42:payout", 75.00)
    conn.close()
finally:
    DB_FILE.unlink(missing_ok=True)
