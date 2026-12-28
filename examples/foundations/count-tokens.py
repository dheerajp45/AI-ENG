import tiktoken

# Load the token list that several OpenAI models use.
encoder = tiktoken.get_encoding("o200k_base")

sentences = [
    "The sun rises in the east.",
    "Unbelievable!",
    "strawberry",
    "सूरज पूर्व में उगता है।",
]

for sentence in sentences:
    numbers = encoder.encode(sentence)
    print(f"{len(numbers)} tokens: {sentence}")

# Look inside one word: each number stands for a piece of text.
for number in encoder.encode("Unbelievable!"):
    piece = encoder.decode([number])
    print(number, repr(piece))
