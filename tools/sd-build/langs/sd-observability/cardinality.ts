//@note The memory is what V8 reports as used heap after a garbage collection. The flag that opens gc to the program is set at the top.
//@varies One series costs about 700 bytes here in place of 900, because the names and labels are stored in a shorter form. So the description is about a quarter of the whole and not half of it. The number of series is the same, and the label for the user multiplies the memory by a hundred here too.
// What one label costs. A tiny metrics store keeps one counter with 60 values for each combination of labels.
import v8 from "node:v8";
import vm from "node:vm";

v8.setFlagsFromString("--expose-gc");
const gc: () => void = vm.runInNewContext("gc");

const shops = Array.from({ length: 20 }, (_, i) => `/api/v1/endpoint-${i}`);
const codes = ["200", "400", "404", "500", "503"];
const pods = Array.from({ length: 10 }, (_, i) => `orders-7c9f-${String(i).padStart(3, "0")}`);
//@ Only 100 users, so that the test fits into your computer.
const users = Array.from({ length: 100 }, (_, i) => `user-${String(i).padStart(6, "0")}`);     // only 100 of them, for this small test

type Labels = [name: string, values: string[]][];

function* product(labels: Labels): Generator<string[]> {
  if (labels.length === 0) {
    yield [];
    return;
  }
  const [name, values] = labels[labels.length - 1];
  for (const rest of product(labels.slice(0, -1))) {
    for (const value of values) yield [...rest, `${name}="${value}"`];
  }
}

function memory(): number {
  gc();
  return process.memoryUsage().heapUsed;
}

/** Create every series that these labels can produce and measure the memory. */
function store(labels: Labels): [number, number] {
  const before = memory();
  const series = new Map<string, number[]>();
  //@ Every combination of the values, one after another.
  for (const combination of product(labels)) {
    //@ The values of the last hour, 8 bytes each.
    series.set(combination.join(","), Array(60).fill(0));      // the last hour, one value per minute
  }
  const used = memory() - before;
  return [series.size, used];
}

const number = (n: number, width = 0) => n.toLocaleString("en-US").padStart(width);

store([["route", shops]]);                                     // once for nothing, so that all code is loaded
const labels: Labels = [];
let each = 0;
for (const [name, values] of [["route", shops], ["status", codes], ["pod", pods], ["user", users]] as Labels) {
  labels.push([name, values]);
  const [n, used] = store(labels);
  each = used / n;
  console.log(`+ ${name.padEnd(7)} ${number(values.length, 4)} values   ${number(n, 8)} series   about ${number(Math.round(used / 10_000) * 10, 8)} KB`);
}
console.log(`one series costs about ${Math.round(each / 100) * 100} bytes here`);
//@ The sum for a real shop, without building it.
const real = 20 * 5 * 10 * 1_000_000;
console.log(`with a million real users: ${number(real)} series, about ${(real * each / 1e12).toFixed(1)} TB`);
