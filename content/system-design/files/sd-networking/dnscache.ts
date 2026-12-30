// 1.2 Networking that changes designs
// Program "dnscache" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node dnscache.ts (Node.js 22.18 or newer).

// A resolver with a cache. Each lookup is (minute, name). The TTL says how long an answer may be kept.
const ttl = 5;                                   // minutes
const lookups: [number, string][] = [
  [0, "shop.example"], [1, "shop.example"], [3, "img.example"], [4, "shop.example"],
  [6, "shop.example"], [7, "img.example"], [12, "shop.example"],
];

const cache = new Map<string, number>();         // name -> minute the cached answer expires
let upstream = 0;
for (const [minute, name] of lookups) {
  const start = `minute ${String(minute).padStart(2)} ${name.padEnd(13)}`;
  const expires = cache.get(name);
  if (expires !== undefined && minute < expires) {
    console.log(`${start} from cache (expires at ${expires})`);
  } else {
    upstream += 1;
    cache.set(name, minute + ttl);
    console.log(`${start} asked the authoritative server`);
  }
}
console.log(`${upstream} of ${lookups.length} lookups left the resolver`);
