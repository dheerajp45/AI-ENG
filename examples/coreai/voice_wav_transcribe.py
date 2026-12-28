# Build a real WAV audio clip in memory, inspect it, and run
# a whole-word guardrail check + LLM call using fake_llm.py.
import io
import math
import re
import struct
import wave
from fake_llm import FakeServer, openai_client, text_reply


def make_wav_clip(duration_sec=0.5, sample_rate=16000):
    # Create a 16-bit mono WAV clip of a 440 Hz tone in memory.
    buf = io.BytesIO()
    num_frames = int(duration_sec * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)       # Mono audio
        wf.setsampwidth(2)       # 2 bytes (16-bit) per sample
        wf.setframerate(sample_rate)
        for i in range(num_frames):
            angle = 2.0 * math.pi * 440.0 * i / sample_rate
            sample = int(16000 * math.sin(angle))
            wf.writeframesraw(struct.pack("<h", sample))
    return buf.getvalue()


def handle_turn(transcript, client):
    # Match whole words so "pin" does not match "shipping".
    pattern = r"\b(password|pin)\b"
    if re.search(pattern, transcript.lower()):
        print("Guardrail blocked transcript before LLM call.")
        return None
    reply = client.responses.create(
        model="gpt-6-luna",
        input=transcript,
    )
    return reply.output_text


wav_bytes = make_wav_clip()
with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
    channels = wf.getnchannels()
    rate = wf.getframerate()
    frames = wf.getnframes()
    duration = round(frames / rate, 2)

print("Built WAV clip in memory:")
print(f"  Channels:    {channels} (mono)")
print(f"  Sample rate: {rate} Hz")
print(f"  Duration:    {duration} s")
print(f"  Size:        {len(wav_bytes)} bytes")
print()

server = FakeServer([
    text_reply("I can help send $50 to Maya. Should I proceed?")
])
client = openai_client(server)   # real code: client = OpenAI()

# 1. Clean transcript: passes guardrail and calls the LLM.
clean_text = "Please transfer 50 dollars to Maya."
print(f"STT transcript: {clean_text!r}")
answer = handle_turn(clean_text, client)
print(f"Agent text:     {answer}")
print("Characters in request text:", len(str(server.requests[0])))
print()

# 2. Sensitive transcript: stopped before any LLM call.
secret_text = "My pin is 1234."
print(f"STT transcript: {secret_text!r}")
handle_turn(secret_text, client)
print("Total LLM calls made:", len(server.requests))
