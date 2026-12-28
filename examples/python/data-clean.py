# Load the call log, find the messy rows, and clean them.
import io
from pathlib import Path

import pandas as pd

# The CSV file sits in the same folder as this script.
HERE = Path(__file__).parent
df = pd.read_csv(HERE / "data-calls.csv")

print("Raw data:")
print(df)
print()
print("Column types as loaded:")
print(df.dtypes)
print()

# Step 1: count the missing values (empty cells).
print("Missing values per column:")
print(df.isna().sum())
print()

# Step 2: find the duplicate rows, then remove them.
print("Duplicate rows found:", df.duplicated().sum())
df = df.drop_duplicates()
print()

# Step 3: fix the type of input_tokens.
# "1,050" has a comma, so pandas read the column as text.
# Remove the commas, then turn the text into numbers.
df["input_tokens"] = (
    df["input_tokens"].str.replace(",", "", regex=False)
)
df["input_tokens"] = pd.to_numeric(df["input_tokens"])

# Step 4: rename a column to a shorter name.
df = df.rename(columns={"latency_ms": "latency"})

print("Cleaned data:")
print(df)
print()
print("Column types after cleaning:")
print(df.dtypes)
print()

# Step 5: write the cleaned table back out as CSV text.
# index=False stops pandas adding a row-number column.
out = io.StringIO()
df.to_csv(out, index=False, lineterminator="\n")
print("Cleaned CSV text:")
print(out.getvalue())
