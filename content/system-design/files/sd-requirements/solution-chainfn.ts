// 1.4 Requirements, availability and scalability
// Assignment: Availability of a chain with copies. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-chainfn.ts (Node.js 22.18 or newer).

type Part = [a: number, copies: number];

function chain(parts: Part[]): number {
  const total = parts.reduce((product, [a, copies]) => product * (1 - (1 - a) ** copies), 1);
  return Number(total.toFixed(6));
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
  await bbCheck("chain([[0.999, 1], [0.999, 1], [0.999, 1]])", "0.997003", () => chain([[0.999, 1], [0.999, 1], [0.999, 1]]));
  await bbCheck("chain([[0.99, 2]])", "0.9999", () => chain([[0.99, 2]]));
  await bbCheck("chain([[0.999, 2], [0.9, 1]])", "0.899999", () => chain([[0.999, 2], [0.9, 1]]));
  await bbCheck("chain([])", "1", () => chain([]));
}
bbMain();
