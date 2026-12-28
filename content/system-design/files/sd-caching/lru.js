// 2.2 Caching patterns and failures
// Program "lru" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node lru.js (Node.js 22 or newer).

// An LRU cache in a few lines. The Map keeps the order, the oldest entry is at the front.
class LRU {
  constructor(size) {
    this.size = size;
    this.data = new Map();
  }

  get(key) {
    if (!this.data.has(key)) return null;
    const value = this.data.get(key);
    this.data.delete(key);
    this.data.set(key, value);
    return value;
  }

  put(key, value) {
    this.data.delete(key);
    this.data.set(key, value);
    if (this.data.size > this.size) {
      const old = this.data.keys().next().value;
      this.data.delete(old);
      return old;
    }
    return null;
  }
}

const cache = new LRU(3);
for (const key of "A B C A D E A".split(" ")) {
  if (cache.get(key) === null) {
    const thrown = cache.put(key, "page " + key);
    console.log(key, "miss", "  throws out", thrown ?? "nothing", "  now", [...cache.data.keys()].join(" "));
  } else {
    console.log(key, "hit ", "                    now", [...cache.data.keys()].join(" "));
  }
}
