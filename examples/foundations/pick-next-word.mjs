// Made-up scores for the next word after "The sky is".
const scores = { blue: 5.0, clear: 4.0, falling: 2.5, green: 1.0 };

// Turn the scores into chances that add up to 100%.
function chances(temperature) {
  const result = {};
  let total = 0;
  for (const word in scores) {
    result[word] = Math.exp(scores[word] / temperature);
    total += result[word];
  }
  for (const word in result) {
    result[word] = result[word] / total;
  }
  return result;
}

for (const temperature of [0.2, 1.0, 2.0]) {
  const now = chances(temperature);
  const row = [];
  for (const word in now) {
    row.push(`${word} ${Math.round(now[word] * 100)}%`);
  }
  const name = `temperature ${temperature.toFixed(1)}:`;
  console.log(name, row.join(", "));
}

// Pick one word: walk along the chances until the number runs out.
function pick(now) {
  let left = Math.random();
  for (const word in now) {
    left -= now[word];
    if (left <= 0) return word;
  }
  return "blue";
}

// Pick ten times. The likeliest word wins often, but not always.
const picks = [];
for (let i = 0; i < 10; i++) {
  picks.push(pick(chances(1.0)));
}
console.log("ten picks:", ...picks);
