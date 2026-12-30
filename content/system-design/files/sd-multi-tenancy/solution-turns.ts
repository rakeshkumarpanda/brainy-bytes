// 6.5 Multi-tenancy: many customers on one system
// Assignment: Fair turns with weights. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-turns.ts (Node.js 22.18 or newer).

function serve(jobs: Record<string, number[]>, weight: Record<string, number>, n: number): number[] {
  const left = Object.keys(jobs).sort().map((tenant) => ({ line: [...jobs[tenant]], turns: weight[tenant] ?? 1 }));
  const out: number[] = [];
  while (out.length < n && left.some(({ line }) => line.length > 0)) {
    for (const { line, turns } of left) {
      out.push(...line.splice(0, Math.min(turns, n - out.length)));
    }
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
  await bbCheck("serve({ w: [1, 2, 3, 4, 5], a: [10], b: [20, 21] }, {}, 99)", "[10,20,1,21,2,3,4,5]", () => serve({ w: [1, 2, 3, 4, 5], a: [10], b: [20, 21] }, {}, 99));
  await bbCheck("serve({ w: [1, 2, 3, 4, 5], a: [10, 11] }, { w: 3 }, 99)", "[10,1,2,3,11,4,5]", () => serve({ w: [1, 2, 3, 4, 5], a: [10, 11] }, { w: 3 }, 99));
  await bbCheck("serve({ w: [1, 2, 3, 4, 5], a: [10, 11] }, { w: 3 }, 4)", "[10,1,2,3]", () => serve({ w: [1, 2, 3, 4, 5], a: [10, 11] }, { w: 3 }, 4));
  await bbCheck("serve({ a: [], b: [7] }, {}, 5)", "[7]", () => serve({ a: [], b: [7] }, {}, 5));
  await bbCheck("serve({}, {}, 5)", "[]", () => serve({}, {}, 5));
  await bbCheck("serve({ a: [1, 2] }, {}, 0)", "[]", () => serve({ a: [1, 2] }, {}, 0));
}
bbMain();
