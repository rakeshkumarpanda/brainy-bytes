//== starter
function gcra(times: number[], step: number, size: number): number[] {
  // your code here
  return [-1];
}
//== solution
function gcra(times: number[], step: number, size: number): number[] {
  let due = 0;
  const tolerance = (size - 1) * step;
  return times.map((now) => {
    const start = Math.max(due, now);
    const ahead = start - now;
    if (ahead > tolerance) return ahead - tolerance;
    due = start + step;
    return 0;
  });
}
//== tests
gcra([0, 0, 0, 0, 0, 1000, 2000], 2000, 4)
gcra([0, 100, 200], 200, 1)
gcra([0, 0, 0], 200, 2)
gcra([], 200, 2)
gcra([5000, 5000, 9000], 1000, 1)
