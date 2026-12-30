//@note Node.js has no random generator with a seed, so mulberry32 is written out, a well known small one. Numbers in TypeScript have no fixed length, so >>> 0 keeps the lowest 32 bits, as the & does in Python.
//@varies The random bytes of this version are others than those of Python, so the blocks by content are cut at other places. The blocks of equal size give the same numbers, and the conclusion is the same.
// Cut a file into blocks in two ways, put one byte in at the front, and see how much must be sent again.
import { createHash } from "node:crypto";

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return (t ^ (t >>> 14)) >>> 0;
  };
}

const dice = mulberry32(1);
const file = Buffer.from(Array.from({ length: 60_000 }, () => dice() & 255));
const gear = Array.from({ length: 256 }, dice);            // one random number for each possible byte

type Cut = (data: Buffer) => Buffer[];

const fixed: Cut = (data) => {
  const parts: Buffer[] = [], size = 2048;
  //@ The usual way: a cut after every 2,048 bytes.
  for (let i = 0; i < data.length; i += size) parts.push(data.subarray(i, i + size));
  return parts;
};

const byContent: Cut = (data) => {
  const parts: Buffer[] = [], low = 512, high = 8192;
  let start = 0, h = 0;
  for (const [i, byte] of data.entries()) {
    //@ The sliding number. Old bytes are pushed out on the left, so only the last 32 count.
    h = ((h << 1) + gear[byte]) >>> 0;                     // only the last 32 bytes have a say
    const length = i + 1 - start;
    //@ Cut where the first eleven bits are zero, but not too early and not too late.
    if ((length >= low && h >>> 21 === 0) || length === high) {       // true for about 1 of 2,048 places
      parts.push(data.subarray(start, i + 1));
      start = i + 1;
    }
  }
  if (start < data.length) parts.push(data.subarray(start));
  return parts;
};

const sha256 = (part: Buffer) => createHash("sha256").update(part).digest("hex");

function again(cut: Cut, old: Buffer, now: Buffer): string {
  const known = new Set(cut(old).map(sha256));
  const parts = cut(now);
  const fresh = parts.filter((part) => !known.has(sha256(part)));
  return `${parts.length} blocks, ${fresh.length} to send, ${fresh.reduce((sum, part) => sum + part.length, 0)} bytes`;
}

const front = file.subarray(0, 30_000), back = file.subarray(30_000);
const changes = {
  "one byte at the front": Buffer.concat([Buffer.from("X"), file]),
  "ten bytes in the middle": Buffer.concat([front, Buffer.from("0123456789"), back]),
  "one byte replaced": Buffer.concat([front, Buffer.from("X"), back.subarray(1)]),
};
for (const [name, now] of Object.entries(changes)) {
  console.log(name);
  console.log("   equal size:", again(fixed, file, now));
  console.log("   by content:", again(byContent, file, now));
}
