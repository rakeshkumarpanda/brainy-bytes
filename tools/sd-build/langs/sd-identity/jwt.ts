//@note Buffer knows base64url, so no padding has to be handled. timingSafeEqual does the work of compare_digest and only accepts two values of the same length. In a project take the package jose.
//@varies JSON.stringify writes no spaces, so the second part of the token is a little shorter.
// A signed token by hand. Anybody can read it, but nobody without the key can change it.
import { createHmac, timingSafeEqual } from "node:crypto";

type Claims = { iss: string; aud: string; sub: string; exp: number };

const KEY = "a long random secret that only the server knows";

const b64 = (text: string) => Buffer.from(text).toString("base64url");
const unb64 = (text: string) => Buffer.from(text, "base64url").toString();
const seal = (text: string) => createHmac("sha256", KEY).update(text).digest("base64url");

function sign(claims: Claims): string {
  const body = b64('{"alg":"HS256","typ":"JWT"}') + "." + b64(JSON.stringify(claims));
  return body + "." + seal(body);
}

function same(a: string, b: string): boolean {
  return a.length === b.length && timingSafeEqual(Buffer.from(a), Buffer.from(b));
}

function check(token: string, now: number, issuer: string, audience: string): string {
  const [head, payload, sig] = token.split(".");
  if (JSON.parse(unb64(head)).alg !== "HS256") return "refused: method";    // we decide the method, not the token
  if (!same(sig, seal(`${head}.${payload}`))) return "refused: seal";
  const c: Claims = JSON.parse(unb64(payload));                             // only now do we believe the content
  if (c.iss !== issuer || c.aud !== audience) return "refused: not from there or not for us";
  if (now >= c.exp) return "refused: too old";
  return `welcome ${c.sub}`;
}

const token = sign({ iss: "login.shop", aud: "orders", sub: "asha", exp: 1600 });
const [head, payload, sig] = token.split(".");
console.log("three parts of", head.length, payload.length, sig.length, "characters");
console.log("anybody can read:", unb64(payload));

const changed = b64(unb64(payload).replace("asha", "root"));
const unsigned = b64('{"alg":"none"}') + "." + changed + ".";
const visits: [what: string, token: string, now: number, audience: string][] = [
  ["as it is", token, 1000, "orders"],
  ["changed name", `${head}.${changed}.${sig}`, 1000, "orders"],
  ["without a seal", unsigned, 1000, "orders"],
  ["at another service", token, 1000, "payments"],
  ["later", token, 1700, "orders"],
];
for (const [what, t, now, audience] of visits) {
  console.log(what.padEnd(18), check(t, now, "login.shop", audience));
}
