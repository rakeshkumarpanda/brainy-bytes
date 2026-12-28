// 7.4 Changing data while the system runs
// Program "drill" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node drill.ts (Node.js 22.18 or newer).

// Two copies of a table with 4,096 rows. Which rows differ? We compare sums of whole ranges first.
import { createHash } from "node:crypto";

type Table = Map<number, string>;

const old: Table = new Map(Array.from({ length: 4096 }, (_, n) => [n, `person ${n}`]));
const fresh: Table = new Map(old);
fresh.set(1500, "person 15OO");                              // letters in place of zeros
fresh.set(1501, "");
fresh.delete(4000);
let asked = 0;

/** One short sum for many rows. In a database this is one question. */
function total(table: Table, low: number, high: number): string {
  const rows: string[] = [];
  for (let n = low; n < high; n++) rows.push(`${n}=${table.get(n) ?? "None"}`);
  return createHash("sha256").update(rows.join("|")).digest("hex").slice(0, 8);
}

function differ(low: number, high: number): number[] {
  asked++;
  if (total(old, low, high) === total(fresh, low, high)) return [];
  if (high - low === 1) return [low];
  const middle = Math.floor((low + high) / 2);
  return [...differ(low, middle), ...differ(middle, high)];
}

console.log("count of rows:", old.size, "and", fresh.size);
console.log("all in one sum:", total(old, 0, 4096), "and", total(fresh, 0, 4096));
const rows = differ(0, 4096);
console.log("different rows:", JSON.stringify(rows));
console.log("sums compared :", asked, "instead of", old.size, "rows sent over the network");
for (const n of rows) console.log(`  ${n}: ${JSON.stringify(old.get(n))} and ${JSON.stringify(fresh.get(n))}`);
