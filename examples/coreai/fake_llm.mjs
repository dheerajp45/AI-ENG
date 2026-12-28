// A fake AI provider, so the lesson examples run with no key,
// no internet and no cost. The real openai SDK sends its
// requests here instead of to the provider.
// In real code you write `new OpenAI()` and nothing else.
import OpenAI from "openai";

// Not a real key. Real keys come from environment variables.
const FAKE_KEY = "offline-demo-not-a-real-key";

export function textReply(text, inputTokens = 20, outputTokens) {
  outputTokens ??= Math.max(1, text.split(/\s+/).length);
  return {
    id: "resp_demo", object: "response", created_at: 0,
    model: "demo-model", status: "completed",
    output: [{
      type: "message", id: "msg_demo", role: "assistant",
      status: "completed",
      content: [{ type: "output_text", text, annotations: [] }],
    }],
    usage: {
      input_tokens: inputTokens, output_tokens: outputTokens,
      total_tokens: inputTokens + outputTokens,
    },
  };
}

export function toolCallReply(calls) {
  // `calls` is a list of [callId, toolName, argumentsObject].
  const body = textReply("", 40, 15);
  body.output = calls.map(([callId, name, args]) => ({
    type: "function_call", id: "fc_" + callId, call_id: callId,
    name, arguments: JSON.stringify(args), status: "completed",
  }));
  return body;
}

export function errorReply(status, message) {
  return { error: true, status, message };
}

export class FakeServer {
  // `replies` is a list (one per call) or a function that
  // gets the request body. Bodies are saved in `requests`.
  constructor(replies) {
    this.replies = replies;
    this.requests = [];
  }
  async fetch(url, init) {
    const body = JSON.parse(init?.body ?? "{}");
    this.requests.push(body);
    const reply = typeof this.replies === "function"
      ? this.replies(body)
      : this.replies[this.requests.length - 1];
    const status = reply.error ? reply.status : 200;
    const json = reply.error
      ? { error: { message: reply.message, type: "demo_error" } }
      : reply;
    return new Response(JSON.stringify(json), {
      status, headers: { "content-type": "application/json" },
    });
  }
}

export function openaiClient(server, maxRetries = 0) {
  return new OpenAI({
    apiKey: FAKE_KEY,
    baseURL: "https://fake-provider.local/v1",
    maxRetries,
    fetch: (url, init) => server.fetch(url, init),
  });
}
