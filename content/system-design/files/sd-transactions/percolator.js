// 4.5 Isolation anomalies and distributed transactions
// Program "percolator" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node percolator.js (Node.js 22 or newer).

// Transactions over a plain key value store. No coordinator remembers anything, the cells remember it all.

/** Each key has three columns: data (by start time), lock, and write (commit time -> start time). */
class Store {
  data = new Map();
  lock = new Map();
  write = new Map();
  clock = 0;

  now() {                              // the oracle: every number once, always larger
    this.clock += 1;
    return this.clock;
  }

  put(column, key, time, value) {
    if (!column.has(key)) column.set(key, new Map());
    column.get(key).set(time, value);
  }

  get(key, at) {
    const lock = this.lock.get(key);
    if (lock && lock.start <= at) this.clean(key, lock);     // somebody left a lock behind, find out what became of it
    const writes = this.write.get(key) ?? new Map();
    const times = [...writes.keys()].filter(commit => commit <= at);
    if (times.length === 0) return undefined;
    return this.data.get(key)?.get(writes.get(Math.max(...times)));
  }

  clean(key, { start, primary }) {
    const done = [...this.write.get(primary) ?? []].find(([, s]) => s === start);
    if (done) {                                // the primary was committed: roll forward
      this.put(this.write, key, done[0], start);
      console.log(`   (a reader finishes ${key} for a dead client)`);
    } else {                                   // not committed: take everything back
      console.log(`   (a reader takes back the lock on ${key})`);
      if (this.lock.get(primary)?.start === start) this.lock.delete(primary);
    }
    this.lock.delete(key);
  }
}

class Client {
  changes = {};

  constructor(store) {
    this.store = store;
    this.start = store.now();
  }

  commit(dies) {
    const { store, start } = this;
    const keys = Object.keys(this.changes);
    for (const k of keys) {                    // phase 1: lock and write, but nobody sees it
      const newer = [...store.write.get(k)?.keys() ?? []].some(commit => commit > start);
      if (newer || store.lock.has(k)) {
        for (const u of keys) if (store.lock.get(u)?.start === start) store.lock.delete(u);
        return "conflict, try again";
      }
      store.lock.set(k, { start, primary: keys[0] });
      store.put(store.data, k, start, this.changes[k]);
    }
    if (dies === "before") return "client dies before the commit point";
    const at = store.now();
    for (const [i, k] of keys.entries()) {     // phase 2: the first key decides everything
      store.put(store.write, k, at, start);
      store.lock.delete(k);
      if (i === 0 && dies === "after") return "client dies right after the commit point";
    }
    return `committed at ${at}`;
  }
}

const s = new Store();

function transfer(amount, dies) {
  const t = new Client(s);
  const a = s.get("asha", t.start) ?? 0, b = s.get("bilal", t.start) ?? 0;
  t.changes = { asha: a - amount, bilal: b + amount };
  return t.commit(dies);
}

function look() {
  const at = s.now();
  return `asha ${s.get("asha", at)}, bilal ${s.get("bilal", at)}`;
}

const first = new Client(s);
first.changes = { asha: 100, bilal: 100 };
console.log("open accounts:", first.commit(), "|", look());
console.log("transfer 30:  ", transfer(30), "|", look());
console.log("transfer 20:  ", transfer(20, "before"));
console.log("  ", look());
console.log("transfer 10:  ", transfer(10, "after"));
console.log("  ", look());
const x = new Client(s), y = new Client(s);
x.changes = { asha: 1 };
y.changes = { asha: 2 };
console.log("two at once:  ", x.commit(), "and", y.commit());
