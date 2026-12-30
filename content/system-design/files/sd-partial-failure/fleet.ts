// 4.1 The trouble with distributed systems
// Program "fleet" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node fleet.ts (Node.js 22.18 or newer).

// How often is everything healthy at the same time? One machine is down 0.1 percent of the time.
const down = 0.001;
const percent = (share: number) => (100 * share).toFixed(2) + "%";
console.log("machines   all healthy   something is broken   broken on average");
for (const n of [1, 10, 100, 1000, 10000]) {
  const allOk = (1 - down) ** n;
  console.log(`${String(n).padStart(8)}   ${percent(allOk).padStart(11)}   ${percent(1 - allOk).padStart(19)}   ${(n * down).toFixed(3).padStart(17)}`);
}

// the same question for one request that must touch several machines, one after the other
console.log();
for (const touched of [1, 5, 20]) {
  console.log(`a request that needs ${String(touched).padStart(2)} machines succeeds ${percent((1 - down) ** touched)} of the time`);
}
