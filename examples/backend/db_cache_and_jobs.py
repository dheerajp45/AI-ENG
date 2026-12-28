# Example 4: A cache with a time limit, and a background job.
import sqlite3
from collections.abc import Callable

from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel


class TTLCache:
    # A tiny cache. Each value has a time when it expires.
    def __init__(self, ttl: float, now: Callable[[], float]):
        self.ttl = ttl
        self.now = now
        self.items: dict[str, tuple[float, str]] = {}
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> str | None:
        item = self.items.get(key)
        # A missing or expired value is a miss.
        if item is None or self.now() >= item[0]:
            self.items.pop(key, None)
            self.misses += 1
            return None
        self.hits += 1
        return item[1]

    def set(self, key: str, value: str) -> None:
        self.items[key] = (self.now() + self.ttl, value)


class FakeClock:
    # A fake clock makes cache expiry instant and repeatable.
    def __init__(self) -> None:
        self.seconds = 0.0

    def now(self) -> float:
        return self.seconds

    def advance(self, seconds: float) -> None:
        self.seconds += seconds


model_calls = 0


def fake_model(question: str) -> str:
    # Pretend this is slow and costs money. Count every call.
    global model_calls
    model_calls += 1
    return f"Answer {model_calls} to: {question}"


# One shared connection, because TestClient uses worker threads.
db = sqlite3.connect(":memory:", check_same_thread=False)
db.executescript(
    """
    CREATE TABLE messages (
        id INTEGER PRIMARY KEY,
        role TEXT NOT NULL,
        content TEXT NOT NULL
    );
    CREATE TABLE usage_log (
        id INTEGER PRIMARY KEY,
        question TEXT NOT NULL
    );
    """
)
db.commit()

clock = FakeClock()
cache = TTLCache(ttl=60, now=clock.now)


def get_answer(question: str) -> tuple[str, str]:
    # Cache-aside: check the cache first, then the model.
    key = "answer:" + question
    found = cache.get(key)
    if found is not None:
        return found, "hit"
    answer = fake_model(question)
    cache.set(key, answer)
    return answer, "miss"


def log_usage(question: str) -> None:
    # This runs after the response has been sent.
    db.execute(
        "INSERT INTO usage_log (question) VALUES (?)", (question,)
    )
    db.commit()


class AskBody(BaseModel):
    question: str


app = FastAPI()


@app.post("/ask")
def ask(body: AskBody, background: BackgroundTasks) -> dict:
    answer, where = get_answer(body.question)
    pairs = [("user", body.question), ("assistant", answer)]
    for role, content in pairs:
        db.execute(
            "INSERT INTO messages (role, content) VALUES (?, ?)",
            (role, content),
        )
    db.commit()
    # The slow side job runs after the reply is ready.
    background.add_task(log_usage, body.question)
    return {"answer": answer, "served_from": where}


client = TestClient(app)
question = "What is a cache?"


def show(label: str, response) -> None:
    data = response.json()
    print(label, "served_from:", data["served_from"])
    print("  answer:", data["answer"])
    print("  model calls so far:", model_calls)


first = client.post("/ask", json={"question": question})
show("First ask", first)
second = client.post("/ask", json={"question": question})
show("Same question", second)

# Move the fake clock past the 60 second time limit.
clock.advance(61)
third = client.post("/ask", json={"question": question})
show("61 seconds later", third)

rows = db.execute(
    "SELECT question FROM usage_log ORDER BY id"
).fetchall()
print("Background usage log rows:", len(rows))
count = db.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
print("Messages saved:", count)
print("Cache hits:", cache.hits, "misses:", cache.misses)
db.close()
