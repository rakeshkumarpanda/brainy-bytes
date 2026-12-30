// 8.11 Design a distributed key value store
// Program "merkle" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node merkle.ts (Node.js 22.18 or newer).

// Two copies of 4,096 keys. Three keys differ. How much must be sent to find them?
import { createHash } from "node:crypto";

const h = (text: string) => createHash("sha256").update(text).digest("hex").slice(0, 16);
const one = new Map(Array.from({ length: 4096 }, (_, n) => [`cart:${n}`, `value ${n}`]));
const two = new Map(one);
two.set("cart:77", "old value").set("cart:3001", "old value");
two.delete("cart:1500");
const LEAVES = 256;

type Tree = { levels: string[][]; boxes: string[][] };

function tree(data: Map<string, string>): Tree {                     // level 0 is the top, the last level has 256 boxes
  const boxes: string[][] = Array.from({ length: LEAVES }, () => []);
  for (const key of [...data.keys()].sort()) {
    boxes[Number(BigInt("0x" + h(key)) % BigInt(LEAVES))].push(key + "=" + data.get(key));
  }
  let level = boxes.map((box) => h(box.join("|")));
  const levels = [level];
  while (level.length > 1) {
    const below = level;
    level = Array.from({ length: below.length / 2 }, (_, i) => h(below[2 * i] + below[2 * i + 1]));
    levels.unshift(level);
  }
  return { levels, boxes };
}

const a = tree(one), b = tree(two);
let look = [0], bad: number[] = [], asked = 0;                        // begin with the single number at the top
for (const [depth, level] of a.levels.entries()) {
  asked += look.length;
  bad = look.filter((i) => level[i] !== b.levels[depth][i]);
  console.log(`level ${depth}: ${look.length} numbers compared, ${bad.length} differ`);
  look = bad.flatMap((i) => [2 * i, 2 * i + 1]);
}
const sent = bad.reduce((sum, i) => sum + a.boxes[i].length, 0);
console.log("numbers compared in all:", asked, " keys sent:", sent, "of", one.size);
const found = new Set<string>();
for (const i of bad) {
  const onlyInOne = a.boxes[i].filter((line) => !b.boxes[i].includes(line));
  const onlyInTwo = b.boxes[i].filter((line) => !a.boxes[i].includes(line));
  for (const line of [...onlyInOne, ...onlyInTwo]) found.add(line.split("=")[0]);
}
console.log("the difference:", [...found].sort());
