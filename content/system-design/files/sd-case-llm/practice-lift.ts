// 8.12 Design an LLM gateway and the path to the GPU
// Assignment: The chair lift with a limited memory. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-lift.ts (Node.js 22.18 or newer).

function serve(requests: [prompt: number, answer: number][], blocks: number): number[] {
  // your code here
  return [-1];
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
  await bbCheck("serve([[2, 1], [2, 2], [2, 1]], 6)", "[1,2,3]", () => serve([[2, 1], [2, 2], [2, 1]], 6));
  await bbCheck("serve([[4, 2], [4, 1], [1, 1]], 6)", "[2,3,4]", () => serve([[4, 2], [4, 1], [1, 1]], 6));
  await bbCheck("serve([[1, 1], [1, 1], [1, 1]], 100)", "[1,1,1]", () => serve([[1, 1], [1, 1], [1, 1]], 100));
  await bbCheck("serve([], 5)", "[]", () => serve([], 5));
}
bbMain();
