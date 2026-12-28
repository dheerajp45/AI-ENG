"""A tiny LLM gateway in front of two fake providers.

Shows round-robin load balancing, failover on 429 or 500,
and model routing. Providers A and B are pretend servers
(FakeServer), so this runs with no key and no internet.
"""

import sys, pathlib
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "coreai"))

import openai
from fake_llm import (FakeServer, openai_client,
                      text_reply, error_reply)

# Example model names and prices, $ per 1 million tokens.
# These are NOT real prices. Check the pricing page.
MODELS = {
    "cheap": {"name": "gpt-6-luna", "in": 0.10, "out": 0.50},
    "strong": {"name": "gpt-6.3-astra", "in": 8.00, "out": 40.00},
}

# None means healthy. Set to 429 or 500 to make a provider fail.
health = {"A": None, "B": None}


def make_handler(name):
    # The fake provider's answer. It fails if health says so.
    def handle(body):
        if health[name] is not None:
            return error_reply(health[name], f"{name} is busy")
        return text_reply(f"Answer from provider {name}.")
    return handle


SERVERS = {"A": FakeServer(make_handler("A")),
           "B": FakeServer(make_handler("B"))}
# Real code: one OpenAI(...) client per provider, with its URL.
CLIENTS = {name: openai_client(server)
           for name, server in SERVERS.items()}

# Each deployment is (provider, model group).
DEPLOYMENTS = [("A", "cheap"), ("B", "cheap"),
               ("A", "strong"), ("B", "strong")]


def price_of(group, usage):
    # Turn token counts into dollars.
    price = MODELS[group]
    return (usage.input_tokens * price["in"]
            + usage.output_tokens * price["out"]) / 1_000_000


class Gateway:
    def __init__(self):
        self.turn = {}  # next round-robin position for each group

    def ask(self, group, question):
        options = [p for p, g in DEPLOYMENTS if g == group]
        start = self.turn.get(group, 0)
        self.turn[group] = start + 1
        # Round-robin: begin at the next option, then try the rest.
        for i in range(len(options)):
            provider = options[(start + i) % len(options)]
            try:
                reply = CLIENTS[provider].responses.create(
                    model=MODELS[group]["name"], input=question)
            except (openai.RateLimitError,
                    openai.InternalServerError) as err:
                code = err.status_code
                print(f"    provider {provider} gave {code}"
                      " -> failover")
                continue  # try the next option
            return provider, reply.output_text, reply.usage
        raise RuntimeError("every provider failed")


def pick_group(question):
    # A simple rule: long or hard-sounding questions go to the
    # strong model. Real routers often use a small classifier.
    hard_words = {"prove", "debug", "why", "design"}
    words = [w.strip("?.,!").lower() for w in question.split()]
    if len(words) > 12 or hard_words & set(words):
        return "strong"
    return "cheap"


def main():
    gw = Gateway()

    print("1. Round-robin: both healthy, they take turns")
    for n in range(4):
        provider, text, _ = gw.ask("cheap", f"Question {n + 1}?")
        print(f"  request {n + 1} -> provider {provider}")
    print()

    print("2. Failover: A returns 429, then 500, then recovers")
    for code in [429, 500, None]:
        health["A"] = code
        for _ in range(2):
            provider, text, _ = gw.ask("cheap", "Say hello.")
            print(f"  answered by provider {provider}: {text}")
    print()

    print("3. Model routing: easy -> cheap, hard -> strong")
    questions = [
        "What is a token?",
        "Why does the bill grow when prompts get long?",
        "Say hello.",
        "Design a retry plan for a payment API that times out "
        "twice a day and sometimes returns a server error.",
    ]
    routed_cost = 0.0
    all_strong_cost = 0.0
    for q in questions:
        group = pick_group(q)
        provider, text, usage = gw.ask(group, q)
        routed_cost += price_of(group, usage)
        all_strong_cost += price_of("strong", usage)
        print(f"  {group:<6} provider {provider}: {q[:30]}")
    print()
    print("  last model name sent over the wire:",
          SERVERS["B"].requests[-1]["model"])
    print(f"  cost with routing:   ${routed_cost:.7f}")
    print(f"  cost, all to strong: ${all_strong_cost:.7f}")
    print(f"  saved: {1 - routed_cost / all_strong_cost:.1%}")


if __name__ == "__main__":
    main()
