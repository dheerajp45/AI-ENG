# Two common patterns, each in a few lines of real code.
# A router reads a question once and sends it to one helper.
# An evaluator-optimiser writes a draft, checks it, and tries
# again with the feedback. It stops after a fixed number of rounds.
# The examples use a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete
# the fake_llm imports and the FakeServer setup, and add
# `from openai import OpenAI`. Use OpenAI() in place of each
# openai_client(...) call. Delete the lines that use .requests,
# and the printing that depends on them. Set OPENAI_API_KEY in
# your environment.
import textwrap

from fake_llm import FakeServer, openai_client, text_reply

MODEL = "gpt-6-luna"
MAX_ROUNDS = 3       # the optimiser stops after this many drafts
MAX_WORDS = 12       # our own rule for the draft length
LABELS = ("billing", "tech", "other")


def show_text(label, text):
    # Print a long text in lines of at most 64 characters.
    print("  " + label)
    for line in textwrap.wrap(text, 64):
        print("    " + line)


def ask(client, prompt):
    # One plain model call. Returns the reply text, without spaces
    # at the ends.
    reply = client.responses.create(model=MODEL, input=prompt)
    return reply.output_text.strip()


# ---------- Pattern 1: a router ----------

# One instruction for each helper. A real app might use a
# different model or a different tool set for each one.
HELPERS = {
    "billing": "You are the billing helper. Be brief. ",
    "tech": "You are the tech helper. Be brief. ",
    "other": "You are the general helper. Be brief. ",
}


def route(client, question):
    # The model picks a label. Our code checks it, because the
    # model might answer with a word we did not ask for.
    prompt = "Label as billing, tech or other: " + question
    raw = ask(client, prompt)
    label = raw.lower().strip(" .")
    if label not in LABELS:
        label = "other"  # a safe default
    return label


def answer(client, question):
    label = route(client, question)
    reply = ask(client, HELPERS[label] + question)
    return label, reply


# ---------- Pattern 2: an evaluator-optimiser ----------

def check_draft(draft):
    # Our own check first. It is cheap and exact. Returns a
    # problem message, or None when the draft is fine.
    if len(draft.split()) > MAX_WORDS:
        limit = str(MAX_WORDS)
        return "too long, keep it under " + limit + " words"
    return None


def judge(client, draft):
    # A second model call acts as the evaluator. It answers PASS,
    # or gives one short reason. Returns None when the draft passes.
    prompt = "Reply PASS, or one short reason: " + draft
    verdict = ask(client, prompt)
    return None if verdict == "PASS" else verdict


def write_with_checks(client, task):
    feedback = ""
    draft = ""
    for round_no in range(1, MAX_ROUNDS + 1):
        draft = ask(client, "Write this: " + task + feedback)
        show_text(f"round {round_no} draft:", draft)
        # Our check runs first. The judge runs only if ours passes.
        problem = check_draft(draft) or judge(client, draft)
        if problem is None:
            return "Accepted after " + str(round_no) + " round(s)."
        show_text(f"round {round_no} problem:", problem)
        feedback = " Fix this problem: " + problem
    return "Stopped after " + str(MAX_ROUNDS) + " rounds: " + draft


# ---------- Run the demos ----------

print("Router:")
router_server = FakeServer([
    text_reply("Billing."),
    text_reply("Your refund is on its way."),
    text_reply("tech"),
    text_reply("Try restarting the app."),
    text_reply("banana"),
    text_reply("Why did the chicken cross the road?"),
])
router_client = openai_client(router_server)
questions = [
    "Where is my refund?",
    "The app will not open.",
    "Tell me a joke.",
]
for question in questions:
    label, reply = answer(router_client, question)
    print(f"  {label}: {reply}")

print("Evaluator-optimiser, the second draft passes:")
good_server = FakeServer([
    text_reply(
        "Our shop is open from nine to five on weekdays, "
        "and we are closed on weekends and public holidays."
    ),
    text_reply("Open nine to five on weekdays. Closed weekends."),
    text_reply("PASS"),
])
good_client = openai_client(good_server)
show_text("result:", write_with_checks(
    good_client, "Write the opening hours of the shop."))

print("Evaluator-optimiser, every draft is too long:")
long_server = FakeServer([
    text_reply("We are open every day of the week, from morning "
               "until late at night, with no breaks at all."),
    text_reply("We are open every day, morning until late night, "
               "with no breaks at all and no closing days."),
    text_reply("Open every day, with no breaks, from morning to "
               "night, and no days when the shop is closed."),
])
long_client = openai_client(long_server)
show_text("result:", write_with_checks(
    long_client, "Write the opening hours of the shop."))
print("Drafts made in the last demo:", len(long_server.requests))
