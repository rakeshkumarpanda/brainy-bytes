// 2.7 Search and typeahead
// Program "bm25" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node bm25.ts (Node.js 22.18 or newer).

// BM25 by hand: four tiny pages and the question "red teapot".
const pages = { A: "red teapot", B: "teapot with red lid and cup", C: "red red red scarf", D: "green tea for two" };
const question = ["red", "teapot"];
const k1 = 1.2, b = 0.75;

const texts = Object.entries(pages).map(([name, text]) => ({ name, words: text.split(" ") }));
const N = texts.length;
const average = texts.reduce((sum, t) => sum + t.words.length, 0) / N;

const idf = new Map<string, number>();
for (const word of question) {
  const n = texts.filter((t) => t.words.includes(word)).length;     // pages that contain the word
  const weight = Math.log(1 + (N - n + 0.5) / (n + 0.5));
  idf.set(word, weight);
  console.log(`${word.padEnd(7)} in ${n} of ${N} pages, weight ${weight.toFixed(4)}`);
}

for (const { name, words } of texts) {
  const size = 1 - b + b * words.length / average;      // 1 for a page of average length
  const parts = question.map((word) => {
    const f = words.filter((w) => w === word).length;
    return idf.get(word)! * f * (k1 + 1) / (f + k1 * size);
  });
  const score = parts.reduce((sum, part) => sum + part, 0);
  const shown = parts.map((part) => Math.round(part * 1000) / 1000).join(", ");
  console.log(`${name}: length ${words.length}, size factor ${size.toFixed(3)}, parts [${shown}], score ${score.toFixed(3)}`);
}
