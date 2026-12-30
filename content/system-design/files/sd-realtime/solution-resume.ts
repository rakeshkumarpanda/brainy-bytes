// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Assignment: What does the returning client get?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-resume.ts (Node.js 22.18 or newer).

type Event = [number: number, text: string];

function resume(memory: Event[], newest: number, last: number): string[] | "load" {
  if (last > newest) return "load";
  const missed = memory.filter(([number]) => number > last).map(([, text]) => text);
  if (missed.length !== newest - last) return "load";          // there must be exactly this many
  return missed;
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
  await bbCheck("resume([[4, \"d\"], [5, \"e\"]], 5, 3)", "[\"d\",\"e\"]", () => resume([[4, "d"], [5, "e"]], 5, 3));
  await bbCheck("resume([[4, \"d\"], [5, \"e\"]], 5, 5)", "[]", () => resume([[4, "d"], [5, "e"]], 5, 5));
  await bbCheck("resume([[4, \"d\"], [5, \"e\"]], 5, 2)", "\"load\"", () => resume([[4, "d"], [5, "e"]], 5, 2));
  await bbCheck("resume([[4, \"d\"], [5, \"e\"]], 5, 9)", "\"load\"", () => resume([[4, "d"], [5, "e"]], 5, 9));
  await bbCheck("resume([], 5, 5)", "[]", () => resume([], 5, 5));
  await bbCheck("resume([], 5, 4)", "\"load\"", () => resume([], 5, 4));
  await bbCheck("resume([[4, \"d\"], [5, \"e\"]], 5, 4)", "[\"e\"]", () => resume([[4, "d"], [5, "e"]], 5, 4));
}
bbMain();
