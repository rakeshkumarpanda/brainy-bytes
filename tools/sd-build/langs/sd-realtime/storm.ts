//@note The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed.
//@varies The random numbers of TypeScript are others than those of Python, so the worst seconds differ a little and the conclusion is the same.
// A gateway with 60,000 open lines stops. How many clients knock in each second?
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

const random = mulberry32(7);
const clients = 60_000;

function worstSecond(spread: number): number {           // each client waits a random time before it comes back
  const seconds: number[] = new Array(spread).fill(0);
  for (let i = 0; i < clients; i++) seconds[Math.floor(random() * spread)] += 1;
  return Math.max(...seconds);
}

const show = (n: number) => n.toLocaleString("en-US");

console.log("all at once:      ", show(clients), "in the first second");
for (const spread of [5, 30, 120]) {
  const worst = show(worstSecond(spread)).padStart(6);
  console.log(`spread over ${String(spread).padStart(3)} s: ${worst} in the worst second, on average ${show(clients / spread)}`);
}
const logins = 2_000;                                    // what the login service can take in a second
console.log("time the login service needs in any case:", clients / logins, "s");
