//@note Node runs one thread, and all 50 readers are asynchronous functions that wait at the same time. So built needs no lock in the program, but the lock in Redis is still needed, because every await lets another reader run.
//@varies The functions have names in the style of TypeScript. All numbers are the same.
// One popular page expires, and 50 readers want it in the same moment. Building the page takes 0.2 s.
import { randomUUID } from "node:crypto";
import { setTimeout as sleep } from "node:timers/promises";
import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
let built = 0;
//@ Delete the lock only if it still holds my own token.
const UNLOCK = "if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end return 0";

async function buildPage(): Promise<string> {
  built += 1;
  //@ Stands for the slow query. The function waits 200 ms and the other readers go on.
  await sleep(200);
  return "front page";
}

async function naive(): Promise<string> {
  let page = await r.get("page");
  if (page === null) {
    //@ Without protection every reader who misses comes here.
    page = await buildPage();
    await r.set("page", page, { expiration: { type: "EX", value: 60 } });
  }
  return page;
}

async function oneBuilder(): Promise<string> {
  for (let i = 0; i < 100; i++) {
    const found = await r.get("page");
    if (found !== null) return found;
    const token = randomUUID();
    //@ The lock. NX lets only one succeed, EX removes it if the builder dies.
    if (await r.set("page:lock", token, { condition: "NX", expiration: { type: "EX", value: 5 } })) {
      const page = await buildPage();
      await r.set("page", page, { expiration: { type: "EX", value: 60 } });
      await r.eval(UNLOCK, { keys: ["page:lock"], arguments: [token] });     // give back only our own lock
      return page;
    }
    //@ Everybody else sleeps for 20 ms and looks again.
    await sleep(20);
  }
  throw new Error("no page after 100 tries");
}

async function staleIsFine(): Promise<string> {
  const page = await r.hGetAll("page2");
  //@ The soft limit is stored next to the text.
  if (Number(page.fresh_until) > Date.now()) return page.text;
  if (await r.set("page2:lock", "1", { condition: "NX", expiration: { type: "EX", value: 5 } })) {      // one reader renews it
    await r.hSet("page2", { text: await buildPage(), fresh_until: Date.now() + 60_000 });
  }
  //@ No waiting: the old page is good enough for these readers.
  return page.text;
}

async function crowd(reader: () => Promise<string>): Promise<void> {
  built = 0;
  const visit = async () => {
    const start = performance.now();
    if ((await reader()) !== "front page") throw new Error("wrong page");
    return performance.now() - start;
  };
  const times = await Promise.all(Array.from({ length: 50 }, visit));
  const quick = times.filter(t => t < 150).length;
  console.log(`${reader.name.padEnd(14)} page built ${String(built).padStart(2)} times, readers served at once: ${quick}`);
}

await crowd(naive);
await r.del("page");
await crowd(oneBuilder);
await r.hSet("page2", { text: "front page", fresh_until: Date.now() - 1000 });      // it has just expired
await crowd(staleIsFine);
await r.close();
