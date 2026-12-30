//== starter
type Row = [second: number, id: number];

function page(rows: Row[], size: number, cursor: Row | null): [Row[], Row | null] {
  // your code here
  return [[], [0, 0]];
}
//== solution
type Row = [second: number, id: number];

function newestFirst(a: Row, b: Row): number {
  return b[0] - a[0] || b[1] - a[1];               // equal seconds give 0, and then the id decides
}

function page(rows: Row[], size: number, cursor: Row | null): [Row[], Row | null] {
  const behind = rows.filter((row) => cursor === null || newestFirst(cursor, row) < 0).sort(newestFirst);
  const some = behind.slice(0, size);
  return [some, behind.length > size ? some[some.length - 1] : null];
}
//== tests
page([[5, 7], [5, 6], [5, 5], [4, 4]], 2, null)
page([[5, 7], [5, 6], [5, 5], [4, 4]], 2, [5, 6])
page([[4, 4], [5, 5], [9, 8], [5, 6], [5, 7]], 2, [5, 6])
page([[1, 1], [2, 2], [3, 3]], 2, null)
page([[1, 1]], 3, [1, 1])
page([], 3, null)
