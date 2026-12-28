"""Break-even calculator: a paid API vs your own GPU.

All numbers are EXAMPLES for learning. They are not real prices.
Check the pricing page and your own benchmarks before deciding.
"""

import math

API_PRICE_PER_M = 2.00     # $ per 1 million tokens (example)
GPU_PRICE_PER_HOUR = 2.50  # $ for one GPU for one hour (example)
HOURS_PER_MONTH = 730      # average hours in one month
GPU_TOKENS_PER_SEC = 1500  # tokens one busy GPU makes each second
OPS_PER_MONTH = 500        # $ of engineer time to keep it running

GPU_MONTH_COST = GPU_PRICE_PER_HOUR * HOURS_PER_MONTH
# Millions of tokens one GPU can make in a month if always busy.
GPU_MONTH_M = (GPU_TOKENS_PER_SEC * 3600
               * HOURS_PER_MONTH / 1_000_000)


def api_cost(million_tokens):
    # An API charges per token, so cost grows in a straight line.
    return million_tokens * API_PRICE_PER_M


def self_host_cost(million_tokens):
    # A GPU is paid for by the hour, busy or not.
    # So you need whole GPUs, even if they are only partly busy.
    gpus = max(1, math.ceil(million_tokens / GPU_MONTH_M))
    return gpus * GPU_MONTH_COST + OPS_PER_MONTH


def main():
    print("Example prices and speeds (not real ones):")
    print(f"  API: ${API_PRICE_PER_M:.2f} per 1M tokens")
    print(f"  GPU: ${GPU_PRICE_PER_HOUR:.2f} per hour, "
          f"{GPU_TOKENS_PER_SEC:,} tokens/s")
    print(f"  One GPU costs ${GPU_MONTH_COST:,.0f} a month")
    print(f"  and can make {GPU_MONTH_M:,.0f}M tokens a month")
    print("  if it is always busy.")
    print(f"  Ops cost: ${OPS_PER_MONTH} a month")
    print()
    print("  Volume (M/month) | API cost | Self-host | Cheaper")
    print("  " + "-" * 50)
    for volume in [100, 500, 1000, 2000, 4000, 8000]:
        api = api_cost(volume)
        own = self_host_cost(volume)
        cheaper = "self-host" if own < api else "API"
        print(f"  {volume:>16,} | ${api:>7,.0f} "
              f"| ${own:>8,.0f} | {cheaper}")
    print()
    # Try volumes in steps of 10M. Stop at the first self-host win.
    for volume in range(10, 20001, 10):
        if self_host_cost(volume) < api_cost(volume):
            print("Self-hosting wins from about "
                  f"{volume:,}M tokens a month.")
            api = api_cost(volume)
            own = self_host_cost(volume)
            print(f"  At that volume: API ${api:,.0f}, "
                  f"self-host ${own:,.0f}")
            break


if __name__ == "__main__":
    main()
