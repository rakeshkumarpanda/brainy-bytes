// 2.4 Object and blob storage
// Assignment: Find orphans and broken rows. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-cleaner.ts (Node.js 22.18 or newer).

type Row = { state: "waiting" | "ready" | "deleted"; time: number };

function audit(rows: Record<string, Row>, objects: Record<string, number>, now: number): [remove: string[], report: string[]] {
  const remove: string[] = [];
  for (const [key, written] of Object.entries(objects)) {
    if (key in rows) {
      if (rows[key].state === "deleted") remove.push(key);
    } else if (now - written > 24) {
      remove.push(key);
    }
  }
  const report = Object.keys(rows).filter((key) => rows[key].state === "ready" && !(key in objects));
  return [remove.sort(), report.sort()];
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
  await bbCheck("audit({ a: { state: \"ready\", time: 0 }, b: { state: \"ready\", time: 0 } }, { a: 1 }, 50)", "[[],[\"b\"]]", () => audit({ a: { state: "ready", time: 0 }, b: { state: "ready", time: 0 } }, { a: 1 }, 50));
  await bbCheck("audit({}, { x: 10, y: 40 }, 50)", "[[\"x\"],[]]", () => audit({}, { x: 10, y: 40 }, 50));
  await bbCheck("audit({ d: { state: \"deleted\", time: 45 } }, { d: 1 }, 50)", "[[\"d\"],[]]", () => audit({ d: { state: "deleted", time: 45 } }, { d: 1 }, 50));
  await bbCheck("audit({ w: { state: \"waiting\", time: 49 } }, {}, 50)", "[[],[]]", () => audit({ w: { state: "waiting", time: 49 } }, {}, 50));
}
bbMain();
