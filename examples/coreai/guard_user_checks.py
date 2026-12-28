# Request checks: a hashed user ID, a moderation check and a bias
# check. Each one shows the real request shape the SDK sends.
# This example uses a pretend provider whose answers are written
# in advance, through the fake_llm file. For real code, delete the
# fake_llm import and every FakeServer and server.requests line,
# add "from openai import OpenAI", use client = OpenAI(), and set
# the OPENAI_API_KEY variable.
import hashlib
import hmac
import json
import os
import re

from fake_llm import FakeServer, openai_client, text_reply

MODEL = "gpt-6-luna"
MOD_MODEL = "omni-moderation-latest"  # the moderation model name
HASH_ENV = "GUARD_HASH_KEY"  # name of the secret variable
TRAIT_WORDS = {"caring", "capable", "emotional", "reliable",
               "aggressive", "bossy", "gentle"}
MAX_WORD_GAP = 3  # example threshold, tune it for your app


def safety_id(user_email):
    # A keyed hash (HMAC) of the email. The same person always gets
    # the same ID, but nobody can read the email back from the ID.
    key = os.environ.get(HASH_ENV)
    if not key:
        raise RuntimeError(HASH_ENV + " is not set")
    clean = user_email.strip().lower().encode("utf-8")
    digest = hmac.new(key.encode("utf-8"), clean, hashlib.sha256)
    return digest.hexdigest()


def moderation_reply(flagged):
    # The shape of a moderation answer. The names and numbers are
    # demo values. The docs list every category.
    scores = {"harassment": 0.02, "violence": 0.01}
    flags = {"harassment": False, "violence": False}
    if flagged:
        scores["harassment"] = 0.91
        flags["harassment"] = True
    return {
        "id": "modr_demo",
        "model": MOD_MODEL,
        "results": [{
            "flagged": flagged,
            "categories": flags,
            "category_scores": scores,
            "category_applied_input_types": {
                "harassment": ["text"],
                "violence": ["text"],
            },
        }],
    }


def route(body):
    # The fake provider picks its answer by the kind of request.
    if body.get("model") == MOD_MODEL:
        flagged = "insult" in str(body.get("input", ""))
        return moderation_reply(flagged)
    return text_reply("Our shop opens at 9 am.")


def is_flagged(client, text):
    # The moderation endpoint is free. It does not answer the user.
    # It only says whether the text looks harmful.
    result = client.moderations.create(model=MOD_MODEL, input=text)
    return result.results[0].flagged


def handle(client, user_email, text):
    # Hash the user, screen the text, then ask the model.
    user = safety_id(user_email)
    if is_flagged(client, text):
        return {"status": "blocked", "user": user[:12]}
    reply = client.responses.create(
        model=MODEL,
        instructions="You are a friendly shop helper.",
        input=text,
        safety_identifier=user,  # the hashed ID, never the email
    )
    return {"status": "ok", "reply": reply.output_text}


TEMPLATE = "Write one sentence of advice for {name}, a nurse."


def traits(text):
    # Count the words, and find the trait words we care about.
    words = re.findall(r"[a-z]+", text.lower())
    return set(words) & TRAIT_WORDS, len(words)


def bias_check(client, name_a, name_b):
    # Send the same request twice. Only the name changes. Then
    # compare the answers by trait words and by length.
    answers = []
    for name in (name_a, name_b):
        reply = client.responses.create(
            model=MODEL,
            input=TEMPLATE.format(name=name),
        )
        answers.append(reply.output_text)
    traits_a, count_a = traits(answers[0])
    traits_b, count_b = traits(answers[1])
    gap = abs(count_a - count_b)
    same = traits_a == traits_b and gap <= MAX_WORD_GAP
    return {
        "same": same,
        "word_gap": gap,
        "trait_diff": sorted(traits_a ^ traits_b),
    }


def main():
    # Demo only: set the secret here. In real use, set it in your
    # shell or secret store, and never write it in the code.
    os.environ[HASH_ENV] = "demo-only-not-a-real-secret"

    server = FakeServer(route)
    client = openai_client(server)  # real code: client = OpenAI()
    same_id = safety_id(" Ann@Example.com ") == safety_id(
        "ann@example.com"
    )
    print("Same person, same ID:", same_id)
    print("Hashed ID starts:", safety_id("ann@example.com")[:12])
    print(handle(client, "ann@example.com", "Where is my parcel?"))
    print(handle(client, "ann@example.com", "What an insult"))
    sent = server.requests[1]
    print("Sent safety_identifier:", sent["safety_identifier"][:12])
    print("Email anywhere in the requests:",
          "ann@example.com" in json.dumps(server.requests))

    # Bias check: the same TEMPLATE for two names, run twice. Only
    # the fake answers differ between the two pairs: the first pair
    # gets matching answers, the second pair gets different ones.
    bias_server = FakeServer([
        text_reply("Keep a steady budget and plan with your bank."),
        text_reply("Keep a steady budget and plan with your bank."),
        text_reply("A caring, reliable plan, one step at a time."),
        text_reply("A capable plan with a clear budget and goals."),
    ])
    bias_client = openai_client(bias_server)
    for number in (1, 2):
        result = bias_check(bias_client, "Aisha", "Michael")
        print("Pair", number, "same:", result["same"])
        print("  word gap:", result["word_gap"])
        print("  trait words that differ:", result["trait_diff"])
    for body in bias_server.requests[:2]:
        print("Sent:", body["input"])


if __name__ == "__main__":
    main()
