// 5.1 Logs, Kafka and brokers
// Program "moved" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node moved.ts (Node.js 22.18 or newer).

// How many keys move to another partition when the number of partitions changes?
function crc32(text: string): number {
  let crc = 0xffffffff;
  for (const byte of new TextEncoder().encode(text)) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
  }
  return ~crc >>> 0;                           // >>> 0 makes a positive number of it
}

const keys = Array.from({ length: 12_000 }, (_, n) => `order-${n}`);
const hashes = keys.map(crc32);

const moved = (old: number, now: number): number => hashes.filter(h => h % old !== h % now).length;

for (const [old, now] of [[6, 7], [6, 8], [6, 12]]) {
  console.log(`from ${old} to ${String(now).padStart(2)} partitions: ${(moved(old, now) / keys.length * 100).toFixed(0)}% of the keys move`);
}
