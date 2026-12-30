// 7.1 Observability: seeing inside a running system
// Program "cardinality" in JavaScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node cardinality.js (Node.js 22 or newer).

// What one label costs. A tiny metrics store keeps one counter with 60 values for each combination of labels.
import v8 from "node:v8";
import vm from "node:vm";

v8.setFlagsFromString("--expose-gc");
const gc = vm.runInNewContext("gc");

const shops = Array.from({ length: 20 }, (_, i) => `/api/v1/endpoint-${i}`);
const codes = ["200", "400", "404", "500", "503"];
const pods = Array.from({ length: 10 }, (_, i) => `orders-7c9f-${String(i).padStart(3, "0")}`);
const users = Array.from({ length: 100 }, (_, i) => `user-${String(i).padStart(6, "0")}`);     // only 100 of them, for this small test

function* product(labels) {
  if (labels.length === 0) {
    yield [];
    return;
  }
  const [name, values] = labels[labels.length - 1];
  for (const rest of product(labels.slice(0, -1))) {
    for (const value of values) yield [...rest, `${name}="${value}"`];
  }
}

function memory() {
  gc();
  return process.memoryUsage().heapUsed;
}

/** Create every series that these labels can produce and measure the memory. */
function store(labels) {
  const before = memory();
  const series = new Map();
  for (const combination of product(labels)) {
    series.set(combination.join(","), Array(60).fill(0));      // the last hour, one value per minute
  }
  const used = memory() - before;
  return [series.size, used];
}

const number = (n, width = 0) => n.toLocaleString("en-US").padStart(width);

store([["route", shops]]);                                     // once for nothing, so that all code is loaded
const labels = [];
let each = 0;
for (const [name, values] of [["route", shops], ["status", codes], ["pod", pods], ["user", users]]) {
  labels.push([name, values]);
  const [n, used] = store(labels);
  each = used / n;
  console.log(`+ ${name.padEnd(7)} ${number(values.length, 4)} values   ${number(n, 8)} series   about ${number(Math.round(used / 10_000) * 10, 8)} KB`);
}
console.log(`one series costs about ${Math.round(each / 100) * 100} bytes here`);
const real = 20 * 5 * 10 * 1_000_000;
console.log(`with a million real users: ${number(real)} series, about ${(real * each / 1e12).toFixed(1)} TB`);
