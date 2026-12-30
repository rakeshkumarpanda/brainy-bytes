// 4.3 Consistency: what readers may expect
// Assignment: Find the reads that came too late. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-stale.ts (Node.js 22.18 or newer).

type Op = [kind: "read" | "write", version: number, start: number, end: number];

function violations(history: Op[]): number[] {
  const bad: number[] = [];
  for (const [kind, version, start, end] of history) {
    if (kind !== "read") continue;
    const tooOld = history.some(([, v, , e]) => e < start && v > version);
    const fromFuture = history.some(([k, v, s]) => k === "write" && v === version && s > end);
    if (tooOld || fromFuture) bad.push(start);
  }
  return bad.sort((a, b) => a - b);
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
  await bbCheck("violations([[\"write\", 1, 0, 6], [\"read\", 1, 2, 4], [\"read\", 0, 5, 8]])", "[5]", () => violations([["write", 1, 0, 6], ["read", 1, 2, 4], ["read", 0, 5, 8]]));
  await bbCheck("violations([[\"write\", 1, 0, 6], [\"read\", 1, 2, 4], [\"read\", 0, 3, 8]])", "[]", () => violations([["write", 1, 0, 6], ["read", 1, 2, 4], ["read", 0, 3, 8]]));
  await bbCheck("violations([[\"write\", 1, 0, 2], [\"read\", 0, 3, 4], [\"write\", 2, 5, 9], [\"read\", 1, 6, 7]])", "[3]", () => violations([["write", 1, 0, 2], ["read", 0, 3, 4], ["write", 2, 5, 9], ["read", 1, 6, 7]]));
  await bbCheck("violations([[\"read\", 1, 0, 1], [\"write\", 1, 2, 3]])", "[0]", () => violations([["read", 1, 0, 1], ["write", 1, 2, 3]]));
  await bbCheck("violations([[\"write\", 1, 0, 2], [\"write\", 2, 3, 9], [\"read\", 2, 4, 5], [\"read\", 1, 6, 7], [\"read\", 1, 8, 10]])", "[6,8]", () => violations([["write", 1, 0, 2], ["write", 2, 3, 9], ["read", 2, 4, 5], ["read", 1, 6, 7], ["read", 1, 8, 10]]));
}
bbMain();
