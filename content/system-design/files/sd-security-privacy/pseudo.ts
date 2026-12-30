// 7.8 Security and privacy architecture
// Program "pseudo" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node pseudo.ts (Node.js 22.18 or newer).

// Is a hashed phone number still a phone number? And what does a secret key change?
import { createHash, createHmac, randomBytes } from "node:crypto";

const plainHash = (phone: string): string => createHash("sha256").update(phone).digest("hex").slice(0, 16);

const KEY = randomBytes(32);                                 // kept in the key service, not beside the data

function token(phone: string, purpose: string): string {
  return createHmac("sha256", KEY).update(`${purpose}:${phone}`).digest("hex").slice(0, 16);
}

/** Tries all possible endings of the number until the hash is the wanted one. */
function search(wanted: string): string | undefined {
  for (let i = 0; i < 100_000; i++) {
    const phone = `+91 98765 ${String(i).padStart(5, "0")}`;
    if (plainHash(phone) === wanted) return phone;
  }
}

const customer = "+91 98765 43210";
const start = performance.now();
const found = search(plainHash(customer));
console.log("plain hash, last five digits unknown: found again:", found === customer, "| under one second:", performance.now() - start < 1000);
console.log("with a secret key, the same search finds it:", search(token(customer, "stats")) !== undefined);
console.log("same person, same purpose, same token:", token(customer, "stats") === token(customer, "stats"));
console.log("same person, two purposes, same token:", token(customer, "stats") === token(customer, "support"));

const RULES: [RegExp, string][] = [[/[\w.+-]+@[\w-]+\.[\w.]+/g, "<email>"], [/\+\d[\d ]{8,}\d/g, "<phone>"]];
const clean = (line: string): string => RULES.reduce((text, [pattern, name]) => text.replace(pattern, name), line);
for (const line of ["order 17 paid by asha@mail.example", "call +91 98765 43210 about order 17", "note: Asha lives above the bakery"]) {
  console.log("log:", clean(line));
}
