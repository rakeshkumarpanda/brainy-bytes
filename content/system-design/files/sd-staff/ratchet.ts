// 8.15 Staff level design
// Program "ratchet" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node ratchet.ts (Node.js 22.18 or newer).

// A ratchet turns in one direction only. The number of old calls may fall and may never rise again.
type Counts = Record<string, number>;

const allowed: Counts = { shop: 14, search: 6, billing: 9 };

function check(counted: Counts): boolean {
  let ok = true;
  for (const [team, now] of Object.entries(counted)) {
    const limit = allowed[team] ?? 0;
    if (now > limit) {
      ok = false;
      console.log(`  ${team}: ${now} old calls, allowed are ${limit}. Use the new login instead.`);
    } else if (now < limit) {
      allowed[team] = now;
      console.log(`  ${team}: ${limit} down to ${now}, and that is the new limit`);
    }
  }
  return ok;
}

const changes: [string, Counts][] = [
  ["shop moves five pages", { shop: 9, search: 6, billing: 9 }],
  ["search copies an old example", { shop: 9, search: 7, billing: 9 }],
  ["a new team starts with the old way", { shop: 9, search: 6, billing: 9, coupons: 1 }],
  ["billing is finished", { shop: 9, search: 6, billing: 0 }],
  ["shop goes back a little", { shop: 11, search: 6, billing: 0 }],
];
for (const [what, counted] of changes) {
  console.log(what);
  console.log(check(counted) ? "  merged" : "  stopped");
}
console.log("left:", Object.values(allowed).reduce((a, b) => a + b, 0), "of 29");
