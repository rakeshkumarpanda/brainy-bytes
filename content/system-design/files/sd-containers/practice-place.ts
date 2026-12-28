// 7.6 Containers and Kubernetes from zero
// Assignment: A scheduler in ten lines. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-place.ts (Node.js 22.18 or newer).

function place(nodes: number[], pods: number[]): (number | null)[] {
  // your code here. null stands for a pod without a place
  return [];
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
  await bbCheck("place([4000, 4000], [1000, 1000, 3000, 3000])", "[0,1,0,1]", () => place([4000, 4000], [1000, 1000, 3000, 3000]));
  await bbCheck("place([4000, 4000, 4000], [1000, 1500, 1000, 1000, 1500, 1000, 3000])", "[0,1,2,0,2,1,null]", () => place([4000, 4000, 4000], [1000, 1500, 1000, 1000, 1500, 1000, 3000]));
  await bbCheck("place([], [100])", "[null]", () => place([], [100]));
  await bbCheck("place([500], [500, 1])", "[0,null]", () => place([500], [500, 1]));
}
bbMain();
