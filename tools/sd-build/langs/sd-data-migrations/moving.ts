//@note The programs initdb and pg_ctl are started with execFileSync, which waits until they have ended. The door is a promise that every sale awaits. While the door is shut, the promise is not yet fulfilled.
// Moving a table to another Postgres server while the shop goes on selling. Logical replication carries the changes.
import { execFileSync } from "node:child_process";
import { chmodSync, mkdtempSync, rmSync } from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const BIN = process.env.SD_PG_BIN ?? "/usr/lib/postgresql/16/bin";
const PORTS = (process.env.SD_PG_PORTS ?? "5522 5523").split(" ").slice(0, 2).map(Number);
const AS = process.getuid?.() === 0 ? ["runuser", "-u", "postgres", "--"] : [];
const home = mkdtempSync("/tmp/pg-move-");
chmodSync(home, 0o777);

function tool(name: string, where: string, ...args: string[]): void {
  const [program, ...rest] = [...AS, `${BIN}/${name}`, "-D", `${home}/${where}`, ...args];
  execFileSync(program, rest, { cwd: "/tmp", stdio: ["ignore", "ignore", "inherit"] });
}

const link = (port: number): string => `host=127.0.0.1 port=${port} user=postgres`;

async function connect(port: number): Promise<pg.Client> {
  const db = new pg.Client({ host: "127.0.0.1", port, user: "postgres", database: "postgres" });
  await db.connect();
  return db;
}

async function one<T>(db: pg.Client, sql: string): Promise<T> {
  const { rows } = await db.query({ text: sql, rowMode: "array" });
  return rows[0][0];
}

//@ A fingerprint over all rows, in the order of the key.
const SUM = "SELECT count(*) || ' rows, ' || left(md5(string_agg(id || ':' || rupees, ',' ORDER BY id)), 8) FROM sale";
let target = PORTS[0], sold = 0, longest = 0, over = false;
let openDoor = () => {}, door = Promise.resolve();

function shutDoor(): void {
  door = new Promise(resolve => { openDoor = resolve; });
}

async function shop(): Promise<void> {                           // sells all the time, at the server that counts now
  while (!over) {
    const start = performance.now();
    //@ Customers do not get an error during the switch. They wait a moment.
    await door;                                                  // the door is shut only during the switch
    const db = await connect(target);
    await db.query("INSERT INTO sale (rupees) VALUES (50)");
    if (sold % 5 === 0) await db.query("UPDATE sale SET rupees = rupees + 1 WHERE id = 7");
    await db.end();
    sold++;
    longest = Math.max(longest, performance.now() - start);
  }
}

async function move(old: pg.Client, fresh: pg.Client): Promise<void> {
  for (const db of [old, fresh]) await db.query("CREATE TABLE sale (id bigserial PRIMARY KEY, rupees int)");
  await old.query("INSERT INTO sale (rupees) SELECT 40 FROM generate_series(1, 200000)");
  const seller = shop();

  //@ The old server is ready to tell others about this table.
  await old.query("CREATE PUBLICATION move FOR TABLE sale");
  //@ The new server copies the rows and then follows the changes.
  await fresh.query(`CREATE SUBSCRIPTION move CONNECTION '${link(PORTS[0])}' PUBLICATION move`);
  //@ r stands for ready: the copy is finished and has caught up with the diary.
  while ((await one(fresh, "SELECT srsubstate FROM pg_subscription_rel")) !== "r") await sleep(50);
  console.log("first copy finished, the shop is selling:", sold > 0);
  await sleep(1000);

  //@ From here on nobody may write to the old server.
  shutDoor();                                                    // 1. shut the door
  await sleep(50);                                               //    the last sale ends
  const end = await one(old, "SELECT pg_current_wal_lsn()");
  // 2. the rest arrives
  //@ We compare places in the log and do not trust a pause of some seconds.
  while (!(await one(old, `SELECT confirmed_flush_lsn >= '${end}' FROM pg_replication_slots`))) await sleep(10);
  //@ Equal number and equal fingerprint. If not, we open the door again at the old server.
  console.log("old server:", await one(old, SUM));               // 3. compare
  console.log("new server:", await one(fresh, SUM));
  console.log("next number on the new server:", await one(fresh, "SELECT last_value FROM sale_id_seq"));
  try {
    await fresh.query("INSERT INTO sale (rupees) VALUES (50)");
  } catch (error) {
    console.log("a sale on the new server:", (error as Error).message);
  }
  const gap = await one<string>(fresh, "SELECT max(id) + 1000 FROM sale");
  //@ The counter that gives out new numbers was never copied.
  await fresh.query("SELECT setval('sale_id_seq', $1)", [gap]);  // 4. the counter, with some room
  await fresh.query("DROP SUBSCRIPTION move");
  //@ One value in a setting. All customers go to the new server from now on.
  target = PORTS[1];                                             // 5. the switch
  openDoor();
  await sleep(300);
  over = true;
  await seller;
  console.log("the new server sells:", await one(fresh, `SELECT count(*) > 0 FROM sale WHERE id > ${gap}`));
  const all = Number(await one(fresh, "SELECT count(*) FROM sale")) === 200_000 + sold;
  console.log(`every sale is somewhere: ${all}, longest wait ${(longest / 1000).toFixed(1)} s`);
}

try {
  for (const [i, where] of ["old", "new"].entries()) {
    tool("initdb", where, "-U", "postgres", "-A", "trust");
    tool("pg_ctl", where, "-w", "-l", `${home}/${where}.log`, "-o", `-p ${PORTS[i]} -k /tmp -c wal_level=logical`, "start");
  }
  const old = await connect(PORTS[0]), fresh = await connect(PORTS[1]);
  await move(old, fresh);
  await Promise.all([old.end(), fresh.end()]);
} finally {
  for (const where of ["old", "new"]) tool("pg_ctl", where, "-m", "immediate", "stop");
  rmSync(home, { recursive: true });
}
