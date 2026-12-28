# Track AI spend per feature and per customer, with budgets.
# Each customer has a budget. We send an alert at 80% of it,
# and we stop new calls once it is used up.
# The prices are EXAMPLE prices. Check the pricing page.
import sys, pathlib
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "coreai"))
from fake_llm import FakeServer, openai_client, text_reply

MODEL = "gpt-6-luna"
# Example prices in dollars per 1 million tokens: (input, output).
EXAMPLE_PRICES = {MODEL: (0.50, 2.00)}
ALERT_AT = 0.8  # warn when 80% of a budget is used


def cost_of(model, input_tokens, output_tokens):
    # Money = tokens times price, for each kind of token.
    in_price, out_price = EXAMPLE_PRICES[model]
    dollars = input_tokens * in_price + output_tokens * out_price
    return dollars / 1_000_000


class SpendTracker:
    def __init__(self, budgets):
        self.budgets = budgets    # customer -> dollars
        self.by_feature = {}      # feature -> dollars
        self.by_customer = {}     # customer -> dollars
        self.alerts = []          # messages we would send

    def can_spend(self, customer):
        # Check BEFORE the call. One call can still push the total
        # past the budget, because we do not know its cost yet.
        spent = self.by_customer.get(customer, 0.0)
        return spent < self.budgets[customer]

    def record(self, feature, customer, dollars):
        old = self.by_feature.get(feature, 0.0)
        self.by_feature[feature] = old + dollars
        before = self.by_customer.get(customer, 0.0)
        after = before + dollars
        self.by_customer[customer] = after
        # Use round() so floating-point noise cannot move a line.
        was = round(before / self.budgets[customer], 6)
        now = round(after / self.budgets[customer], 6)
        # Alert only when we cross a line, not on every call.
        if was < ALERT_AT <= now:
            self.alerts.append(customer + ": 80% of budget used")
        if was < 1.0 <= now:
            self.alerts.append(customer + ": budget used up")


def ask(client, tracker, feature, customer, question):
    if not tracker.can_spend(customer):
        print("blocked:", feature, customer, "(budget used up)")
        return None
    # Real code: client = OpenAI(), then the same call below.
    reply = client.responses.create(model=MODEL, input=question)
    u = reply.usage
    cost = cost_of(MODEL, u.input_tokens, u.output_tokens)
    tracker.record(feature, customer, cost)
    return reply.output_text


if __name__ == "__main__":
    # Each fake reply reports 4,000 input and 1,000 output tokens.
    replies = [text_reply("Answer " + str(i), 4000, 1000)
               for i in range(4)]
    server = FakeServer(replies)
    client = openai_client(server)
    tracker = SpendTracker({"acme": 0.01, "globex": 0.50})

    ask(client, tracker, "chat", "acme", "Hi")
    ask(client, tracker, "chat", "acme", "Hi again")
    ask(client, tracker, "chat", "acme", "One more")
    ask(client, tracker, "chat", "acme", "Too many")  # blocked
    ask(client, tracker, "summary", "globex", "Summarise this")

    print("Spend by feature:")
    for feature, dollars in tracker.by_feature.items():
        print(f"  {feature:<10} ${dollars:.4f}")
    print("Spend by customer:")
    for name, dollars in tracker.by_customer.items():
        budget = tracker.budgets[name]
        print(f"  {name:<10} ${dollars:.4f} of ${budget:.2f}")
    print("Alerts:")
    for alert in tracker.alerts:
        print("  " + alert)
    # Only calls that were allowed reached the server.
    print("Requests the server got:", len(server.requests))
