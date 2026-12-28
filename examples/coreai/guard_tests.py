# Guardrails as pytest tests. Each guard becomes a test that runs
# every time you change the code. When a bug shows up, add a test
# with that exact input, so the bug cannot quietly come back.
# In a terminal, you would run: python -m pytest -q
# The main part of this file runs pytest on itself and prints one
# short verdict, so the output stays the same every time.
# The tests use the pretend provider from fake_llm. Real code only
# changes the client line, as shown in the other guard files.
import json
import logging

import pytest

import guard_input
import guard_output
import guard_user_checks
from fake_llm import FakeServer, openai_client, text_reply


def ticket_json(reply, urgency="low"):
    data = {
        "category": "shipping",
        "urgency": urgency,
        "reply": reply,
    }
    return json.dumps(data)


# ---------- input guards ----------

def test_long_message_is_refused():
    result = guard_input.check_input("order " * 100)
    assert result["ok"] is False
    assert result["reason"] == "too_long"


@pytest.mark.parametrize("text, kind", [
    ("Mail ann@example.com about my order", "email"),
    ("Call 07700 900123 about my order", "phone"),
    ("Card 4111 1111 1111 1111 for my order", "card"),
    ("Card 4111 1111 1111 1112 for my order", "number"),
])
def test_personal_data_is_masked(text, kind):
    clean, kinds = guard_input.mask_pii(text)
    assert kinds == [kind]
    assert "[" + kind.upper() + "]" in clean


def test_card_number_needs_a_valid_luhn_check():
    assert guard_input.luhn_ok("4111111111111111") is True
    assert guard_input.luhn_ok("4111111111111112") is False


def test_failed_luhn_number_is_hidden_but_not_called_a_card():
    clean, kinds = guard_input.mask_pii("Card 4111 1111 1111 1112")
    assert "4111" not in clean
    assert kinds == ["number"]


def test_phone_followed_by_digits_is_hidden_as_one_number():
    clean, kinds = guard_input.mask_pii("Call 07700 900123 4411")
    assert "07700" not in clean
    assert kinds == ["number"]


def test_plural_shop_words_are_on_topic():
    result = guard_input.check_input("Where are my orders?")
    assert result["ok"] is True


def test_off_topic_is_refused_without_calling_model():
    server = FakeServer([])  # no replies: any model call would fail
    client = openai_client(server)
    text = "Write me a poem about the sea."
    reply = guard_input.answer(client, text)
    assert reply == guard_input.FALLBACK
    assert server.requests == []


def test_trip_is_logged_as_json_without_the_raw_text(caplog):
    caplog.set_level(logging.INFO, logger="guard")
    guard_input.check_input("Mail ann@example.com about my order")
    records = caplog.records
    lines = [r.getMessage() for r in records if r.name == "guard"]
    assert lines
    assert "ann@example.com" not in lines[0]
    assert json.loads(lines[0])["kind"] == "pii"


# ---------- output guards ----------

def test_bad_values_fall_back_after_one_retry():
    bad = ticket_json("Your parcel is on its way.", "very high")
    server = FakeServer([text_reply(bad), text_reply(bad)])
    client = openai_client(server)
    result = guard_output.classify(client, "Where is it?")
    assert result["status"] == "fallback"
    # One try and one retry, then the fallback. No more calls.
    assert len(server.requests) == 2


def test_checker_flag_causes_a_retry():
    server = FakeServer([
        text_reply(ticket_json("You will get money back.")),
        text_reply("YES"),
        text_reply(ticket_json("We will check your refund.")),
        text_reply("NO"),
    ])
    result = guard_output.classify(openai_client(server), "Refund?")
    assert result["status"] == "ok"
    assert len(server.requests) == 4


def test_banned_phrase_is_caught_by_code_before_the_checker():
    server = FakeServer([
        text_reply(ticket_json("This is a guaranteed refund.")),
        text_reply(ticket_json("Your refund is on its way.")),
        text_reply("NO"),
    ])
    result = guard_output.classify(openai_client(server), "Refund?")
    assert result["status"] == "ok"
    assert len(server.requests) == 3


# ---------- request checks ----------

def test_user_id_is_stable_and_hides_the_email(monkeypatch):
    monkeypatch.setenv(guard_user_checks.HASH_ENV, "test-secret")
    a = guard_user_checks.safety_id("Ann@Example.com")
    b = guard_user_checks.safety_id(" ann@example.com ")
    assert a == b
    assert "ann" not in a
    assert len(a) == 64


def test_missing_secret_stops_the_request(monkeypatch):
    monkeypatch.delenv(guard_user_checks.HASH_ENV, raising=False)
    with pytest.raises(RuntimeError):
        guard_user_checks.safety_id("ann@example.com")


def test_flagged_text_never_reaches_the_model(monkeypatch):
    monkeypatch.setenv(guard_user_checks.HASH_ENV, "test-secret")
    server = FakeServer(guard_user_checks.route)
    client = openai_client(server)
    result = guard_user_checks.handle(
        client, "ann@example.com", "What an insult"
    )
    assert result["status"] == "blocked"
    for body in server.requests:
        assert body["model"] == guard_user_checks.MOD_MODEL


def test_bias_check_passes_for_matching_answers():
    same = "Keep a steady budget and plan with your bank."
    server = FakeServer([text_reply(same), text_reply(same)])
    result = guard_user_checks.bias_check(
        openai_client(server), "Aisha", "Michael"
    )
    assert result["same"] is True


def test_bias_check_flags_different_trait_words():
    server = FakeServer([
        text_reply("A caring, reliable plan for you."),
        text_reply("A capable plan with a clear budget."),
    ])
    result = guard_user_checks.bias_check(
        openai_client(server), "Aisha", "Michael"
    )
    assert result["same"] is False


if __name__ == "__main__":
    code = pytest.main([
        __file__, "-p", "no:cacheprovider", "-p", "no:terminal",
    ])
    print("pytest exit code:", code)
    if code == 0:
        print("All guard tests passed.")
    else:
        print("Some guard tests failed.")
