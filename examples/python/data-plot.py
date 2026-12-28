# Draw two simple charts and save them to one PNG file.
# The "Agg" setting draws into a file, not into a window.
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

# Load and clean the data, the same way as data-clean.py.
HERE = Path(__file__).parent
df = pd.read_csv(HERE / "data-calls.csv")
df = df.drop_duplicates()
df["input_tokens"] = pd.to_numeric(
    df["input_tokens"].str.replace(",", "", regex=False)
)
df = df.rename(columns={"latency_ms": "latency"})

# One figure with two charts side by side.
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

# Chart 1: histogram. Shows how the latencies are spread.
# dropna() removes the missing latency before drawing.
ax1.hist(df["latency"].dropna(), bins=6, color="#191917")
ax1.set_title("How long calls took")
ax1.set_xlabel("Latency (milliseconds)")
ax1.set_ylabel("Number of calls")

# Chart 2: bar chart of the average cost per model.
avg = df.groupby("model")["cost_usd"].mean()
ax2.bar(avg.index.tolist(), avg.values.tolist(),
        color="#191917")
ax2.set_title("Average cost per call")
ax2.set_ylabel("Dollars")

# Save the picture as a PNG file next to this script.
fig.tight_layout()
out = HERE / "data-latency-chart.png"
fig.savefig(out, dpi=100)
print("Saved chart to", out.name)
print("Latency values drawn:", df["latency"].count())
