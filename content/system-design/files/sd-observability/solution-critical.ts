// 7.1 Observability: seeing inside a running system
// Assignment: The critical path of a trace. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-critical.ts (Node.js 22.18 or newer).

type Span = [id: string, parent: string | null, start: number, end: number];

function selfTimes(spans: Span[]): Record<string, number> {
  const own: Record<string, number> = {};
  for (const [id, , start, end] of spans) own[id] = end - start;
  for (const [, parent, start, end] of spans) {
    if (parent !== null) own[parent] -= end - start;
  }
  return own;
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
  await bbCheck("selfTimes([[\"a\", null, 0, 100]])", "{\"a\":100}", () => selfTimes([["a", null, 0, 100]]));
  await bbCheck("selfTimes([[\"a\", null, 0, 100], [\"b\", \"a\", 20, 80]])", "{\"a\":40,\"b\":60}", () => selfTimes([["a", null, 0, 100], ["b", "a", 20, 80]]));
  await bbCheck("selfTimes([[\"g\", null, 0, 260], [\"o\", \"g\", 20, 250], [\"s\", \"o\", 50, 90], [\"p\", \"o\", 90, 250]])", "{\"g\":30,\"o\":30,\"s\":40,\"p\":160}", () => selfTimes([["g", null, 0, 260], ["o", "g", 20, 250], ["s", "o", 50, 90], ["p", "o", 90, 250]]));
  await bbCheck("selfTimes([])", "{}", () => selfTimes([]));
}
bbMain();
