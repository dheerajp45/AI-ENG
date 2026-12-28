import { getEncoding } from "js-tiktoken";

// Load the token list that several OpenAI models use.
const encoder = getEncoding("o200k_base");

const sentences = [
  "The sun rises in the east.",
  "Unbelievable!",
  "strawberry",
  "सूरज पूर्व में उगता है।",
];

for (const sentence of sentences) {
  const numbers = encoder.encode(sentence);
  console.log(`${numbers.length} tokens: ${sentence}`);
}

// Look inside one word: each number stands for a piece of text.
for (const number of encoder.encode("Unbelievable!")) {
  const piece = encoder.decode([number]);
  console.log(number, `'${piece}'`);
}
