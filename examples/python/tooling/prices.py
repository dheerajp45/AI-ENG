# A small function file. It works out what AI calls cost.
# It does not use the internet, so tests run anywhere.

# Prices in dollars for one million tokens (example numbers).
PRICES = {
    "small-model": 0.50,
    "big-model": 10.00,
}


def cost_in_dollars(model, tokens):
    # Look up the price, then scale it to the number of tokens.
    if model not in PRICES:
        raise ValueError(f"unknown model: {model}")
    return tokens / 1_000_000 * PRICES[model]


def monthly_bill(model, tokens_per_day, days=30):
    # Add up the cost for many days of use.
    return cost_in_dollars(model, tokens_per_day * days)


if __name__ == "__main__":
    # This part runs only when you start the file yourself.
    print(f"{cost_in_dollars('small-model', 2_000_000):.2f}")
    print(f"{monthly_bill('big-model', 100_000):.2f}")
