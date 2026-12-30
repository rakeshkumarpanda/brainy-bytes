// 7.1 Observability: seeing inside a running system
// Program "hist" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node hist.ts (Node.js 22.18 or newer).

// Three servers report how long their requests took. What is the p99 of all of them together?

/** The value that q percent of the requests do not exceed. */
function p(values: number[], q: number): number {
  return values.toSorted((a, b) => a - b)[Math.ceil((q / 100) * values.length) - 1];
}

const many = (n: number, ms: number): number[] => Array(n).fill(ms);
const busy = [...many(980, 20), ...many(20, 900)];       // 1,000 requests, 2 percent are very slow
const calm = [...many(99, 15), 40];                      // 100 requests
const idle = [...many(99, 15), 30];                      // 100 requests
const servers = [busy, calm, idle];

const each = servers.map((s) => p(s, 99));
console.log("p99 of each server :", each);
console.log("average of the p99s:", Math.round(each.reduce((a, b) => a + b) / 3));
console.log("p99 of all requests:", p(servers.flat(), 99));

const bounds = [25, 50, 100, 500, 1000];                 // each server only counts how many requests were at most this slow
const count = (values: number[]) => bounds.map((b) => values.filter((v) => v <= b).length);

const counts = servers.map(count);
const total = bounds.map((_, i) => counts.reduce((sum, server) => sum + server[i], 0));
console.log(`buckets added up   : {${bounds.map((b, i) => `${b}: ${total[i]}`).join(", ")}}`);
const rank = 0.99 * total[total.length - 1];
const i = total.findIndex((n) => n >= rank);
const below = total[i - 1], low = bounds[i - 1];
const guess = low + ((bounds[i] - low) * (rank - below)) / (total[i] - below);
console.log(`p99 from buckets   : between ${low} and ${bounds[i]} ms, estimated ${guess.toFixed(0)}`);
