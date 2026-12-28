// 2.4 Object and blob storage
// Program "scrub" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node scrub.ts (Node.js 22.18 or newer).

// Silent damage: a bit flips on a disk, nobody notices, and a patrol finds and repairs it.
import { crc32 } from "node:zlib";

type Copy = { data: Buffer; sum: number };

const write = (text: string): Copy => ({ data: Buffer.from(text), sum: crc32(text) });
const healthy = (copy: Copy): boolean => crc32(copy.data) === copy.sum;

const disks = [write("salary 5000"), write("salary 5000"), write("salary 5000")];
disks[0].data[7] ^= 0b0000100;                          // one single bit on disk 0 changes
console.log("disk 0 now says:", disks[0].data.toString());

function carelessRead(): string {
  return disks[0].data.toString();
}

function carefulRead(): string | null {
  for (const [number, copy] of disks.entries()) {
    if (healthy(copy)) return `${copy.data} (from disk ${number})`;
  }
  return null;
}

function patrol(): number {
  const good = disks.find(healthy);
  if (!good) throw new Error("no healthy copy is left");
  const bad = disks.filter((copy) => !healthy(copy));
  for (const copy of bad) copy.data = Buffer.from(good.data);
  return bad.length;
}

console.log("no check:       ", carelessRead());
console.log("with a checksum:", carefulRead());
console.log("patrol repaired:", patrol());
console.log("after the patrol:", carefulRead());
