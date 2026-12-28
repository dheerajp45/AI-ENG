// The full tool-calling loop, step by step, with one tool.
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

const MODEL = "gpt-6-luna"; // a model name from the models page

// Step 1: describe the tool with a JSON schema. The model reads
// the name, the description and the schema, then decides when to
// ask for the tool. The model never runs the function itself.
const WEATHER_TOOL = {
  type: "function",
  name: "get_weather",
  description: "Get the current temperature in a city.",
  parameters: {
    type: "object",
    properties: {
      city: { type: "string", enum: ["paris", "cairo"] },
      unit: { type: "string", enum: ["c", "f"] },
    },
    required: ["city", "unit"],
    additionalProperties: false,
  },
  strict: true,
};

const FAKE_TEMPS_C = { paris: 14, cairo: 31 };

function toText(value) {
  // Compact JSON text. The Python version prints the same.
  return JSON.stringify(value);
}

function getWeather(city, unit) {
  // The real work happens in our code. A real app would call a
  // weather service here instead of a small table.
  let temp = FAKE_TEMPS_C[city];
  if (unit === "f") {
    temp = (temp * 9) / 5 + 32;
  }
  return { city, temp: Math.round(temp * 10) / 10, unit };
}

function checkArgs(args) {
  // Never trust the model. Check every field ourselves.
  const problems = [];
  const isObject = typeof args === "object" && args !== null;
  if (!isObject || Array.isArray(args)) {
    return ["arguments must be a JSON object"];
  }
  const extra = Object.keys(args).filter(
    (key) => key !== "city" && key !== "unit",
  );
  if (extra.length > 0) {
    const names = [...extra].sort().join(", ");
    problems.push("unknown fields: " + names);
  }
  if (!["paris", "cairo"].includes(args.city)) {
    problems.push("city must be paris or cairo");
  }
  if (!["c", "f"].includes(args.unit)) {
    problems.push("unit must be c or f");
  }
  return problems;
}

function runTool(name, rawArguments) {
  // Run one tool call. Always return an object, even when it fails,
  // because that object is what the model reads next.
  if (name !== "get_weather") {
    return { error: "there is no tool called " + name };
  }
  let args;
  try {
    args = JSON.parse(rawArguments);
  } catch {
    return { error: "arguments are not valid JSON" };
  }
  const problems = checkArgs(args);
  if (problems.length > 0) {
    return { error: problems.join("; ") };
  }
  return getWeather(args.city, args.unit);
}

// The pretend provider: first it asks for the tool, then answers.
const server = new FakeServer([
  toolCallReply([
    ["call_1", "get_weather", { city: "cairo", unit: "c" }],
  ]),
  textReply("It is 31 degrees in Cairo right now."),
]);
const client = openaiClient(server); // real code: new OpenAI()

const messages = [
  { role: "user", content: "How hot is it in Cairo?" },
];

// Step 2: send the question and the tool menu to the model.
const first = await client.responses.create({
  model: MODEL, input: messages, tools: [WEATHER_TOOL],
});

// Step 3: run each function call the model asked for.
const followUp = [...messages];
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
  console.log(`Model asked for: ${item.name} ${argsText}`);
  // runTool returns an error object for bad input, so this never
  // crashes. The error is sent back to the model below.
  const result = runTool(item.name, item.arguments);
  results.push(result);
  // Step 4: send the call and its result back, with the same
  // call_id, so the model can match them up.
  followUp.push({
    type: "function_call",
    call_id: item.call_id,
    name: item.name,
    arguments: item.arguments,
  });
  followUp.push({
    type: "function_call_output",
    call_id: item.call_id,
    output: toText(result),
  });
}

console.log(`Result from our code: ${toText(results[0])}`);

// Step 5: ask again. Now the model can read the tool result.
const second = await client.responses.create({
  model: MODEL, input: followUp, tools: [WEATHER_TOOL],
});

// Show the last item that really went over the wire.
const lastSent = server.requests[1].input.at(-1);
console.log(`Last item sent: ${toText(lastSent)}`);
console.log(`Final answer: ${second.output_text}`);

// Bad tool calls are caught by our checks, not by the model.
console.log("Checks on bad tool calls:");
const badCalls = [
  ["get_weather", '{"city": "london", "unit": "c"}'],
  ["get_weather", '{"city": "cairo"}'],
  ["get_weather", "not json"],
  ["send_email", "{}"],
];
for (const [name, raw] of badCalls) {
  console.log(`  ${name} -> ${toText(runTool(name, raw))}`);
}
