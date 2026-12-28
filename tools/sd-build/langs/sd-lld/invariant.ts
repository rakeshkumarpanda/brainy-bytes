//@note Math.random of JavaScript takes no seed, so the program brings a small generator of its own, called mulberry32. With a seed the same fault can be found again.
//@varies The random numbers are others than those of Python, so the forgetful lot loses its spot in another step. The conclusion is the same.
// Random cars come and go. After every step we check the rule that must always be true.
function seeded(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

class Lot {
  all: Set<string>;
  free: string[];
  used = new Map<string, string>();

  constructor(names: string[]) {
    this.all = new Set(names);
    this.free = [...names];
  }

  enter(plate: string): boolean {
    if (this.used.has(plate) || this.free.length === 0) return false;
    this.used.set(plate, this.free.pop()!);
    return true;
  }

  leave(plate: string): boolean {
    const spot = this.used.get(plate);
    if (spot === undefined) return false;
    this.used.delete(plate);
    this.free.push(spot);
    return true;
  }
}

class ForgetfulLot extends Lot {                     // one check is missing
  enter(plate: string): boolean {
    if (this.free.length === 0) return false;
    this.used.set(plate, this.free.pop()!);
    return true;
  }
}

function broken(lot: Lot): string | null {
  const places = [...lot.free, ...lot.used.values()];
  const different = new Set(places);
  if (places.length !== different.size) return "a spot is there twice";
  if (different.size !== lot.all.size) return "a spot is lost";
  return null;
}

function firstFault(Kind: typeof Lot, seed: number, steps = 1000): string {
  const dice = seeded(seed), lot = new Kind(["S1", "M1", "L1"]);
  for (let n = 1; n <= steps; n++) {
    const what = dice() < 0.5 ? "enter" : "leave";
    const plate = "ABCD"[Math.floor(dice() * 4)];
    lot[what](plate);
    const fault = broken(lot);
    if (fault) return `step ${n}, ${what} ${plate}: ${fault}`;
  }
  return `${steps} steps without a fault`;
}

for (const Kind of [Lot, ForgetfulLot]) console.log(Kind.name.padEnd(13), firstFault(Kind, 7));
