//== starter
function cells(x: number, y: number, r: number, size: number): [number, number][] {
  // your code here
  return [[Math.floor(x / size), Math.floor(y / size)]];
}
//== solution
function cells(x: number, y: number, r: number, size: number): [number, number][] {
  const cell = (value: number) => Math.floor(Math.max(0, value) / size);
  const out: [number, number][] = [];
  for (let i = cell(x - r); i <= cell(x + r); i++) {
    for (let j = cell(y - r); j <= cell(y + r); j++) out.push([i, j]);
  }
  return out;
}
//== tests
cells(49, 45, 15, 25)
cells(12, 12, 5, 25)
cells(49, 45, 25, 10).length
cells(2, 2, 5, 25)
