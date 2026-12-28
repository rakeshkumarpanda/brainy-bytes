//@note The programs of Postgres are started with execFileSync, which waits until they have ended and throws an error if one of them fails. The settings go into the file of the server as text.
// A wrong DELETE, an obedient replica, and a journey back in time. Three real Postgres 16 servers.
import { execFileSync } from "node:child_process";
import { appendFileSync, chmodSync, existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const BIN = process.env.SD_PG_BIN ?? "/usr/lib/postgresql/16/bin";
const PORTS = (process.env.SD_PG_PORTS ?? "5522 5523 5524").split(" ").map(Number);
const AS = process.getuid?.() === 0 ? ["runuser", "-u", "postgres", "--"] : [];
const home = mkdtempSync("/tmp/pitr-");
chmodSync(home, 0o777);
const archive = home + "/archive";
mkdirSync(archive);
chmodSync(archive, 0o777);
const SHOP = `host=127.0.0.1 port=${PORTS[0]} user=postgres`;
const open: pg.Client[] = [];

function tool(name: string, ...args: string[]): void {
  const [program, ...rest] = [...AS, `${BIN}/${name}`, ...args];
  execFileSync(program, rest, { cwd: "/tmp", stdio: ["ignore", "ignore", "pipe"] });
}

async function start(name: string, port: number, settings: Record<string, string>): Promise<pg.Client> {
  const all = { port, listen_addresses: "127.0.0.1", unix_socket_directories: "/tmp", ...settings };
  const lines = Object.entries(all).map(([key, value]) => `${key} = '${value}'\n`);
  appendFileSync(`${home}/${name}/postgresql.auto.conf`, lines.join(""));
  tool("pg_ctl", "-D", `${home}/${name}`, "-w", "-l", `${home}/${name}.log`, "start");
  const db = new pg.Client({ host: "127.0.0.1", port, user: "postgres", database: "postgres" });
  await db.connect();
  open.push(db);
  return db;
}

async function one<T>(db: pg.Client, sql: string): Promise<T> {
  const { rows } = await db.query({ text: sql, rowMode: "array" });
  return rows[0][0];
}

const orders = (db: pg.Client): Promise<number> => one(db, "SELECT count(*)::int FROM orders");

const add = (db: pg.Client, n: number) =>
  db.query("INSERT INTO orders (item) SELECT 'tea' FROM generate_series(1, $1::int)", [n]);

try {
  tool("initdb", "-D", `${home}/shop`, "-U", "postgres", "-A", "trust");
  const shop = await start("shop", PORTS[0], {
    archive_mode: "on",
    //@ Every finished file of the log is copied into the archive. The command refuses to overwrite a file, as the Postgres manual advises.
    archive_command: `test ! -f ${archive}/%f && cp %p ${archive}/%f`,
  });
  await shop.query("CREATE TABLE orders (id serial PRIMARY KEY, item text)");
  await add(shop, 1000);
  //@ The base backup, a copy of all files of the running server.
  tool("pg_basebackup", "-D", `${home}/nightly`, "-c", "fast", "-d", SHOP);
  console.log("night:     base backup taken with", await orders(shop), "orders");
  //@ The option -R makes the copy a replica that follows the shop.
  tool("pg_basebackup", "-D", `${home}/replica`, "-R", "-c", "fast", "-d", SHOP);
  const replica = await start("replica", PORTS[1], { archive_mode: "off" });

  await add(shop, 250);
  //@ A moment at which all was well. In real life you find it in the log of the app.
  const good = await one<string>(shop, "SELECT clock_timestamp()::text");     // we note the time, as a log of the app would
  await sleep(200);
  console.log("day:       the shop has", await orders(shop), "orders");
  //@ The mistake. It is a perfectly valid command.
  await shop.query("DELETE FROM orders");                    // somebody forgot the WHERE
  await sleep(500);
  console.log("accident:  the shop has", await orders(shop), "orders, the replica has", await orders(replica));

  //@ The current piece of the log is closed early, so that the archive has it.
  const wal = await one<string>(shop, "SELECT pg_walfile_name(pg_switch_wal())");
  while (!existsSync(`${archive}/${wal}`)) await sleep(100);
  //@ With this empty file in its folder a server begins with recovery.
  writeFileSync(`${home}/nightly/recovery.signal`, "");      // this empty file means: recover first
  const back = await start("nightly", PORTS[2], {
    archive_mode: "off",
    //@ How to fetch a piece of the log, at which time to stop, and to open for writing afterwards.
    restore_command: `cp ${archive}/%f %p`,
    recovery_target_time: good,
    recovery_target_action: "promote",
  });
  while (await one(back, "SELECT pg_is_in_recovery()")) await sleep(100);
  console.log("restored:  the new server has", await orders(back), "orders");
  await add(back, 1);
  console.log("and it takes new orders again:", await orders(back));
} finally {
  await Promise.all(open.map(db => db.end()));
  for (const name of ["shop", "replica", "nightly"]) {
    try {
      tool("pg_ctl", "-D", `${home}/${name}`, "-m", "immediate", "stop");
    } catch {
      // it was not running
    }
  }
  rmSync(home, { recursive: true, force: true });
}
