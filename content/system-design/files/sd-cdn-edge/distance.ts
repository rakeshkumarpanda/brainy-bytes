// 2.3 CDNs and the edge
// Program "distance" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node distance.ts (Node.js 22.18 or newer).

// The least time that light in a glass fibre needs, there and back. Nothing can beat these numbers.
const kmPerMs = 200;                    // light in glass travels about 200,000 km in a second
const roundTrips = 3;                   // TCP, TLS 1.3 and the request itself

const places: [string, number][] = [["same city", 50], ["next country", 800], ["across an ocean", 6000], ["other side of the world", 17000]];
for (const [place, km] of places) {
  const rtt = 2 * km / kmPerMs;
  const distance = km.toLocaleString("en-US").padStart(6);
  const ms = (time: number) => time.toFixed(1).padStart(6);
  console.log(`${place.padEnd(24)} ${distance} km   round trip ${ms(rtt)} ms   first byte ${ms(rtt * roundTrips)} ms`);
}
