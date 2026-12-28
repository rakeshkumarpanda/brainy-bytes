// 8.15 Staff level design
// Assignment: The longest chain. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-chain.ts (Node.js 22.18 or newer).

type Work = Record<string, [weeks: number, needs: string[]]>;

function programme(work: Work): [end: number | null, critical: string[]] {
  // your code here
  return [-1, []];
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
  await bbCheck("programme({ a: [4, []], b: [6, [\"a\"]], c: [9, [\"a\"]], d: [5, [\"b\"]], e: [3, [\"c\", \"d\"]] })", "[18,[\"a\",\"b\",\"d\",\"e\"]]", () => programme({ a: [4, []], b: [6, ["a"]], c: [9, ["a"]], d: [5, ["b"]], e: [3, ["c", "d"]] }));
  await bbCheck("programme({ end: [1, [\"x\", \"y\"]], x: [2, []], y: [2, []] })", "[3,[\"end\",\"x\",\"y\"]]", () => programme({ end: [1, ["x", "y"]], x: [2, []], y: [2, []] }));
  await bbCheck("programme({ a: [1, [\"b\"]], b: [1, [\"a\"]] })", "[null,[]]", () => programme({ a: [1, ["b"]], b: [1, ["a"]] }));
  await bbCheck("programme({})", "[0,[]]", () => programme({}));
}
bbMain();
