// 3.2 Choosing a data model
// Assignment: A rollup that can be summed again. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-rollupfn.ts (Node.js 22.18 or newer).

type Window = [count: number, low: number, high: number, total: number];

function rollup(points: [time: number, value: number][], seconds: number): Map<number, Window> {
  const windows = new Map<number, Window>();
  for (const [time, value] of points) {
    const start = Math.floor(time / seconds) * seconds;
    const [count, low, high, total] = windows.get(start) ?? [0, value, value, 0];
    windows.set(start, [count + 1, Math.min(low, value), Math.max(high, value), total + value]);
  }
  return windows;
}

function average(windows: Map<number, Window>): number | null {
  if (windows.size === 0) return null;
  let sum = 0, points = 0;
  for (const [count, , , total] of windows.values()) {
    sum += total;
    points += count;
  }
  return Math.round(sum / points * 100) / 100;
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
  await bbCheck("rollup([[0, 10], [30, 20], [75, 60]], 60)", "{\"0\":[2,10,20,30],\"60\":[1,60,60,60]}", () => rollup([[0, 10], [30, 20], [75, 60]], 60));
  await bbCheck("average(rollup([[0, 10], [30, 20], [75, 60]], 60))", "30", () => average(rollup([[0, 10], [30, 20], [75, 60]], 60)));
  await bbCheck("average(rollup([[5, 1], [6, 2], [7, 3], [100, 10]], 10))", "4", () => average(rollup([[5, 1], [6, 2], [7, 3], [100, 10]], 10)));
  await bbCheck("average(new Map())", "null", () => average(new Map()));
}
bbMain();
