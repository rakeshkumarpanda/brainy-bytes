// 7.3 Changing code and settings safely
// Program "flags" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node flags.ts (Node.js 22.18 or newer).

// Who gets the new checkout? The same person must get the same answer each time, on every server.
import { createHash } from "node:crypto";

function bucket(flag: string, user: string): number {                 // a number from 0 to 99 that never changes
  const hash = createHash("sha256").update(`${flag}:${user}`).digest("hex");
  return Number(BigInt("0x" + hash) % 100n);
}

function isOn(flag: string, user: string, percent: number): boolean {
  return bucket(flag, user) < percent;
}

const users = Array.from({ length: 2000 }, (_, i) => `u${i + 1}`);
const few = users.slice(0, 5).map(u => [u, bucket("new-checkout", u)]);
console.log("buckets for new-checkout:", JSON.stringify(Object.fromEntries(few)));

const group = (flag: string, percent: number): Set<string> => new Set(users.filter(u => isOn(flag, u, percent)));
const inBoth = (a: Set<string>, b: Set<string>): number => [...a].filter(u => b.has(u)).length;

let before = new Set<string>();
for (const percent of [1, 5, 25, 100, 0]) {
  const now = group("new-checkout", percent);
  const lost = before.size - inBoth(before, now);
  console.log(`${String(percent).padStart(3)} percent: ${String(now.size).padStart(4)} users on, `
    + `${String(lost).padStart(4)} of the earlier ones lost it`);
  before = now;
}

const a = group("new-checkout", 5);
const b = group("new-search", 5);
console.log("in both 5 percent groups, name of the flag in the hash:", inBoth(a, b));
const c = group("", 5);
const d = group("", 5);
console.log("in both 5 percent groups, only the user in the hash   :", inBoth(c, d));
