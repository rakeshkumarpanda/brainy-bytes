// 8.5 Design nearby search and ride hailing
// Program "geohash" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node geohash.ts (Node.js 22.18 or newer).

// From two numbers to one short word: the geohash of a place, and the edge where the trick fails.
const LETTERS = "0123456789bcdefghjkmnpqrstuvwxyz";          // 32 letters, so each one stands for 5 bits

function geohash(lat: number, lon: number, length = 6): string {
  const bits = Math.floor(length * 5 / 2);                   // half of the bits for each direction
  const x = Math.floor((lon + 180) / 360 * 2 ** bits);       // which column of the world, counted from the west
  const y = Math.floor((lat + 90) / 180 * 2 ** bits);        // which row, counted from the south
  const columns = x.toString(2).padStart(bits, "0"), rows = y.toString(2).padStart(bits, "0");
  let mixed = "", out = "";
  for (let i = 0; i < bits; i++) mixed += columns[i] + rows[i];
  for (let i = 0; i < mixed.length; i += 5) out += LETTERS[parseInt(mixed.slice(i, i + 5), 2)];
  return out;
}

console.log("cafe".padEnd(22), geohash(12.9712, 77.6050));
console.log("bank, 60 m away".padEnd(22), geohash(12.9716, 77.6054));
console.log("park, 3 km away".padEnd(22), geohash(12.9760, 77.5790));
console.log("Mysuru, 130 km away".padEnd(22), geohash(12.2958, 76.6394));

console.log("two doors of one shop", geohash(12.9712, 77.60741), geohash(12.9712, 77.60743));
