"""Weight memory table for 1B, 8B, and 70B models at 16/8/4 bits."""


def weight_gb(params_billions: float, bits: int) -> float:
    """Return weight-only size in GB (1 GB = 1 billion bytes)."""
    bytes_per_weight = bits / 8
    return round(params_billions * bytes_per_weight, 1)


def main():
    models = [("1B", 1.0), ("8B", 8.0), ("70B", 70.0)]
    bit_widths = [16, 8, 4]

    # Real serving also needs extra RAM/VRAM for the KV cache,
    # activations, and scales (often +15% to +30%).
    print("Model weight memory only (GB, 1 GB = 1B bytes):")
    print(
        f"{'Model':<7} | {'16-bit':>8} | "
        f"{'8-bit':>8} | {'4-bit':>8}"
    )
    print("-" * 40)
    for label, billions in models:
        vals = [
            f"{weight_gb(billions, b):>5.1f} GB" for b in bit_widths
        ]
        print(
            f"{label:<7} | {vals[0]:>8} | "
            f"{vals[1]:>8} | {vals[2]:>8}"
        )

    print("\nRule of thumb (weights + ~20% headroom for KV cache):")
    for label, billions in models:
        gb_4bit = round(weight_gb(billions, 4) * 1.2, 1)
        print(f"  {label} at 4-bit needs roughly {gb_4bit} GB")


if __name__ == "__main__":
    main()
