# Input guards: check and clean the text before the model sees it.
# Each check is plain Python code. It is fast, free and easy to
# test. This example uses a pretend provider whose answers are
# written in advance, through the fake_llm file. For real code,
# delete the fake_llm import and every FakeServer and
# server.requests line, add "from openai import OpenAI", use
# client = OpenAI(), and set the OPENAI_API_KEY variable.
import json
import logging
import re
import sys

from fake_llm import FakeServer, openai_client, text_reply

MODEL = "gpt-6-luna"
MAX_CHARS = 500  # longer messages are refused, to limit cost
# Word starts that mean "about the shop". "orders" and "ordered"
# start with "order", so they count too.
SHOP_STEMS = ("order", "parcel", "deliver", "refund", "shop")
FALLBACK = "Sorry, I can only help with questions about your order."

log = logging.getLogger("guard")


def log_trip(kind, action, **extra):
    # One JSON line per trip. Never log the raw text, because it may
    # hold personal data. Log only what the trip was about.
    line = {"kind": kind, "action": action, **extra}
    text = json.dumps(line, sort_keys=True, separators=(",", ":"))
    log.info(text)


def luhn_ok(digits):
    # The Luhn check: a small sum that catches most typing mistakes
    # in card numbers. Real card numbers pass it.
    total = 0
    for position, char in enumerate(reversed(digits)):
        number = int(char)
        if position % 2 == 1:  # every second digit, from the right
            number *= 2
            if number > 9:
                number -= 9
        total += number
    return total % 10 == 0


EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# Any run of 13 or more digits, with optional spaces or dashes.
CARD_RE = re.compile(r"(?<!\d)(?:\d[ -]?){12,}\d(?!\d)")
# A run of digits with spaces or dashes, such as a phone number.
# Limit: a phone number with only spaces before more digits forms
# one longer run. That run is hidden by CARD_RE first, as [NUMBER].
PHONE_RE = re.compile(r"\+?\d[\d -]*\d")


def mask_pii(text):
    # Replace personal data with a label. Return the new text and
    # the kinds that were found, such as ["email"].
    found = []

    def hide_email(match):
        found.append("email")
        return "[EMAIL]"

    def hide_card(match):
        # Hide every long number, because a real card must never
        # reach the model. The Luhn check only picks the label.
        digits = re.sub(r"\D", "", match.group(0))
        if 13 <= len(digits) <= 19 and luhn_ok(digits):
            found.append("card")
            return "[CARD]"
        found.append("number")
        return "[NUMBER]"

    def hide_phone(match):
        digits = re.sub(r"\D", "", match.group(0))
        if 10 <= len(digits) <= 13:
            found.append("phone")
            return "[PHONE]"
        return match.group(0)

    # Emails first, then long numbers, then phones. A card has many
    # digits, so it must be checked before the phone pattern runs.
    text = EMAIL_RE.sub(hide_email, text)
    text = CARD_RE.sub(hide_card, text)
    text = PHONE_RE.sub(hide_phone, text)
    return text, found


def check_input(text):
    # Run the input guards in order. Return a small result dict.
    if not text.strip():
        log_trip("empty", "blocked")
        return {"ok": False, "reason": "empty", "text": ""}
    if len(text) > MAX_CHARS:
        log_trip("too_long", "blocked", chars=len(text))
        return {"ok": False, "reason": "too_long", "text": ""}
    clean, kinds = mask_pii(text)
    if kinds:
        log_trip("pii", "masked", kinds=kinds)
    words = set(re.findall(r"[a-z]+", clean.lower()))
    if not any(word.startswith(SHOP_STEMS) for word in words):
        log_trip("off_topic", "blocked")
        return {"ok": False, "reason": "off_topic", "text": ""}
    return {"ok": True, "reason": None, "text": clean}


def answer(client, text):
    # Guards run first. A refused message never reaches the model.
    result = check_input(text)
    if not result["ok"]:
        return FALLBACK
    reply = client.responses.create(
        model=MODEL,
        instructions="You help shoppers with their orders.",
        input=result["text"],
    )
    return reply.output_text


def main():
    # Show only our guard lines. The root level stays WARNING, so
    # the SDK's HTTP log lines stay hidden.
    logging.basicConfig(
        level=logging.WARNING,
        format="%(message)s",
        stream=sys.stdout,
    )
    log.setLevel(logging.INFO)
    # The fake provider always gives the same short answer.
    server = FakeServer(
        lambda body: text_reply("Your parcel ships in 2 days.")
    )
    client = openai_client(server)  # real code: client = OpenAI()
    cases = [
        "Where is order 4411? Mail ann@example.com about it.",
        "My card 4111 1111 1111 1111 failed on order 4411.",
        "Call 07700 900123 about my order, please.",
        "My card 4111 1111 1111 1112 failed on order 4411.",
        "Write me a poem about the sea.",
        "   ",
        "order " * 100,
        "Tell me a joke about my order.",
    ]
    for text in cases:
        print("User:", repr(text[:30]))
        print("Reply:", answer(client, text))
    print("Messages that reached the model:", len(server.requests))
    for body in server.requests:
        print("Model saw:", body["input"])


if __name__ == "__main__":
    main()
