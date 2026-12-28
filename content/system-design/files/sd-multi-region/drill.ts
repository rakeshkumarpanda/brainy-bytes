// 7.5 Several regions and disaster recovery
// Program "drill" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node drill.ts (Node.js 22.18 or newer).

// Three backups lie in the cupboard, and all three files exist. Only one of them can save the shop.
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, statSync, truncateSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join } from "node:path";
import pg from "pg";

const address = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const folder = mkdtempSync(join(tmpdir(), "drill-"));
const db = new pg.Client({ connectionString: address });
await db.connect();
await db.query("CREATE TABLE customer (id int PRIMARY KEY, name text)");
await db.query("CREATE TABLE orders (id int PRIMARY KEY, customer int REFERENCES customer, cents int)");
await db.query("INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 500) n");
await db.query("INSERT INTO orders SELECT n, 1 + n % 500, n % 900 FROM generate_series(1, 20000) n");

function dump(name: string, ...options: string[]): string {
  const path = join(folder, `${name}.dump`);
  const done = spawnSync("pg_dump", ["-Fc", "-d", address, "-f", path, ...options], { encoding: "utf8" });
  if (done.status !== 0) throw new Error(`pg_dump: ${done.stderr}`);
  return path;
}

const files = [dump("good"), dump("broken"), dump("partial", "--table=customer")];     // the last one forgets a table
truncateSync(files[1], Math.floor(statSync(files[1]).size * 6 / 10));                  // the disk was full, or the network broke off

async function count(where: pg.Client, table: string): Promise<number> {
  const { rows } = await where.query(`SELECT count(*)::int AS n FROM ${table}`);
  return rows[0].n;
}

/** Restore into an empty database, then ask it questions. */
async function drill(path: string): Promise<string> {
  await db.query("CREATE DATABASE drill_room");
  try {
    const roomAddress = new URL(address);
    roomAddress.pathname = "/drill_room";
    const done = spawnSync("pg_restore", ["--exit-on-error", "-d", roomAddress.href, path], { encoding: "utf8" });
    if (done.status !== 0) return "FAIL  pg_restore: " + done.stderr.trim().split("\n").at(-1)!.split("error: ").at(-1);
    const room = new pg.Client({ connectionString: roomAddress.href });
    await room.connect();
    try {
      return await questions(room);
    } finally {
      await room.end();
    }
  } finally {
    await db.query("DROP DATABASE drill_room WITH (FORCE)");
  }
}

async function questions(room: pg.Client): Promise<string> {
  for (const table of ["customer", "orders"]) {
    const { rows } = await room.query("SELECT to_regclass($1) AS found", [table]);
    if (!rows[0].found) return `FAIL  the table ${table} is missing`;
    const want = await count(db, table), have = await count(room, table);
    if (have < want * 0.95) return `FAIL  ${table}: ${have} of ${want} rows`;
  }
  const { rows } = await room.query("SELECT count(*) AS n, sum(cents) AS cents FROM orders");
  return `PASS  ${rows[0].n} orders worth ${rows[0].cents} cents`;
}

for (const path of files) {
  const size = statSync(path).size > 0 ? "yes" : "no";
  console.log(`${basename(path).padEnd(13)} exists: yes   not empty: ${size}   drill: ${await drill(path)}`);
}
rmSync(folder, { recursive: true });
await db.end();
