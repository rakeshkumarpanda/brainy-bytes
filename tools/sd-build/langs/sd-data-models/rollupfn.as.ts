//== starter
type Window = [count: number, low: number, high: number, total: number];

function rollup(points: [time: number, value: number][], seconds: number): Map<number, Window> {
  // your code here
  return new Map();
}

function average(windows: Map<number, Window>): number | null {
  // your code here
  return -1;
}
//== solution
type Window = [count: number, low: number, high: number, total: number];

function rollup(points: [time: number, value: number][], seconds: number): Map<number, Window> {
  const windows = new Map<number, Window>();
  for (const [time, value] of points) {
    const start = Math.floor(time / seconds) * seconds;
    const [count, low, high, total] = windows.get(start) ?? [0, value, value, 0];
    windows.set(start, [count + 1, Math.min(low, value), Math.max(high, value), total + value]);
  }
  return windows;
}

function average(windows: Map<number, Window>): number | null {
  if (windows.size === 0) return null;
  let sum = 0, points = 0;
  for (const [count, , , total] of windows.values()) {
    sum += total;
    points += count;
  }
  return Math.round(sum / points * 100) / 100;
}
//== tests
rollup([[0, 10], [30, 20], [75, 60]], 60)
average(rollup([[0, 10], [30, 20], [75, 60]], 60))
average(rollup([[5, 1], [6, 2], [7, 3], [100, 10]], 10))
average(new Map())
