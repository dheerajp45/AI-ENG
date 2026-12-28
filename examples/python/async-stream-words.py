# A fake AI client that streams its answer one word at a time.
# It shows an async context manager, an async generator,
# and cancelling a task that is still running.
import asyncio
import time


class FakeClient:
    # "async with" calls __aenter__ first and __aexit__ last.

    async def __aenter__(self):
        # Pretend to connect to the AI service.
        await asyncio.sleep(0.1)
        print("connected")
        return self

    async def __aexit__(self, exc_type, exc, tb):
        # Runs when the block ends, even if it stopped early.
        await asyncio.sleep(0.1)
        print("disconnected")

    async def stream(self, prompt):
        # An async generator: it gives back one word at a time.
        words = ["Async", "lets", "one", "program", "wait", "well"]
        for word in words:
            await asyncio.sleep(0.2)  # pretend the model is typing
            yield word + " "


async def show_stream():
    async with FakeClient() as client:
        print("streaming: ", end="")
        start = time.perf_counter()
        first = None
        # "async for" waits for each word as it arrives.
        async for piece in client.stream("hello"):
            if first is None:
                first = time.perf_counter() - start
            print(piece, end="", flush=True)
        print()
        wait = str(round(first, 1))
        print("first word after " + wait + " seconds")


async def read_all(client):
    # A task that reads the whole stream.
    async for piece in client.stream("hi"):
        print(piece, end="", flush=True)
    print()


async def cancel_early():
    async with FakeClient() as client:
        task = asyncio.create_task(read_all(client))
        # Let the task run for 0.5 seconds, then stop it.
        await asyncio.sleep(0.5)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            print("[stopped early]")


async def main():
    await show_stream()
    await cancel_early()


asyncio.run(main())
