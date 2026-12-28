# Show how LoRA freezes a big weight matrix and trains two small
# matrices instead. It is a tiny NumPy model, not an LLM.
import numpy as np

SIZE = 64          # W turns 64 input numbers into 64 outputs.
RANK = 4           # LoRA learns an update of rank at most 4.
STEPS = 600
LEARNING_RATE = 0.5


def mse(pred, target):
    # Mean squared error: lower is better.
    return float(np.mean((pred - target) ** 2))


rng = np.random.default_rng(7)
inputs = rng.normal(size=(48, SIZE))
W = rng.normal(scale=0.2, size=(SIZE, SIZE))
W_before = W.copy()

# The change we want the model to learn: a hidden rank-4 update.
# It stays rank 4 when you change RANK above.
U = rng.normal(scale=0.25, size=(SIZE, 4))
V = rng.normal(scale=0.25, size=(4, SIZE))
target = inputs @ W.T + inputs @ (U @ V).T

# LoRA: A is (rank, SIZE), B is (SIZE, rank).
# B @ A has shape (SIZE, SIZE) but only rank numbers of freedom.
A = rng.normal(scale=0.05, size=(RANK, SIZE))
B = np.zeros((SIZE, RANK))

full_params = SIZE * SIZE
lora_params = A.size + B.size


def lora_output():
    # Base path uses frozen W; branch uses the small A, B update.
    base = inputs @ W.T
    delta = (inputs @ A.T) @ B.T
    return base + delta, delta


for step in range(STEPS + 1):
    output, delta = lora_output()
    if step in (0, STEPS):
        print(f"Step {step:>3}: loss={mse(output, target):.6f}")
    if step == STEPS:
        break
    # Gradients only for A and B. W never gets an update.
    d_out = 2 * (output - target) / output.size
    d_b = d_out.T @ (inputs @ A.T)
    d_a = (d_out @ B).T @ inputs
    B -= LEARNING_RATE * d_b
    A -= LEARNING_RATE * d_a

update = B @ A
rank_now = np.linalg.matrix_rank(update)
print(f"\nFull fine-tuning: {full_params} trainable weights")
print(f"LoRA rank {RANK}: {lora_params} trainable weights")
share = round(100 * lora_params / full_params, 1)
print(f"LoRA share of full: {share}%")
print(f"Frozen W changed: {not np.array_equal(W, W_before)}")
print(f"Update B @ A shape: {update.shape}")
print(f"Update rank: {rank_now} (asked for at most {RANK})")
