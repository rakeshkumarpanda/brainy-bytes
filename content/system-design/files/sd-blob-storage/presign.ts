// 2.4 Object and blob storage
// Program "presign" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node presign.ts (Node.js 22.18 or newer).

// A signed address: the app writes a permission into the URL, and the store checks it without asking the app.
import { createHmac, timingSafeEqual } from "node:crypto";

const SECRET = "known to the app and the store only";

type SignedUrl = { method: string; key: string; max: number; expires: number; sig: string };

function sign(method: string, key: string, maxBytes: number, expires: number): string {
  const text = `${method} ${key} ${maxBytes} ${expires}`;
  return createHmac("sha256", SECRET).update(text).digest("hex").slice(0, 16);
}

function makeUrl(method: string, key: string, maxBytes: number, now: number, seconds: number): SignedUrl {
  const expires = now + seconds;
  return { method, key, max: maxBytes, expires, sig: sign(method, key, maxBytes, expires) };
}

function storeCheck(url: SignedUrl, method: string, size: number, now: number): string {
  const good = sign(method, url.key, url.max, url.expires);
  if (!timingSafeEqual(Buffer.from(good), Buffer.from(url.sig))) return "403 wrong signature";
  if (now > url.expires) return "403 too late";
  if (size > url.max) return "413 too large";
  return "200 stored";
}

const url = makeUrl("PUT", "users/17/cat.jpg", 5_000_000, 1000, 300);
console.log("signature", url.sig);
console.log("as agreed        ", storeCheck(url, "PUT", 2_000_000, 1100));
console.log("ten minutes later", storeCheck(url, "PUT", 2_000_000, 1600));
console.log("a huge file      ", storeCheck(url, "PUT", 9_000_000, 1100));
console.log("DELETE instead   ", storeCheck(url, "DELETE", 0, 1100));
console.log("other user's file", storeCheck({ ...url, key: "users/18/cat.jpg" }, "PUT", 2_000_000, 1100));
console.log("longer time      ", storeCheck({ ...url, expires: 9999 }, "PUT", 2_000_000, 1600));
