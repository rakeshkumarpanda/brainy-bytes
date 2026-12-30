// 3.1 Database basics for design
// Program "rules" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node rules.ts (Node.js 22.18 or newer).

// The database refuses rows that break the rules of the tables. We try one good order and four bad ones.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query(`
    CREATE TABLE customer (
        id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        name  text NOT NULL,
        email text NOT NULL UNIQUE
    )`);
await db.query(`
    CREATE TABLE orders (
        id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        customer_id bigint NOT NULL REFERENCES customer (id),
        amount      integer NOT NULL CHECK (amount > 0)
    )`);
await db.query("INSERT INTO customer (name, email) VALUES ('Asha', 'asha@shop.example')");

const tries = [
  ["a normal order", "INSERT INTO orders (customer_id, amount) VALUES (1, 450)"],
  ["same email again", "INSERT INTO customer (name, email) VALUES ('Asha K', 'asha@shop.example')"],
  ["order of nobody", "INSERT INTO orders (customer_id, amount) VALUES (77, 450)"],
  ["negative amount", "INSERT INTO orders (customer_id, amount) VALUES (1, -5)"],
  ["delete a buyer in use", "DELETE FROM customer WHERE id = 1"],
];
for (const [name, sql] of tries) {
  try {
    await db.query(sql);
    console.log(name.padEnd(22), "accepted");
  } catch (error) {
    if (!(error instanceof pg.DatabaseError)) throw error;
    console.log(name.padEnd(22), "refused ", error.code, "", error.message);
  }
}
const count = async (table: string) => (await db.query(`SELECT count(*) FROM ${table}`)).rows[0].count;
console.log("customers:", await count("customer"), " orders:", await count("orders"));
await db.end();
