# Type hints show what each value should look like.
# Python does not check them while the code runs.
# A type checker such as mypy reads them before that.

from typing import Optional, Union


def estimate_cost(tokens: int, price_per_million: float) -> float:
    # Money for some tokens, at a price per million tokens.
    return tokens / 1_000_000 * price_per_million


def find_price(
    name: str, prices: dict[str, float]
) -> Optional[float]:
    # The price of a model, or None if we do not know it.
    return prices.get(name)


def greet(name: int) -> str:
    # The hint says int, but nothing stops a text value.
    return "Hi " + str(name)


def show(value: Union[int, str]) -> str:
    # Accepts a number or a word such as "unknown".
    return f"value: {value}"


prices = {"small-model": 0.10, "large-model": 4.00}

cost = estimate_cost(20_000, prices["small-model"])
print(f"cost: ${cost:.4f}")

print(greet("Ana"))  # wrong type, but Python runs it anyway

missing = find_price("huge-model", prices)
if missing is None:
    print("unknown model, no price")
else:
    print("price:", missing)

print(show(42))
print(show("unknown"))
