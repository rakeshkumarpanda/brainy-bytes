// 5.2 Idempotency, the outbox, CDC and exactly once
// Assignment: The relay and its crashes. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-relay.ts (Node.js 22.18 or newer).

function carry(notes: number[], batch: number, crashes: number[]): [log: number[], handled: number[]] {
  // your code here
  return [[], []];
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
  await bbCheck("carry([1, 2, 3], 2, [])", "[[1,2,3],[1,2,3]]", () => carry([1, 2, 3], 2, []));
  await bbCheck("carry([1, 2, 3], 2, [1])", "[[1,2,1,2,3],[1,2,3]]", () => carry([1, 2, 3], 2, [1]));
  await bbCheck("carry([1, 2, 3], 3, [1, 2])", "[[1,2,3,1,2,3,1,2,3],[1,2,3]]", () => carry([1, 2, 3], 3, [1, 2]));
  await bbCheck("carry([5, 6], 1, [2])", "[[5,6,6],[5,6]]", () => carry([5, 6], 1, [2]));
  await bbCheck("carry([], 2, [1])", "[[],[]]", () => carry([], 2, [1]));
}
bbMain();
