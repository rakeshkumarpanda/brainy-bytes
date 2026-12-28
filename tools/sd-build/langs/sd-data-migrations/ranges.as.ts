//== starter
type Table = Map<number, string>;

/** The last test uses this: the rows from 0 up to end, without one of them. */
function numbered(end: number, without = -1): Table {
  const table: Table = new Map();
  for (let n = 0; n < end; n++) if (n !== without) table.set(n, `row ${n}`);
  return table;
}

function differing(old: Table, fresh: Table, low: number, high: number): [ids: number[], compared: number] {
  // your code here
  return [[], 0];
}
//== solution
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
//== tests
differing(new Map([[1, "a"]]), new Map([[1, "a"]]), 0, 8)
differing(new Map([[1, "a"]]), new Map([[1, "b"]]), 0, 8)
differing(new Map(), new Map([[5, "x"], [6, "y"]]), 0, 8)
differing(new Map([[3, "a"]]), new Map(), 3, 4)
differing(numbered(1024), numbered(1024, 700), 0, 1024)
