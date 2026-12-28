# Compare voice pipeline latency using example numbers (in ms).
# Real latencies vary by model, network, and audio length.

# Example numbers for each stage (milliseconds).
VAD_MS = 250       # Wait for user silence to detect end of turn
STT_FULL_MS = 450  # Transcribe full clip after user stops
STT_STREAM_MS = 120  # Finalize last words when streaming STT
LLM_FULL_MS = 900  # Generate the complete text reply
LLM_TTFT_MS = 280  # Time to first token when streaming LLM
TTS_FULL_MS = 600  # Synthesize the full audio reply
TTS_CHUNK_MS = 180  # Synthesize the first audio chunk

# Single realtime speech-to-speech model (example numbers).
S2S_VAD_MS = 220
S2S_MODEL_MS = 190

# 1. Chained pipeline WITHOUT streaming: wait for each step.
chained_wait = (
    VAD_MS + STT_FULL_MS + LLM_FULL_MS + TTS_FULL_MS
)

# 2. Chained pipeline WITH streaming: overlap the stages.
#    TTS starts as soon as the LLM emits its first few words.
chained_stream = (
    VAD_MS + STT_STREAM_MS + LLM_TTFT_MS + TTS_CHUNK_MS
)

# 3. Single speech-to-speech model: no text step in between.
speech_to_speech = S2S_VAD_MS + S2S_MODEL_MS

HUMAN_TARGET_MS = 200   # Average human-to-human gap (about 200 ms)
AWKWARD_MS = 500        # Gaps longer than this feel sluggish

print("Example voice latency budgets (time to first audio):")
print("-" * 52)
print(f"Chained (non-streaming):   {chained_wait:>4} ms")
print(f"Chained (streaming):       {chained_stream:>4} ms")
print(f"Speech-to-speech model:    {speech_to_speech:>4} ms")
print("-" * 52)
print(f"Human conversation gap:   ~{HUMAN_TARGET_MS:>4} ms")
print(f"Noticeably slow above:     {AWKWARD_MS:>4} ms")
print()

saved = chained_wait - chained_stream
print(f"Streaming cuts chained wait by {saved} ms.")
