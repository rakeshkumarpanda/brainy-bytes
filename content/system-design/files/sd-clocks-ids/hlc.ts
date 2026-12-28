// 4.2 Time, order and unique ids
// Program "hlc" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node hlc.ts (Node.js 22.18 or newer).

// A hybrid clock: as close to the wall clock as possible, and never out of order.
type Stamp = [l: number, c: number];

class Hybrid {
  readonly error: number;
  private l = 0;
  private c = 0;

  constructor(error: number) {
    this.error = error;
  }

  /** A local event, or a message leaves. */
  now(trueTime: number): Stamp {
    const wall = trueTime + this.error;
    if (wall > this.l) {
      this.l = wall;
      this.c = 0;
    } else {
      this.c++;
    }
    return [this.l, this.c];
  }

  /** A message with a stamp comes in. */
  receive(trueTime: number, [ml, mc]: Stamp): Stamp {
    const wall = trueTime + this.error;
    const largest = Math.max(wall, this.l, ml);
    if (largest === this.l && largest === ml) this.c = Math.max(this.c, mc) + 1;
    else if (largest === this.l) this.c++;
    else if (largest === ml) this.c = mc + 1;
    else this.c = 0;
    this.l = largest;
    return [this.l, this.c];
  }
}

const before = (x: Stamp, y: Stamp) => x[0] < y[0] || (x[0] === y[0] && x[1] < y[1]);

const a = new Hybrid(0), b = new Hybrid(-100);         // the clock of B is 100 ms behind
const s1 = a.now(1000);
console.log("true 1000  A writes            wall", 1000, " stamp", s1);
const s2 = b.receive(1020, s1);
console.log("true 1020  B hears of it       wall", 1020 - 100, "  stamp", s2);
const s3 = b.now(1050);
console.log("true 1050  B writes            wall", 1050 - 100, "  stamp", s3);
const s4 = b.now(1130);
console.log("true 1130  B writes again      wall", 1130 - 100, " stamp", s4);
const right = before(s1, s2) && before(s2, s3) && before(s3, s4);
const walls = [1000, 920, 950, 1030].every((wall, i, all) => i === 0 || all[i - 1] < wall);
console.log("in the right order:", right, "| by the wall clocks it would be:", walls);
