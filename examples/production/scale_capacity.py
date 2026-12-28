# Capacity planning and a tiny load test, with example numbers.
# Part 1: how many replicas (copies of the service) do we need?
# Part 2: ramp up the load and find the bottleneck.
# All numbers are EXAMPLES. Measure your own before you buy.
import math

PEAK_RPS = 20.0      # requests per second at the busiest time
SERVICE_SEC = 0.5    # one replica needs 0.5 s for one request
SLO_P95_SEC = 3.0    # goal: 95% of requests finish in 3 s


def p95_seconds(replicas):
    # Simple queue model (M/M/1), one queue per replica.
    mu = 1 / SERVICE_SEC        # a replica does 2 requests a second
    lam = PEAK_RPS / replicas   # load each replica gets
    if lam >= mu:
        return math.inf        # the queue grows forever
    # Response times follow an exponential pattern in this model.
    return -math.log(1 - 0.95) / (mu - lam)


def mean_seconds(replicas):
    mu = 1 / SERVICE_SEC
    lam = PEAK_RPS / replicas
    return 1 / (mu - lam)


print("Part 1: replicas needed")
# Throughput alone: total work divided by work per replica.
print("throughput only:", math.ceil(PEAK_RPS * SERVICE_SEC),
      "replicas at 100% busy")
print("  replicas  busy   p95 (s)  meets SLO")
needed = None
for n in range(10, 22):
    busy = PEAK_RPS / n / (1 / SERVICE_SEC)
    p95 = p95_seconds(n)
    ok = p95 <= SLO_P95_SEC
    if ok and needed is None:
        needed = n
    print(f"  {n:>8}  {busy:>4.0%}  {p95:>7.2f}  {str(ok):>9}")
print("replicas needed for the SLO:", needed)

# Little's law: average number of requests in the system equals
# arrival rate times average time in the system.
n = needed
in_system = PEAK_RPS * mean_seconds(n)
print("average requests in flight:", round(in_system, 1))
print()

print("Part 2: load test, find the bottleneck")
# Max requests per second each stage can handle (example numbers).
STAGES = {
    "gateway": 50.0,
    "app servers": 30.0,
    "database": 60.0,
    "provider limit": 15.0,
}
BASE_SEC = 1.0  # latency when nothing is busy


def load_test(offered):
    # Every request passes through every stage, so the stage with
    # the highest busy share (lowest spare room) limits the system.
    busiest = max(STAGES, key=lambda s: offered / STAGES[s])
    busy = offered / STAGES[busiest]
    served = min(offered, STAGES[busiest])
    return busiest, busy, served


print("  offered  served  busiest stage    busy  est. latency (s)")
for offered in [5, 10, 15, 20, 25, 30]:
    busiest, busy, served = load_test(offered)
    if busy < 1:
        latency = f"{BASE_SEC / (1 - busy):.2f}"
    else:
        latency = "queue grows"
    print(f"  {offered:>7}  {served:>6.1f}  {busiest:<15}  "
          f"{busy:>4.0%}  {latency:>16}")

slowest = min(STAGES, key=STAGES.get)
print("bottleneck:", slowest, "at", STAGES[slowest], "requests/s")
