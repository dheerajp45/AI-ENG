"""Per-key spend tracking with a budget, in front of one provider.
"""

import sys, pathlib
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "coreai"))

from fake_llm import FakeServer, openai_client, text_reply

# Example price for the cheap model, $ per 1 million tokens.
# NOT a real price. Check the pricing page.
MODEL = "gpt-6-luna"
PRICE_IN = 0.10
PRICE_OUT = 0.50


class OverBudget(Exception):
    pass


class Gateway:
    def __init__(self, server):
        # Real code: client = OpenAI(), with your own key.
        self.client = openai_client(server)
        self.keys = {}  # api key -> budget and spend, in dollars

    def add_key(self, key, budget):
        self.keys[key] = {"budget": budget, "spent": 0.0}

    def ask(self, key, question):
        if key not in self.keys:
            raise PermissionError("unknown key")
        account = self.keys[key]
        # Check BEFORE the call. The last one may go over the limit.
        if account["spent"] >= account["budget"]:
            raise OverBudget("budget used up for this key")
        reply = self.client.responses.create(
            model=MODEL, input=question)
        usage = reply.usage
        cost = (usage.input_tokens * PRICE_IN
                + usage.output_tokens * PRICE_OUT) / 1_000_000
        account["spent"] = round(account["spent"] + cost, 9)
        return reply.output_text, cost, account["spent"]


def main():
    server = FakeServer(
        lambda body: text_reply("Here is a short answer for you."))
    gw = Gateway(server)
    a_budget = 0.00002  # tiny on purpose
    gw.add_key("team-a-key", budget=a_budget)
    gw.add_key("team-b-key", budget=1.00)

    print(f"Team A, budget ${a_budget:.7f}:")
    for n in range(1, 7):
        try:
            _, cost, spent = gw.ask("team-a-key", "Hi?")
            print(f"  call {n}: ok, cost ${cost:.7f}, "
                  f"spent ${spent:.7f}")
        except OverBudget as err:
            print(f"  call {n}: refused, {err}")
    print()

    _, cost, spent = gw.ask("team-b-key", "Hi?")
    print(f"Team B, budget $1.00: call ok, spent ${spent:.7f}")
    print()
    count = len(server.requests)
    print("Requests that reached the provider:", count)
    print("Refused calls never reached it.")
    try:
        gw.ask("unknown-key", "Hi?")
    except PermissionError as err:
        print("Unknown key:", err)


if __name__ == "__main__":
    main()
