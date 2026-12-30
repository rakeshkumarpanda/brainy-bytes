// 4.2 Time, order and unique ids
// Program "snowflake" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node snowflake.js (Node.js 22 or newer).

// A maker of ids in the way of Snowflake: 41 bits of time, 10 bits of machine, 12 bits of counter.
const EPOCH = 1_700_000_000_000;  // our own year zero, in milliseconds

class Maker {
  last = -1;
  n = 0;

  constructor(machine) {
    this.machine = machine;
  }

  make(now) {
    if (now < this.last) throw new Error(`the clock went back by ${this.last - now} ms, no id`);
    if (now === this.last) {
      this.n++;
      if (this.n === 4096) throw new Error("4096 ids in one millisecond, wait for the next");
    } else {
      this.last = now;
      this.n = 0;
    }
    return BigInt(now - EPOCH) << 22n | BigInt(this.machine) << 12n | BigInt(this.n);
  }
}

function read(id) {
  return `time ${id >> 22n}, machine ${id >> 12n & 1023n}, counter ${id & 4095n}`;
}

const m = new Maker(7);
const t = EPOCH + 5;
for (const now of [t, t, t + 1]) {
  const x = m.make(now);
  console.log(`${String(x).padStart(12)} = ${read(x)}`);
}
const other = new Maker(8).make(t + 1);
console.log(`${String(other).padStart(12)} = ${read(other)}   from machine 8`);
try {
  m.make(t - 20);
} catch (error) {
  console.log("refused:", (error ).message);
}
console.log("years until 41 bits are used up:", (2 ** 41 / 1000 / 86400 / 365.25).toFixed(1));
console.log("ids per second from one machine, at most:", 4096 * 1000);
