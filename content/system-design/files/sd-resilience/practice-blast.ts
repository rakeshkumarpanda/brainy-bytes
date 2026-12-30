// 6.7 Resilience: when the neighbours are in trouble
// Assignment: Who goes down with him. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-blast.ts (Node.js 22.18 or newer).

type Blast = { down: string[]; part: string[]; fine: string[] };

function blast(hands: Record<string, number[]>, bad: string): Blast {
  // your code here
  return { down: [], part: [], fine: ["?"] };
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
