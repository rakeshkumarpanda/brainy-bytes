// 7.4 Changing data while the system runs
// Assignment: Find the rows that differ. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-ranges.ts (Node.js 22.18 or newer).

type Table = Map<number, string>;

/** The last test uses this: the rows from 0 up to end, without one of them. */
function numbered(end: number, without = -1): Table {
  const table: Table = new Map();
  for (let n = 0; n < end; n++) if (n !== without) table.set(n, `row ${n}`);
  return table;
}

function differing(old: Table, fresh: Table, low: number, high: number): [ids: number[], compared: number] {
  let same = true;
  for (let n = low; n < high; n++) same &&= old.get(n) === fresh.get(n);
  if (same) return [[], 1];
  if (high - low === 1) return [[low], 1];
  const middle = Math.floor((low + high) / 2);
  const [left, a] = differing(old, fresh, low, middle);
  const [right, b] = differing(old, fresh, middle, high);
  return [[...left, ...right], a + b + 1];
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
  await bbCheck("differing(new Map([[1, \"a\"]]), new Map([[1, \"a\"]]), 0, 8)", "[[],1]", () => differing(new Map([[1, "a"]]), new Map([[1, "a"]]), 0, 8));
  await bbCheck("differing(new Map([[1, \"a\"]]), new Map([[1, \"b\"]]), 0, 8)", "[[1],7]", () => differing(new Map([[1, "a"]]), new Map([[1, "b"]]), 0, 8));
  await bbCheck("differing(new Map(), new Map([[5, \"x\"], [6, \"y\"]]), 0, 8)", "[[5,6],9]", () => differing(new Map(), new Map([[5, "x"], [6, "y"]]), 0, 8));
  await bbCheck("differing(new Map([[3, \"a\"]]), new Map(), 3, 4)", "[[3],1]", () => differing(new Map([[3, "a"]]), new Map(), 3, 4));
  await bbCheck("differing(numbered(1024), numbered(1024, 700), 0, 1024)", "[[700],21]", () => differing(numbered(1024), numbered(1024, 700), 0, 1024));
}
bbMain();
