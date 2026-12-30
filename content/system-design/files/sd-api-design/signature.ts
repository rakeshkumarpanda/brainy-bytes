// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "signature" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node signature.ts (Node.js 22.18 or newer).

// How a receiver checks that a webhook is real, whole and fresh. The sender and the receiver share a secret.
import { createHmac, timingSafeEqual } from "node:crypto";

const SECRET = "whsec_demo_only";

function seal(time: string, body: string): string {
  return createHmac("sha256", SECRET).update(`${time}.${body}`).digest("hex");   // the time is a part of what is signed
}

function sign(body: string, now: number): string {
  return `t=${now},v1=${seal(String(now), body)}`;
}

function same(a: string, b: string): boolean {                // takes equally long wherever the first difference is
  return a.length === b.length && timingSafeEqual(Buffer.from(a), Buffer.from(b));
}

const handled = new Set<string>();

function receive(header: string, body: string, eventId: string, now: number): string {
  const parts = Object.fromEntries(header.split(",").map((part) => part.split("=")));
  if (!same(seal(parts.t, body), parts.v1)) return "400 wrong signature";
  if (Math.abs(now - Number(parts.t)) > 300) return "400 too old";
  if (handled.has(eventId)) return "200 already handled";
  handled.add(eventId);
  return "200 put into the queue";
}

const body = '{"id":"evt_1","type":"order.paid","amount":500}';
const header = sign(body, 1000);
console.log(header.slice(0, 30) + "...");
console.log("the real one        :", receive(header, body, "evt_1", 1002));
console.log("sent again          :", receive(sign(body, 1060), body, "evt_1", 1061));
console.log("amount changed      :", receive(header, body.replaceAll("500", "900"), "evt_1", 1002));
console.log("one space added     :", receive(header, body.replaceAll(":", ": "), "evt_1", 1002));
console.log("replayed an hour on :", receive(header, body, "evt_1", 4600));
console.log("new time, old seal  :", receive(header.replace("t=1000", "t=4600"), body, "evt_1", 4600));
