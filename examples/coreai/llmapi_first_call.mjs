// Your first call to a model, with the OpenAI Responses API.
// The fake provider answers, so no key or internet is needed.
import {
  FakeServer, openaiClient, textReply,
} from "./fake_llm.mjs";

// The answer the pretend model will give. It is written in advance.
const answer =
  "A token is a small piece of text, often part of a word.";
const server = new FakeServer([
  textReply(answer, 34, 12),
]);
const client = openaiClient(server); // real code: new OpenAI()

// Chat messages: one system message and one user message.
const messages = [
  { role: "system", content: "Answer in one short sentence." },
  { role: "user", content: "What is a token?" },
];

const reply = await client.responses.create({
  model: "gpt-6-luna", // a small, cheap model
  input: messages,
  max_output_tokens: 60, // stop after 60 output tokens at most
});

// The text of the answer.
console.log("Answer:", reply.output_text);

// How many tokens this request used.
console.log("Input tokens:", reply.usage.input_tokens);
console.log("Output tokens:", reply.usage.output_tokens);
console.log("Total tokens:", reply.usage.total_tokens);

// The JSON body the SDK really sent over the network.
const sent = server.requests[0];
console.log("Model sent:", sent.model);
const roles = sent.input.map((m) => m.role);
console.log("Roles sent:", roles.join(", "));
console.log("Max output tokens sent:", sent.max_output_tokens);
