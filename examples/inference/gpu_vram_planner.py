"""VRAM planner: how many GPUs does a model need?

All model shapes and prices here are EXAMPLES. The GPU memory
sizes come from NVIDIA's product pages. In this file, 1 GB is
1,000,000,000 bytes, the same way GPU makers count memory.
"""

import math

GB = 1_000_000_000       # bytes in one GB, as GPU makers count
CONTEXT_TOKENS = 4096    # example: each user chat holds 4,096
RESERVE_FRACTION = 0.10  # keep 10% of each GPU free as margin
OVERHEAD_GB = 2.0        # example runtime and working memory
KV_BYTES = 2             # the KV cache stores 16-bit numbers

# Example GPUs: memory in GB, from NVIDIA's official pages.
GPUS = {
    "RTX 4090": 24,
    "L40S": 48,
    "H100": 80,
}

# Example model shapes. Real numbers are on each model's card.
# params_b: billions of parameters.
# layers: how many stages the model passes each token through.
# kv_heads: key/value heads, the parts stored in the KV cache.
# head: head size, how many numbers describe one token per head.
MODELS = {
    "8B model": {
        "params_b": 8, "layers": 32, "kv_heads": 8, "head": 128,
    },
    "70B model": {
        "params_b": 70, "layers": 80, "kv_heads": 8, "head": 128,
    },
}

# How many bytes each weight takes at each precision.
PRECISIONS = {"16-bit": 2.0, "8-bit": 1.0, "4-bit": 0.5}


def weights_gb(params_b: float, bytes_per_weight: float) -> float:
    # 8 billion weights x 2 bytes each = 16 GB. The "billion"
    # and the "GB" cancel out, so no conversion is needed.
    return params_b * bytes_per_weight


def kv_per_token_bytes(model: dict) -> int:
    # Keys and values (the factor 2) are stored for every
    # layer, every KV head and every token.
    per_value = 2 * model["layers"] * model["kv_heads"]
    return per_value * model["head"] * KV_BYTES


def kv_cache_gb(model: dict, tokens: int) -> float:
    # Memory for all the tokens kept in the cache.
    return kv_per_token_bytes(model) * tokens / GB


def total_gb(model: dict, bytes_per_weight: float,
             users: int) -> float:
    # Weights + memory for every user's chat + overhead.
    weights = weights_gb(model["params_b"], bytes_per_weight)
    cache = kv_cache_gb(model, CONTEXT_TOKENS * users)
    return weights + cache + OVERHEAD_GB


def gpus_needed(total: float, gpu_gb: int) -> int:
    # Only part of each GPU can be used, so divide by the
    # usable share. We assume memory can be pooled across GPUs.
    # That is a simplification: real setups lose a little.
    usable = gpu_gb * (1 - RESERVE_FRACTION)
    return max(1, math.ceil(total / usable))


def main() -> None:
    print(f"Context per user: {CONTEXT_TOKENS:,} tokens")
    print(f"Usable share of each GPU: {1 - RESERVE_FRACTION:.0%}")
    for name, model in MODELS.items():
        per_user = kv_cache_gb(model, CONTEXT_TOKENS)
        print(f"{name}: KV cache per user = {per_user:.3f} GB")
    print()

    gpu_names = list(GPUS)
    header = (
        f"{'Model':<11}{'Weights':<9}{'Users':>6}"
        f"{'Total GB':>10}  "
        + "".join(f"{n:>10}" for n in gpu_names)
    )
    print("GPUs needed for each GPU type:")
    print(header)
    print("-" * len(header))
    for name, model in MODELS.items():
        for label, bytes_per_weight in PRECISIONS.items():
            for users in (1, 8, 32):
                total = total_gb(model, bytes_per_weight, users)
                counts = [
                    gpus_needed(total, GPUS[g]) for g in gpu_names
                ]
                print(
                    f"{name:<11}{label:<9}{users:>6}"
                    f"{total:>10.1f}  "
                    + "".join(f"{c:>10}" for c in counts)
                )


if __name__ == "__main__":
    main()
