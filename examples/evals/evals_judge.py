# LLM-as-judge: a written rubric, scripted judge replies,
# position-bias control by swapping A and B, and agreement
# with a few human labels.
import sys, pathlib
parent_dir = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir / "coreai"))
from fake_llm import (FakeServer, openai_client,
                       text_reply)

import json

# The rubric is the judge's written instructions.
RUBRIC = """Which answer would a customer find more useful?
A better answer is correct and says which policy it relies on.
Reply with only the letter A or B."""

# Pairs of answers, with a human label: "1", "2" or "tie".
PAIRS = [
    {"q": "How many days can I return an item?",
     "first": "You can return items within 30 days.",
     "second": "Returns are accepted for 30 days "
               "(source: returns).",
     "human": "2"},
    {"q": "Can I get a refund after 60 days?",
     "first": "Yes, always (source: refund policy).",
     "second": "No, refunds end at 30 days "
               "(source: refund policy).",
     "human": "2"},
    {"q": "What are your hours?",
     "first": "We are open 9am to 5pm (source: hours page).",
     "second": "Open all day.",
     "human": "1"},
    {"q": "Do you ship abroad?",
     "first": "Yes, to 40 countries.",
     "second": "No.",
     "human": "tie"},
    {"q": "Can I pay by cheque?",
     "first": "Yes, by cheque.",
     "second": "No cheques (source: payments page).",
     "human": "2"},
    {"q": "How long is shipping?",
     "first": "3 to 5 days (source: shipping page).",
     "second": "A week.",
     "human": "1"},
]


def fake_judge(body):
    # A scripted judge with one fixed rule. It picks B only when
    # B contains "source:" and A does not. Otherwise it picks A.
    prompt = body["input"]
    a_part = prompt.split("Answer A: ")[1].split("\nAnswer B: ")[0]
    b_part = prompt.split("\nAnswer B: ")[1]
    if "source:" in b_part and "source:" not in a_part:
        return text_reply("B")
    return text_reply("A")


server = FakeServer(fake_judge)
client = openai_client(server)  # real code: client = OpenAI()


def judge_once(question, answer_a, answer_b):
    # Ask the judge once, with answer_a shown as A.
    prompt = (RUBRIC + "\n\nQuestion: " + question +
              "\nAnswer A: " + answer_a +
              "\nAnswer B: " + answer_b)
    # Real code: the same call, with a real model name.
    reply = client.responses.create(
        model="gpt-6-luna", input=prompt)
    return reply.output_text.strip()


def judge_naive(pair):
    # One pass only: the first answer is shown as A.
    letter = judge_once(pair["q"], pair["first"], pair["second"])
    return "1" if letter == "A" else "2"


def judge_swapped(pair, first_pick):
    # Pass 2 swaps the order, so a judge that likes "A" gets no
    # advantage. Both passes must agree, or the result is a tie.
    letter = judge_once(pair["q"], pair["second"], pair["first"])
    second_pick = "2" if letter == "A" else "1"
    if first_pick == second_pick:
        return first_pick
    return "tie"  # the two orders disagree, so call it a tie


def main():
    naive_agree = 0
    swap_agree = 0
    for n, pair in enumerate(PAIRS, 1):
        naive = judge_naive(pair)
        swapped = judge_swapped(pair, naive)
        naive_ok = naive == pair["human"]
        swap_ok = swapped == pair["human"]
        naive_agree += int(naive_ok)
        swap_agree += int(swap_ok)
        print(f"pair {n}: human={pair['human']:4s} "
              f"one pass={naive:4s} swapped={swapped:4s}")

    total = len(PAIRS)
    print("one-pass agreement:", round(naive_agree / total, 3))
    print("swapped agreement: ", round(swap_agree / total, 3))
    print("judge calls made:", len(server.requests))


if __name__ == "__main__":
    main()
