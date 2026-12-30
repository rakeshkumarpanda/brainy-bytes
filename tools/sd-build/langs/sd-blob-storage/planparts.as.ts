//== starter
type Part = [number: number, start: number, length: number];

function plan(size: number, wanted: number, done: number[]): Part[] {
  // your code here
  return [[0, 0, 0]];
}
//== solution
type Part = [number: number, start: number, length: number];

function plan(size: number, wanted: number, done: number[]): Part[] {
  const part = Math.max(wanted, 5, Math.ceil(size / 10_000));
  const have = new Set(done);
  const missing: Part[] = [];
  for (let number = 1, start = 0; start < size; number++, start += part) {
    if (!have.has(number)) missing.push([number, start, Math.min(part, size - start)]);
  }
  return missing;
}
//== tests
plan(22, 10, [])
plan(22, 10, [1, 3])
plan(12, 1, [])
plan(200000, 5, Array.from({ length: 9999 }, (_, i) => i + 2))
plan(10, 5, [1, 2])
