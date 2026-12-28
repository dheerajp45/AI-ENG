# A spam filter checked 510 emails.
# People had marked the right answer for each one first.
# Right: spam, and it said spam
true_positives = 80
# Wrong: not spam, but it said spam
false_positives = 20
# Wrong: spam, but it said not spam
false_negatives = 10
# Right: not spam, and it said not spam
true_negatives = 400

right = true_positives + true_negatives
wrong = false_positives + false_negatives
total = right + wrong
accuracy = right / total
precision = true_positives / (true_positives + false_positives)
recall = true_positives / (true_positives + false_negatives)
f1 = 2 * precision * recall / (precision + recall)

print(f"accuracy  {accuracy:.0%}")
print(f"precision {precision:.0%}")
print(f"recall    {recall:.0%}")
print(f"F1        {f1:.2f}")

# A lazy filter that says "not spam" to every single email.
# It is right for every email that is really not spam: 20 + 400.
lazy_accuracy = (false_positives + true_negatives) / total
print(f"lazy filter accuracy {lazy_accuracy:.0%}")
print("lazy filter recall 0%")
