// Streaming: show each piece of the answer as it arrives.
// The fake provider sends its answer in small pieces, in advance.
import OpenAI from "openai";
import { textReply } from "./fake_llm.mjs";

// Not a real key. Real keys come from environment variables.
const FAKE_KEY = "offline-demo-not-a-real-key";

// Builds a streamed answer as server-sent events: one event per
// piece, the same way fake_llm.py does it.
function streamText(pieces, inputTokens) {
  const lines = [];
  pieces.forEach((piece, n) => {
    const event = {
      type: "response.output_text.delta",
      item_id: "msg_demo",
      output_index: 0,
      content_index: 0,
      delta: piece,
      sequence_number: n,
    };
    lines.push("event: " + event.type);
    lines.push("data: " + JSON.stringify(event));
    lines.push("");
  });
  const text = pieces.join("");
  const response = textReply(text, inputTokens, pieces.length);
  const done = {
    type: "response.completed",
    sequence_number: pieces.length,
    response,
  };
  lines.push("event: response.completed");
  lines.push("data: " + JSON.stringify(done));
  lines.push("");
  return lines.join("\n") + "\n";
}

const pieces = ["Tokens ", "are ", "small ", "pieces ", "of text."];
const client = new OpenAI({
  apiKey: FAKE_KEY,
  // Fake only. Real code needs no baseURL or fetch lines.
  baseURL: "https://fake-provider.local/v1",
  maxRetries: 0,
  fetch: async () => new Response(streamText(pieces, 18), {
    headers: { "content-type": "text/event-stream" },
  }),
});

const stream = await client.responses.create({
  model: "gpt-6-luna",
  input: "What is a token?",
  stream: true, // ask for the answer piece by piece
});

let count = 0;
for await (const event of stream) {
  // Each new piece of text comes in this kind of event.
  if (event.type === "response.output_text.delta") {
    process.stdout.write(event.delta);
    count += 1;
  } else if (event.type === "response.completed") {
    // The last event says that the answer is finished.
    const usage = event.response.usage;
    console.log();
    console.log("Pieces received:", count);
    console.log("Input tokens:", usage.input_tokens);
    console.log("Output tokens:", usage.output_tokens);
  }
}
