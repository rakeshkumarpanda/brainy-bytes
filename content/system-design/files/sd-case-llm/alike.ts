// 8.12 Design an LLM gateway and the path to the GPU
// Program "alike" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node alike.ts (Node.js 22.18 or newer).

// A cache that also answers questions which only look alike. The vectors are word counts, a real one uses a model for them.
function count(text: string): Map<string, number> {
  const words = new Map<string, number>();
  for (const word of text.toLowerCase().split(" ")) words.set(word, (words.get(word) ?? 0) + 1);
  return words;
}

const size = (words: Map<string, number>) => Math.hypot(...words.values());

function alike(a: string, b: string): number {            // 1 for the same words, 0 for nothing in common
  const x = count(a), y = count(b);
  let both = 0;
  for (const [word, n] of x) both += n * (y.get(word) ?? 0);
  return both / (size(x) * size(y));
}

const stored = "how can i cancel my order from monday";
for (const asked of ["how can i cancel my order from monday",
  "how can i cancel the order from monday",
  "how can i cancel my order from friday",
  "how can i change my order from monday",
  "i want to stop a delivery that i bought"]) {
  console.log(`${alike(stored, asked).toFixed(2)}  ${asked}`);
}
