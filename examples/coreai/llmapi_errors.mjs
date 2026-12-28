// Errors, retries and timeouts when calling a model.
import OpenAI from "openai";

import {
  FakeServer, errorReply, openaiClient, textReply,
} from "./fake_llm.mjs";

// Case 1: a 400 error means the request itself is wrong.
// The SDK does not retry it, because the same request would fail.
let server = new FakeServer([errorReply(400, "input is missing")]);
let client = openaiClient(server, 2);
try {
  await client.responses.create({
    model: "gpt-6-luna",
    input: "",
  });
} catch (err) {
  if (err instanceof OpenAI.BadRequestError) {
    console.log("Case 1 status:", err.status);
    console.log("Case 1 message:", err.error.message);
    console.log("Case 1 calls made:", server.requests.length);
  }
}

// Case 2: a 429 means "too many requests, slow down".
// With retries on, the SDK waits and tries again, and succeeds.
server = new FakeServer([
  errorReply(429, "slow down"),
  textReply("Done after one retry."),
]);
client = openaiClient(server, 2);
const reply = await client.responses.create({
  model: "gpt-6-luna",
  input: "Hi",
});
console.log("Case 2 answer:", reply.output_text);
console.log("Case 2 calls made:", server.requests.length);

// Case 3: the same 429 with retries turned off. Now we decide.
server = new FakeServer([errorReply(429, "slow down")]);
client = openaiClient(server, 0);
try {
  await client.responses.create({
    model: "gpt-6-luna",
    input: "Hi",
  });
} catch (err) {
  if (err instanceof OpenAI.RateLimitError) {
    console.log("Case 3 status:", err.status);
    console.log("Case 3 calls made:", server.requests.length);
  }
}

// Case 4: a timeout is how long we wait for one try.
// Real code: new OpenAI({ timeout: 20000, maxRetries: 2 })
server = new FakeServer([textReply("Hi back.")]);
client = openaiClient(server, 2);
const patient = client.withOptions({ timeout: 20000 });
console.log("Case 4: each try waits at most 20 seconds.");
const reply4 = await patient.responses.create({
  model: "gpt-6-luna",
  input: "Hi",
});
console.log("Case 4 answer:", reply4.output_text);
