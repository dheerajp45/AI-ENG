# Toy speculative decoding simulation:
# A small draft model proposes K tokens; the large target
# model checks all K at once and accepts or corrects.

TARGET_TOKENS = [
    "The", "fast", "train", "arrived", "at",
    "the", "central", "station", "on", "time",
    "today", ".",
]

# What the small draft model guesses at each position.
# Sometimes it matches the target; sometimes it misses.
DRAFT_GUESSES = [
    "The", "fast", "bus", "arrived", "at",
    "the", "central", "station", "early", "time",
    "today", ".",
]

DRAFT_K = 4


def run_speculative(target, draft, k):
    pos = 0
    target_steps = 0
    accepted_total = 0

    while pos < len(target):
        # 1. Draft model proposes up to k tokens.
        proposed = draft[pos : pos + k]
        # 2. Target model checks all proposed tokens in 1 step.
        target_steps += 1
        accepted = []
        rejected_at = None

        for i, tok in enumerate(proposed):
            if tok == target[pos + i]:
                accepted.append(tok)
            else:
                # Replace wrong draft token with target's token.
                accepted.append(target[pos + i])
                rejected_at = tok
                break

        # If all k matched and more remain, target gives 1 bonus.
        all_ok = rejected_at is None
        if all_ok and pos + len(proposed) < len(target):
            bonus = target[pos + len(proposed)]
            accepted.append(bonus)

        print(
            f"Step {target_steps}: draft={proposed} -> "
            f"accepted={accepted}"
        )
        accepted_total += len(accepted)
        pos += len(accepted)

    return target_steps, accepted_total


steps, total = run_speculative(
    TARGET_TOKENS, DRAFT_GUESSES, DRAFT_K
)
speedup = round(total / steps, 2)

print()
print("Total tokens generated:", total)
print("Standard decode target steps:", total)
print("Speculative decode target steps:", steps)
print("Tokens per target step:", speedup)
