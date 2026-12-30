//@note A Redis connection that listens cannot do anything else, so every listening service gets a connection of its own. The await on subscribe ends when Redis has confirmed it, so no sleep is needed at the start.
// Taking a right back: a version number for each user, pushed to every service, so that tokens stay checkable without questions.
import { createHmac, timingSafeEqual } from "node:crypto";
import { setTimeout as sleep } from "node:timers/promises";
import { createClient } from "redis";

type Claims = { sub: string; ver: number; exp: number };

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
const KEY = "only for this example", TTL = 600;
const sealOf = (body: string) => createHmac("sha256", KEY).update(body).digest("hex");

async function token(user: string, now: number): Promise<string> {          // made by the login server
  //@ The present version goes into the token when it is made.
  const claims: Claims = { sub: user, ver: Number(await r.get(`ver:${user}`) ?? 1), exp: now + TTL };
  const body = Buffer.from(JSON.stringify(claims)).toString("base64url");
  return `${body}.${sealOf(body)}`;
}

async function revoke(user: string, now: number): Promise<void> {
  await r.setNX(`ver:${user}`, "1");
  const ver = await r.incr(`ver:${user}`);
  //@ For services that start later. After the end of the last old token the entry is no longer needed.
  await r.zAdd("revoked", { value: user, score: now + TTL });   // after that time all old tokens are dead anyway
  await r.publish("revoked", JSON.stringify({ user, ver }));
}

class Service {
  #least = new Map<string, number>();
  #bus = r.duplicate();

  async listen(): Promise<this> {
    await this.#bus.connect();
    //@ The other way round, a message between loading and listening would be lost.
    await this.#bus.subscribe("revoked", (text) => {            // first listen, then load, so that nothing falls between
      const { user, ver } = JSON.parse(text);
      this.#learn(user, ver);
    });
    for (const user of await r.zRange("revoked", 0, -1)) this.#learn(user, Number(await r.get(`ver:${user}`)));
    return this;
  }

  #learn(user: string, ver: number): void {
    //@ Messages can come twice or in the wrong order. The larger number wins.
    this.#least.set(user, Math.max(ver, this.#least.get(user) ?? 0));
  }

  check(token: string, now: number): string {
    const [body, seal] = token.split(".");
    const good = sealOf(body);
    if (seal.length !== good.length || !timingSafeEqual(Buffer.from(seal), Buffer.from(good))) return "401 seal";
    const c: Claims = JSON.parse(Buffer.from(body, "base64url").toString());
    if (now >= c.exp) return "401 too old";
    //@ The whole check: one look into a Map.
    if (c.ver < (this.#least.get(c.sub) ?? 0)) return "401 taken back";     // a look into local memory, no question over the network
    return "200";
  }

  stop(): void {
    if (this.#bus.isOpen) this.#bus.destroy();
  }
}

const deaf = new Service(), orders = await new Service().listen();
const asha = await token("asha", 0), ben = await token("ben", 0);
console.log("minute 0   deaf:", deaf.check(asha, 0), "| listening:", orders.check(asha, 0));
await revoke("asha", 60);
await sleep(200);
console.log("minute 1   Asha is dismissed. deaf:", deaf.check(asha, 61), "| listening:", orders.check(asha, 61), "| ben:", orders.check(ben, 61));
const late = await new Service().listen();
console.log("a service that starts now:", late.check(asha, 62));
const fresh = await token("asha", 120);
console.log("minute 2   she is hired again, new token:", orders.check(fresh, 121), "| the old one:", orders.check(asha, 121));
console.log("minute 10  the old one is dead anyway. deaf:", deaf.check(asha, 600));
console.log("entries that can be forgotten at minute 12:", await r.zRemRangeByScore("revoked", "-inf", 720));
orders.stop();
late.stop();
await r.close();
