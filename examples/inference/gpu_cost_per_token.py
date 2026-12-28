"""Cost per million tokens for a self-hosted GPU.

All prices and speeds here are EXAMPLES. Check your cloud
provider's pricing page, and measure your own model's speed.
"""

SECONDS_PER_HOUR = 3600
HOURS_PER_MONTH = 730    # a common average for one month

# Example numbers only. Not real prices or real speeds.
GPU_PRICE_PER_HOUR = 2.00        # dollars per GPU-hour (example)
FULL_LOAD_TOKENS_PER_SEC = 1500  # tokens/sec at full load (example)
API_PRICE_PER_MILLION = 3.00     # dollars per 1M tokens (example)


def million_tokens_per_hour(tokens_per_sec: float,
                            utilisation: float) -> float:
    # Tokens made in one hour. A GPU that sits idle makes none.
    made = tokens_per_sec * SECONDS_PER_HOUR * utilisation
    return made / 1_000_000


def cost_per_million(price_per_hour: float,
                     tokens_per_sec: float,
                     utilisation: float) -> float:
    # The hourly bill is the same however busy the GPU is.
    # Dividing it by the tokens made gives the cost per million.
    made = million_tokens_per_hour(tokens_per_sec, utilisation)
    return price_per_hour / made


def breakeven_utilisation(price_per_hour: float,
                          tokens_per_sec: float,
                          api_price: float) -> float:
    # The share of full load where self-hosting costs the same
    # as the API. Above 1.0 means it can never be cheaper.
    full_millions = million_tokens_per_hour(tokens_per_sec, 1.0)
    return price_per_hour / (full_millions * api_price)


def main() -> None:
    print("Example inputs (not real prices):")
    print(f"  GPU price: ${GPU_PRICE_PER_HOUR:.2f} per hour")
    print(f"  Speed at full load: "
          f"{FULL_LOAD_TOKENS_PER_SEC:,} tokens/sec")
    print(f"  Example API price: "
          f"${API_PRICE_PER_MILLION:.2f} per 1M")
    full = million_tokens_per_hour(FULL_LOAD_TOKENS_PER_SEC, 1.0)
    print(f"  Full-load output: {full:.2f} million tokens per hour")
    monthly = GPU_PRICE_PER_HOUR * HOURS_PER_MONTH
    print(f"  Monthly bill (730 hours): ${monthly:,.2f}")
    print()

    # The "vs API" column: "cheaper" means self-hosting costs less
    # per token than the example API price. "dearer" means more.
    header = (f"{'Utilisation':>11}{'M tokens/h':>12}"
              f"{'$ per 1M':>11}  vs API")
    print(header)
    print("-" * len(header))
    for util in (1.0, 0.5, 0.25, 0.10):
        made = million_tokens_per_hour(
            FULL_LOAD_TOKENS_PER_SEC, util)
        cost = cost_per_million(GPU_PRICE_PER_HOUR,
                                FULL_LOAD_TOKENS_PER_SEC, util)
        if cost < API_PRICE_PER_MILLION:
            verdict = "cheaper"
        else:
            verdict = "dearer"
        print(f"{util:>10.0%} {made:>12.2f}"
              f"{cost:>11.3f}  {verdict}")
    print()

    be = breakeven_utilisation(GPU_PRICE_PER_HOUR,
                               FULL_LOAD_TOKENS_PER_SEC,
                               API_PRICE_PER_MILLION)
    print(f"Break-even utilisation: {be:.1%}")
    print("Below that share of full load, the API is cheaper.")


if __name__ == "__main__":
    main()
