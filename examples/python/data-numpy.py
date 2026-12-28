# Use NumPy arrays: shapes, whole-array maths and a loop check.
# The numbers are the input and output tokens of a few calls.
import numpy as np

# An array is a grid of numbers that all have the same type.
# Here: the input tokens of five calls.
inputs = np.array([420, 310, 1050, 275, 980])
print("Array:", inputs)
print("Shape (length of each dimension):", inputs.shape)
print("Number of dimensions:", inputs.ndim)
print("Number of items:", inputs.size)
print()

# Output tokens for the same five calls.
outputs = np.array([130, 95, 70, 80, 350])

# Whole-array maths: every pair is added in one step.
totals = inputs + outputs
print("Total tokens per call:", totals)
print()

# The same sum written as a Python loop, one item at a time.
loop_totals = []
for i in range(len(inputs)):
    loop_totals.append(inputs[i] + outputs[i])
same = np.array_equal(np.array(loop_totals), totals)
print("Loop gives the same answer:", same)
print()

# Simple summaries of the whole array.
print("Total input tokens:", inputs.sum())
print("Average input tokens:", inputs.mean())
print("Biggest call:", inputs.max())
print()

# A 2-row, 3-column grid, and sums down each column.
table = np.arange(6).reshape(2, 3)
print(table)
print("Column sums:", table.sum(axis=0))
