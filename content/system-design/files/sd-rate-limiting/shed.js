// 2.6 Rate limiting and load shedding
// Program "shed" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node shed.js (Node.js 22 or newer).

// A server that can do 100 requests per second. Three kinds of requests, and the load grows.
const CAPACITY = 100;

const kinds = [["pay", 20], ["browse", 50], ["report", 30]];     // requests per second on a normal day

function blind(load) {
  const total = load.reduce((sum, [, n]) => sum + n, 0);
  const share = Math.min(1, CAPACITY / total);          // everybody loses the same part
  return load.map(([, n]) => Math.round(n * share));
}

function byImportance(load) {
  let left = CAPACITY;
  return load.map(([, n]) => {                          // the list is sorted, the most important first
    const now = Math.min(n, left);
    left -= now;
    return now;
  });
}

const show = (numbers) => `[${numbers.join(", ")}]`;

console.log("load   wanted pay/browse/report   refuse blindly   refuse the least important");
for (const times of [1, 1.5, 2, 4]) {
  const load = kinds.map(([name, n]) => [name, Math.round(n * times)]);
  const wanted = load.map(([, n]) => n);
  console.log(`x${String(times).padEnd(4)}  ${show(wanted).padEnd(26)} ${show(blind(load)).padEnd(16)} ${show(byImportance(load))}`);
}
