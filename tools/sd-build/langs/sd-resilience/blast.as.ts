//== starter
type Blast = { down: string[]; part: string[]; fine: string[] };

function blast(hands: Record<string, number[]>, bad: string): Blast {
  // your code here
  return { down: [], part: [], fine: ["?"] };
}
//== solution
type Blast = { down: string[]; part: string[]; fine: string[] };

function blast(hands: Record<string, number[]>, bad: string): Blast {
  const dead = new Set(hands[bad]);
  const out: Blast = { down: [], part: [], fine: [] };
  for (const name of Object.keys(hands).sort()) {
    if (name === bad) continue;
    const lost = hands[name].filter((server) => dead.has(server)).length;
    const kind = lost === 0 ? "fine" : lost === hands[name].length ? "down" : "part";
    out[kind].push(name);
  }
  return out;
}
//== tests
blast({ a: [1, 4], b: [1, 2], c: [4, 1], d: [5, 6] }, "a")
blast({ a: [1, 2], b: [1, 2], c: [3, 4], d: [3, 4] }, "c")
blast({ a: [1] }, "a")
