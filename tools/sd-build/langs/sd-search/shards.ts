//@note The coordinator sorts what it got and keeps the front. Python has heapq.nlargest for this step. JavaScript has no random numbers with a seed, so mulberry32 makes them, a well known generator of a few lines.
// One index cut into 5 shards. How much work is page 1 of the results, and how much is page 1,000?
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const random = mulberry32(2);
const highestFirst = (scores: number[]): number[] => scores.toSorted((a, b) => b - a);
const shards = Array.from({ length: 5 }, () => highestFirst(Array.from({ length: 20_000 }, random)));     // scores

type Page = { hits: number[]; sent: number };

function page(number: number, size = 10): Page {
  const need = number * size;                           // a shard cannot know which of its hits are too low
  const sent = shards.flatMap((hits) => hits.slice(0, need));
  return { hits: highestFirst(sent).slice(need - size, need), sent: sent.length };
}

function after(score: number, size = 10): Page {
  const sent = shards.flatMap((hits) => {
    const from = hits.findIndex((s) => s < score);      // a real shard jumps there
    return hits.slice(from, from + size);
  });
  return { hits: highestFirst(sent).slice(0, size), sent: sent.length };
}

const truth = highestFirst(shards.flat());
const right = (hits: number[], from: number): boolean => hits.every((score, i) => score === truth[from + i]);
for (const number of [1, 10, 1000]) {
  const { hits, sent } = page(number);
  console.log(`page ${String(number).padStart(5)}: right ${right(hits, number * 10 - 10)}, hits sent by all shards ${String(sent).padStart(6)}`);
}
const last = page(999).hits[9];
const { hits, sent } = after(last);
console.log(`page  1000 with a bookmark: right ${right(hits, 9990)}, hits sent ${sent}`);
