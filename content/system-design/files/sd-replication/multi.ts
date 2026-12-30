// 3.5 Replication
// Program "multi" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node multi.ts (Node.js 22.18 or newer).

// Two servers that both accept writes, each one a subscriber of the other. The line between them is cut for a while.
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

async function words(db: pg.Client, n: number): Promise<string | null> {
  const { rows } = await db.query<{ words: string }>("SELECT words FROM note WHERE id = $1", [n]);
  return rows[0]?.words ?? null;
}

async function until(test: () => Promise<boolean>): Promise<void> {
  for (let i = 0; i < 400 && !(await test()); i++) await sleep(50);
}

const c = new Cluster("delhi", "london");
try {
  for (const name of ["delhi", "london"]) await c.primary(name, { wal_level: "logical" });
  const delhi = await c.connect("delhi"), london = await c.connect("london");
  for (const db of [delhi, london]) {
    await db.query("CREATE TABLE note (id int PRIMARY KEY, words text)");
    await db.query("INSERT INTO note VALUES (1, 'draft')");
    await db.query("CREATE PUBLICATION changes FOR TABLE note");
  }
  for (const [db, other] of [[delhi, "london"], [london, "delhi"]] as const) {
    await db.query(`CREATE SUBSCRIPTION from_${other}
      CONNECTION 'host=127.0.0.1 port=${c.port[other]} user=postgres dbname=postgres'
      PUBLICATION changes WITH (copy_data = false, origin = none)`);
  }

  await delhi.query("INSERT INTO note VALUES (2, 'from Delhi')");
  await london.query("INSERT INTO note VALUES (3, 'from London')");
  await until(async () => (await words(london, 2)) !== null && (await words(delhi, 3)) !== null);
  console.log("both write, no quarrel:  Delhi has", await words(delhi, 3), "/ London has", await words(london, 2));

  async function line(state: "ENABLE" | "DISABLE"): Promise<void> {
    await delhi.query(`ALTER SUBSCRIPTION from_london ${state}`);
    await london.query(`ALTER SUBSCRIPTION from_delhi ${state}`);
    for (const db of [delhi, london]) {
      await until(async () => (await one<boolean>(db, "SELECT count(pid) > 0 FROM pg_stat_subscription")) === (state === "ENABLE"));
    }
  }

  await line("DISABLE");
  await delhi.query("UPDATE note SET words = 'Delhi version' WHERE id = 1");
  await london.query("UPDATE note SET words = 'London version' WHERE id = 1");
  await line("ENABLE");
  await until(async () => (await words(delhi, 1)) === "London version" && (await words(london, 1)) === "Delhi version");
  await sleep(1000);
  console.log("the same note, changed on both sides while the line was cut");
  console.log("   Delhi now says: ", await words(delhi, 1));
  console.log("   London now says:", await words(london, 1));

  await line("DISABLE");
  await delhi.query("INSERT INTO note VALUES (4, 'four from Delhi')");
  await london.query("INSERT INTO note VALUES (4, 'four from London')");
  await delhi.query("INSERT INTO note VALUES (5, 'five from Delhi')");
  await delhi.query("ALTER SUBSCRIPTION from_london ENABLE");
  await london.query("ALTER SUBSCRIPTION from_delhi ENABLE");
  const failed = () => one<boolean>(london, "SELECT apply_error_count > 0 FROM pg_stat_subscription_stats");
  await until(failed);
  console.log("the same new number on both sides");
  console.log("   errors counted in London:", await failed());
  console.log("   note 5 arrived in London:", await words(london, 5));
} finally {
  await c.close();
}
