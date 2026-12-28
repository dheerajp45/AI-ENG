"""Batching (latency vs throughput) and prefix caching simulator."""

# Example hardware & model numbers (illustrative, not a real GPU).
WEIGHTS_GB = 16.0
BANDWIDTH_GB_PER_S = 1000.0
KV_BYTES_PER_TOKEN = 131072      # 128 KiB per token (from example)
AVG_CONTEXT_TOKENS = 2048
COMPUTE_MS_PER_TOKEN = 0.25      # Extra compute cost per batch item


def simulate_decode_step(
    batch_size: int,
) -> tuple[float, float, float]:
    """Return (step_ms, per_user_tps, total_tps) for a batch."""
    # Weights are read from GPU memory once per step for all users.
    weight_read_ms = (WEIGHTS_GB / BANDWIDTH_GB_PER_S) * 1000.0

    # Each active request also reads its own KV cache from memory.
    kv_bytes = batch_size * AVG_CONTEXT_TOKENS * KV_BYTES_PER_TOKEN
    kv_gb = kv_bytes / 1e9
    kv_read_ms = (kv_gb / BANDWIDTH_GB_PER_S) * 1000.0

    # Small compute overhead grows with batch size.
    compute_ms = batch_size * COMPUTE_MS_PER_TOKEN

    step_ms = weight_read_ms + kv_read_ms + compute_ms
    per_user_tps = 1000.0 / step_ms
    total_tps = per_user_tps * batch_size
    return step_ms, per_user_tps, total_tps


def simulate_prefix_caching() -> None:
    """Compare prefill work with and without a shared prefix."""
    shared_prefix_tokens = 2000
    unique_question_tokens = 200
    num_requests = 5

    # Without prefix caching: each request prefills full prompt.
    no_cache_prefill = num_requests * (
        shared_prefix_tokens + unique_question_tokens
    )
    no_cache_kv_tokens = no_cache_prefill

    # With prefix caching: first request caches prefix; others skip.
    with_cache_prefill = (
        shared_prefix_tokens + unique_question_tokens
    ) + (num_requests - 1) * unique_question_tokens
    with_cache_kv_tokens = (
        shared_prefix_tokens + num_requests * unique_question_tokens
    )

    saved_pct = (1 - with_cache_prefill / no_cache_prefill) * 100
    print("\nPrefix caching (5 reqs, 2,000-token shared prefix):")
    print(f"  Prefill WITHOUT prefix cache: {no_cache_prefill:,}")
    print(
        f"  Prefill WITH prefix cache:    {with_cache_prefill:,}"
        f" ({saved_pct:.1f}% saved)"
    )
    print(f"  Prefix+question KV tokens in memory: "
          f"{no_cache_kv_tokens:,} -> {with_cache_kv_tokens:,}")


def main() -> None:
    print("Decode batching (example 16 GB model, 1,000 GB/s):")
    print(f"{'Batch':>5} | {'Step (ms)':>9} | {'User tok/s':>10} | "
          f"{'Total tok/s':>11}")
    print("-" * 44)
    for batch in [1, 4, 16, 64, 128, 256]:
        step_ms, user_tps, total_tps = simulate_decode_step(batch)
        print(f"{batch:>5} | {step_ms:>9.1f} | {user_tps:>10.1f} | "
              f"{total_tps:>11.1f}")

    simulate_prefix_caching()


if __name__ == "__main__":
    main()
