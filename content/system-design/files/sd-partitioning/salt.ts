// 3.6 Partitioning and sharding
// Program "salt" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node salt.ts (Node.js 22.18 or newer).

import { createHash } from "node:crypto";

const MACHINES = 8;
const machine = (key: string) => createHash("md5").update(key).digest().readUInt32BE(12) % MACHINES;

// writes in one second: 7,000 for ordinary channels, one each, and 3,000 for one channel with a famous match
const ordinary = Array.from({ length: 7000 }, (_, i) => `channel-${i}`);
const LIMIT = 2000;  // what one machine can take in a second

for (const pieces of [1, 4, 16, 64]) {
  const load: number[] = Array(MACHINES).fill(0);
  for (const channel of ordinary) load[machine(channel)]++;
  for (let n = 0; n < 3000; n++) load[machine(`final#${n % pieces}`)]++;
  const touched = new Set(Array.from({ length: pieces }, (_, p) => machine(`final#${p}`))).size;
  const top = Math.max(...load);
  console.log(`${String(pieces).padStart(3)} pieces: fullest machine ${String(top).padStart(5)} writes ${top > LIMIT ? "too much" : "fine    "}`,
    `reading the channel asks ${pieces} keys on ${touched} machines`);
}
