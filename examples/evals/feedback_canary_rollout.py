# Canary rollout simulator: 5% -> 25% -> 100% with auto-rollback
# when error rate rises above a limit or quality drops below it.

MAX_ERROR_RATE = 0.02
MIN_QUALITY = 0.80
STAGES = [5, 25, 100]


def run_rollout(name, stage_metrics):
    print(f"=== Rollout: {name} ===")
    for pct, metrics in zip(STAGES, stage_metrics):
        err = metrics["error_rate"]
        qual = metrics["quality"]
        print(
            f"Stage {pct:>3}% traffic | "
            f"error_rate={err:.3f}, quality={qual:.2f}"
        )
        if err > MAX_ERROR_RATE or qual < MIN_QUALITY:
            print("  -> LIMIT CROSSED! Rolling back to 0% (v1).")
            return "rolled_back"
        print("  -> Healthy. Advancing to next stage.")
    print("  -> Rollout complete at 100%!")
    return "shipped"


# Run 1: healthy candidate passes all stages
healthy = [
    {"error_rate": 0.005, "quality": 0.88},
    {"error_rate": 0.008, "quality": 0.87},
    {"error_rate": 0.007, "quality": 0.89},
]

# Run 2: candidate looks fine at 5%, breaks under 25% traffic
buggy = [
    {"error_rate": 0.010, "quality": 0.85},
    {"error_rate": 0.045, "quality": 0.74},
    {"error_rate": 0.060, "quality": 0.70},
]

run_rollout("prompt_v2_concise", healthy)
print()
run_rollout("prompt_v3_aggressive", buggy)
