// A guard that blocks a risky action until a person approves it.
// The model can ask for a refund. Our code decides what happens,
// and every check is done again in our code.
// The examples use a pretend provider whose answers are written
// in advance, through the fake_llm file. For real code, delete
// the fake_llm imports, the FakeServer setup and any line that
// reads server.requests. Then use client = new OpenAI(), with
// the OPENAI_API_KEY environment variable set.
import {
  FakeServer,
  openaiClient,
  textReply,
  toolCallReply,
} from "./fake_llm.mjs";

const MODEL = "gpt-6-luna";
const NEEDS_APPROVAL_OVER = 50; // refunds above this need a person

// A fake order table: order id -> amount paid, in dollars.
const ORDERS = { A100: 30, B200: 120 };

const REFUND_TOOL = {
  type: "function",
  name: "refund_order",
  description: "Refund part or all of one order.",
  parameters: {
    type: "object",
    properties: {
      order_id: { type: "string" },
      amount_usd: { type: "number" },
    },
    required: ["order_id", "amount_usd"],
    additionalProperties: false,
  },
  strict: true,
};

// Pretend human answers, used in order. Real code shows the request
// to a staff member, saves it, and waits for their click.
const HUMAN_ANSWERS = [false, true];

function toText(value) {
  // Compact JSON text. The Python version prints the same.
  return JSON.stringify(value);
}

function failed(reason) {
  return { status: "error", reason };
}

function askHuman(orderId, amount) {
  const answer = HUMAN_ANSWERS.shift();
  console.log(`  Approval asked: refund ${amount} on ${orderId}?`);
  console.log(`  Person answered: ${answer ? "yes" : "no"}`);
  return answer;
}

function refund(orderId, amountUsd) {
  // The guard. Every check is done by our code, not by the model.
  if (!Object.hasOwn(ORDERS, orderId)) {
    return failed("unknown order");
  }
  if (typeof amountUsd !== "number" || amountUsd <= 0) {
    return failed("amount must be above 0");
  }
  if (amountUsd > ORDERS[orderId]) {
    return failed("more than the order cost");
  }
  if (amountUsd > NEEDS_APPROVAL_OVER) {
    if (!askHuman(orderId, amountUsd)) {
      return {
        status: "blocked",
        reason: "a person said no",
      };
    }
  }
  return {
    status: "refunded",
    order_id: orderId,
    amount_usd: amountUsd,
  };
}

function runCall(name, rawArguments) {
  // Route one tool call to the right function. Bad JSON becomes
  // an error result, not a crash.
  if (name !== "refund_order") {
    return failed("unknown tool");
  }
  let args;
  try {
    args = JSON.parse(rawArguments);
  } catch {
    return failed("arguments are not valid JSON");
  }
  const isObject = typeof args === "object" && args !== null;
  if (!isObject || Array.isArray(args)) {
    return failed("arguments must be an object");
  }
  return refund(args.order_id, args.amount_usd);
}

const QUESTION =
  "Please refund $20 on A100, $80 and $60 on B200, " +
  "and $999 on A100.";

// The pretend provider asks for four refunds in one reply.
const server = new FakeServer([
  toolCallReply([
    ["r1", "refund_order", { order_id: "A100", amount_usd: 20 }],
    ["r2", "refund_order", { order_id: "B200", amount_usd: 80 }],
    ["r3", "refund_order", { order_id: "B200", amount_usd: 60 }],
    ["r4", "refund_order", { order_id: "A100", amount_usd: 999 }],
  ]),
  textReply(
    "Refunded: $20 on A100 and $60 on B200. Blocked: $80.",
  ),
]);
const client = openaiClient(server); // real code: new OpenAI()

const first = await client.responses.create({
  model: MODEL, input: QUESTION, tools: [REFUND_TOOL],
});

// Run the calls one by one, so each approval happens in turn.
const followUp = [{ role: "user", content: QUESTION }];
const results = [];
for (const item of first.output) {
  if (item.type === "reasoning") {
    followUp.push(item); // reasoning models need it back
  }
  if (item.type !== "function_call") {
    continue;
  }
  let argsText;
  try {
    argsText = toText(JSON.parse(item.arguments));
  } catch {
    argsText = "(not valid JSON)";
  }
  console.log(`Model asked: ${item.name} ${argsText}`);
  const outcome = runCall(item.name, item.arguments);
  results.push([item.call_id, outcome]);
  const reason = outcome.reason ?? "ok";
  console.log(`  Result: ${outcome.status} (${reason})`);
  followUp.push({
    type: "function_call",
    call_id: item.call_id,
    name: item.name,
    arguments: item.arguments,
  });
}

for (const [callId, outcome] of results) {
  followUp.push({
    type: "function_call_output",
    call_id: callId,
    output: toText(outcome),
  });
}

const final = await client.responses.create({
  model: MODEL, input: followUp, tools: [REFUND_TOOL],
});
console.log(`Final answer: ${final.output_text}`);
