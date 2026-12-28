# Two-proportion z-test and sample-size estimate using math.
# Shows why small samples fool you and big samples reveal truth.
import math


def normal_cdf(z):
    # Standard normal cumulative distribution using math.erf
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def ab_z_test(n_a, wins_a, n_b, wins_b):
    # Compare two success rates (control A vs variant B)
    p_a = wins_a / n_a
    p_b = wins_b / n_b
    p_pool = (wins_a + wins_b) / (n_a + n_b)
    se = math.sqrt(
        p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b)
    )
    z = (p_b - p_a) / se
    # Two-sided p-value: chance of seeing this gap by luck alone
    p_val = 2.0 * (1.0 - normal_cdf(abs(z)))
    return (
        round(p_a, 3), round(p_b, 3), round(z, 3), round(p_val, 4)
    )


def estimate_sample_size(p_base, mde):
    # Rough per-group size for 95% confidence and 80% power
    # z_alpha = 1.96 (alpha=0.05), z_beta = 0.84 (power=0.80)
    z_alpha = 1.96
    z_beta = 0.84
    p_new = p_base + mde
    p_avg = (p_base + p_new) / 2.0
    num = (
        z_alpha * math.sqrt(2.0 * p_avg * (1.0 - p_avg))
        + z_beta * math.sqrt(
            p_base * (1.0 - p_base) + p_new * (1.0 - p_new)
        )
    ) ** 2
    return math.ceil(num / (mde ** 2))


# 1. Tiny sample: 15-point jump looks big, but is just noise
pa1, pb1, z1, pv1 = ab_z_test(20, 10, 20, 13)
print("Tiny sample (20 per group):")
print(f"  A={pa1}, B={pb1}, z={z1}, p={pv1}, win={pv1 < 0.05}")

# 2. Bigger sample: 6-point jump is smaller, but passes the test
pa2, pb2, z2, pv2 = ab_z_test(1000, 500, 1000, 560)
print("Bigger sample (1000 per group):")
print(f"  A={pa2}, B={pb2}, z={z2}, p={pv2}, win={pv2 < 0.05}")

# 3. How many users do we need for a 5-point lift from 50%?
lift = 0.05
needed = estimate_sample_size(0.50, lift)
pct = int(round(lift * 100))
print(f"Needed per group for +{pct}% lift from 0.50: {needed}")
