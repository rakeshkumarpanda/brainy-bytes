//@note The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed.
//@varies The random numbers of TypeScript are others than those of Python, so an average can differ by a few tenths of a round and the conclusion is the same.
// A piece of news spreads by gossip: each round, everybody who knows it tells a few others at random.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

/** Choose some different machines out of n. */
function sample(n: number, count: number, random: () => number): number[] {
  const chosen: number[] = [];
  while (chosen.length < count) {
    const one = Math.floor(random() * n);
    if (!chosen.includes(one)) chosen.push(one);
  }
  return chosen;
}

function rounds(n: number, fanout: number, lost: number, random: () => number): number {
  const knows = new Array<boolean>(n).fill(false);
  knows[0] = true;
  const informed = [0];                        // the same news as a list: the machines that know it
  let count = 0;
  while (informed.length < n) {
    //@ Only those who knew it before this round may tell it. The new ones stand behind them in the list.
    const tellers = informed.length;
    for (let i = 0; i < tellers; i++) {
      for (const other of sample(n, fanout, random)) {
        if (random() >= lost && !knows[other]) {
          knows[other] = true;
          informed.push(other);
        }
      }
    }
    count += 1;
  }
  return count;
}

console.log("machines   rounds, 3 each   rounds, half of all messages lost   messages for one machine per round");
for (const n of [10, 100, 1000, 10_000]) {
  const random = mulberry32(3);
  let clean = 0, noisy = 0;
  for (let i = 0; i < 20; i++) clean += rounds(n, 3, 0, random) / 20;
  for (let i = 0; i < 20; i++) noisy += rounds(n, 3, 0.5, random) / 20;
  console.log(String(n).padStart(8), clean.toFixed(1).padStart(14), noisy.toFixed(1).padStart(22), "3".padStart(30));
}

console.log("everybody asks everybody, 1000 machines:", 1000 * 999, "messages per round");
