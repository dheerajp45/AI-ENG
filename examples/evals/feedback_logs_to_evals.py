# Log explicit feedback and implicit signals next to each
# trace in SQLite, then mine failures into new eval cases.
import json
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("""
CREATE TABLE traces (
    trace_id TEXT PRIMARY KEY,
    prompt_ver TEXT,
    user_input TEXT,
    model_output TEXT,
    thumbs TEXT,
    rating INTEGER,
    user_edit TEXT,
    retried INTEGER,
    copied INTEGER,
    abandoned INTEGER,
    accept_sec REAL
)
""")

# Example production traces with explicit + implicit signals
rows = [
    ("tr_01", "v1", "Reset my password",
     "Click Settings -> Security -> Reset.",
     "up", 5, None, 0, 1, 0, 4.2),
    ("tr_02", "v1", "Cancel my Pro plan",
     "Sorry, I cannot help with billing.",
     "down", 1, "Go to Billing -> Cancel plan.",
     1, 0, 0, 18.5),
    ("tr_03", "v1", "Export invoice PDF",
     "Try clicking the download button.",
     None, None, None, 1, 0, 1, 22.0),
    ("tr_04", "v1", "Change team role",
     "Open Team -> Members -> Edit role.",
     None, None, None, 0, 1, 0, 5.1),
    ("tr_05", "v1", "Delete old workspace",
     "Run rm -rf /workspace in terminal.",
     "down", 1, "Use Settings -> Danger Zone.",
     0, 0, 1, 9.4),
]

db.executemany(
    "INSERT INTO traces VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows
)

# Find explicit thumbs-down AND silent failures (retried or
# abandoned with no thumbs-down button clicked).
bad_rows = db.execute("""
SELECT trace_id, user_input, model_output,
       thumbs, user_edit, retried, abandoned
FROM traces
WHERE thumbs = 'down' OR retried = 1 OR abandoned = 1
ORDER BY trace_id
""").fetchall()

eval_cases = []
for tid, q, out, thumbs, edit, retried, abandoned in bad_rows:
    reason = "thumbs_down" if thumbs == "down" else "implicit"
    eval_cases.append({
        "case_id": f"eval_{tid}",
        "input": q,
        "bad_output": out,
        "expected_hint": edit or "Needs human-written answer",
        "source": reason,
    })

print(f"Total traces logged: {len(rows)}")
print(f"Failures mined into evals: {len(eval_cases)}")
print(json.dumps(eval_cases, indent=2))
