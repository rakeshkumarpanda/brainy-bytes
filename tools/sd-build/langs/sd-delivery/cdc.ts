//@note The programs initdb and pg_ctl are started with execFileSync, which waits until they have ended. The slot is read with ordinary SQL functions, so the package pg is enough.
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
//@ peek leaves the bookmark where it is, get moves it.
async function changes(how: "peek" | "get", slot = "search"): Promise<string[]> {
  const { rows } = await db.query<{ data: string }>(
    `SELECT data FROM pg_logical_slot_${how}_changes('${slot}', NULL, NULL, 'include-xids', '0')`);
  return rows.map(row => row.data.replace("table public.", "")).filter(line => line !== "BEGIN" && line !== "COMMIT");
}

tool("initdb", "-U", "postgres", "-A", "trust");
//@ The limit of patience. Without it, the server keeps the log until the disk is full.
const settings = `-p ${PORT} -k /tmp -c wal_level=logical -c max_slot_wal_keep_size=64MB`;
tool("pg_ctl", "-w", "-l", `${home}/log`, "-o", settings, "start");
try {
  await db.connect();
  await other.connect();
  await db.query("CREATE TABLE product (id int PRIMARY KEY, name text, rupees int)");
  //@ From here on the server remembers where this reader is.
  await db.query("SELECT pg_create_logical_replication_slot('search', 'test_decoding')");

  await other.query("BEGIN");
  //@ The insert of tea is written into the log before the one of rice.
  await other.query("INSERT INTO product VALUES (1, 'tea', 40)");       // begins first, commits last
  await db.query("INSERT INTO product VALUES (2, 'rice', 90)");
  await other.query("COMMIT");
  await db.query("UPDATE product SET rupees = 42 WHERE id = 1");
  await other.query("BEGIN");
  await other.query("INSERT INTO product VALUES (3, 'gold', 9999)");
  //@ Gold must never appear.
  await other.query("ROLLBACK");                                         // never happened
  await db.query("DELETE FROM product WHERE id = 2");
  console.log((await changes("peek")).join("\n"));

  console.log("crash before the place was saved, so again:", (await changes("peek")).length, "changes");
  console.log("handled and saved:", (await changes("get")).length, "changes, then:", (await changes("get")).length);

  //@ The distance between the end of the log and the oldest part that the slot still needs.
  const kept = "SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)::bigint / 1000000 FROM pg_replication_slots";
  console.log("log kept for the reader:", await one(kept), "MB");
  for (let step = 0; step < 3; step++) {                                 // the reader is away, the shop is busy
    await db.query("INSERT INTO product SELECT n, repeat('x', 200), 1 FROM generate_series($1::int, $2::int) n",
      [step * 100_000 + 10, step * 100_000 + 100_009]);
    //@ At a checkpoint the server tidies up old log files.
    await db.query("CHECKPOINT");
    const state = await one("SELECT wal_status FROM pg_replication_slots");
    console.log("reader is away, kept:", await one(kept), "MB, state:", state);
  }
  //@ Too late.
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
