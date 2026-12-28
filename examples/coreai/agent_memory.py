# Memory for an agent, in two parts.
# Short-term memory is the chat so far. It must fit a budget, so
# the oldest messages are dropped first. Long-term memory is a
# store of facts that lives on after a chat ends. We find the
# facts that match a question by shared keywords.
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete
# the fake_llm imports and the FakeServer setup, and add
# `from openai import OpenAI`. Use OpenAI() in place of each
# openai_client(...) call. Delete the lines that use .requests,
# and the printing that depends on them. Set OPENAI_API_KEY in
# your environment.
import re
import sqlite3

from fake_llm import FakeServer, openai_client, text_reply

MODEL = "gpt-6-luna"
BUDGET_WORDS = 22  # a rough budget. Real apps count tokens.
SYSTEM = "You are a shop helper. Be brief."

# Small words that do not help a keyword match.
STOP_WORDS = {
    "the", "a", "an", "is", "my", "what", "to", "of", "and",
    "i", "you", "it", "in", "for", "on", "does", "like", "me",
}


def keywords(text):
    # Lower-case words of letters and digits, without stop words.
    found = re.findall(r"[a-z0-9]+", text.lower())
    return set(w for w in found if w not in STOP_WORDS)


def size(text):
    # A rough size: the number of words. Real code counts tokens.
    return len(text.split())


def trim(system_text, turns, budget):
    # Drop the oldest message, one at a time, until the total fits.
    # The system text is never dropped. It counts toward the budget.
    # The newest message (the question) is never dropped, even if
    # it alone is over the budget. So we stop at one message left.
    kept = list(turns)
    while len(kept) > 1:
        total = size(system_text)
        total += sum(size(t["content"]) for t in kept)
        if total <= budget:
            break
        kept.pop(0)  # the oldest message goes first
    return kept


class NoteStore:
    # Long-term memory. Facts are kept in a small SQLite table.
    # SQLite is in the standard library, so nothing to install.
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute(
            "create table notes (id integer primary key, text text)"
        )

    def save(self, text):
        self.db.execute(
            "insert into notes (text) values (?)", (text,)
        )
        # Commit makes the new row final. Without it, the row stays
        # in an open transaction that other connections cannot see.
        self.db.commit()

    def recall(self, question, limit=2):
        # Score each fact by how many keywords it shares with the
        # question. Facts with no shared keyword are not returned.
        wanted = keywords(question)
        scored = []
        rows = self.db.execute("select id, text from notes")
        for note_id, text in rows:
            score = len(wanted & keywords(text))
            if score > 0:
                scored.append((-score, note_id, text))
        scored.sort()  # best score first, then the older note
        return [text for _, _, text in scored[:limit]]


class Agent:
    # One chat. It keeps the short-term turns, and adds facts.
    def __init__(self, client, store):
        self.client = client
        self.store = store
        self.turns = []

    def ask(self, question):
        facts = self.store.recall(question)
        system_text = SYSTEM
        if facts:
            system_text += " Known facts: " + "; ".join(facts)
        self.turns.append({"role": "user", "content": question})
        self.turns = trim(system_text, self.turns, BUDGET_WORDS)
        # Instructions go first, then the kept turns.
        sent = [{"role": "system", "content": system_text}]
        sent = sent + self.turns
        reply = self.client.responses.create(
            model=MODEL, input=sent,
        )
        self.turns.append(
            {"role": "assistant", "content": reply.output_text}
        )
        return reply.output_text


# Part 1: short-term memory. Four turns, with a small budget.
print("Short-term memory, budget", BUDGET_WORDS, "words:")
chat_server = FakeServer([
    text_reply("Hi, nice to meet you."),
    text_reply("Noted, short answers it is."),
    text_reply("Four."),
    text_reply("Refunds take 5 working days."),
])
chat = Agent(openai_client(chat_server), NoteStore())
questions = [
    "My name is Ana.",
    "I like short answers.",
    "What is two plus two?",
    "Please explain every refund rule we have for each order "
    "type, in full detail, with examples of all cases.",
]
for n, question in enumerate(questions, start=1):
    chat.ask(question)
    # The messages that really went over the wire this turn.
    sent = chat_server.requests[n - 1]["input"]
    words = sum(size(m["content"]) for m in sent)
    print(f"  turn {n}: sent {len(sent)} messages, {words} words")
    for m in sent:
        print(f"    {m['role']}: {m['content'][:34]}")
    newest = sent[-1]["content"] == question
    print("    newest message is the question:", newest)

# Part 2: long-term memory. Facts saved in an earlier chat are
# found by keyword and added to a new chat.
print("Long-term memory, in a new chat:")
store = NoteStore()
store.save("The customer's name is Ana.")
store.save("Ana prefers short answers in English.")
store.save("The shop is closed on Sunday.")
question = "Does Ana like short answers?"
print("  recalled:")
for fact in store.recall(question):
    print("    " + fact)

new_server = FakeServer([
    text_reply("Yes. Ana likes short answers."),
])
new_chat = Agent(openai_client(new_server), store)
print("  answer:", new_chat.ask(question))
system_sent = new_server.requests[0]["input"][0]["content"]
base, _, facts = system_sent.partition(" Known facts: ")
print("  system text:")
print("    " + base)
print("  known facts sent:")
for fact in facts.split("; "):
    print("    " + fact)
