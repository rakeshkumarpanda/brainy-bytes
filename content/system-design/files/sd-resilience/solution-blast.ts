// 6.7 Resilience: when the neighbours are in trouble
// Assignment: Who goes down with him. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-blast.ts (Node.js 22.18 or newer).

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

function bbShow(v: unknown): string {
  const plain = (k: string, x: unknown) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call: string, want: string, test: () => unknown) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("blast({ a: [1, 4], b: [1, 2], c: [4, 1], d: [5, 6] }, \"a\")", "{\"down\":[\"c\"],\"part\":[\"b\"],\"fine\":[\"d\"]}", () => blast({ a: [1, 4], b: [1, 2], c: [4, 1], d: [5, 6] }, "a"));
  await bbCheck("blast({ a: [1, 2], b: [1, 2], c: [3, 4], d: [3, 4] }, \"c\")", "{\"down\":[\"d\"],\"part\":[],\"fine\":[\"a\",\"b\"]}", () => blast({ a: [1, 2], b: [1, 2], c: [3, 4], d: [3, 4] }, "c"));
  await bbCheck("blast({ a: [1] }, \"a\")", "{\"down\":[],\"part\":[],\"fine\":[]}", () => blast({ a: [1] }, "a"));
}
bbMain();
