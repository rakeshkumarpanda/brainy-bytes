// 1.5 The design interview method
// Assignment: The state of a parcel. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-state.ts (Node.js 22.18 or newer).

type Scan = [eventId: string, scannedAt: number, status: string];

function state(scans: Scan[]): [count: number, status: string | null] {
  const rows = new Map(scans.map((scan) => [scan[0], scan]));     // one entry for each event id
  let latest: Scan | null = null;
  for (const scan of rows.values()) {
    if (latest === null || scan[1] > latest[1]) latest = scan;
  }
  return [rows.size, latest ? latest[2] : null];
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
  await bbCheck("state([[\"a\", 1, \"in\"], [\"b\", 5, \"done\"], [\"c\", 3, \"moving\"]])", "[3,\"done\"]", () => state([["a", 1, "in"], ["b", 5, "done"], ["c", 3, "moving"]]));
  await bbCheck("state([[\"a\", 1, \"in\"], [\"a\", 1, \"in\"]])", "[1,\"in\"]", () => state([["a", 1, "in"], ["a", 1, "in"]]));
  await bbCheck("state([])", "[0,null]", () => state([]));
  await bbCheck("state([[\"z\", 9, \"done\"], [\"y\", 2, \"in\"], [\"z\", 9, \"done\"]])", "[2,\"done\"]", () => state([["z", 9, "done"], ["y", 2, "in"], ["z", 9, "done"]]));
}
bbMain();
