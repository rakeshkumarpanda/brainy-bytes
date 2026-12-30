// 5.2 Idempotency, the outbox, CDC and exactly once
// Assignment: A memory that forgets in time. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-window.ts (Node.js 22.18 or newer).

type Event = [minute: number, id: string, rupees: number];

function total(events: Event[], window: number): number {
  // your code here
  return 0;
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
  await bbCheck("total([[0, \"a\", 10], [1, \"a\", 10]], 5)", "10", () => total([[0, "a", 10], [1, "a", 10]], 5));
  await bbCheck("total([[0, \"a\", 10], [5, \"a\", 10]], 5)", "20", () => total([[0, "a", 10], [5, "a", 10]], 5));
  await bbCheck("total([[0, \"a\", 10], [4, \"a\", 10], [6, \"a\", 10]], 5)", "20", () => total([[0, "a", 10], [4, "a", 10], [6, "a", 10]], 5));
  await bbCheck("total([[0, \"a\", 10], [1, \"b\", 20], [3, \"a\", 10], [9, \"b\", 20], [12, \"a\", 10], [12, \"c\", 5]], 10)", "45", () => total([[0, "a", 10], [1, "b", 20], [3, "a", 10], [9, "b", 20], [12, "a", 10], [12, "c", 5]], 10));
  await bbCheck("total([[0, \"a\", 10], [1, \"b\", 20], [3, \"a\", 10], [9, \"b\", 20], [12, \"a\", 10], [12, \"c\", 5]], 20)", "35", () => total([[0, "a", 10], [1, "b", 20], [3, "a", 10], [9, "b", 20], [12, "a", 10], [12, "c", 5]], 20));
  await bbCheck("total([], 5)", "0", () => total([], 5));
}
bbMain();
