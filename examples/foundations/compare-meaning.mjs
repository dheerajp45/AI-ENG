import { cos_sim, pipeline } from "@huggingface/transformers";

// A small, free model that turns a text into 384 numbers.
const embed = await pipeline(
  "feature-extraction",
  "Xenova/all-MiniLM-L6-v2",
  { dtype: "fp32" },
);

async function numbersFor(text) {
  const result = await embed(text, {
    pooling: "mean",
    normalize: true,
  });
  return Array.from(result.data);
}

const question = "I lost my bike.";
const others = [
  "My bicycle is missing.",
  "Where can I buy a bike?",
  "The soup is hot.",
];

const questionNumbers = await numbersFor(question);
console.log("numbers per text:", questionNumbers.length);

for (const text of others) {
  const score = cos_sim(questionNumbers, await numbersFor(text));
  console.log(`${score.toFixed(2)}  ${text}`);
}
