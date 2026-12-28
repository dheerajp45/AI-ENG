# Explore the call log to answer one question:
# which model costs more per call, and which one is slower?
import io
from pathlib import Path

import pandas as pd

# Load and clean the data, the same way as data-clean.py.
HERE = Path(__file__).parent
df = pd.read_csv(HERE / "data-calls.csv")
df = df.drop_duplicates()
df["input_tokens"] = pd.to_numeric(
    df["input_tokens"].str.replace(",", "", regex=False)
)
df = df.rename(columns={"latency_ms": "latency"})

# describe() gives count, mean, spread and quartiles.
print("Summary of the numbers (describe):")
cols = ["input_tokens", "output_tokens", "cost_usd"]
print(df[cols].describe().round(5))
print()

# value_counts() counts how often each value appears.
print("Calls per model (value_counts):")
print(df["model"].value_counts())
print()

# A boolean mask: True for rows that cost over 1 cent.
mask = df["cost_usd"] > 0.01
print("Expensive calls (over $0.01):")
print(df.loc[mask, ["call_id", "model", "cost_usd"]])
print()

# groupby() splits the rows by model, then summarises each group.
# Missing latency values are skipped by mean and median.
summary = df.groupby("model").agg(
    calls=("call_id", "count"),
    avg_cost=("cost_usd", "mean"),
    median_latency=("latency", "median"),
)
print("Summary per model (groupby):")
print(summary.round(5))
print()

# Answer the question with the summary numbers.
fast = summary.loc["fast-mini", "avg_cost"]
large = summary.loc["pro-large", "avg_cost"]
print("pro-large costs about",
      round(large / fast, 1), "times fast-mini per call")
print()

# Reading JSON: write the table as JSON text, read it back.
json_text = df.to_json(orient="records")
print("Start of the JSON text:")
print(json_text[:100])
back = pd.read_json(io.StringIO(json_text), orient="records")
print("Rows read back from JSON:", len(back))
