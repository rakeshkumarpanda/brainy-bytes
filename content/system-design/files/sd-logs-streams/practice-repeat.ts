// 5.1 Logs, Kafka and brokers
// Assignment: What a crash repeats. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-repeat.ts (Node.js 22.18 or newer).

function handled(total: number, every: number, crashes: number[]): number[] {
  // your code here
  return new Array(total).fill(0);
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
  await bbCheck("handled(5, 2, [])", "[1,1,1,1,1]", () => handled(5, 2, []));
  await bbCheck("handled(5, 2, [3])", "[1,1,2,1,1]", () => handled(5, 2, [3]));
  await bbCheck("handled(6, 3, [2, 2])", "[3,3,1,1,1,1]", () => handled(6, 3, [2, 2]));
  await bbCheck("handled(6, 1, [2])", "[1,2,1,1,1,1]", () => handled(6, 1, [2]));
  await bbCheck("handled(4, 10, [4, 4])", "[3,3,3,3]", () => handled(4, 10, [4, 4]));
  await bbCheck("handled(3, 2, [9])", "[1,1,1]", () => handled(3, 2, [9]));
}
bbMain();
