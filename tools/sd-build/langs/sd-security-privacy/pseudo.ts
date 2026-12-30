//@note The hash and the token with a key come from the module node:crypto.
// Is a hashed phone number still a phone number? And what does a secret key change?
import { createHash, createHmac, randomBytes } from "node:crypto";

//@ A plain hash. Everybody can compute it.
const plainHash = (phone: string): string => createHash("sha256").update(phone).digest("hex").slice(0, 16);

//@ The key makes the difference. It must not lie in the same database.
const KEY = randomBytes(32);                                 // kept in the key service, not beside the data

function token(phone: string, purpose: string): string {
  //@ The purpose goes in as well, so each use gets its own tokens.
  return createHmac("sha256", KEY).update(`${purpose}:${phone}`).digest("hex").slice(0, 16);
}

/** Tries all possible endings of the number until the hash is the wanted one. */
function search(wanted: string): string | undefined {
  //@ All 100,000 possible endings are tried.
  for (let i = 0; i < 100_000; i++) {
    const phone = `+91 98765 ${String(i).padStart(5, "0")}`;
    if (plainHash(phone) === wanted) return phone;
  }
}

const customer = "+91 98765 43210";
const start = performance.now();
const found = search(plainHash(customer));
console.log("plain hash, last five digits unknown: found again:", found === customer, "| under one second:", performance.now() - start < 1000);
//@ The same search against a token with a key.
console.log("with a secret key, the same search finds it:", search(token(customer, "stats")) !== undefined);
console.log("same person, same purpose, same token:", token(customer, "stats") === token(customer, "stats"));
console.log("same person, two purposes, same token:", token(customer, "stats") === token(customer, "support"));

//@ Simple patterns for the log.
const RULES: [RegExp, string][] = [[/[\w.+-]+@[\w-]+\.[\w.]+/g, "<email>"], [/\+\d[\d ]{8,}\d/g, "<phone>"]];
const clean = (line: string): string => RULES.reduce((text, [pattern, name]) => text.replace(pattern, name), line);
for (const line of ["order 17 paid by asha@mail.example", "call +91 98765 43210 about order 17", "note: Asha lives above the bakery"]) {
  console.log("log:", clean(line));
}
