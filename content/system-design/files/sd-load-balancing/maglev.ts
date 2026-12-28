// 2.1 Load balancers, proxies and gateways
// Program "maglev" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node maglev.ts (Node.js 22.18 or newer).

// The Maglev lookup table, with the small example of the paper: 3 backends, 7 slots.
const M = 7;
const prefs: Record<string, { offset: number; skip: number }> = {      // of each backend
  B0: { offset: 3, skip: 4 },
  B1: { offset: 0, skip: 2 },
  B2: { offset: 3, skip: 1 },
};

function build(backends: string[]): string[] {
  const table: string[] = new Array(M).fill("");           // an empty text means that the slot is free
  const next = new Map(backends.map(b => [b, 0]));         // how far each backend is in its wish list
  let filled = 0;
  while (true) {
    for (const b of backends) {                            // they take turns
      const { offset, skip } = prefs[b];
      let wish = next.get(b)!;
      while (table[(offset + wish * skip) % M] !== "") {   // already taken, go to the next wish
        wish += 1;
      }
      table[(offset + wish * skip) % M] = b;
      next.set(b, wish + 1);
      filled += 1;
      if (filled === M) return table;
    }
  }
}

const slots = Array.from({ length: M }, (_, i) => i);
const row = (cells: (string | number)[]) => cells.map(c => String(c).padStart(3)).join(" ");

for (const [b, { offset, skip }] of Object.entries(prefs)) {
  console.log(b, `wants the slots [${slots.map(j => (offset + j * skip) % M).join(", ")}]`);
}
const full = build(["B0", "B1", "B2"]);
const less = build(["B0", "B2"]);
console.log("slot        ", row(slots));
console.log("all three   ", row(full));
console.log("without B1  ", row(less));
console.log("changed although B1 was not there:", slots.filter(i => full[i] !== less[i] && full[i] !== "B1").length);
