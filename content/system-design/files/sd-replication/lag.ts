// 3.5 Replication
// Program "lag" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node lag.ts (Node.js 22.18 or newer).

// One primary and two standbys. One of them is held back, as if it were busy. We look at what a reader sees.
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

const c = new Cluster("primary", "near", "far");
try {
  await c.primary("primary");
  await c.standby("near", "primary");
  await c.standby("far", "primary");
  const primary = await c.connect("primary"), near = await c.connect("near"), far = await c.connect("far");
  await primary.query("CREATE TABLE comments (id int PRIMARY KEY, name text, words text)");
  const start = await one<string>(primary, "SELECT pg_current_wal_lsn()");
  await waitFor(near, start);
  await waitFor(far, start);
  await far.query("SELECT pg_wal_replay_pause()");  // still receives the log, does not carry it out

  async function page(server: pg.Client): Promise<string[]> {
    const { rows } = await server.query<{ words: string }>("SELECT words FROM comments ORDER BY id");
    return rows.map(row => row.words);
  }

  await primary.query("INSERT INTO comments VALUES (1, 'Asha', 'Who has the key?')");
  const mine = await one<string>(primary, "SELECT pg_current_wal_lsn()");
  await waitFor(near, mine);
  console.log("1. Asha writes, then reloads on far: ", await page(far));
  console.log("2. Bilal opens the page on near:     ", await page(near));
  console.log("   Bilal reloads, now from far:      ", await page(far));

  const there = await one<string>(far, "SELECT pg_last_wal_replay_lsn()");
  const behind = await one<string>(primary, "SELECT pg_wal_lsn_diff($1, $2)", mine, there);
  console.log("3. far is behind by some bytes:      ", Number(behind) > 0);

  /** Take the first copy that has reached this place in the log, else ask the primary. */
  async function readAfter(lsn: string, servers: Record<string, pg.Client>): Promise<[string, string[]]> {
    for (const [name, server] of Object.entries(servers)) {
      if (await one<boolean>(server, "SELECT pg_last_wal_replay_lsn() >= $1::pg_lsn", lsn)) return [name, await page(server)];
    }
    return ["primary", await page(primary)];
  }

  console.log("4. with a marker, only far to choose:", ...(await readAfter(mine, { far })));
  console.log("   with a marker, both to choose:    ", ...(await readAfter(mine, { far, near })));
  await far.query("SELECT pg_wal_replay_resume()");
  await waitFor(far, mine);
  console.log("5. far has caught up:                ", ...(await readAfter(mine, { far })));
} finally {
  await c.close();
}
