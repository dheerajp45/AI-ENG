# Example 3: What an index changes, shown by EXPLAIN QUERY PLAN.
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute(
    "CREATE TABLE messages ("
    " id INTEGER PRIMARY KEY,"
    " user_id INTEGER NOT NULL,"
    " tokens INTEGER NOT NULL)"
)

# Fill the table with 20,000 messages from 200 users.
rows = [(n % 200, 5 + n % 20) for n in range(1, 20001)]
conn.executemany(
    "INSERT INTO messages (user_id, tokens) VALUES (?, ?)", rows
)
conn.commit()

query = "SELECT SUM(tokens) FROM messages WHERE user_id = 42"


def show_plan() -> None:
    # EXPLAIN QUERY PLAN shows how SQLite plans to run a query.
    plan = conn.execute("EXPLAIN QUERY PLAN " + query)
    for row in plan:
        print(" ", row[3])


print("Plan before the index:")
show_plan()

# An index is a sorted lookup table for one column. Without
# one, SQLite has to check every row in the whole table.
conn.execute(
    "CREATE INDEX idx_messages_user_id ON messages (user_id)"
)

print("\nPlan after the index:")
show_plan()

# The answer must be the same either way.
answer = conn.execute(query).fetchone()[0]
print("\nTokens used by user 42:", answer)
conn.close()
