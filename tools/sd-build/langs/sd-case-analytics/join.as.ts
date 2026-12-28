//== starter
type Part = { count: number; sum: number; max: number; boxes: number[] };

function join(parts: Part[]): [average: number, largest: number, p95: number] {
  // your code here
  return [0, 0, 0];
}
//== solution
type Part = { count: number; sum: number; max: number; boxes: number[] };

function join(parts: Part[]): [average: number, largest: number, p95: number] {
  const edges = [10, 50, 100, 500, 1000];
  const add = (pick: (part: Part) => number) => parts.reduce((total, part) => total + pick(part), 0);
  const count = add((part) => part.count);
  const average = add((part) => part.sum) / count;
  const p95 = edges.find((_, i) => add((part) => part.boxes[i]) * 100 >= 95 * count)!;
  return [Math.round(average * 10) / 10, Math.max(...parts.map((part) => part.max)), p95];
}
//== tests
join([{ count: 900, sum: 36000, max: 90, boxes: [0, 800, 900, 900, 900] }, { count: 100, sum: 24000, max: 700, boxes: [0, 0, 0, 90, 100] }])
join([{ count: 10, sum: 50, max: 9, boxes: [10, 10, 10, 10, 10] }])
join([{ count: 0, sum: 0, max: 0, boxes: [0, 0, 0, 0, 0] }, { count: 4, sum: 1000, max: 400, boxes: [0, 1, 2, 4, 4] }])
