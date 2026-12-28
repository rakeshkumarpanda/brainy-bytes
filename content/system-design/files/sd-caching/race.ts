// 2.2 Caching patterns and failures
// Program "race" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node race.ts (Node.js 22.18 or newer).

// The stale set. A slow reader puts an old price into the cache after the writer has deleted it.
// We play the unlucky order step by step on a real Redis, first without and then with a lease.
import { randomUUID } from "node:crypto";
import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
const database = { price: 450 };

// Store the value only if the token from our own miss is still there. Redis runs a script without interruption.
const SET_WITH_LEASE = `
if redis.call('GET', KEYS[2]) == ARGV[1] then
  redis.call('SET', KEYS[1], ARGV[2], 'EX', 60)
  redis.call('DEL', KEYS[2])
  return 1
end
return 0
`;

async function play(withLease: boolean): Promise<void> {
  await r.del(["price", "price:lease"]);
  database.price = 450;
  const token = randomUUID();
  console.log("reader: looks in the cache and finds", await r.get("price"));
  if (withLease) {
    await r.set("price:lease", token, { condition: "NX", expiration: { type: "EX", value: 10 } });
  }
  const seen = database.price;
  console.log("reader: reads", seen, "from the database and is then held up");
  database.price = 500;
  await r.del(["price", "price:lease"]);
  console.log("writer: sets the price to 500 and deletes the copy");
  if (withLease) {
    const stored = await r.eval(SET_WITH_LEASE, { keys: ["price", "price:lease"], arguments: [token, String(seen)] });
    console.log("reader: wants to store", seen, "->", stored ? "stored" : "refused, the token is gone");
  } else {
    await r.set("price", seen, { expiration: { type: "EX", value: 60 } });
    console.log("reader: stores", seen);
  }
  console.log("result: cache", await r.get("price"), "database", database.price);
}

console.log("without a lease");
await play(false);
console.log("with a lease");
await play(true);
await r.close();
