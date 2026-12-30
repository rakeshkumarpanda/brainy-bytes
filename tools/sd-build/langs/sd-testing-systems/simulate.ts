//@note The random numbers come from mulberry32, a small generator with a seed, because Math.random cannot start from a seed. Fake timers, as in node:test, move the clock in the same way as this program does.
//@varies The random numbers are others than those of Python. Here 13 of the 300 worlds are wrong, and the first of them has the seed 6. The diary shows the same mistake, payment 2 comes for the second time after payment 3.
// A whole small world in one program: a client, a bank, and a network that loses, delays and doubles. One seed rules it.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

type Event = { time: number; to: "client" | "bank"; kind: "pay" | "take" | "done"; payment: number };

function world(seed: number, rememberAll = false, log: string[] = []): number {
  const random = mulberry32(seed);
  const events: Event[] = [];
  const seen = new Set<number>(), confirmed = new Set<number>();
  let clock = 0, balance = 100, last = 0;

  function send(to: Event["to"], kind: Event["kind"], payment: number): void {
    const chance = random();
    const copies = chance < 0.02 ? 0 : chance < 0.98 ? 1 : 2;      // lost, delivered, or delivered twice
    for (let i = 0; i < copies; i++) {
      events.push({ time: clock + 0.01 + random() * 0.89, to, kind, payment });
    }
  }

  function later(seconds: number, payment: number): void {
    events.push({ time: clock + seconds, to: "client", kind: "pay", payment });
  }

  for (const payment of [1, 2, 3]) later(payment, payment);        // three payments of 10
  while (events.length > 0 && clock < 60) {
    events.sort((a, b) => a.time - b.time);
    const { time, to, kind, payment } = events.shift()!;           // the clock jumps to the next event
    clock = time;
    log.push(`${clock.toFixed(2).padStart(6)} s  ${to.padEnd(6)} ${kind} ${payment}`);
    if (kind === "pay" && !confirmed.has(payment)) {
      send("bank", "take", payment);
      later(2, payment);                                           // no answer after two seconds: once more
    } else if (kind === "done") {
      confirmed.add(payment);
    } else if (kind === "take") {
      const known = rememberAll ? seen.has(payment) : payment === last;
      if (!known) balance -= 10;
      seen.add(payment);
      last = payment;
      send("client", "done", payment);
    }
  }
  return balance;
}

const SEEDS = 300;
const seeds = [...Array(SEEDS).keys()];
const bad = seeds.filter((s) => world(s) !== 70);
console.log(`the bank remembers the last payment: ${bad.length} of ${SEEDS} worlds are wrong, first seed ${bad[0]}`);
const diary: string[] = [];
console.log("seed", bad[0], "again:", world(bad[0], false, diary), "and again:", world(bad[0]));
for (const line of diary.filter((d) => d.includes("take"))) console.log(line);
console.log("the bank remembers all payments:", seeds.filter((s) => world(s, true) !== 70).length, "wrong");
