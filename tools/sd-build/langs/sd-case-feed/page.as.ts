//== starter
// The bookmark is null where the task says None
function page(lists: number[][], size: number, before: number | null = null): [number[], number | null] {
  // your code here
  return [[], null];
}
//== solution
// The bookmark is null where the task says None
function page(lists: number[][], size: number, before: number | null = null): [number[], number | null] {
  const all = [...new Set(lists.flat())]                       // a Set keeps each number once
    .filter((n) => before === null || n < before)
    .sort((a, b) => b - a);
  const out = all.slice(0, size);
  return [out, all.length > size ? out[size - 1] : null];
}
//== tests
page([[98, 91, 80], [95, 90], [99, 70]], 4)
page([[98, 91, 80], [95, 90], [99, 70]], 4, 91)
page([[5, 4, 3], [5, 4]], 2)
page([[5, 4], [5, 4]], 2)
page([], 3)
