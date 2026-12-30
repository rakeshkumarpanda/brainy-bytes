//@note The first part, up to the function waitFor, is the helper of the first program of this chapter. No second thread is needed here: patience() is started without await, so it waits its two seconds while order 4 hangs. process.kill sends any signal, it does not end the process.
// What a commit waits for. A standby that is slow at carrying out, and one that has stopped answering.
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
  home = mkdtempSync("/tmp/pg-family-");
  open = [];

  constructor(...names) {
    chmodSync(this.home, 0o777);
    this.port = Object.fromEntries(names.map((name, i) => [name, PORTS[i]]));
  }

  async run(tool, ...args) {
    const [program, ...rest] = [...AS, `${BIN}/${tool}`, ...args];
    const { stdout, stderr } = await promisify(execFile)(program, rest, { cwd: "/tmp" });
    return stdout + stderr;
  }

  dir(name) {
    return `${this.home}/${name}`;
  }

  async start(name, settings = {}) {
    const lines = Object.entries({ port: this.port[name], ...settings }).map(([key, value]) => `${key} = '${value}'\n`);
    await appendFile(`${this.dir(name)}/postgresql.auto.conf`, lines.join(""));
    await this.run("pg_ctl", "-D", this.dir(name), "-w", "-l", `${this.dir(name)}.log`, "start");
  }

  async primary(name, settings = {}) {
    await this.run("initdb", "-D", this.dir(name), "-U", "postgres", "-A", "trust");
    const usual = { listen_addresses: "127.0.0.1", unix_socket_directories: "/tmp", wal_log_hints: "on" };
    await this.start(name, { ...usual, ...settings });
  }

  async standby(name, source) {
    // copies all files of the running primary, and -R writes down where to stream from
    await this.run("pg_basebackup", "-D", this.dir(name), "-R", "-X", "stream", "-c", "fast", "-d",
      `host=127.0.0.1 port=${this.port[source]} user=postgres application_name=${name}`);
    await this.start(name);
  }

  async stop(name, how = "fast") {
    await this.run("pg_ctl", "-D", this.dir(name), "-m", how, "stop");
  }

  async connect(name) {
    const db = new pg.Client({ host: "127.0.0.1", port: this.port[name], user: "postgres", database: "postgres" });
    await db.connect();
    this.open.push(db);
    return db;
  }

  async close() {
    for (const db of this.open) await db.end();
    for (const name of Object.keys(this.port)) {
      await this.stop(name, "immediate").catch(() => {});  // it was not running
    }
    await rm(this.home, { recursive: true, force: true });
  }
}

/** The first value of the first row. */
async function one(db, sql, ...args) {
  const { rows } = await db.query({ text: sql, values: args, rowMode: "array" });
  return rows[0][0];
}
async function waitFor(db, lsn) {
  while (!(await one(db, "SELECT pg_last_wal_replay_lsn() >= $1::pg_lsn", lsn))) await sleep(10);
}

const c = new Cluster("primary", "standby");
try {
  await c.primary("primary");
  await c.standby("standby", "primary");
  const db = await c.connect("primary"), watcher = await c.connect("primary"), standby = await c.connect("standby");
  await db.query("CREATE TABLE orders (id int PRIMARY KEY)");
  //@ Without this name, no commit ever waits for a standby.
  await db.query("ALTER SYSTEM SET synchronous_standby_names = 'standby'");  // from now on, commits wait for it
  await db.query("SELECT pg_reload_conf()");
  while ((await one(watcher, "SELECT sync_state FROM pg_stat_replication")) !== "sync") await sleep(50);

  async function order(n, level) {
    await db.query(`SET synchronous_commit = '${level}'`);
    await db.query("INSERT INTO orders VALUES ($1)", [n]);
    const here = await one(watcher, "SELECT pg_current_wal_flush_lsn()");
    //@ How far the standby has written the log to its disk.
    const hasLog = await one(standby, "SELECT pg_last_wal_receive_lsn() >= $1::pg_lsn", here);
    const visible = await one(standby, "SELECT count(*) = 1 FROM orders WHERE id = $1", n);
    console.log(`   order ${n}, ${level.padEnd(12)} confirmed. In the log of the standby: ${hasLog}, visible there: ${visible}`);
  }

  console.log("the standby receives, but is held back in carrying out");
  await waitFor(standby, await one(db, "SELECT pg_current_wal_lsn()"));
  //@ Receiving goes on, carrying out stops.
  await standby.query("SELECT pg_wal_replay_pause()");
  await order(1, "on");
  await standby.query("SELECT pg_wal_replay_resume()");
  console.log("the standby is healthy again");
  await order(2, "remote_apply");

  console.log("the standby is frozen, and the connection still looks open");
  const receiver = await one(standby, "SELECT pid FROM pg_stat_wal_receiver");
  //@ Freezes the process. It neither answers nor closes the connection.
  process.kill(receiver, "SIGSTOP");
  await order(3, "local");

  const session = await one(db, "SELECT pg_backend_pid()");
  async function patience() {
    await sleep(2000);
    const what = await one(watcher, "SELECT wait_event FROM pg_stat_activity WHERE pid = $1", session);
    console.log("   order 4 is still waiting after 2 seconds, for", what);
    //@ What an administrator does when a session hangs.
    await watcher.query("SELECT pg_cancel_backend($1)", [session]);
  }

  db.on("notice", notice => console.log("   warning:", notice.detail));
  const helper = patience();
  await order(4, "on");
  await helper;
  process.kill(receiver, "SIGCONT");
} finally {
  await c.close();
}
