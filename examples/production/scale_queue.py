# A worker pool behind a bounded queue, absorbing a traffic spike.
# The queue holds at most `maxsize` waiting jobs. When it is full,
# we reject the new job (backpressure: the caller must back off).
# Time is simulated in ticks, so every run prints the same numbers.
import asyncio

TICKS = 60          # how long the test runs
SPIKE_END = 20      # traffic is high until this tick
SERVICE_TICKS = 4   # one job takes 4 ticks for one worker
WORKERS = 2         # two workers: about 0.5 jobs per tick


class VirtualClock:
    # Tasks ask to "sleep" for some ticks. The clock wakes them
    # when the test moves time forward. No real waiting happens.
    def __init__(self):
        self.now = 0
        self._waiting = []  # (wake_at_tick, future)

    async def sleep(self, ticks):
        future = asyncio.get_running_loop().create_future()
        self._waiting.append((self.now + ticks, future))
        await future

    def advance(self):
        self.now += 1
        still = []
        for wake_at, future in self._waiting:
            if wake_at <= self.now:
                future.set_result(None)
            else:
                still.append((wake_at, future))
        self._waiting = still


def arrivals(tick):
    # Spike: 3 new jobs per tick. After the spike, 0 new jobs.
    return 3 if tick < SPIKE_END else 0


async def worker(queue, clock, state):
    while True:
        arrived_at, job_id = await queue.get()
        state["in_service"] += 1
        wait = clock.now - arrived_at  # ticks spent in the queue
        await clock.sleep(SERVICE_TICKS)  # do the work
        state["in_service"] -= 1
        state["waits"].append(wait)
        queue.task_done()


async def run(maxsize):
    queue = asyncio.Queue(maxsize=maxsize)
    clock = VirtualClock()
    state = {"in_service": 0, "waits": []}
    rejected, next_id, max_depth = 0, 0, 0
    tasks = [asyncio.create_task(worker(queue, clock, state))
             for _ in range(WORKERS)]
    print(f"queue size {maxsize}:")
    print("  tick  depth  served  rejected")
    tick = 0
    # Keep going until the spike is over AND the queue is empty.
    while tick < TICKS or queue.qsize() or state["in_service"]:
        for _ in range(arrivals(tick)):
            try:
                queue.put_nowait((tick, next_id))
                next_id += 1
            except asyncio.QueueFull:
                rejected += 1  # the caller gets "try again later"
        max_depth = max(max_depth, queue.qsize())
        if tick % 10 == 0:
            print(f"  {tick:>4}  {queue.qsize():>5}  "
                  f"{len(state['waits']):>6}  {rejected:>8}")
        clock.advance()
        for _ in range(3):  # let the woken workers run
            await asyncio.sleep(0)
        tick += 1
    for task in tasks:
        task.cancel()
    waits = sorted(state["waits"])
    # Nearest-rank 95th percentile: the value 95% of jobs beat.
    p95 = waits[max(0, round(0.95 * len(waits)) - 1)]
    print(f"  offered {next_id + rejected}, accepted {next_id}, "
          f"rejected {rejected}")
    print(f"  max queue depth {max_depth}, "
          f"max wait {waits[-1]} ticks, p95 wait {p95} ticks")
    print()


async def main():
    await run(maxsize=10)   # small queue: rejects some jobs
    await run(maxsize=40)   # big queue: accepts all, but waits


if __name__ == "__main__":
    asyncio.run(main())
