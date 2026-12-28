# Two traps in async code: a blocking call that freezes
# everything, and a timeout that cancels a slow call.
import asyncio
import time


async def ticker(times):
    # Record the time 10 times, 0.1 seconds apart.
    # If the event loop is frozen, the gaps get longer.
    for _ in range(10):
        times.append(time.perf_counter())
        await asyncio.sleep(0.1)


def longest_gap(times):
    # The longest pause between two recorded times.
    gaps = [b - a for a, b in zip(times, times[1:])]
    return max(gaps)


async def blocking_version():
    # time.sleep does NOT hand control back to the event loop.
    # Every other task must wait until it ends.
    time.sleep(0.5)


async def offloaded_version():
    # Run the blocking work in a worker thread instead.
    # The event loop stays free while the thread works.
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, time.sleep, 0.5)


async def check(label, job):
    # Run the ticker and the job at the same time.
    times = []
    await asyncio.gather(ticker(times), job())
    gap = round(longest_gap(times), 1)
    print(label + ": longest pause " + str(gap) + " seconds")


async def slow_model_call():
    # A model call that takes 2 seconds.
    await asyncio.sleep(2.0)
    return "finished"


async def try_with_timeout():
    # wait_for cancels the call if it takes longer than 0.5 s.
    try:
        result = await asyncio.wait_for(slow_model_call(), 0.5)
        print("Got: " + result)
    except asyncio.TimeoutError:
        print("Gave up after 0.5 seconds")


async def main():
    await check("Blocking call", blocking_version)
    await check("Run in a thread", offloaded_version)
    await try_with_timeout()


asyncio.run(main())
