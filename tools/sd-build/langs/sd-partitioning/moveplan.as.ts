//== starter
type Move = [box: number, from: string, to: string];

function plan(table: Record<string, number[]>, machines: string[]): Move[] {
  // your code here
  return [];
}
//== solution
type Move = [box: number, from: string, to: string];

function plan(table: Record<string, number[]>, machines: string[]): Move[] {
  const have = new Map(machines.map(m => [m, table[m]?.length ?? 0]));
  const total = Object.values(table).reduce((sum, boxes) => sum + boxes.length, 0);
  const base = Math.floor(total / machines.length), extra = total % machines.length;
  const lucky = machines.toSorted((a, b) => have.get(b)! - have.get(a)!).slice(0, extra);
  const target = new Map(machines.map(m => [m, base + (lucky.includes(m) ? 1 : 0)]));

  const spare: [number, string][] = [];
  for (const [m, boxes] of Object.entries(table)) {
    for (const box of boxes.slice(target.get(m) ?? 0).reverse()) spare.push([box, m]);
  }
  const moves: Move[] = [];
  for (const m of machines) {
    for (let missing = target.get(m)! - have.get(m)!; missing > 0; missing--) {
      const [box, source] = spare.shift()!;
      moves.push([box, source, m]);
    }
  }
  return moves;
}
//== tests
plan({ a: [0, 1, 2], b: [3, 4, 5] }, ["a", "b", "c"])
plan({ a: [0, 1], b: [2, 3] }, ["a", "b"])
plan({ a: [0, 1], b: [2, 3], c: [4, 5] }, ["a", "b"])
plan({ a: [0, 1, 2, 3, 4], b: [] }, ["a", "b"])
plan(Object.fromEntries([..."abcdefgh"].map((m, i) => [m, Array.from({ length: 15 }, (_, n) => i * 15 + n)])), [..."abcdefghijkl"]).length
