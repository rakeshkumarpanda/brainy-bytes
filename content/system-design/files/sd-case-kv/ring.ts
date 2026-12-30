// 8.11 Design a distributed key value store
// Program "ring" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node ring.ts (Node.js 22.18 or newer).

// Six machines share 96 equal pieces of the ring. Who holds which key, and what moves when a seventh machine comes?
import { createHash } from "node:crypto";

const PIECES = 96, N = 3;
const piece = (key: string) => Number(BigInt("0x" + createHash("md5").update(key).digest("hex")) % BigInt(PIECES));
const names = ["A", "B", "C", "D", "E", "F"];
const owner = Array.from({ length: PIECES }, (_, p) => names[p % 6]);     // every machine starts with 16 pieces

function homes(p: number): string[] {                         // walk clockwise until three DIFFERENT machines are found
  const found: string[] = [];
  while (found.length < N) {
    const name = owner[p % PIECES];
    if (!found.includes(name)) found.push(name);
    p++;
  }
  return found;
}

for (const key of ["cart:mia", "cart:tom", "cart:ana"]) {
  console.log(key, "is in piece", piece(key), "with copies on", homes(piece(key)));
}

for (let i = 0; i < Math.floor(PIECES / 7); i++) {             // G takes one piece in turn from each of the others
  const giver = names[i % 6];
  let p = i * 7;
  while (owner[p % PIECES] !== giver) p++;
  owner[p % PIECES] = "G";
}
const count = (name: string) => owner.filter((n) => n === name).length;
console.log("pieces now:", Object.fromEntries([...names, "G"].map((name) => [name, count(name)])));
console.log("the first copy moved for", Math.round(100 * count("G") / PIECES), "percent of the keys");
