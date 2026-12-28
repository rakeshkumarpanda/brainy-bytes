// 1.2 Networking that changes designs
// Program "calls" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node calls.ts (Node.js 22.18 or newer).

// A checkout page makes six calls. Each needs some milliseconds and the results of other calls.
const calls: { name: string; ms: number; needs: string[] }[] = [
  { name: "user", ms: 20, needs: [] },             // needs: the calls that must be ready first
  { name: "cart", ms: 30, needs: ["user"] },
  { name: "stock", ms: 40, needs: ["cart"] },
  { name: "prices", ms: 25, needs: ["cart"] },
  { name: "tax", ms: 15, needs: ["prices"] },
  { name: "recommend", ms: 60, needs: ["user"] },
];

const done = new Map<string, number>();
const pad = (ms: number) => String(ms).padStart(3);
for (const { name, ms, needs } of calls) {
  const start = Math.max(0, ...needs.map(n => done.get(n)!));     // wait for the slowest thing it needs
  done.set(name, start + ms);
  console.log(`${name.padEnd(10)} starts at ${pad(start)} ms, ready at ${pad(start + ms)} ms`);
}
const inARow = calls.reduce((sum, call) => sum + call.ms, 0);
console.log(`one after another ${inARow} ms, as early as possible ${Math.max(...done.values())} ms`);
