//@note Node.js runs all 20 requests in one thread, and the race is there all the same. At every await the others get their turn, so between looking and writing the world goes on. A promise that is kept when all have arrived does the work of the barrier.
// 20 requests of one customer arrive on many app servers in the same moment. The limit is 10.
import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
const LIMIT = 10, CROWD = 20;

// A meeting point: wait() goes on when all have called it.
class Barrier {
  missing: number;
  open = Promise.withResolvers<void>();

  constructor(size: number) {
    this.missing = size;
  }

  wait(): Promise<void> {
    this.missing -= 1;
    if (this.missing === 0) this.open.resolve();
    return this.open.promise;
  }
}

//@ Three steps with gaps between them.
async function lookThenWrite(key: string, together: Barrier): Promise<boolean> {
  const count = Number(await r.get(key) ?? 0);
  //@ The barrier waits until all 20 requests have looked.
  await together.wait();                // the unlucky moment: everybody has looked, nobody has written
  if (count >= LIMIT) return false;
  //@ Everybody writes the same number, 1.
  await r.set(key, count + 1, { expiration: { type: "EX", value: 60 } });
  return true;
}

async function oneStep(key: string, together: Barrier): Promise<boolean> {
  //@ One step inside Redis. Each request gets its own number.
  const count = await r.incr(key);      // Redis adds and answers in one step
  await together.wait();
  //@ The first one of the minute gives the counter an end.
  if (count === 1) await r.expire(key, 60);
  return count <= LIMIT;
}

async function crowd(name: string, rule: (key: string, together: Barrier) => Promise<boolean>): Promise<void> {
  const together = new Barrier(CROWD);
  const answers = await Promise.all(Array.from({ length: CROWD }, () => rule(name, together)));
  const allowed = String(answers.filter(Boolean).length).padStart(2);
  console.log(`${name.padEnd(16)} allowed ${allowed} of ${CROWD}, the counter in Redis says ${await r.get(name)}`);
}

await crowd("look then write", lookThenWrite);
await crowd("one step", oneStep);
await r.close();
