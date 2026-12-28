// 3.5 Replication
// Program "cluster" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node cluster.ts (Node.js 22.18 or newer).

// Starts and stops a small family of Postgres 16 servers: one primary and up to two standbys.
import { execFile } from "node:child_process";
import { chmodSync, mkdtempSync } from "node:fs";
import { appendFile, rm } from "node:fs/promises";
import { setTimeout as sleep } from "node:timers/promises";
import { promisify } from "node:util";
import pg from "pg";

const BIN = process.env.SD_PG_BIN ?? "/usr/lib/postgresql/16/bin";
const PORTS = (process.env.SD_PG_PORTS ?? "5522 5523 5524").split(" ").map(Number);
const AS = process.getuid?.() === 0 ? ["runuser", "-u", "postgres", "--"] : [];

/** Starts and stops a small family of Postgres 16 servers: one primary and up to two standbys. */
class Cluster {
  readonly home = mkdtempSync("/tmp/pg-family-");
  readonly port: Record<string, number>;
  readonly open: pg.Client[] = [];

  constructor(...names: string[]) {
    chmodSync(this.home, 0o777);
    this.port = Object.fromEntries(names.map((name, i) => [name, PORTS[i]]));
  }

  async run(tool: string, ...args: string[]): Promise<string> {
    const [program, ...rest] = [...AS, `${BIN}/${tool}`, ...args];
    const { stdout, stderr } = await promisify(execFile)(program, rest, { cwd: "/tmp" });
    return stdout + stderr;
  }

  dir(name: string): string {
    return `${this.home}/${name}`;
  }

  async start(name: string, settings: Record<string, string> = {}): Promise<void> {
    const lines = Object.entries({ port: this.port[name], ...settings }).map(([key, value]) => `${key} = '${value}'\n`);
    await appendFile(`${this.dir(name)}/postgresql.auto.conf`, lines.join(""));
    await this.run("pg_ctl", "-D", this.dir(name), "-w", "-l", `${this.dir(name)}.log`, "start");
  }

  async primary(name: string, settings: Record<string, string> = {}): Promise<void> {
    await this.run("initdb", "-D", this.dir(name), "-U", "postgres", "-A", "trust");
    const usual = { listen_addresses: "127.0.0.1", unix_socket_directories: "/tmp", wal_log_hints: "on" };
    await this.start(name, { ...usual, ...settings });
  }

  async standby(name: string, source: string): Promise<void> {
    // copies all files of the running primary, and -R writes down where to stream from
    await this.run("pg_basebackup", "-D", this.dir(name), "-R", "-X", "stream", "-c", "fast", "-d",
      `host=127.0.0.1 port=${this.port[source]} user=postgres application_name=${name}`);
    await this.start(name);
  }

  async stop(name: string, how = "fast"): Promise<void> {
    await this.run("pg_ctl", "-D", this.dir(name), "-m", how, "stop");
  }

  async connect(name: string): Promise<pg.Client> {
    const db = new pg.Client({ host: "127.0.0.1", port: this.port[name], user: "postgres", database: "postgres" });
    await db.connect();
    this.open.push(db);
    return db;
  }

  async close(): Promise<void> {
    for (const db of this.open) await db.end();
    for (const name of Object.keys(this.port)) {
      await this.stop(name, "immediate").catch(() => {});  // it was not running
    }
    await rm(this.home, { recursive: true, force: true });
  }
}

/** The first value of the first row. */
async function one<T>(db: pg.Client, sql: string, ...args: unknown[]): Promise<T> {
  const { rows } = await db.query({ text: sql, values: args, rowMode: "array" });
  return rows[0][0];
}

async function waitFor(db: pg.Client, lsn: string): Promise<void> {
  while (!(await one<boolean>(db, "SELECT pg_last_wal_replay_lsn() >= $1::pg_lsn", lsn))) await sleep(10);
}

const c = new Cluster("delhi", "mumbai");
try {
  await c.primary("delhi");
  const delhi = await c.connect("delhi");
  await delhi.query("CREATE TABLE stock (item text PRIMARY KEY, pieces int)");
  await delhi.query("INSERT INTO stock VALUES ('rice', 40)");
  await c.standby("mumbai", "delhi");
  const mumbai = await c.connect("mumbai");
  console.log("in Mumbai:", (await mumbai.query("SELECT * FROM stock")).rows, " came with the copy");

  await delhi.query("INSERT INTO stock VALUES ('salt', 15)");
  await delhi.query("UPDATE stock SET pieces = 39 WHERE item = 'rice'");
  const lsn = await one<string>(delhi, "SELECT pg_current_wal_lsn()");
  await waitFor(mumbai, lsn);
  console.log("in Mumbai:", (await mumbai.query("SELECT * FROM stock ORDER BY item")).rows, " came with the log");

  const same = (await one<string>(mumbai, "SELECT pg_last_wal_replay_lsn()")) === lsn;
  console.log("both have reached the same place in the log:", same);
  try {
    await mumbai.query("UPDATE stock SET pieces = 38 WHERE item = 'rice'");
  } catch (e) {
    console.log("a write in Mumbai:", (e as Error).message);
  }
  const { rows } = await delhi.query("SELECT application_name, state, sync_state FROM pg_stat_replication");
  console.log("Delhi knows its copies:", rows[0]);
} finally {
  await c.close();
}
