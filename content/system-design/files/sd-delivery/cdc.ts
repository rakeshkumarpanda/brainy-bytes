// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "cdc" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node cdc.ts (Node.js 22.18 or newer).

// Reading the changes of a real Postgres out of its log, with a logical replication slot.
import { execFileSync } from "node:child_process";
import { chmodSync, mkdtempSync, rmSync } from "node:fs";
import pg from "pg";

const BIN = process.env.SD_PG_BIN ?? "/usr/lib/postgresql/16/bin";
const PORT = Number((process.env.SD_PG_PORTS ?? "5522").split(" ")[0]);
const AS = process.getuid?.() === 0 ? ["runuser", "-u", "postgres", "--"] : [];
const home = mkdtempSync("/tmp/pg-cdc-");
chmodSync(home, 0o777);

function tool(name: string, ...args: string[]): void {
  const [program, ...rest] = [...AS, `${BIN}/${name}`, "-D", `${home}/data`, ...args];
  execFileSync(program, rest, { cwd: "/tmp", stdio: ["ignore", "ignore", "inherit"] });
}

const db = new pg.Client({ host: "127.0.0.1", port: PORT, user: "postgres", database: "postgres" });
const other = new pg.Client({ host: "127.0.0.1", port: PORT, user: "postgres", database: "postgres" });

async function one(sql: string): Promise<string | null> {
  const { rows } = await db.query({ text: sql, rowMode: "array" });
  return rows[0][0];
}

/** peek only looks, get also moves the place of the slot */
async function changes(how: "peek" | "get", slot = "search"): Promise<string[]> {
  const { rows } = await db.query<{ data: string }>(
    `SELECT data FROM pg_logical_slot_${how}_changes('${slot}', NULL, NULL, 'include-xids', '0')`);
  return rows.map(row => row.data.replace("table public.", "")).filter(line => line !== "BEGIN" && line !== "COMMIT");
}

tool("initdb", "-U", "postgres", "-A", "trust");
const settings = `-p ${PORT} -k /tmp -c wal_level=logical -c max_slot_wal_keep_size=64MB`;
tool("pg_ctl", "-w", "-l", `${home}/log`, "-o", settings, "start");
try {
  await db.connect();
  await other.connect();
  await db.query("CREATE TABLE product (id int PRIMARY KEY, name text, rupees int)");
  await db.query("SELECT pg_create_logical_replication_slot('search', 'test_decoding')");

  await other.query("BEGIN");
  await other.query("INSERT INTO product VALUES (1, 'tea', 40)");       // begins first, commits last
  await db.query("INSERT INTO product VALUES (2, 'rice', 90)");
  await other.query("COMMIT");
  await db.query("UPDATE product SET rupees = 42 WHERE id = 1");
  await other.query("BEGIN");
  await other.query("INSERT INTO product VALUES (3, 'gold', 9999)");
  await other.query("ROLLBACK");                                         // never happened
  await db.query("DELETE FROM product WHERE id = 2");
  console.log((await changes("peek")).join("\n"));

  console.log("crash before the place was saved, so again:", (await changes("peek")).length, "changes");
  console.log("handled and saved:", (await changes("get")).length, "changes, then:", (await changes("get")).length);

  const kept = "SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)::bigint / 1000000 FROM pg_replication_slots";
  console.log("log kept for the reader:", await one(kept), "MB");
  for (let step = 0; step < 3; step++) {                                 // the reader is away, the shop is busy
    await db.query("INSERT INTO product SELECT n, repeat('x', 200), 1 FROM generate_series($1::int, $2::int) n",
      [step * 100_000 + 10, step * 100_000 + 100_009]);
    await db.query("CHECKPOINT");
    const state = await one("SELECT wal_status FROM pg_replication_slots");
    console.log("reader is away, kept:", await one(kept), "MB, state:", state);
  }
  await changes("get");                                                  // the reader comes back
} catch (error) {
  if (!(error instanceof pg.DatabaseError)) throw error;
  console.log("Postgres says:", error.message);
  console.log("DETAIL: ", error.detail);
} finally {
  await db.end();
  await other.end();
  tool("pg_ctl", "-m", "immediate", "stop");
  rmSync(home, { recursive: true });
}
