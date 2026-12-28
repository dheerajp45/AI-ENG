"""Load a cached model with transformers and inspect its output."""


# The first run downloads the small model (needs the internet).
# After that it is read from your local cache.

import torch
from transformers import AutoModel, AutoTokenizer

MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"

# AutoTokenizer turns text into IDs; AutoModel loads weights.
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModel.from_pretrained(MODEL_ID)

text = "Open models run on your own hardware."
encoded = tokenizer(text, return_tensors="pt")
tokens = tokenizer.convert_ids_to_tokens(encoded["input_ids"][0])

print("Model:", MODEL_ID)
print("Tokens:", tokens)
print("Input ID shape:", tuple(encoded["input_ids"].shape))

# Run a forward pass without tracking gradients (inference only).
with torch.no_grad():
    output = model(**encoded)

# last_hidden_state shape: (batch_size, num_tokens, hidden_size).
hidden = output.last_hidden_state
print("Output shape:", tuple(hidden.shape))

# Average across the token dimension to get one embedding vector.
sentence_vec = hidden.mean(dim=1)
print("Sentence vector shape:", tuple(sentence_vec.shape))
first_four = [round(x, 3) for x in sentence_vec[0][:4].tolist()]
print("First 4 values:", first_four)
