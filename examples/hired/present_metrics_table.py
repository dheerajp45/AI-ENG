# present_metrics_table.py
# Turn a small metrics dict into an honest before/after
# markdown table, then list the method and trade-off.
# All numbers here are made up for teaching.

# Below this many runs, the table says "small sample".
SMALL_SAMPLE = 100

# Each metric records the start and end values, how we
# measured them, how many runs we used, and the trade-off.
METRICS = {
    "p95 latency (ms)": {
        "before": 920.0,
        "after": 505.0,
        "how": "load test, same 500 prompts",
        "n": 500,
        "trade_off": "cache uses extra memory",
    },
    "Cost (example $)": {
        "before": 0.0120,
        "after": 0.0047,
        "how": "token counts x example prices",
        "n": 500,
        "trade_off": "shorter prompt may drop detail",
    },
    "Score (0-1)": {
        "before": 0.82,
        "after": 0.79,
        "how": "hand-scored by me, 40 questions",
        "n": 40,
        "trade_off": "small quality drop",
    },
}


def change_percent(before, after):
    # How far did the number move, as a percent of the start?
    return (after - before) / before * 100


def sample_text(n):
    # Say "small sample" out loud when the count is low.
    text = f"{n} runs"
    if n < SMALL_SAMPLE:
        text += " (small sample)"
    return text


def build_table(metrics):
    # One column per metric; rows are the values to compare.
    names = list(metrics)
    rows = [
        ("Before", [f"{m['before']:g}" for m in metrics.values()]),
        ("After", [f"{m['after']:g}" for m in metrics.values()]),
        ("Change", [
            f"{change_percent(m['before'], m['after']):+.1f}%"
            for m in metrics.values()
        ]),
        ("Sample size", [
            sample_text(m["n"]) for m in metrics.values()
        ]),
    ]
    lines = ["| | " + " | ".join(names) + " |"]
    lines.append("|---|" + "---|" * len(names))
    for label, cells in rows:
        row = " | ".join([label] + cells)
        lines.append("| " + row + " |")
    return "\n".join(lines)


def build_notes(metrics):
    # Under the table, say how each number was measured and
    # what it cost. Readers need this to judge the result.
    lines = []
    for name, m in metrics.items():
        lines.append(f"{name}: {m['how']}.")
        lines.append(f"  Trade-off: {m['trade_off']}.")
    return "\n".join(lines)


print(build_table(METRICS))
print()
print(build_notes(METRICS))
