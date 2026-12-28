// 4.5 Isolation anomalies and distributed transactions
// Program "spanner" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node spanner.js (Node.js 22 or newer).

// Two shards, stamps from honest clocks, and a reader who wants one moment everywhere.
const E_MS = 4;                                // each clock may be wrong by this much

class Shard {
  prepared = null;
  last = 0;                                    // the latest stamp that this shard has given out

  constructor(value) {
    this.versions = [{ stamp: 0, value }];
  }

  /** Promise, and name a stamp that is later than everything this shard has given out. */
  prepare(now, value) {
    this.last = Math.max(this.last, now) + 1;
    this.prepared = { stamp: this.last, value };
    return this.last;
  }

  commit(stamp) {
    if (!this.prepared) throw new Error("nothing was prepared");
    this.versions.push({ stamp, value: this.prepared.value });
    this.prepared = null;
    this.last = Math.max(this.last, stamp);
  }

  read(at) {
    if (this.prepared && this.prepared.stamp <= at) return null;     // something may still get a stamp before this moment
    return this.versions.findLast(v => v.stamp <= at).value;
  }
}

const delhi = new Shard(100), london = new Shard(100);
let real = 1000;                               // the true time in ms, nobody knows this number exactly
const p1 = delhi.prepare(real + 2, 70), p2 = london.prepare(real - 3, 130);
console.log("proposed stamps: delhi", p1, " london", p2);
const latest = real + 3 + E_MS;                // the coordinator's clock is 3 ms ahead, plus the error
const stamp = Math.max(p1, p2, latest);
console.log("commit stamp:", stamp);
console.log("a reader asks for the moment 1005 now:", delhi.read(1005), london.read(1005), "(both must wait)");
while (real + 3 - E_MS <= stamp) real += 1;    // commit wait
console.log("answer to the client at true time", real, "after waiting", real - 1000, "ms");
delhi.commit(stamp);
london.commit(stamp);
for (const at of [999, 1006, 1007, 1020]) {
  const a = delhi.read(at) ?? 0, b = london.read(at) ?? 0;
  console.log(`read at ${at}: delhi ${String(a).padStart(3)}  london ${String(b).padStart(3)}  sum ${a + b}`);
}
