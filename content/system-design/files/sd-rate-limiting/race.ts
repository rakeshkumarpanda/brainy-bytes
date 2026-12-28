// 2.6 Rate limiting and load shedding
// Program "race" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node race.ts (Node.js 22.18 or newer).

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

async function lookThenWrite(key: string, together: Barrier): Promise<boolean> {
  const count = Number(await r.get(key) ?? 0);
  await together.wait();                // the unlucky moment: everybody has looked, nobody has written
  if (count >= LIMIT) return false;
  await r.set(key, count + 1, { expiration: { type: "EX", value: 60 } });
  return true;
}

async function oneStep(key: string, together: Barrier): Promise<boolean> {
  const count = await r.incr(key);      // Redis adds and answers in one step
  await together.wait();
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
