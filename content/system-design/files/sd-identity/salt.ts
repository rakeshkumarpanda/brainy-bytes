// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "salt" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node salt.ts (Node.js 22.18 or newer).

// Three users, two of them with the same password. What does somebody see who gets hold of the table?
import { createHash } from "node:crypto";

const people = [                                              // salts are random in real life, and much longer
  { name: "asha", password: "tea-and-rain-7", salt: "9f31" },
  { name: "ben", password: "sunshine", salt: "c07a" },
  { name: "carl", password: "sunshine", salt: "51de" },
];

function digest(text: string): string {
  return createHash("sha256").update(text).digest("hex").slice(0, 12);      // shortened, so that it fits on the page
}

console.log("without a salt");
for (const { name, password } of people) console.log(`  ${name.padEnd(5)} ${digest(password)}`);

const ready = new Set(["123456", "password", "sunshine"].map(digest));      // computed once, years ago
console.log("  one ready list opens:", people.filter((p) => ready.has(digest(p.password))).map((p) => p.name));

console.log("with a salt");
for (const { name, password, salt } of people) console.log(`  ${name.padEnd(5)} ${salt} ${digest(salt + password)}`);
console.log("  the ready list opens:", people.filter((p) => ready.has(digest(p.salt + p.password))).map((p) => p.name));

console.log("one letter changed:", digest("sunshine"), "and", digest("sunshinf"));
