"""Mini 'eval before you ship': FP32 vs 8-bit vs 4-bit."""

import numpy as np


def quantize_dequantize(w: np.ndarray, bits: int) -> np.ndarray:
    """Symmetric per-row quantize then dequantize to float32."""
    max_int = (2 ** (bits - 1)) - 1
    row_max = np.max(np.abs(w), axis=1, keepdims=True)
    scales = np.where(row_max == 0, 1.0, row_max / max_int)
    q = np.clip(np.round(w / scales), -max_int, max_int)
    return q * scales


def forward(x: np.ndarray, w1: np.ndarray, w2: np.ndarray):
    """Two-layer ReLU network returning raw output scores."""
    hidden = np.maximum(0.0, x @ w1)
    return hidden @ w2


TOLERANCE = 0.15


def main():
    rng = np.random.default_rng(12)
    w1 = rng.normal(0.0, 0.5, size=(8, 16)).astype(np.float32)
    w2 = rng.normal(0.0, 0.5, size=(16, 3)).astype(np.float32)
    x = rng.normal(0.0, 1.0, size=(100, 8)).astype(np.float32)

    base_out = forward(x, w1, w2)
    base_cls = np.argmax(base_out, axis=1)

    print("Eval on 100 fixed test items vs FP32 baseline:")
    col = f"Score within {TOLERANCE}"
    print(
        f"{'Precision':<10} | {'Routing match':>13} | "
        f"{col:>17}"
    )
    print("-" * 46)

    for label, bits in [("FP32", None), ("8-bit", 8), ("4-bit", 4)]:
        if bits is None:
            qw1, qw2 = w1, w2
        else:
            qw1 = quantize_dequantize(w1, bits)
            qw2 = quantize_dequantize(w2, bits)

        out = forward(x, qw1, qw2)
        cls_match = float(
            np.mean(np.argmax(out, axis=1) == base_cls)
        )
        # Check if max score error per item stays within TOLERANCE.
        max_diff = np.max(np.abs(out - base_out), axis=1)
        tight_match = float(np.mean(max_diff <= TOLERANCE))
        print(
            f"{label:<10} | "
            f"{round(cls_match * 100, 1):>12.1f}% | "
            f"{round(tight_match * 100, 1):>16.1f}%"
        )


if __name__ == "__main__":
    main()
