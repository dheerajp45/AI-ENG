"""Quantize a weight matrix to 8-bit and 4-bit, check error."""

import numpy as np


def quantize_per_row(weights: np.ndarray, bits: int):
    """Quantize 2D weights symmetrically, one scale per row."""
    # 8-bit signed ints: -127..127; 4-bit signed ints: -7..7.
    max_int = (2 ** (bits - 1)) - 1
    row_max = np.max(np.abs(weights), axis=1, keepdims=True)
    # Avoid dividing by zero if a row is all zeros.
    scales = np.where(row_max == 0, 1.0, row_max / max_int)
    q = np.clip(np.round(weights / scales), -max_int, max_int)
    return q.astype(np.int8), scales.astype(np.float16)


def dequantize_per_row(q: np.ndarray, scales: np.ndarray):
    """Turn integer weights back into float32 approximations."""
    return q.astype(np.float32) * scales.astype(np.float32)


def main():
    rng = np.random.default_rng(7)
    # A small 64x128 weight layer (8,192 weights) in 16-bit.
    raw = rng.normal(0.0, 0.4, size=(64, 128))
    weights = raw.astype(np.float16)
    fp16_bytes = weights.nbytes
    print(f"Matrix shape: {weights.shape} ({weights.size} weights)")
    print(f"16-bit (FP16) size: {fp16_bytes} bytes")
    print(f"Sample row 0[:4] FP16: {np.round(weights[0, :4], 3)}")

    for bits in (8, 4):
        q, scales = quantize_per_row(
            weights.astype(np.float32), bits
        )
        restored = dequantize_per_row(q, scales)
        # 4-bit packs two weights per byte; 8-bit uses one byte.
        weight_bytes = (weights.size * bits) // 8
        total_bytes = weight_bytes + scales.nbytes
        mae = float(np.mean(np.abs(weights - restored)))
        max_err = float(np.max(np.abs(weights - restored)))
        ratio = fp16_bytes / total_bytes
        print(f"\n--- {bits}-bit symmetric (per-row scale) ---")
        print(
            f"Size: {total_bytes} bytes "
            f"({round(ratio, 2)}x smaller than FP16)"
        )
        print(
            f"Sample row 0[:4]:      {np.round(restored[0, :4], 3)}"
        )
        print(
            f"Mean error: {round(mae, 4)}, "
            f"Max error: {round(max_err, 4)}"
        )


if __name__ == "__main__":
    main()
