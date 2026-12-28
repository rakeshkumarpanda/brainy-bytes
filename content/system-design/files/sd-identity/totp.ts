// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "totp" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node totp.ts (Node.js 22.18 or newer).

// The six digits in an authenticator app: a shared secret, the clock and one HMAC (RFC 6238).
import { createHmac, timingSafeEqual } from "node:crypto";

const SECRET = "12345678901234567890";                        // the test secret of the RFC, never use it

function code(secret: string, step: number, digits = 6): string {
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(step));
  const h = createHmac("sha1", secret).update(counter).digest();
  const start = h[h.length - 1] & 15;                         // the last half byte says where to look
  const number = h.readUInt32BE(start) & 0x7fffffff;
  return String(number % 10 ** digits).padStart(digits, "0");
}

const stepAt = (second: number) => Math.floor(second / 30);

console.log("test vector of the RFC at 59 s:", code(SECRET, stepAt(59), 8));

let used = -1;

function same(a: string, b: string): boolean {
  return a.length === b.length && timingSafeEqual(Buffer.from(a), Buffer.from(b));
}

function check(typed: string, now: number): boolean {
  for (const step of [stepAt(now), stepAt(now) - 1]) {        // now, or one step late
    if (step > used && same(typed, code(SECRET, step))) {
      used = step;                                            // each code opens the door once
      return true;
    }
  }
  return false;
}

const phone = code(SECRET, stepAt(1000));
console.log("the app shows", phone, "at second 1000");
console.log("typed at 1010:", check(phone, 1010));
console.log("the same code again at 1012:", check(phone, 1012));
const late = code(SECRET, stepAt(1030));
console.log("a code from 1030, typed at 1055:", check(late, 1055));
console.log("a code from 1000, typed at 1100:", check(phone, 1100));
