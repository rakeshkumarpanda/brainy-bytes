//@note The machines are numbered from 0 to 7, so a plain list of eight numbers does the work of the Counter. The last four bytes of the md5 are enough for the remainder of a division by 8.
import { createHash } from "node:crypto";

const MACHINES = 8;
const machine = (key: string) => createHash("md5").update(key).digest().readUInt32BE(12) % MACHINES;

// writes in one second: 7,000 for ordinary channels, one each, and 3,000 for one channel with a famous match
const ordinary = Array.from({ length: 7000 }, (_, i) => `channel-${i}`);
//@ An assumed limit of one machine for this example.
const LIMIT = 2000;  // what one machine can take in a second

for (const pieces of [1, 4, 16, 64]) {
  const load: number[] = Array(MACHINES).fill(0);
  for (const channel of ordinary) load[machine(channel)]++;
  //@ The salt. Piece number n modulo pieces.
  for (let n = 0; n < 3000; n++) load[machine(`final#${n % pieces}`)]++;
  //@ On how many machines the pieces have landed.
  const touched = new Set(Array.from({ length: pieces }, (_, p) => machine(`final#${p}`))).size;
  const top = Math.max(...load);
  console.log(`${String(pieces).padStart(3)} pieces: fullest machine ${String(top).padStart(5)} writes ${top > LIMIT ? "too much" : "fine    "}`,
    `reading the channel asks ${pieces} keys on ${touched} machines`);
}
