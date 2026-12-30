// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "squeeze" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node squeeze.ts (Node.js 22.18 or newer).

// Sixty measurements of one server, one for each second. We keep one line for the minute. What survives?
const repeat = (value: number, times: number): number[] => Array(times).fill(value);
const sum = (v: number[]) => v.reduce((a, b) => a + b, 0);

const times = [...repeat(20, 57), 900, 950, 980];     // milliseconds: three seconds of this minute were terrible
console.log("average:", (sum(times) / 60).toFixed(1), " largest:", Math.max(...times));

// Two servers with different load. The average of the averages is wrong, and so is the average of percentiles.
const busy = [...repeat(100, 900), ...repeat(300, 100)], quiet = [...repeat(10, 9), 2000];
const avg = (v: number[]) => sum(v) / v.length;
const p99 = (v: number[]) => v.toSorted((a, b) => a - b)[Math.ceil(v.length * 0.99) - 1];
console.log("average of two averages:", (avg(busy) + avg(quiet)) / 2, "  true average:", avg([...busy, ...quiet]).toFixed(1));
console.log("average of two p99:     ", (p99(busy) + p99(quiet)) / 2, "  true p99:", p99([...busy, ...quiet]));

// Counts in fixed boxes can be added, for any number of servers and minutes.
const edges = [10, 25, 50, 100, 250, 500, 1000, 2500];
const boxes = (v: number[]) => edges.map((edge) => v.filter((x) => x <= edge).length);     // how many are at most 10, at most 25, ...
const quietBoxes = boxes(quiet);
const both = boxes(busy).map((n, i) => n + quietBoxes[i]);
const need = Math.ceil(both[both.length - 1] * 0.99);
console.log("p99 from added boxes: at most", edges.find((_, i) => both[i] >= need), "ms");
