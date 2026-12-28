// 6.5 Multi-tenancy: many customers on one system
// Program "fair" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node fair.ts (Node.js 22.18 or newer).

// One worker, one big customer and two small ones. Who waits how long?
type Job = [second: number, tenant: string];

const jobs: Job[] = [...Array.from({ length: 12 }, (): Job => [0, "whale"]), [1, "asha"], [1, "ben"], [2, "asha"]];

function run(jobs: Job[], fair: boolean): Map<string, number[]> {
  const todo = [...jobs].sort((a, b) => a[0] - b[0]);
  const waits = new Map<string, number[]>();
  const lines = new Map<string, Job[]>();                     // one waiting line for each tenant
  for (let now = 0; todo.length > 0 || lines.size > 0; now++) {               // each job takes one second
    while (todo.length > 0 && todo[0][0] <= now) {
      const job = todo.shift()!;
      const name = fair ? job[1] : "all";
      lines.set(name, [...(lines.get(name) ?? []), job]);
    }
    if (lines.size === 0) continue;
    const [name, [[start, tenant], ...rest]] = [...lines][0];                 // the tenant whose turn it is
    waits.set(tenant, [...(waits.get(tenant) ?? []), now - start]);
    lines.delete(name);
    if (rest.length > 0) lines.set(name, rest);               // back to the end of the round
  }
  return waits;
}

for (const [name, fair] of [["one line for all", false], ["one line for each", true]] as const) {
  console.log(name);
  for (const [tenant, w] of run(jobs, fair)) {
    const average = w.reduce((sum, seconds) => sum + seconds, 0) / w.length;
    console.log(`   ${tenant.padEnd(5)} waits [${w.join(", ")}], on average ${average.toFixed(1)} s`);
  }
}
