// 6.7 Resilience: when the neighbours are in trouble
// Program "shuffle" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node shuffle.ts (Node.js 22.18 or newer).

// Shuffle sharding: how many hands are there, and how much do two hands share?
function comb(n: number, k: number): number {
  let hands = 1;
  for (let i = 1; i <= k; i++) hands = (hands * (n - k + i)) / i;
  return hands;
}

/** Chance that another random hand shares exactly k servers with mine. */
function overlap(servers: number, hand: number, k: number): number {
  return (comb(hand, k) * comb(servers - hand, hand - k)) / comb(servers, hand);
}

for (const [servers, hand] of [[8, 2], [20, 4], [100, 5], [2048, 4]]) {
  const hands = comb(servers, hand).toLocaleString("en-US");
  const chances = [0, 1, 2].map((k) => (100 * overlap(servers, hand, k)).toFixed(2) + "%");
  console.log(`${servers} servers, ${hand} for each customer: ${hands} hands`);
  console.log("   shares 0, 1, 2 ... with me:", chances.join("  "), " all:", `1 in ${hands}`);
}

const customers = 1000;
console.log("one bad customer among", customers, "on 8 servers takes down with him");
console.log("   everybody on all servers:", customers - 1);
console.log("   four fixed pairs        :", Math.round((customers - 1) / 4));
console.log("   hands of two            : about", Math.round((customers - 1) / comb(8, 2)));
