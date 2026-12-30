//@note The first part, up to the function waitFor, is the helper of the first program of this chapter.
// A failover that loses orders, two primaries at the same time, and the repair with pg_rewind.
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

  async promote(name: string): Promise<void> {
    await this.run("pg_ctl", "-D", this.dir(name), "-w", "promote");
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

/** The orders of one server, from the number to the thing. */
async function orders(db: pg.Client): Promise<Map<number, string>> {
  const { rows } = await db.query<{ id: number; what: string }>("SELECT id, what FROM orders ORDER BY id");
  return new Map(rows.map(row => [row.id, row.what]));
}

const text = (all: Map<number, string>) => [...all].map(([id, what]) => `${id}:${what}`).join(" ");

const c = new Cluster("east", "west");
try {
  //@ Keep enough old log, so that the repair can find the place where the two went apart.
  await c.primary("east", { wal_keep_size: "256MB" });
  await c.standby("west", "east");
  let east = await c.connect("east");
  const west = await c.connect("west");
  await east.query("CREATE TABLE orders (id int PRIMARY KEY, what text)");
  await east.query("INSERT INTO orders VALUES (1, 'tea'), (2, 'rice'), (3, 'salt')");
  await waitFor(west, await one<string>(east, "SELECT pg_current_wal_lsn()"));

  // the line between the two is cut. West stops receiving, and both keep running.
  //@ The standby no longer knows where to listen. For it, the line is cut.
  await west.query("ALTER SYSTEM SET primary_conninfo = ''");
  await west.query("SELECT pg_reload_conf()");
  while (await one<boolean>(west, "SELECT count(*) > 0 FROM pg_stat_wal_receiver")) await sleep(10);
  await east.query("INSERT INTO orders VALUES (4, 'lamp')");
  await east.query("INSERT INTO orders VALUES (5, 'pen')");
  console.log("east has confirmed:   ", text(await orders(east)));

  //@ The standby stops following and begins a history of its own, a new timeline.
  await c.promote("west");  // the watchman cannot reach east, so west takes over
  await west.query("INSERT INTO orders VALUES (4, 'soap')");
  await west.query("INSERT INTO orders VALUES (5, 'milk')");
  await east.query("INSERT INTO orders VALUES (6, 'cup')");  // some customers still reach east
  const a = await orders(east), b = await orders(west);
  console.log("two primaries:   east ", text(a));
  console.log("                 west ", text(b));
  //@ The question that a driver or a proxy asks: false means that I accept writes.
  const standby = (db: pg.Client) => one<boolean>(db, "SELECT pg_is_in_recovery()");
  console.log("still a standby? east ", await standby(east), " west", await standby(west));

  const different = [...a.keys()].filter(id => b.has(id) && a.get(id) !== b.get(id));
  console.log("one number, two orders:", different, " only in east:", [...a.keys()].filter(id => !b.has(id)));

  // the repair: east has to follow west. The orders that only east knows were saved in a above.
  await east.end();
  await c.stop("east");
  //@ Sets the pages of East back to the state of West. The changes that only East had are gone.
  const said = await c.run("pg_rewind", "-D", c.dir("east"), "-R", "--source-server",
    `host=127.0.0.1 port=${c.port.west} user=postgres dbname=postgres`);
  const timeline = said.match(/timeline \d+/)?.[0], last = said.trim().split(": ").at(-1);
  console.log("pg_rewind:             they diverged on", timeline, "/", last);
  await c.start("east");
  east = await c.connect("east");
  await waitFor(east, await one<string>(west, "SELECT pg_current_wal_lsn()"));
  console.log("after it:        east ", text(await orders(east)));
  console.log("still a standby? east ", await standby(east));
} finally {
  await c.close();
}
