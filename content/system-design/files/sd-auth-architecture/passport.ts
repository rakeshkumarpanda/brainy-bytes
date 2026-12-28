// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "passport" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node passport.ts (Node.js 22.18 or newer).

// Who is asking, on whose behalf, and for which service? A small letter that is rewritten at each step.
import { createHmac, timingSafeEqual } from "node:crypto";

type Letter = { from: string; to: string; user: string; scope: string[]; exp: number };
type Message = { body: string; seal: Buffer };

const KEYS: Record<string, string> = { gateway: "g", orders: "o", prices: "p" };      // one key for each sender, toys here
const CALLERS: Record<string, string[]> = { orders: ["gateway"], prices: ["orders"], payments: ["orders"] };

const sealOf = (sender: string, body: string) => createHmac("sha256", KEYS[sender]).update(body).digest();

function letter(sender: string, to: string, user: string, scope: string[], now: number): Message {
  const body = JSON.stringify({ from: sender, to, user, scope, exp: now + 60 });
  return { body, seal: sealOf(sender, body) };
}

function accept(me: string, needs: string, { body, seal }: Message, now: number): string {
  const c: Letter = JSON.parse(body);
  if (!timingSafeEqual(seal, sealOf(c.from, body))) return "refused: seal";
  if (c.to !== me) return "refused: written to " + c.to;
  if (!CALLERS[me].includes(c.from)) return `refused: ${c.from} may not call ${me}`;
  if (now >= c.exp) return "refused: too old";
  if (!c.scope.includes(needs)) return "refused: no right for " + needs;
  return `ok, ${c.from} asks for ${c.user}`;
}

const first = letter("gateway", "orders", "asha", ["orders.read", "pay"], 0);
console.log("orders:              ", accept("orders", "orders.read", first, 1));
const second = letter("orders", "payments", "asha", ["pay"], 1);      // a new letter with fewer rights
console.log("payments:            ", accept("payments", "pay", second, 2));
console.log("the first one reused:", accept("payments", "pay", first, 2));
console.log("prices tries to pay: ", accept("payments", "pay", letter("prices", "payments", "asha", ["pay"], 2), 3));
console.log("a changed name:      ", accept("payments", "pay", { ...second, body: second.body.replace("asha", "ben") }, 3));
console.log("two minutes later:   ", accept("payments", "pay", second, 121));
