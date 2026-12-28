# Simulate voice turn-taking and barge-in (user interruption).
# Uses fake_llm.py so it runs offline with no API key.
import asyncio
from fake_llm import FakeServer, openai_client, stream_events

# Each frame is 100 ms of audio with an energy level (0.0 to 1.0).
SPEECH_THRESHOLD = 0.2
SILENCE_LIMIT = 3  # 3 * 100 ms = 300 ms silence timeout


async def speak_reply(chunks):
    # Speak each streamed text chunk (~150 ms per chunk).
    # If the user talks, this task gets cancelled (barge-in).
    try:
        for chunk in chunks:
            print(f"  [Agent speaking] {chunk.strip()}")
            await asyncio.sleep(0.15)
        print("  [Agent finished speaking]")
    except asyncio.CancelledError:
        print("  [Barge-in!] Agent stopped mid-sentence.")
        raise


async def run_voice_loop():
    # Set up the fake OpenAI client (real code: client = OpenAI()).
    server = FakeServer([
        stream_events([
            "Sure, I can help ",
            "you check your ",
            "account balance ",
            "right away.",
        ])
    ])
    client = openai_client(server)

    # Simulated incoming mic frames: (label, energy)
    # User speaks, pauses (300 ms), then interrupts agent.
    mic_frames = [
        ("speech", 0.55),
        ("speech", 0.62),
        ("silence", 0.03),
        ("silence", 0.02),
        ("silence", 0.01),  # 3rd silent frame -> end of turn
    ]

    silent_count = 0
    user_spoke = False

    print("1. Listening for user speech...")
    for label, energy in mic_frames:
        await asyncio.sleep(0.1)
        if energy > SPEECH_THRESHOLD:
            user_spoke = True
            silent_count = 0
            print(f"  [Mic] energy={energy:.2f} -> voice active")
        else:
            silent_count += 1
            msg = f"energy={energy:.2f} -> silence ({silent_count})"
            print(f"  [Mic] {msg}")
            if user_spoke and silent_count >= SILENCE_LIMIT:
                ms = silent_count * 100
                print(f"2. End of turn detected ({ms} ms silence).")
                break

    # Transcribed user text (from STT in a real app).
    transcript = "What is my account balance?"
    print(f"3. Transcript sent to LLM: {transcript!r}")

    # Stream the LLM reply via the Responses API.
    stream = client.responses.create(
        model="gpt-6-luna",
        input=transcript,
        stream=True,
    )
    chunks = [
        ev.delta for ev in stream
        if ev.type == "response.output_text.delta"
    ]

    # Start speaking the reply in the background.
    speak_task = asyncio.create_task(speak_reply(chunks))
    await asyncio.sleep(0.22)  # Let agent speak 2 chunks

    # User starts talking again -> barge-in!
    energy = 0.68
    print(f"4. [Mic] energy={energy:.2f} -> user talking!")
    if energy > SPEECH_THRESHOLD and not speak_task.done():
        speak_task.cancel()
        try:
            await speak_task
        except asyncio.CancelledError:
            pass

    print("5. Ready to listen to the user's new turn.")


asyncio.run(run_voice_loop())
