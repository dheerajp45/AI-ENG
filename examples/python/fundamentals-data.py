# Lesson: Python fundamentals, part 2 (data structures).

# A list keeps items in order. A list can change.
fruits = ["apple", "pear", "plum"]
fruits.append("kiwi")      # add one item at the end
print("list:", fruits)
print("first item:", fruits[0])   # counting starts at 0
print("how many:", len(fruits))

# A tuple is like a list that cannot change.
point = (4, 9)
print("tuple:", point, "x is", point[0])

# A set keeps only unique items. Its order is not kept.
colours = {"red", "blue", "red", "green"}
print("set:", len(colours), "unique colours")
print("has blue:", "blue" in colours)

# A dictionary stores pairs: a key and its value.
prices = {"coffee": 3.50, "tea": 2.25}
prices["juice"] = 4.00     # add a new pair
print("tea costs", prices["tea"])
print("keys:", list(prices.keys()))

# Loop over a dictionary to see each key and its value.
for drink, price in prices.items():
    print(drink, "->", price)

# A list comprehension builds a new list in one line.
squares = [n * n for n in range(5)]
print("squares:", squares)

# A condition inside a comprehension keeps only some items.
even_squares = [n * n for n in range(6) if n % 2 == 0]
print("even squares:", even_squares)

# A dict comprehension builds a dictionary the same way.
lengths = {word: len(word) for word in ["cat", "horse"]}
print("lengths:", lengths)
