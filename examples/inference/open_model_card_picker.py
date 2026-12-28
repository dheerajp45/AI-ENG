"""Parse a model card and pick the smallest passing model."""

# A model card on Hugging Face starts with YAML metadata between
# "---" lines, followed by Markdown sections for humans.
SAMPLE_CARD = """---
language:
  - en
license: apache-2.0
pipeline_tag: text-generation
---
# ExampleChat-3B-Instruct

- **Parameters**: 3.2B
- **Intended use**: Short customer support drafts in English.
- **Limitations**: Weak on multi-step maths and non-English text.
"""


def parse_model_card(card_text: str) -> dict[str, str]:
    """Extract key fields from a simple model card."""
    info: dict[str, str] = {}
    for raw_line in card_text.splitlines():
        line = raw_line.strip().lstrip("- ").replace("**", "")
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        clean_key = key.strip().lower()
        clean_val = value.strip()
        if clean_key in (
            "license",
            "pipeline_tag",
            "parameters",
            "intended use",
            "limitations",
        ):
            info[clean_key] = clean_val
    return info


# Example candidates for a support classifier (not real scores).
# Bar: commercial licence allowed, and eval score >= 0.85.
CANDIDATES = [
    {"name": "Tiny-1B", "params_b": 1.0, "score": 0.78, "ok": True},
    {"name": "Sml-3B", "params_b": 3.0, "score": 0.87, "ok": True},
    {"name": "Mid-8B", "params_b": 8.0, "score": 0.90, "ok": True},
    {"name": "Gate-9B", "params_b": 9, "score": 0.92, "ok": False},
    {"name": "Big-70B", "params_b": 70, "score": 0.94, "ok": True},
]


def pick_smallest(candidates: list[dict], min_score: float) -> dict:
    """Return smallest model meeting the licence and score."""
    passing = [
        c for c in candidates if c["ok"] and c["score"] >= min_score
    ]
    # Sort by parameter count so the smallest qualifying model wins.
    passing.sort(key=lambda c: c["params_b"])
    return passing[0]


if __name__ == "__main__":
    card = parse_model_card(SAMPLE_CARD)
    print("Parsed model card:")
    for k, v in card.items():
        print(f"  {k}: {v}")

    min_score = 0.85
    winner = pick_smallest(CANDIDATES, min_score=min_score)
    print(
        f"\nPicked model (min score {min_score:.2f}, "
        "commercial ok):"
    )
    print(f"  {winner['name']} ({winner['params_b']}B, "
          f"score {winner['score']})")
