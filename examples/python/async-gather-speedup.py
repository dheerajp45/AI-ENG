# Fake slow AI model calls with asyncio.sleep.
# Each call waits 1 second, like a real network call would.
import asyncio
import time


async def ask_model(question):
    # Pretend to wait for the AI service to answer.
    await asyncio.sleep(1.0)
    return "answer to " + question


async def run_one_by_one(questions):
    # Wait for each call to finish before starting the next.
    answers = []
    for q in questions:
        answers.append(await ask_model(q))
    return answers


async def run_together(questions):
    # Start all the calls at once, then wait for all of them.
    tasks = [ask_model(q) for q in questions]
    return await asyncio.gather(*tasks)


async def main():
    questions = ["Q1", "Q2", "Q3"]

    # perf_counter() is a clock that measures small time gaps.
    start = time.perf_counter()
    await run_one_by_one(questions)
    slow = time.perf_counter() - start

    start = time.perf_counter()
    answers = await run_together(questions)
    fast = time.perf_counter() - start

    print("One by one: " + str(round(slow, 1)) + " seconds")
    print("With gather: " + str(round(fast, 1)) + " seconds")
    print("Answers: " + ", ".join(answers))


# asyncio.run starts the event loop and runs main() in it.
asyncio.run(main())
