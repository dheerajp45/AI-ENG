from sentence_transformers import SentenceTransformer

# A small, free model that turns a text into 384 numbers.
model = SentenceTransformer("all-MiniLM-L6-v2")

question = "I lost my bike."
others = [
    "My bicycle is missing.",
    "Where can I buy a bike?",
    "The soup is hot.",
]

question_numbers = model.encode(question)
print("numbers per text:", len(question_numbers))

for text in others:
    text_numbers = model.encode(text)
    score = model.similarity(question_numbers, text_numbers)
    print(f"{score.item():.2f}  {text}")
