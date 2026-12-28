# Example 1: A small chat database with raw SQL in sqlite3.
import sqlite3

# ":memory:" makes a private database in RAM. It vanishes
# when the connection closes, so nothing is left on disk.
conn = sqlite3.connect(":memory:")

# SQLite does not check foreign keys unless we ask it to.
conn.execute("PRAGMA foreign_keys = ON")

# Two tables. Each message belongs to one user.
conn.executescript(
    """
    CREATE TABLE users (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL
    );
    CREATE TABLE messages (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id),
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        tokens INTEGER NOT NULL
    );
    """
)

# INSERT adds rows. The ? marks are filled in safely.
conn.execute(
    "INSERT INTO users (id, name) VALUES (?, ?)", (1, "Ada")
)
conn.execute(
    "INSERT INTO users (id, name) VALUES (?, ?)", (2, "Ben")
)
rows = [
    (1, 1, "user", "What is SQL?", 3),
    (2, 1, "assistant", "A language for asking data.", 6),
    (3, 2, "user", "What is an index?", 4),
    (4, 2, "user", "And a cache?", 3),
]
conn.executemany(
    "INSERT INTO messages (id, user_id, role, content, tokens)"
    " VALUES (?, ?, ?, ?, ?)",
    rows,
)
conn.commit()

# SELECT with WHERE: only the user messages.
print("User messages:")
for row in conn.execute(
    "SELECT content FROM messages WHERE role = ?"
    " ORDER BY id",
    ("user",),
):
    print(" ", row[0])

# JOIN: combine each message with the name of its user.
print("\nAll messages with user names:")
for row in conn.execute(
    "SELECT users.name, messages.role, messages.content"
    " FROM messages JOIN users"
    " ON messages.user_id = users.id"
    " ORDER BY messages.id"
):
    print(" ", row[0], "|", row[1], "|", row[2])

# GROUP BY: one summary row per user.
print("\nTokens per user:")
for row in conn.execute(
    "SELECT users.name, SUM(messages.tokens)"
    " FROM messages JOIN users"
    " ON messages.user_id = users.id"
    " GROUP BY users.name"
    " ORDER BY users.name"
):
    print(" ", row[0], "used", row[1], "tokens")

# UPDATE changes existing rows.
conn.execute(
    "UPDATE messages SET content = ? WHERE id = ?",
    ("A language for asking questions.", 2),
)
row = conn.execute(
    "SELECT content FROM messages WHERE id = 2"
).fetchone()
print("\nUpdated message 2:", row[0])

# DELETE removes rows.
conn.execute("DELETE FROM messages WHERE id = ?", (4,))
count = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
print("Messages after delete:", count)
# Save the update and delete, so the next part starts clean.
conn.commit()

# A transaction: with conn: commits at the end, and rolls
# back everything if an error escapes the block.
try:
    with conn:
        conn.execute(
            "INSERT INTO users (id, name) VALUES (?, ?)",
            (3, "Cleo"),
        )
        # This row breaks the foreign key rule: there is no
        # user 99. The whole transaction is undone.
        conn.execute(
            "INSERT INTO messages (id, user_id, role, content,"
            " tokens) VALUES (?, ?, ?, ?, ?)",
            (5, 99, "user", "Hello?", 2),
        )
except sqlite3.IntegrityError:
    print("\nSecond insert failed: no user 99.")

row = conn.execute(
    "SELECT COUNT(*) FROM users WHERE name = ?", ("Cleo",)
).fetchone()
print("Users named Cleo after rollback:", row[0])

conn.close()
