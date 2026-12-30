// 2.2 Caching patterns and failures
// Program "aside" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg redis.
// Run it with node aside.ts (Node.js 22.18 or newer).

// Cache-aside on a real Redis in front of a real Postgres. We count every query that reaches the database.
import pg from "pg";
import { createClient } from "redis";

const cache = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await cache.connect();
const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("CREATE TABLE product (id int PRIMARY KEY, name text, price int)");
await db.query("INSERT INTO product VALUES (1, 'teapot', 450), (2, 'cup', 120)");
let queries = 0;

type Product = { name: string; price: number };

async function getProduct(id: number): Promise<[Product | null, "hit" | "miss"]> {
  const key = `product:${id}`;
  const text = await cache.get(key);
  if (text !== null) return [JSON.parse(text), "hit"];
  queries += 1;
  const answer = await db.query<Product>("SELECT name, price FROM product WHERE id = $1", [id]);
  const value = answer.rows[0] ?? null;
  await cache.set(key, JSON.stringify(value), { expiration: { type: "EX", value: value ? 60 : 5 } });
  return [value, "miss"];
}

async function setPrice(id: number, price: number): Promise<void> {
  await db.query("UPDATE product SET price = $1 WHERE id = $2", [price, id]);
  await cache.del(`product:${id}`);
}

for (const id of [1, 1, 2, 1]) console.log("read", id, ...(await getProduct(id)));
console.log("seconds the copy may still live:", await cache.ttl("product:1"));
await setPrice(1, 500);
console.log("price changed in the database, copy deleted");
for (const id of [1, 1, 99, 99]) console.log("read", id, ...(await getProduct(id)));
console.log("reads: 8, queries at the database:", queries);

await db.end();
await cache.close();
