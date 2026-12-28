// Several tool calls in one reply, run at the same time.
// Two work, one fails, and one is too slow. Each problem goes
// back to the model as a message, so the program does not crash.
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
const MAX_STEPS = 3;          // at most 3 rounds of tool calls
const TIMEOUT_MS = 500;       // a slower tool is stopped
const TIMED_OUT = Symbol("timed out");

// Wait for some milliseconds. The timer does not keep Node alive.
function sleep(ms) {
  return new Promise((resolve) => {
    const timer = setTimeout(resolve, ms);
    timer.unref();
  });
}

// Four async tools. Each one pretends to wait for a slow service.
async function getWeather(city) {
  await sleep(200);
  return { city, temp_c: 12 };
}

async function getTime(zone) {
  await sleep(200);
  return { zone, time: "09:30" };
}

async function getStock(symbol) {
  await sleep(200);
  // A tool can fail. The error text goes back to the model.
  // (A real tool would look up the price of `symbol` here.)
  void symbol;
  throw new Error("stock service is down");
}

async function slowReport(name) {
  await sleep(5000); // much longer than the timeout
  return { report: name };
}

const TOOLS = {
  get_weather: getWeather,
  get_time: getTime,
  get_stock: getStock,
  slow_report: slowReport,
};

// The one field each tool expects.
const TOOL_FIELDS = {
  get_weather: "city",
  get_time: "zone",
  get_stock: "symbol",
  slow_report: "name",
};

function toolSchema(name, description, prop) {
  // The JSON schema for one tool that takes one text value.
  return {
    type: "function",
    name,
    description,
    parameters: {
      type: "object",
      properties: { [prop]: { type: "string" } },
      required: [prop],
      additionalProperties: false,
    },
    strict: true,
  };
}

const TOOL_SCHEMAS = [
  toolSchema("get_weather", "Get the weather in a city.", "city"),
  toolSchema("get_time", "Get the time in a zone.", "zone"),
  toolSchema("get_stock", "Get a stock price.", "symbol"),
  toolSchema("slow_report", "Make a long report.", "name"),
];

let running = 0; // how many tools are running right now
let peak = 0;    // the most tools that ran at the same time

function toText(value) {
  // Compact JSON text. The Python version prints the same.
  return JSON.stringify(value);
}

function checkArgs(name, args) {
  // A short check before a tool runs: exactly the one expected
  // field, holding some non-empty text. Returns null if fine.
  if (!Object.hasOwn(TOOL_FIELDS, name)) {
    return "no tool named " + name;
  }
  const field = TOOL_FIELDS[name];
  const isObject = typeof args === "object" && args !== null;
  if (!isObject || Array.isArray(args)) {
    return "expected only the field " + field;
  }
  const keys = Object.keys(args);
  if (keys.length !== 1 || keys[0] !== field) {
    return "expected only the field " + field;
  }
  const value = args[field];
  if (typeof value !== "string" || value.trim() === "") {
    return field + " must be text";
  }
  return null;
}

async function runOne(callId, name, args) {
  // Run one tool call. This never throws: it always returns a
  // [callId, result] pair, so one failure cannot stop the others.
  running += 1;
  peak = Math.max(peak, running);
  try {
    const fn = TOOLS[name];
    let timer;
    const timeout = new Promise((resolve) => {
      timer = setTimeout(() => resolve(TIMED_OUT), TIMEOUT_MS);
    });
    const work = fn(...Object.values(args));
    const outcome = await Promise.race([work, timeout]);
    clearTimeout(timer);
    if (outcome === TIMED_OUT) {
      return [callId, { error: name + " took too long" }];
    }
    return [callId, outcome];
  } catch (exc) {
    return [callId, { error: name + " failed: " + exc.message }];
  } finally {
    running -= 1;
  }
}

async function runRound(calls) {
  // Start every call at once, then wait until all of them finish.
  // Results come back in the same order as the calls.
  peak = 0;
  return Promise.all(calls.map(([c, n, a]) => runOne(c, n, a)));
}

async function chat(client, question) {
  // The harness loop: ask, run the tools, send results, repeat.
  const messages = [{ role: "user", content: question }];
  for (let step = 1; step <= MAX_STEPS; step += 1) {
    const response = await client.responses.create({
      model: MODEL, input: messages, tools: TOOL_SCHEMAS,
    });
    const calls = response.output.filter(
      (i) => i.type === "function_call",
    );
    if (calls.length === 0) {
      return response.output_text; // no tools asked: done
    }
    console.log(`Round ${step}: ${calls.length} tool call(s)`);

    // Parse and check each call first. A call that fails a check
    // gets an error result and never runs.
    const results = new Map();
    const ready = [];
    for (const c of calls) {
      let args;
      try {
        args = JSON.parse(c.arguments);
      } catch {
        results.set(c.call_id, {
          error: "arguments are not valid JSON",
        });
        continue;
      }
      const problem = checkArgs(c.name, args);
      if (problem !== null) {
        results.set(c.call_id, { error: c.name + ": " + problem });
      } else {
        ready.push([c.call_id, c.name, args]);
      }
    }

    for (const [callId, result] of await runRound(ready)) {
      results.set(callId, result);
    }
    console.log(`  most running at once: ${peak}`);

    // Reasoning models need their reasoning items sent back.
    messages.push(
      ...response.output.filter((i) => i.type === "reasoning"),
    );
    for (const c of calls) {
      messages.push({
        type: "function_call",
        call_id: c.call_id,
        name: c.name,
        arguments: c.arguments,
      });
    }
    for (const c of calls) {
      const result = results.get(c.call_id);
      console.log(`  ${c.call_id}: ${toText(result)}`);
      messages.push({
        type: "function_call_output",
        call_id: c.call_id,
        output: toText(result),
      });
    }
  }
  console.log(`Stopped: reached the limit of ${MAX_STEPS} rounds.`);
  return null;
}

// Scenario 1: one reply asks for four tools at once.
console.log("Scenario 1: four tools in one reply");
const server = new FakeServer([
  toolCallReply([
    ["c1", "get_weather", { city: "Paris" }],
    ["c2", "get_time", { zone: "Europe/Paris" }],
    ["c3", "get_stock", { symbol: "ACME" }],
    ["c4", "slow_report", { name: "sales" }],
  ]),
  textReply(
    "Paris is 12 degrees and the time is 09:30. " +
    "I could not get the stock price or the report.",
  ),
]);
const client = openaiClient(server); // real code: new OpenAI()
const answer1 = await chat(
  client, "Weather, time, stock and report?",
);
console.log(`Answer: ${answer1 ?? "None"}`);

// Scenario 2: a model that never stops asking for tools.
console.log();
console.log("Scenario 2: a model that keeps asking");
const loopCall = [["loop", "get_time", { zone: "UTC" }]];
const runaway = new FakeServer(() => toolCallReply(loopCall));
const answer2 = await chat(
  openaiClient(runaway), "What time is it?",
);
console.log(`Answer: ${answer2 ?? "None"}`);
