"""Toy numpy decoder showing prefill, decode, and KV caching."""

import numpy as np


def softmax(scores: np.ndarray) -> np.ndarray:
    """Turn raw attention scores into probabilities."""
    shifted = scores - np.max(scores, axis=-1, keepdims=True)
    exp_scores = np.exp(shifted)
    return exp_scores / np.sum(exp_scores, axis=-1, keepdims=True)


def step_without_cache(
    tokens: np.ndarray,
    w_q: np.ndarray,
    w_k: np.ndarray,
    w_v: np.ndarray,
) -> tuple[np.ndarray, int]:
    """Recompute Q, K, V for every token seen so far."""
    q_all = tokens @ w_q
    k_all = tokens @ w_k
    v_all = tokens @ w_v
    d_model = tokens.shape[1]

    # Only the last token needs a new output vector here.
    q_last = q_all[-1:]
    scores = (q_last @ k_all.T) / np.sqrt(d_model)
    weights = softmax(scores)
    out_last = weights @ v_all
    kv_projected = tokens.shape[0]
    return out_last[0], kv_projected


def prefill_with_cache(
    prompt: np.ndarray,
    w_q: np.ndarray,
    w_k: np.ndarray,
    w_v: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Process all prompt tokens at once and save K, V."""
    q_all = prompt @ w_q
    k_cache = prompt @ w_k
    v_cache = prompt @ w_v
    d_model = prompt.shape[1]

    # Causal mask: token i can only see tokens 0..i.
    n = prompt.shape[0]
    scores = (q_all @ k_cache.T) / np.sqrt(d_model)
    mask = np.triu(np.ones((n, n), dtype=bool), k=1)
    scores = np.where(mask, -1e9, scores)
    out_all = softmax(scores) @ v_cache
    return out_all[-1], k_cache, v_cache, n


def decode_with_cache(
    new_token: np.ndarray,
    k_cache: np.ndarray,
    v_cache: np.ndarray,
    w_q: np.ndarray,
    w_k: np.ndarray,
    w_v: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Project only 1 new token and reuse cached K, V."""
    q_new = new_token @ w_q
    k_new = new_token @ w_k
    v_new = new_token @ w_v
    d_model = new_token.shape[1]

    k_cache = np.vstack([k_cache, k_new])
    v_cache = np.vstack([v_cache, v_new])

    scores = (q_new @ k_cache.T) / np.sqrt(d_model)
    out_new = softmax(scores) @ v_cache
    return out_new[0], k_cache, v_cache, 1


def main() -> None:
    rng = np.random.default_rng(42)
    d_model = 4
    prompt_len = 6
    gen_steps = 6

    # Toy embeddings and weight matrices (fixed random values).
    all_tokens = rng.normal(size=(prompt_len + gen_steps, d_model))
    w_q = rng.normal(scale=0.5, size=(d_model, d_model))
    w_k = rng.normal(scale=0.5, size=(d_model, d_model))
    w_v = rng.normal(scale=0.5, size=(d_model, d_model))

    # --- Run 1: Without KV cache ---
    no_cache_outs = []
    no_cache_work = 0
    for end in range(prompt_len, prompt_len + gen_steps + 1):
        out, proj = step_without_cache(
            all_tokens[:end], w_q, w_k, w_v
        )
        no_cache_outs.append(out)
        no_cache_work += proj

    # --- Run 2: With KV cache (prefill once, then decode) ---
    out0, k_cache, v_cache, prefill_work = prefill_with_cache(
        all_tokens[:prompt_len], w_q, w_k, w_v
    )
    cache_outs = [out0]
    cache_work = prefill_work

    for i in range(prompt_len, prompt_len + gen_steps):
        out, k_cache, v_cache, proj = decode_with_cache(
            all_tokens[i : i + 1], k_cache, v_cache, w_q, w_k, w_v
        )
        cache_outs.append(out)
        cache_work += proj

    same = all(
        np.allclose(a, b) for a, b in zip(no_cache_outs, cache_outs)
    )
    print(
        f"Prompt tokens: {prompt_len}, Generated: {gen_steps}"
    )
    print(f"Outputs match (up to rounding): {same}")
    print(f"K/V projections WITHOUT cache: {no_cache_work}")
    print(f"K/V projections WITH cache:    {cache_work}")
    print(f"Cached K shape at end: {k_cache.shape}")

    # Scaling example: 500 prompt tokens + 200 generated tokens.
    p, g = 500, 200
    work_no_cache = sum(range(p, p + g + 1))
    work_with_cache = p + g
    ratio = round(work_no_cache / work_with_cache, 1)
    print(f"\nAt {p} prompt + {g} generated tokens:")
    print(f"  Without cache: {work_no_cache:,} token projections")
    print(f"  With cache:    {work_with_cache:,} token projections")
    print(f"  Reduction:     {ratio}x fewer projections")


if __name__ == "__main__":
    main()
