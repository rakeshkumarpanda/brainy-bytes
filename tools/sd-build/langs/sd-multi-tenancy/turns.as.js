//== starter
function serve(jobs, weight, n) {
  // your code here
  return [-1];
}
//== solution
function serve(jobs, weight, n) {
  const left = Object.keys(jobs).sort().map((tenant) => ({ line: [...jobs[tenant]], turns: weight[tenant] ?? 1 }));
  const out = [];
  while (out.length < n && left.some(({ line }) => line.length > 0)) {
    for (const { line, turns } of left) {
      out.push(...line.splice(0, Math.min(turns, n - out.length)));
    }
  }
  return out;
}
//== tests
serve({ w: [1, 2, 3, 4, 5], a: [10], b: [20, 21] }, {}, 99)
serve({ w: [1, 2, 3, 4, 5], a: [10, 11] }, { w: 3 }, 99)
serve({ w: [1, 2, 3, 4, 5], a: [10, 11] }, { w: 3 }, 4)
serve({ a: [], b: [7] }, {}, 5)
serve({}, {}, 5)
serve({ a: [1, 2] }, {}, 0)
