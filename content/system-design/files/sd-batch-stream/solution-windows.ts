// 5.4 Batch and stream processing
// Assignment: Close windows with a watermark. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-windows.ts (Node.js 22.18 or newer).

type Event = [source: string, minute: number, amount: number];

function stream(events: Event[], size: number, slack: number): [closed: [start: number, sum: number][], dropped: number] {
  const newest = new Map(events.map(([source]) => [source, -Infinity]));   // nothing seen yet from any source
  const sums = new Map<number, number>();
  const closed: [number, number][] = [];
  let dropped = 0, mark = -Infinity;
  for (const [source, minute, amount] of events) {
    const start = minute - minute % size;
    if (start + size <= mark) dropped += amount;
    else sums.set(start, (sums.get(start) ?? 0) + amount);
    newest.set(source, Math.max(newest.get(source)!, minute));
    mark = Math.max(mark, Math.min(...newest.values()) - slack);
    for (const open of [...sums.keys()].sort((a, b) => a - b)) {
      if (open + size > mark) break;
      closed.push([open, sums.get(open)!]);
      sums.delete(open);
    }
  }
  return [closed, dropped];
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
  await bbCheck("stream([[\"A\", 1, 5], [\"A\", 6, 1]], 5, 0)", "[[[0,5]],0]", () => stream([["A", 1, 5], ["A", 6, 1]], 5, 0));
  await bbCheck("stream([[\"A\", 1, 5], [\"A\", 6, 1], [\"A\", 2, 7]], 5, 0)", "[[[0,5]],7]", () => stream([["A", 1, 5], ["A", 6, 1], ["A", 2, 7]], 5, 0));
  await bbCheck("stream([[\"A\", 1, 5], [\"A\", 6, 1], [\"A\", 2, 7], [\"A\", 8, 1]], 5, 3)", "[[[0,12]],0]", () => stream([["A", 1, 5], ["A", 6, 1], ["A", 2, 7], ["A", 8, 1]], 5, 3));
  await bbCheck("stream([[\"A\", 1, 1], [\"A\", 20, 1], [\"B\", 3, 1]], 5, 0)", "[[],0]", () => stream([["A", 1, 1], ["A", 20, 1], ["B", 3, 1]], 5, 0));
  await bbCheck("stream([[\"A\", 1, 1], [\"B\", 2, 2], [\"A\", 12, 3], [\"B\", 11, 4], [\"B\", 7, 9]], 5, 0)", "[[[0,3]],9]", () => stream([["A", 1, 1], ["B", 2, 2], ["A", 12, 3], ["B", 11, 4], ["B", 7, 9]], 5, 0));
  await bbCheck("stream([], 5, 0)", "[[],0]", () => stream([], 5, 0));
}
bbMain();
