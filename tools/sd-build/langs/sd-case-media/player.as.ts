//== starter
function player(line: number[], sizes: number[]): [number[], number] {
  // your code here
  return [[], 0];
}
//== solution
function player(line: number[], sizes: number[]): [number[], number] {
  const chosen: number[] = [];
  let still = 0, buffer = 0;
  for (const [n, speed] of line.entries()) {
    const fits = n > 0 ? sizes.filter((s) => s <= 0.8 * line[n - 1]) : [];
    const size = fits.length > 0 ? Math.max(...fits) : Math.min(...sizes);
    chosen.push(size);
    if (n > 0) {
      const load = 4 * size / speed;
      still += Math.max(0, load - buffer);
      buffer = Math.max(0, buffer - load);
    }
    buffer += 4;
  }
  return [chosen, Math.round(still * 10) / 10];
}
//== tests
player([7, 7, 1], [1, 2.5, 5])
player([5, 5, 2, 1], [1, 2.5, 5])
player([1, 1, 1], [2, 4])
