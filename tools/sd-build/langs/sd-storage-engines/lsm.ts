//@note The memtable is a Map and the flush sorts it by the key. The standard library has no search by halving, so the function search does it by hand. A value of null is the tombstone.
// A small LSM tree: a memtable, sorted files, reading from new to old, and a merge.
type Value = string | null;
type Entry = [key: number, value: Value];

const LIMIT = 4;                                 // entries in the memtable
const GONE = null;                               // the tombstone

const sortedFile = (table: Map<number, Value>): Entry[] => [...table].sort(([a], [b]) => a - b);

function search(file: Entry[], key: number): Entry | undefined {
  let low = 0, high = file.length;
  while (low < high) {                           // halving, because the file is sorted
    const middle = Math.floor((low + high) / 2);
    if (file[middle][0] < key) low = middle + 1;
    else high = middle;
  }
  return file[low]?.[0] === key ? file[low] : undefined;
}

class Tree {
  memtable = new Map<number, Value>();
  files: Entry[][] = [];                         // newest first, each a sorted list of entries
  written = 0;                                   // entries written to disk, for the write amplification

  put(key: number, value: Value): void {
    this.memtable.set(key, value);
    if (this.memtable.size === LIMIT) {
      this.files.unshift(sortedFile(this.memtable));
      this.written += LIMIT;
      this.memtable = new Map();
    }
  }

  get(key: number): [Value, number] {
    if (this.memtable.has(key)) return [this.memtable.get(key)!, 0];
    for (const [i, file] of this.files.entries()) {
      const entry = search(file, key);
      if (entry) return [entry[1], i + 1];
    }
    return [null, this.files.length];
  }

  compact(): void {
    // oldest first, so newer values overwrite
    const newest = new Map(this.files.toReversed().flat());
    const alive = sortedFile(newest).filter(([, value]) => value !== GONE);
    this.files = [alive];
    this.written += alive.length;
  }
}

const t = new Tree();
[5, 9, 2, 7,  5, 1, 8, 2,  9, 3, 5, 6].forEach((key, i) => t.put(key, `v${i + 1}`));
for (const key of [7, 4, 6]) t.put(key, key !== 4 ? GONE : "v13");
t.put(8, "v14");

for (const file of t.files) console.log(JSON.stringify(file));
for (const key of [8, 1, 7, 100]) {
  const [value, looked] = t.get(key);
  console.log(`get ${key}: ${value}, ${looked} files opened`);
}
t.compact();
console.log("after compaction:", JSON.stringify(t.files[0]));
console.log("get 1:", JSON.stringify(t.get(1)), " entries written for 16 puts:", t.written);
