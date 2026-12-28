// 2.6 Rate limiting and load shedding
// Program "shed" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node shed.ts (Node.js 22.18 or newer).

// A server that can do 100 requests per second. Three kinds of requests, and the load grows.
const CAPACITY = 100;

type Kind = [name: string, requests: number];

const kinds: Kind[] = [["pay", 20], ["browse", 50], ["report", 30]];     // requests per second on a normal day

function blind(load: Kind[]): number[] {
  const total = load.reduce((sum, [, n]) => sum + n, 0);
  const share = Math.min(1, CAPACITY / total);          // everybody loses the same part
  return load.map(([, n]) => Math.round(n * share));
}

function byImportance(load: Kind[]): number[] {
  let left = CAPACITY;
  return load.map(([, n]) => {                          // the list is sorted, the most important first
    const now = Math.min(n, left);
    left -= now;
    return now;
  });
}

const show = (numbers: number[]): string => `[${numbers.join(", ")}]`;

console.log("load   wanted pay/browse/report   refuse blindly   refuse the least important");
for (const times of [1, 1.5, 2, 4]) {
  const load = kinds.map(([name, n]): Kind => [name, Math.round(n * times)]);
  const wanted = load.map(([, n]) => n);
  console.log(`x${String(times).padEnd(4)}  ${show(wanted).padEnd(26)} ${show(blind(load)).padEnd(16)} ${show(byImportance(load))}`);
}
