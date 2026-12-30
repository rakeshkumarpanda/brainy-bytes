//@note The function randomBytes makes the number, and Math.random would be wrong here. The server reads the text of the cookie by hand. In a project take the package express-session with connect-redis.
// Sessions with a cookie: a random number in the browser, everything else on the server.
import { createHash, randomBytes } from "node:crypto";
import { once } from "node:events";
import { createServer } from "node:http";
import type { IncomingMessage, ServerResponse } from "node:http";
import { createClient } from "redis";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);
const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
const IDLE = 1800;                                              // half an hour without a request ends the session

function key(sid: string): string {                             // the store holds only a fingerprint of the number
  //@ If the store is stolen, the thief gets fingerprints and no usable numbers. A fast hash is fine here, since the number is random and cannot be guessed.
  return "sess:" + createHash("sha256").update(sid).digest("hex");
}

async function openSession(user: string): Promise<string> {
  //@ 32 random bytes. The function Math.random would be wrong here, because its numbers can be predicted.
  const sid = randomBytes(32).toString("base64url");            // 256 random bits
  await r.hSet(key(sid), { user });
  await r.expire(key(sid), IDLE);
  await r.sAdd(`sessions:${user}`, key(sid));
  return sid;
}

async function act(request: IncomingMessage, answer: ServerResponse): Promise<void> {
  const cookies = (request.headers.cookie ?? "").split("; ");
  const sid = cookies.find((cookie) => cookie.startsWith("__Host-sid="))?.slice("__Host-sid=".length);
  const user = sid ? await r.hGet(key(sid), "user") : null;
  if (sid && user) {
    //@ The idle clock starts again with each request.
    await r.expire(key(sid), IDLE);                             // still in use, so the half hour starts again
  }
  //@ A second lock beside SameSite for everything that changes something.
  if (request.method === "POST" && request.headers.origin !== "https://shop.example") {
    return say(answer, 403, { error: "foreign page" });
  }
  if (request.url === "/login") {                               // the password was checked before, see the login program
    //@ The number the browser came with is ignored.
    const fresh = await openSession("asha");                    // always a new number, never the one the browser came with
    return say(answer, 200, { hello: "asha" }, `__Host-sid=${fresh}; Path=/; Secure; HttpOnly; SameSite=Lax`);
  }
  if (!user) return say(answer, 401, { error: "please log in" });
  if (request.url === "/logout-everywhere") {
    await r.del([...await r.sMembers(`sessions:${user}`), `sessions:${user}`]);
    return say(answer, 200, { bye: user }, "__Host-sid=; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=0");
  }
  say(answer, 200, { "orders of": user });
}

function say(answer: ServerResponse, status: number, body: object, cookie?: string): void {
  if (cookie) answer.setHeader("Set-Cookie", cookie);
  answer.writeHead(status, { "Cache-Control": "no-store" }).end(JSON.stringify(body));
}

class Browser {
  sid: string;
  flags = "";

  constructor(sid = "") {
    this.sid = sid;
  }

  async go(method: string, path: string, origin = "https://shop.example"): Promise<string> {
    const headers = { cookie: `__Host-sid=${this.sid}`, origin, connection: "close" };
    const answer = await fetch(`http://127.0.0.1:${PORT}${path}`, { method, headers });
    const cookie = answer.headers.get("set-cookie");
    if (cookie) {
      const end = cookie.indexOf(";");
      this.sid = cookie.slice(cookie.indexOf("=") + 1, end);
      this.flags = cookie.slice(end + 1);
    }
    return `${answer.status} ${await answer.text()}`;
  }
}

const server = createServer(act);
await once(server.listen(PORT, "127.0.0.1"), "listening");

const planted = "a-number-somebody-else-chose";
const laptop = new Browser(planted), phone = new Browser();
console.log("before the login: ", await laptop.go("GET", "/orders"));
console.log("login:            ", await laptop.go("POST", "/login"), "| the old number was kept:", laptop.sid === planted);
console.log("the cookie:       ", laptop.sid.length, "characters |" + laptop.flags);
console.log("orders:           ", await laptop.go("GET", "/orders"));
console.log("a foreign page:   ", await laptop.go("POST", "/pay", "https://evil.example"));
await phone.go("POST", "/login");
const stored = await r.sMembers("sessions:asha");
console.log("sessions of asha: ", stored.length, "| the store knows the number itself:", stored.some((s) => s.includes(laptop.sid)));
console.log("logout everywhere:", await phone.go("POST", "/logout-everywhere"));
console.log("the laptop now:   ", await laptop.go("GET", "/orders"));
server.close();
await r.close();
