// 8.15 Staff level design
// Assignment: The longest chain. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-chain.ts (Node.js 22.18 or newer).

type Work = Record<string, [weeks: number, needs: string[]]>;

function programme(work: Work): [end: number | null, critical: string[]] {
  const end = new Map<string, number>();              // a Map keeps the order, so needs always stand before
  const open = new Set(Object.keys(work));
  while (open.size) {
    const ready = [...open].filter(n => work[n][1].every(x => end.has(x)));
    if (!ready.length) return [null, []];
    for (const n of ready) {
      const [weeks, needs] = work[n];
      end.set(n, Math.max(0, ...needs.map(x => end.get(x)!)) + weeks);
      open.delete(n);
    }
  }
  const last = Math.max(0, ...end.values());
  const latest = new Map([...end.keys()].map(n => [n, last]));
  for (const n of [...end.keys()].reverse()) {
    const [weeks, needs] = work[n];
    for (const x of needs) latest.set(x, Math.min(latest.get(x)!, latest.get(n)! - weeks));
  }
  return [last, [...end.keys()].filter(n => latest.get(n) === end.get(n)).sort()];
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
