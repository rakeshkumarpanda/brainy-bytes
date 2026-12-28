//@note The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed.
//@varies The random numbers of TypeScript are others than those of Python, so the shares differ by about one percent and the conclusion is the same.
// Five servers, no leader. How often does the first try elect one, and how long is the gap?
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

/** Timers run out at random moments. Whoever is first asks for votes. */
function firstTry(low: number, high: number, travel: number, random: () => number): { elected: boolean; time: number } {
  const uniform = (from: number, to: number) => from + random() * (to - from);
  const timers = Array.from({ length: 5 }, () => uniform(low, high));
  const first = Math.min(...timers);
  const candidates = timers.filter(t => t <= first + travel);       // they had not heard of the first one yet
  const votes = candidates.map(() => 1);                            // each candidate votes for itself
  for (let voter = candidates.length; voter < 5; voter++) {
    //@ The question of every candidate travels for a random time. The one that arrives first gets the vote.
    const arrives = candidates.map(t => t + uniform(0.5, 1.5) * travel);
    votes[arrives.indexOf(Math.min(...arrives))] += 1;
  }
  return { elected: Math.max(...votes) >= 3, time: first + 2 * travel };
}

console.log("timer range     elected at the first try   average time");
for (const [low, high] of [[150, 150], [150, 155], [150, 175], [150, 200], [150, 300]]) {
  const random = mulberry32(7);
  const runs = Array.from({ length: 10_000 }, () => firstTry(low, high, 10, random));
  const good = runs.filter(r => r.elected).length / runs.length;
  const time = runs.reduce((sum, r) => sum + r.time, 0) / runs.length;
  console.log(`${low} to ${high} ms   ${((good * 100).toFixed(1) + "%").padStart(22)}   ${time.toFixed(0).padStart(9)} ms`);
}
