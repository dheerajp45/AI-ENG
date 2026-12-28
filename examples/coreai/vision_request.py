# Send one picture and one question to a vision model.
# A vision model can read images as well as text.
import base64
import struct
import zlib

from fake_llm import FakeServer, openai_client, text_reply


def make_png(width, height):
    # Build a tiny PNG picture in memory, with no image library.
    # Left half of the picture is red, right half is blue.
    rows = b""
    for y in range(height):
        rows += b"\x00"  # filter byte, needed at each row start
        for x in range(width):
            if x < width // 2:
                rows += bytes([255, 0, 0])  # red pixel
            else:
                rows += bytes([0, 0, 255])  # blue pixel

    def chunk(kind, data):
        # A PNG file is a list of chunks, each with a checksum.
        body = kind + data
        crc = zlib.crc32(body) & 0xFFFFFFFF
        length = struct.pack(">I", len(data))
        return length + body + struct.pack(">I", crc)

    # Width, height, 8 bits per colour, RGB colour type, defaults.
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


picture = make_png(8, 8)

# Bytes cannot sit inside JSON, so we write them as base64 text.
# base64 uses only letters, digits and a few signs.
encoded = base64.b64encode(picture).decode("ascii")
data_url = "data:image/png;base64," + encoded

# The fake provider answers in advance. Real code uses
# client = OpenAI() with OPENAI_API_KEY set, and has no FakeServer,
# no fake_llm import and no server.requests lines.
server = FakeServer([
    text_reply("The left side is red and the right side is blue."),
])
client = openai_client(server)  # real code: client = OpenAI()

reply = client.responses.create(
    model="gpt-6-luna",
    input=[{
        "role": "user",
        "content": [
            # One text part for the question...
            {"type": "input_text",
             "text": "What colours do you see?"},
            # ...and one image part. "detail" asks for high detail.
            {"type": "input_image",
             "image_url": data_url,
             "detail": "high"},
        ],
    }],
)
print("Answer:", reply.output_text)

# Now look at what the SDK really sent over the wire.
sent = server.requests[0]
print("Model:", sent["model"])
for part in sent["input"][0]["content"]:
    if part["type"] == "input_image":
        print("Image part type:", part["type"])
        print("Detail:", part["detail"])
        print("URL starts with:", part["image_url"][:22])
        b64 = part["image_url"].split(",", 1)[1]
        print("Base64 characters:", len(b64))
        # Decoding the text gives back the exact same PNG bytes.
        print("Same bytes after decoding:",
              base64.b64decode(b64) == picture)
    else:
        print("Text part:", part["text"])
