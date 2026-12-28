// 2.7 Search and typeahead
// Program "invert" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node invert.ts (Node.js 22.18 or newer).

// Build an inverted index from five tiny pages, then answer a question with two words.
const pages = new Map([[1, "The red teapot"], [2, "Teapots and cups"], [3, "A red scarf, very red"],
  [4, "Cup with a red lid"], [5, "Two small red teapots"]]);
const STOP = new Set(["the", "and", "a", "with"]);

function words(text: string): string[] {
  const found = text.toLowerCase().match(/[a-z]+/g) ?? [];     // small letters, no commas
  return found.filter((w) => !STOP.has(w)).map((w) => w.replace(/s$/, ""));
}

const index = new Map<string, number[]>();
for (const [number, text] of pages) {
  for (const word of new Set(words(text))) {
    if (!index.has(word)) index.set(word, []);
    index.get(word)!.push(number);                      // pages come in order, so every list is sorted
  }
}

const show = (numbers: number[]): string => `[${numbers.join(", ")}]`;
for (const word of [...index.keys()].sort()) console.log(word.padEnd(7), show(index.get(word)!));

function both(a: number[], b: number[]): { found: number[]; steps: number } {
  let i = 0, j = 0, steps = 0;
  const found: number[] = [];
  while (i < a.length && j < b.length) {
    steps++;
    if (a[i] === b[j]) {
      found.push(a[i]);
      i++;
      j++;
    } else if (a[i] < b[j]) {
      i++;                                              // the smaller number cannot be in the other list
    } else {
      j++;
    }
  }
  return { found, steps };
}

const [first, second] = words("Red Teapots");
const { found, steps } = both(index.get(first)!, index.get(second)!);
console.log("question:", first, "+", second, "-> pages, steps:", show(found), steps);
