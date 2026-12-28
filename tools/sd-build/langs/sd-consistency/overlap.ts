//@note The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed.
//@varies The random numbers of TypeScript are others than those of Python, so the counts differ a little and the conclusion is the same.
// Three copies, W = 2, R = 2. Quorums overlap, and still a later reader can see an older value.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

/** The writer sends version 1 to all copies, and the messages arrive one by one. A reads, and then B reads. */
function trial(repair: boolean, random: () => number): [a: number, b: number] {
  const time = () => 1 + Math.floor(random() * 100);          // 1 to 100 ms
  const arrives = [time(), time(), time()];

  function read(at: number, repaired: number[] = []): [asked: number[], value: number] {
    //@ To ask two of three copies is the same as to leave one out.
    const leftOut = Math.floor(random() * 3);
    const asked = [0, 1, 2].filter(c => c !== leftOut);
    return [asked, asked.some(c => arrives[c] <= at || repaired.includes(c)) ? 1 : 0];
  }

  const start = time();
  const [asked, a] = read(start);
  const fixed = repair && a === 1 ? asked : [];               // A writes the newest value back before it answers
  const [, b] = read(start + 5, fixed);
  return [a, b];
}

for (const repair of [false, true]) {
  const random = mulberry32(1);
  const seen = new Map<string, number>();
  for (let i = 0; i < 20_000; i++) {
    const [a, b] = trial(repair, random);
    const pair = `A ${a} then B ${b}`;
    seen.set(pair, (seen.get(pair) ?? 0) + 1);
  }
  const lines = [...seen].sort().map(([pair, n]) => `${pair}: ${n}`);
  console.log(repair ? "with repair:" : "plain quorum:", lines.join(", "));
}
