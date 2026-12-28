// 8.14 The low level design round
// Assignment: Which floors does the lift visit?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-liftway.ts (Node.js 22.18 or newer).

function visits(floor: number, calls: number[]): [order: number[], way: number] {
  const waiting = [...new Set(calls)];
  const below = waiting.filter((f) => f < floor).sort((a, b) => b - a);
  const above = waiting.filter((f) => f > floor).sort((a, b) => a - b);
  const downFirst = below.length > 0 && (above.length === 0 || floor - below[0] <= above[0] - floor);
  const order = waiting.filter((f) => f === floor);
  order.push(...(downFirst ? [...below, ...above] : [...above, ...below]));
  let way = 0, at = floor;
  for (const f of order) {
    way += Math.abs(f - at);
    at = f;
  }
  return [order, way];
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
  await bbCheck("visits(3, [5, 2, 8, 1])", "[[2,1,5,8],9]", () => visits(3, [5, 2, 8, 1]));
  await bbCheck("visits(4, [7, 1, 5])", "[[5,7,1],9]", () => visits(4, [7, 1, 5]));
  await bbCheck("visits(5, [6, 4, 5, 6])", "[[5,4,6],3]", () => visits(5, [6, 4, 5, 6]));
  await bbCheck("visits(2, [])", "[[],0]", () => visits(2, []));
}
bbMain();
