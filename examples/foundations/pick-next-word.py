import math
import random

# Made-up scores for the next word after "The sky is".
scores = {"blue": 5.0, "clear": 4.0, "falling": 2.5, "green": 1.0}


def chances(temperature):
    """Turn the scores into chances that add up to 100%."""
    result = {}
    for word in scores:
        result[word] = math.exp(scores[word] / temperature)
    total = sum(result.values())
    for word in result:
        result[word] = result[word] / total
    return result


for temperature in [0.2, 1.0, 2.0]:
    now = chances(temperature)
    row = [f"{word} {now[word]:.0%}" for word in now]
    print(f"temperature {temperature}:", ", ".join(row))

# Pick ten times. The likeliest word wins often, but not always.
now = chances(1.0)
picks = random.choices(list(now), weights=now.values(), k=10)
print("ten picks:", *picks)
