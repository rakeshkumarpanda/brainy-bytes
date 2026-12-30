//@note A TypeScript Map remembers the order in which keys were added. Deleting a key and adding it again moves it to the back, so the Map does the work of the OrderedDict in the Python version.
// An LRU cache in a few lines. The Map keeps the order, the oldest entry is at the front.
class LRU<V> {
  readonly size: number;
  readonly data = new Map<string, V>();

  constructor(size: number) {
    this.size = size;
  }

  get(key: string): V | null {
    if (!this.data.has(key)) return null;
    const value = this.data.get(key)!;
    //@ Out and in again: the key was used just now, so it goes to the back.
    this.data.delete(key);
    this.data.set(key, value);
    return value;
  }

  put(key: string, value: V): string | null {
    this.data.delete(key);
    this.data.set(key, value);
    if (this.data.size > this.size) {
      //@ The first key of the Map was not used for the longest time.
      const old = this.data.keys().next().value!;
      this.data.delete(old);
      return old;
    }
    return null;
  }
}

const cache = new LRU<string>(3);
for (const key of "A B C A D E A".split(" ")) {
  if (cache.get(key) === null) {
    const thrown = cache.put(key, "page " + key);
    console.log(key, "miss", "  throws out", thrown ?? "nothing", "  now", [...cache.data.keys()].join(" "));
  } else {
    console.log(key, "hit ", "                    now", [...cache.data.keys()].join(" "));
  }
}
