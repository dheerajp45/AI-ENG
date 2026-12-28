"""KV-cache memory calculator for an example model and GPU."""

# Example model config (illustrative values, not a specific model).
LAYERS = 32
KV_HEADS = 8         # Many modern models share fewer KV heads.
HEAD_SIZE = 128
PRECISION_BYTES = 2  # 2 bytes per number for 16-bit (FP16 / BF16).

# Example GPU budget (illustrative 48 GiB GPU).
GPU_VRAM_GIB = 48.0
MODEL_WEIGHTS_GIB = 16.0
OVERHEAD_GIB = 2.0   # Activations and runtime overhead.
FREE_FOR_KV_GIB = GPU_VRAM_GIB - MODEL_WEIGHTS_GIB - OVERHEAD_GIB

GIB = 1024 ** 3
MIB = 1024 ** 2


def kv_bytes_per_token(
    layers: int,
    kv_heads: int,
    head_size: int,
    precision_bytes: int,
) -> int:
    """NVIDIA formula: layers * heads * head_size * 2 * bytes."""
    return layers * kv_heads * head_size * 2 * precision_bytes


def main() -> None:
    per_tok = kv_bytes_per_token(
        LAYERS, KV_HEADS, HEAD_SIZE, PRECISION_BYTES
    )
    print("Example model config:")
    print(f"  {LAYERS} layers, {KV_HEADS} KV heads, "
          f"{HEAD_SIZE} head size, {PRECISION_BYTES} bytes "
          f"({PRECISION_BYTES * 8}-bit)")
    print(f"KV cache per token: {per_tok:,} bytes "
          f"({per_tok / 1024:.1f} KiB)")
    print(
        f"GPU VRAM budget for KV cache: {FREE_FOR_KV_GIB:.1f} GiB\n"
    )

    print("Context length vs KV memory & max concurrent requests:")
    hdr = (
        f"{'Tokens':>8} | {'KV per req':>11} | {'Max requests':>12}"
    )
    print(hdr)
    print("-" * 38)
    for tokens in [1024, 4096, 16384, 32768, 65536, 131072]:
        req_bytes = per_tok * tokens
        req_gib = req_bytes / GIB
        max_reqs = int((FREE_FOR_KV_GIB * GIB) // req_bytes)
        if req_gib < 1.0:
            size_str = f"{req_bytes / MIB:6.1f} MiB"
        else:
            size_str = f"{req_gib:6.2f} GiB"
        print(f"{tokens:>8,} | {size_str:>11} | {max_reqs:>12}")


if __name__ == "__main__":
    main()
