// 2.5 Queues and async work
// Assignment: When is the backlog gone. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-drain.ts (Node.js 22.18 or newer).

function drain(arrivals: number[], capacity: number): [largest: number, minutes: number] {
  // your code here
  return [0, 0];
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
  await bbCheck("drain([40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40], 100)", "[300,7]", () => drain([40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40], 100));
  await bbCheck("drain([10, 10], 10)", "[0,0]", () => drain([10, 10], 10));
  await bbCheck("drain([5, 5, 5], 4)", "[3,3]", () => drain([5, 5, 5], 4));
  await bbCheck("drain([], 5)", "[0,0]", () => drain([], 5));
  await bbCheck("drain([2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1], 4)", "[15,7]", () => drain([2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1], 4));
}
bbMain();
