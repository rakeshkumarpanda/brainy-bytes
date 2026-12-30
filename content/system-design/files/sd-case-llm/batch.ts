// 8.12 Design an LLM gateway and the path to the GPU
// Program "batch" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node batch.ts (Node.js 22.18 or newer).

// Six requests, a machine with three places. Each request needs as many steps as its answer has words.
const need: Record<string, number> = { a: 2, b: 9, c: 3, d: 2, e: 4, f: 2 };
const PLACES = 3;

type Result = { ready: Record<string, number>; steps: number };

function wholeGroups(): Result {                          // a new group starts when everybody in the old one is ready
  const ready: Record<string, number> = {};
  const names = Object.keys(need);
  let now = 0;
  for (let i = 0; i < names.length; i += PLACES) {
    const group = names.slice(i, i + PLACES);
    for (const n of group) ready[n] = now + need[n];
    now += Math.max(...group.map((n) => need[n]));
  }
  return { ready, steps: now };
}

function stepByStep(): Result {                           // after each step the free places are given away again
  const ready: Record<string, number> = {};
  const line = Object.keys(need);
  const busy = new Map<string, number>();
  let now = 0;
  while (line.length > 0 || busy.size > 0) {
    while (line.length > 0 && busy.size < PLACES) {
      const n = line.shift()!;
      busy.set(n, need[n]);
    }
    now += 1;
    for (const [n, left] of busy) {
      if (left > 1) {
        busy.set(n, left - 1);
      } else {
        ready[n] = now;
        busy.delete(n);
      }
    }
  }
  return { ready, steps: now };
}

const sum = (numbers: Record<string, number>) => Object.values(numbers).reduce((a, b) => a + b, 0);

for (const [name, plan] of [["whole_groups", wholeGroups], ["step_by_step", stepByStep]] as const) {
  const { ready, steps } = plan();
  const inOrder = Object.keys(ready).sort().map((n) => `${n}: ${ready[n]}`);
  console.log(name, `{${inOrder.join(", ")}}`);
  console.log("  steps:", steps, " places in use:", Math.round(100 * sum(need) / (steps * PLACES)), "percent",
    " average wait:", (sum(ready) / 6).toFixed(1));
}
