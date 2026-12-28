//== starter
type Range = [start: number, length: number];

function rewrite(start: number, length: number, q: number, n: number): Range[] {
  // your code here
  return [];
}
//== solution
type Range = [start: number, length: number];

function rewrite(start: number, length: number, q: number, n: number): Range[] {
  if (q <= start) return [[start + n, length]];
  if (q >= start + length) return [[start, length]];
  const left = q - start;
  return [[start, left], [start + n, length - left]];
}
//== tests
rewrite(5, 3, 2, 4)
rewrite(5, 3, 8, 4)
rewrite(5, 3, 5, 1)
rewrite(5, 3, 6, 2)
rewrite(0, 10, 9, 1)
