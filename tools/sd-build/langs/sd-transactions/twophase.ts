//@note The package pg reaches the two databases, and the tools of Postgres are started with node:child_process. Every helper opens a connection for one command and ends it again, as separate programs would do.
// A transfer between two real Postgres servers, and a coordinator that dies at the worst moment.
import { execFileSync } from "node:child_process";
import { appendFileSync, chmodSync, mkdtempSync, rmSync } from "node:fs";
import pg from "pg";

const BIN = process.env.SD_PG_BIN ?? "/usr/lib/postgresql/16/bin";
const PORTS = (process.env.SD_PG_PORTS ?? "5522 5523").split(" ").map(Number);
const port: Record<string, number> = { delhi: PORTS[0], london: PORTS[1] };
const banks = Object.keys(port);
const AS = process.getuid?.() === 0 ? ["runuser", "-u", "postgres", "--"] : [];     // Postgres refuses to run as root
const home = mkdtempSync("/tmp/pg-two-");
chmodSync(home, 0o777);

function tool(name: string, ...args: string[]): void {
  const [program, ...rest] = [...AS, `${BIN}/${name}`, ...args];
  execFileSync(program, rest, { cwd: "/tmp", stdio: "ignore" });
}

/** Sends the commands over one connection and returns the first column of the last answer. */
async function ask<T>(bank: string, ...commands: string[]): Promise<T[]> {
  const c = new pg.Client({ host: "127.0.0.1", port: port[bank], user: "postgres", database: "postgres" });
  await c.connect();
  try {
    let rows: T[][] = [];
    for (const text of commands) rows = (await c.query<T[]>({ text, rowMode: "array" })).rows;
    return rows.map(row => row[0]);
  } finally {
    await c.end();
  }
}

//@ All transactions that have said yes and wait for the decision.
const prepared = (bank: string) => ask<string>(bank, "SELECT gid FROM pg_prepared_xacts");

async function show(text: string): Promise<void> {
  const money: Record<string, number> = {}, waiting: Record<string, string[]> = {};
  for (const bank of banks) {
    [money[bank]] = await ask<number>(bank, "SELECT money FROM account");
    waiting[bank] = await prepared(bank);
  }
  const sum = money.delhi + money.london;
  console.log(`${text}\n   money ${JSON.stringify(money)}, sum ${sum}, prepared ${JSON.stringify(waiting)}`);
}

/** Phase 1. Do the work and promise. After this, the bank can no longer say no. */
async function vote(bank: string, change: number, name: string): Promise<void> {
  //@ The last command is the yes. It is on the disk now, and the session is free.
  await ask(bank, "BEGIN", `UPDATE account SET money = money + ${change}`, `PREPARE TRANSACTION '${name}'`);
}

const hasCode = (e: unknown, code: string): e is pg.DatabaseError => e instanceof pg.DatabaseError && e.code === code;

try {
  for (const bank of banks) {
    tool("initdb", "-D", `${home}/${bank}`, "-U", "postgres", "-A", "trust");
    //@ The normal value of max_prepared_transactions is 0, which means that this feature is off.
    const settings = `port = ${port[bank]}\nunix_socket_directories = '/tmp'\nmax_prepared_transactions = 10\n`;
    appendFileSync(`${home}/${bank}/postgresql.auto.conf`, settings);
    tool("pg_ctl", "-D", `${home}/${bank}`, "-w", "-l", `${home}/${bank}.log`, "start");
    await ask(bank, "CREATE TABLE account (money int CHECK (money >= 0))", "INSERT INTO account VALUES (100)");
  }
  await show("at the beginning");

  await vote("delhi", -30, "t1");
  await vote("london", 30, "t1");
  await show("both have promised, nothing is visible yet");
  for (const bank of banks) await ask(bank, "COMMIT PREPARED 't1'");
  await show("both have carried it out");

  await vote("london", 500, "t2");
  try {
    await vote("delhi", -500, "t2");
  } catch (e) {
    if (!hasCode(e, "23514")) throw e;         // the number of a broken CHECK rule
    console.log("Delhi votes no, there is not enough money");
    await ask("london", "ROLLBACK PREPARED 't2'");
  }
  await show("so London takes it back");

  const decided: string[] = [];                // the log of the coordinator, on a disk in real life
  await vote("delhi", -20, "t3");
  await vote("london", 20, "t3");
  //@ The one line that counts. Whatever is not in the log was never decided.
  decided.push("t3");                          // the moment of the decision
  await ask("delhi", "COMMIT PREPARED 't3'");
  await show("the coordinator dies after telling only Delhi");

  try {
    //@ Do not wait for the lock for ever, only for 300 ms.
    await ask("london", "SET lock_timeout = 300", "UPDATE account SET money = money + 1");
  } catch (e) {
    if (!hasCode(e, "55P03")) throw e;         // the number of a lock that was not free in time
    console.log("another customer in London:", e.message);
  }
  tool("pg_ctl", "-D", `${home}/london`, "-w", "-m", "immediate", "-l", `${home}/london.log`, "restart");
  await show("London crashes and starts again, and its promise is still there");

  for (const bank of banks) {                  // a new coordinator reads the log
    for (const name of await prepared(bank)) {
      //@ Found in the log: commit. Not found: take it back.
      await ask(bank, `${decided.includes(name) ? "COMMIT" : "ROLLBACK"} PREPARED '${name}'`);
    }
  }
  await show("a new coordinator reads the log and finishes");
} finally {
  for (const bank of banks) {
    try {
      tool("pg_ctl", "-D", `${home}/${bank}`, "-m", "immediate", "stop");
    } catch {
      // this server was not running
    }
  }
  rmSync(home, { recursive: true, force: true });
}
