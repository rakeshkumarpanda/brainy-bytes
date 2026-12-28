//@note A text stands for the file. All letters here are ASCII, so a position in the text is the same as the position of a byte in the file. The table of places is a Map, which keeps the order in which the keys came.
// A key and value store in 40 lines: a log that only grows and a table of places in memory.
class Store {
  log: string;                                      // stands for the file on the disk
  readonly place = new Map<string, number>();       // key -> where its newest record begins

  constructor(log = "") {
    this.log = log;
    let at = 0;
    while (at < this.log.length) {                  // after a restart: read the whole log once
      const { key, value, after } = this.readRecord(at);
      this.remember(key, value, at);
      at = after;
    }
  }

  readRecord(at: number): { key: string; value: string; after: number } {
    const end = this.log.indexOf("\n", at);
    const [key, value] = this.log.slice(at, end).split("=");
    return { key, value, after: end + 1 };
  }

  remember(key: string, value: string, at: number): void {
    if (value === "") this.place.delete(key);       // an empty value is our tombstone
    else this.place.set(key, at);
  }

  set(key: string, value: string): void {
    const at = this.log.length;
    this.log += `${key}=${value}\n`;                // always at the end, never in the middle
    this.remember(key, value, at);
  }

  delete(key: string): void {
    this.set(key, "");
  }

  get(key: string): string | null {
    const at = this.place.get(key);
    return at === undefined ? null : this.readRecord(at).value;
  }

  merge(): Store {
    const fresh = new Store();
    for (const key of this.place.keys()) fresh.set(key, this.get(key)!);
    return fresh;
  }
}

const s = new Store();
s.set("asha", "Pune");
s.set("bilal", "Delhi");
s.set("asha", "Mumbai");
s.delete("bilal");
s.set("chen", "Goa");
console.log(s.log);
const places = (store: Store) => JSON.stringify(Object.fromEntries(store.place));
console.log("places:", places(s));
console.log("asha:", s.get("asha"), " bilal:", s.get("bilal"));

const again = new Store(s.log);                     // the program was stopped and starts again
console.log("after a restart:", places(again) === places(s));
const small = s.merge();
console.log("merged from", s.log.length, "to", small.log.length, "bytes:", JSON.stringify(small.log.trim().split("\n")));
