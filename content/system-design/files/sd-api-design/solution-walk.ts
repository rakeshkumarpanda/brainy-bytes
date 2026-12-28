// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Assignment: Walk through pages that have ties. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-walk.ts (Node.js 22.18 or newer).

type Row = [second: number, id: number];

function newestFirst(a: Row, b: Row): number {
  return b[0] - a[0] || b[1] - a[1];               // equal seconds give 0, and then the id decides
}

function page(rows: Row[], size: number, cursor: Row | null): [Row[], Row | null] {
  const behind = rows.filter((row) => cursor === null || newestFirst(cursor, row) < 0).sort(newestFirst);
  const some = behind.slice(0, size);
  return [some, behind.length > size ? some[some.length - 1] : null];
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
  await bbCheck("page([[5, 7], [5, 6], [5, 5], [4, 4]], 2, null)", "[[[5,7],[5,6]],[5,6]]", () => page([[5, 7], [5, 6], [5, 5], [4, 4]], 2, null));
  await bbCheck("page([[5, 7], [5, 6], [5, 5], [4, 4]], 2, [5, 6])", "[[[5,5],[4,4]],null]", () => page([[5, 7], [5, 6], [5, 5], [4, 4]], 2, [5, 6]));
  await bbCheck("page([[4, 4], [5, 5], [9, 8], [5, 6], [5, 7]], 2, [5, 6])", "[[[5,5],[4,4]],null]", () => page([[4, 4], [5, 5], [9, 8], [5, 6], [5, 7]], 2, [5, 6]));
  await bbCheck("page([[1, 1], [2, 2], [3, 3]], 2, null)", "[[[3,3],[2,2]],[2,2]]", () => page([[1, 1], [2, 2], [3, 3]], 2, null));
  await bbCheck("page([[1, 1]], 3, [1, 1])", "[[],null]", () => page([[1, 1]], 3, [1, 1]));
  await bbCheck("page([], 3, null)", "[[],null]", () => page([], 3, null));
}
bbMain();
