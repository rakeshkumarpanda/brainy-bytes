//== starter
function visits(floor: number, calls: number[]): [order: number[], way: number] {
  // your code here
  return [[], -1];
}
//== solution
function visits(floor: number, calls: number[]): [order: number[], way: number] {
  const waiting = [...new Set(calls)];
  const below = waiting.filter((f) => f < floor).sort((a, b) => b - a);
  const above = waiting.filter((f) => f > floor).sort((a, b) => a - b);
  const downFirst = below.length > 0 && (above.length === 0 || floor - below[0] <= above[0] - floor);
  const order = waiting.filter((f) => f === floor);
  order.push(...(downFirst ? [...below, ...above] : [...above, ...below]));
  let way = 0, at = floor;
  for (const f of order) {
    way += Math.abs(f - at);
    at = f;
  }
  return [order, way];
}
//== tests
visits(3, [5, 2, 8, 1])
visits(4, [7, 1, 5])
visits(5, [6, 4, 5, 6])
visits(2, [])
