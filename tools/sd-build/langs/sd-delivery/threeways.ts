//@note The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed. Its random numbers are others than those of Python, and the seed 24 was chosen because it gives the same counts as in the text.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

type Way = "save the place first" | "work first" | "work first, remember ids";

/** Each event is worth 10 rupees. The worker may crash between its two steps. */
function run(way: Way, events = 1000, crash = 0.05, seed = 24): [number, number] {
  const random = mulberry32(seed);
  const seen = new Set<number>();
  let total = 0, deliveries = 0;
  for (let event = 0; event < events; event++) {
    while (true) {                               // until the place behind this event is saved
      deliveries += 1;
      const crashed = random() < crash;
      if (way === "save the place first") {
        if (!crashed) total += 10;
        break;                                   // the place is saved, whatever happened to the work
      }
      if (way === "work first" || !seen.has(event)) {
        total += 10;
        seen.add(event);                         // in one transaction with the work
      }
      if (!crashed) break;
    }
  }
  return [deliveries, total];
}

for (const way of ["save the place first", "work first", "work first, remember ids"] as const) {
  const [deliveries, total] = run(way);
  const off = total - 10_000;
  console.log(`${way.padEnd(25)} ${deliveries} deliveries  ${String(total).padStart(6)} rupees  off by ${off < 0 ? "" : "+"}${off}`);
}
