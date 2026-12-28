// A spam filter checked 510 emails.
// People had marked the right answer for each one first.
// Right: spam, and it said spam
const truePositives = 80;
// Wrong: not spam, but it said spam
const falsePositives = 20;
// Wrong: spam, but it said not spam
const falseNegatives = 10;
// Right: not spam, and it said not spam
const trueNegatives = 400;

const right = truePositives + trueNegatives;
const wrong = falsePositives + falseNegatives;
const total = right + wrong;
const accuracy = right / total;
const precision = truePositives / (truePositives + falsePositives);
const recall = truePositives / (truePositives + falseNegatives);
const f1 = (2 * precision * recall) / (precision + recall);

const percent = (x) => `${Math.round(x * 100)}%`;
console.log(`accuracy  ${percent(accuracy)}`);
console.log(`precision ${percent(precision)}`);
console.log(`recall    ${percent(recall)}`);
console.log(`F1        ${f1.toFixed(2)}`);

// A lazy filter that says "not spam" to every single email.
// It is right for every email that is really not spam: 20 + 400.
const lazyAccuracy = (falsePositives + trueNegatives) / total;
console.log(`lazy filter accuracy ${percent(lazyAccuracy)}`);
console.log("lazy filter recall 0%");
