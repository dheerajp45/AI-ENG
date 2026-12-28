# Compare static batching vs continuous (in-flight) batching.
# All numbers are a small toy simulation with fixed output.


def simulate_static(lengths, max_batch):
    # Static batching: wait for the longest request in each
    # batch before starting any waiting request.
    queue = list(lengths)
    steps = 0
    used_slots = 0
    idle_slots = 0

    while queue:
        batch = queue[:max_batch]
        queue = queue[max_batch:]
        batch_steps = max(batch)
        steps += batch_steps
        for req_len in batch:
            used_slots += req_len
            idle_slots += batch_steps - req_len

    return steps, used_slots, idle_slots


def simulate_continuous(lengths, max_batch):
    # Continuous batching: each GPU step, finished requests
    # leave and waiting requests take their seat right away.
    queue = list(lengths)
    active = []
    steps = 0
    used_slots = 0
    idle_slots = 0

    while queue or active:
        while len(active) < max_batch and queue:
            active.append(queue.pop(0))
        steps += 1
        used_slots += len(active)
        idle_slots += max_batch - len(active)
        # Advance every active request by 1 decode token.
        active = [left - 1 for left in active if left - 1 > 0]

    return steps, used_slots, idle_slots


requests = [2, 7, 3, 6, 2, 4]
max_batch = 3

s_steps, s_used, s_idle = simulate_static(requests, max_batch)
c_steps, c_used, c_idle = simulate_continuous(requests, max_batch)

s_util = round(100 * s_used / (s_used + s_idle), 1)
c_util = round(100 * c_used / (c_used + c_idle), 1)

print("Request decode lengths:", requests)
print("Max batch size:", max_batch)
print()
print("Static batching:")
print("  GPU steps:", s_steps)
print("  Used slots:", s_used, "| Idle slots:", s_idle)
print("  Slot utilisation:", s_util, "%")
print()
print("Continuous batching:")
print("  GPU steps:", c_steps)
print("  Used slots:", c_used, "| Idle slots:", c_idle)
print("  Slot utilisation:", c_util, "%")
