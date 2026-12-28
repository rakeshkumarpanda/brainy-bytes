// 4.2 Time, order and unique ids
// Program "vector" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node vector.ts (Node.js 22.18 or newer).

// Vector clocks: one counter for each participant. Now "neither knew of the other" becomes visible.
type Clock = Record<string, number>;
type Version = [clock: Clock, value: string];

const names = (a: Clock, b: Clock) => [...new Set([...Object.keys(a), ...Object.keys(b)])].sort();

function merge(a: Clock, b: Clock): Clock {
  return Object.fromEntries(names(a, b).map(k => [k, Math.max(a[k] ?? 0, b[k] ?? 0)]));
}

function compare(a: Clock, b: Clock): string {
  const less = names(a, b).every(k => (a[k] ?? 0) <= (b[k] ?? 0));
  const more = names(a, b).every(k => (a[k] ?? 0) >= (b[k] ?? 0));
  return less && more ? "the same" : less ? "before" : more ? "after" : "concurrent";
}

/** One key in a store that keeps every version it cannot put in order. */
class Basket {
  versions: Version[] = [];

  read(): [seen: Clock, values: string[]] {
    let seen: Clock = {};
    for (const [clock] of this.versions) seen = merge(seen, clock);
    return [seen, this.versions.map(([, value]) => value)];
  }

  write(me: string, seen: Clock, value: string): Clock {
    const clock = { ...seen, [me]: (seen[me] ?? 0) + 1 };
    this.versions = this.versions.filter(([old]) => compare(old, clock) !== "before");
    this.versions.push([clock, value]);
    return clock;
  }
}

const b = new Basket();
b.write("phone", {}, "milk");
console.log("phone writes milk:            ", b.versions);
const [seen] = b.read();                            // both devices read this version
b.write("phone", seen, "milk, tea");
console.log("phone adds tea:               ", b.versions);
b.write("laptop", seen, "milk, rice");              // the laptop did not know of the tea
console.log("laptop adds rice, unaware:");
for (const [clock, value] of b.versions) console.log("    ", clock, value);
console.log("the two are", compare(b.versions[0][0], b.versions[1][0]));
const [both] = b.read();
b.write("phone", both, "milk, tea, rice");          // a person or a program has put them together
console.log("after merging:                ", b.versions);
