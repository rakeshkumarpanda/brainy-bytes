# Chapter: Express with Postgres. The pg driver and its connection pool (with a real pool running out of connections),
# parameterised queries and SQL injection, migrations with drizzle-kit and the drizzle-orm migrator, Drizzle queries,
# transactions on one client, a lost update fixed with SELECT ... FOR UPDATE, and an Express API wired to it all.
# Every program runs against a real Postgres 16 database that the build creates for it and drops afterwards.
from kit import part, run, show, say, quiz, calc, ex, panel, srv, spread

MODULE = ('🚂', 'Node backends: Express and NestJS', 'js-node-backends',
          'Real servers on Node.js: Express 5 done properly, Postgres with pg and Drizzle, production hardening, then NestJS 12 from modules and dependency injection to shipping.')

PKG = '{\n  "type": "module",\n  "dependencies": { "express": "5.3.0", "pg": "8.23.1", "drizzle-orm": "0.45.4", "zod": "4.6.7" },\n  "devDependencies": { "drizzle-kit": "0.31.11" }\n}'

CALL = r'''
export async function call(method, path, body) {
  const res = await fetch(process.env.BASE + path, {
    method,
    headers: body ? { "content-type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  console.log(`${method} ${path}`.padEnd(40), res.status, await res.text());
}
'''

SCHEMA = r'''
import { pgTable, serial, text, integer, timestamp, check } from "drizzle-orm/pg-core";
import { sql } from "drizzle-orm";

// The tables, written once in code. drizzle-kit turns changes to this file into SQL migrations.
export const notes = pgTable("notes", {
  id: serial("id").primaryKey(),
  title: text("title").notNull().unique(),
  body: text("body").notNull().default(""),
  createdAt: timestamp("created_at", { withTimezone: true }).notNull().defaultNow(),
});

export const accounts = pgTable("accounts", {
  id: serial("id").primaryKey(),
  owner: text("owner").notNull(),
  balance: integer("balance").notNull(),
}, t => [check("balance_not_negative", sql`${t.balance} >= 0`)]);
'''

CONFIG = r'''
import { defineConfig } from "drizzle-kit";

export default defineConfig({
  dialect: "postgresql",
  schema: "./schema.js",
  out: "./drizzle",                 // migration SQL files are written here and committed to git
});
'''

MIGRATE = r'''
import pg from "pg";
import { drizzle } from "drizzle-orm/node-postgres";
import { migrate } from "drizzle-orm/node-postgres/migrator";

// Apply every migration in ./drizzle that this database has not seen yet, in order, then stop.
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
await migrate(drizzle({ client: pool }), { migrationsFolder: "./drizzle" });
const { rows } = await pool.query("select id, hash from drizzle.__drizzle_migrations order by id");
console.log("applied migrations:", rows.length);
await pool.end();
'''

DB = r'''
import pg from "pg";
import { drizzle } from "drizzle-orm/node-postgres";
import * as schema from "./schema.js";

// One pool for the whole process, created when the module is first imported
export const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 10 });
pool.on("error", e => console.error("lost an idle connection:", e.code));      // without this line it would end the process
export const db = drizzle({ client: pool, schema });
'''

CODES = {
    'setup': show(r'''
# Windows (PowerShell): PostgreSQL 16 with its command line tools
winget install PostgreSQL.PostgreSQL.16
# macOS
brew install postgresql@16
brew services start postgresql@16
# Linux (Ubuntu 24.04 ships PostgreSQL 16)
sudo apt install postgresql
sudo -u postgres createuser --superuser "$USER"

# every system
createdb notes_dev
psql notes_dev -c "select version()"
npm install pg@8.23.1 drizzle-orm@0.45.4
npm install --save-dev drizzle-kit@0.31.11
export DATABASE_URL=postgres://localhost/notes_dev      # PowerShell: $env:DATABASE_URL = "..."
''', 'Install PostgreSQL 16 and the database packages', lang='bash', note='Commands to type on your own computer',
        result='PostgreSQL runs as a background service on port 5432. createdb makes an empty database, and DATABASE_URL tells your program where it is. Keep the URL in an environment variable, never in the code.'),

    'pool': srv({'package.json': PKG, 'pool.mjs': r'''
import pg from "pg";

// A pool keeps a few open connections and lends them out. Here at most 2, to make the queue visible.
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 2, connectionTimeoutMillis: 500 });
pool.on("connect", () => console.log("  (pool opened a new connection)"));
const show = what => console.log(what.padEnd(34), `total=${pool.totalCount} idle=${pool.idleCount} waiting=${pool.waitingCount}`);

show("start");
const t0 = performance.now();
const jobs = [1, 2, 3, 4].map(n => pool.query("select pg_sleep(0.2), $1::int as n", [n]));
await new Promise(r => setTimeout(r, 50));
show("4 queries of 200 ms each");
await Promise.all(jobs);
console.log("all 4 done after about", Math.round((performance.now() - t0) / 100) * 100, "ms");
show("after the queries");

// pool.query borrows and returns a connection by itself. pool.connect() lends one to YOU.
const a = await pool.connect();
const b = await pool.connect();
show("2 checked out, not released");
try { await pool.query("select 1"); }
catch (e) { console.log("next query:", e.message); }
a.release();
b.release();
show("both released");
console.log("works again:", (await pool.query("select 1 as ok")).rows[0]);
await pool.end();
'''}, 'A pool of 2 connections, four queries, and a leak', client='node pool.mjs', db=True),

    'inject': srv({'package.json': PKG, 'http.mjs': CALL, 'server.mjs': r'''
import express from "express";
import pg from "pg";

const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
await pool.query(`create table users (id serial primary key, name text, email text);
  insert into users (name, email) values ('Asha', 'asha@shop.test'), ('Ravi', 'ravi@shop.test'), ('Meera', 'meera@shop.test')`);

const app = express();

// WRONG: user text glued into the SQL string. The text can change the meaning of the query.
app.get("/unsafe", async (req, res) => {
  const sql = `select name, email from users where name = '${req.query.name}'`;
  res.json((await pool.query(sql)).rows);
});

// RIGHT: a parameterised query. The SQL and the value travel separately, so the value is only ever a value.
app.get("/safe", async (req, res) => {
  const { rows } = await pool.query("select name, email from users where name = $1", [req.query.name]);
  res.json(rows);
});

app.listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
import { call } from "./http.mjs";

const trick = encodeURIComponent("x' or '1'='1");
await call("GET", "/unsafe?name=Asha");
await call("GET", "/unsafe?name=" + trick);
await call("GET", "/safe?name=Asha");
await call("GET", "/safe?name=" + trick);
const irish = encodeURIComponent("O'Brien");
await call("GET", "/unsafe?name=" + irish);
await call("GET", "/safe?name=" + irish);
'''}, 'SQL injection, and the parameterised query that stops it', start='node server.mjs', client='node client.mjs', db=True,
        show=['server.mjs', 'client.mjs'], replace=[(r'<!DOCTYPE html>[\s\S]*?</html>\n?', '(an HTML error page)')]),

    'migrate': srv({'package.json': PKG, 'schema.js': SCHEMA, 'drizzle.config.js': CONFIG, 'migrate.mjs': MIGRATE, 'columns.mjs': r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
const { rows } = await pool.query(`select table_name, column_name, data_type from information_schema.columns
  where table_schema = 'public' order by table_name, ordinal_position`);
for (const r of rows) console.log(`  ${r.table_name}.${r.column_name}`.padEnd(26), r.data_type);
await pool.end();
'''}, 'Generate a migration from the schema, apply it, look at the tables',
        client='drizzle-kit generate --name init > /dev/null && cat drizzle/0000_init.sql && echo && echo "--- run 1" && node migrate.mjs && echo "--- run 2" && node migrate.mjs && node columns.mjs',
        db=True, show=['schema.js', 'drizzle.config.js', 'migrate.mjs'],
        shown_cmd='$ npx drizzle-kit generate --name init     # writes drizzle/0000_init.sql\n$ cat drizzle/0000_init.sql\n$ node migrate.mjs                          # run 1\n$ node migrate.mjs                          # run 2 does nothing new\n$ node columns.mjs'),

    'drizzle': srv({'package.json': PKG, 'schema.js': SCHEMA, 'drizzle.config.js': CONFIG, 'migrate.mjs': MIGRATE, 'db.js': DB, 'queries.mjs': r'''
import { eq, ilike, desc, count, sql } from "drizzle-orm";
import { db, pool } from "./db.js";
import { notes } from "./schema.js";

// insert ... returning: get the new rows back in the same round trip
const added = await db.insert(notes).values([
  { title: "Buy milk" }, { title: "Call the bank", body: "about the card" }, { title: "Book train" },
]).returning({ id: notes.id, title: notes.title });
console.log("inserted:", added);

// A query builder that reads like SQL, with typed columns
const found = await db.select({ id: notes.id, title: notes.title }).from(notes)
  .where(ilike(notes.title, "%b%")).orderBy(desc(notes.id)).limit(2);
console.log("search:", found);

const [{ n }] = await db.select({ n: count() }).from(notes);
console.log("count:", n);

await db.update(notes).set({ body: "two litres" }).where(eq(notes.id, 1));
console.log("relational query:", await db.query.notes.findFirst({ where: eq(notes.id, 1), columns: { title: true, body: true } }));

// See the SQL Drizzle sends. Values are always parameters, never pasted into the text.
console.log(db.select().from(notes).where(eq(notes.title, "x' or '1'='1")).toSQL());

// The sql tag escapes values too, for the rare query the builder cannot express
const { rows } = await db.execute(sql`select upper(${notes.title}) as t from ${notes} where ${notes.id} = ${2}`);
console.log("raw sql:", rows);
await pool.end();
'''}, 'Drizzle queries on a real database', client='drizzle-kit generate --name init > /dev/null && node migrate.mjs && node queries.mjs', db=True,
        show=['db.js', 'queries.mjs'], shown_cmd='$ npx drizzle-kit generate --name init && node migrate.mjs\n$ node queries.mjs'),

    'pids': srv({'package.json': PKG, 'pids.mjs': r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 3 });

// Every pool.query may run on a DIFFERENT connection. Each connection is its own Postgres process.
const pids = await Promise.all([1, 2, 3].map(() =>
  pool.query("select pg_backend_pid() as pid, pg_sleep(0.1)").then(r => r.rows[0].pid)));
console.log("three pool.query calls ran on", new Set(pids).size, "different connections");

// So BEGIN on one call and UPDATE on the next are NOT one transaction. Take one client for the whole thing.
const client = await pool.connect();
try {
  const one = (await client.query("select pg_backend_pid() as pid")).rows[0].pid;
  const two = (await client.query("select pg_backend_pid() as pid")).rows[0].pid;
  console.log("one client, same connection twice:", one === two);
} finally {
  client.release();
}
await pool.end();
'''}, 'Why a transaction needs one client', client='node pids.mjs', db=True),

    'transfer': srv({'package.json': PKG, 'bank.mjs': r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
await pool.query(`create table accounts (id int primary key, owner text, balance int not null check (balance >= 0));
  insert into accounts values (1, 'Asha', 100), (2, 'Ravi', 50)`);

// Move money: both updates happen, or neither does
async function transfer(from, to, amount) {
  const client = await pool.connect();
  try {
    await client.query("BEGIN");
    await client.query("update accounts set balance = balance + $1 where id = $2", [amount, to]);
    await client.query("update accounts set balance = balance - $1 where id = $2", [amount, from]);   // the check may fail here
    await client.query("COMMIT");
    return "committed";
  } catch (e) {
    await client.query("ROLLBACK");
    return `rolled back (${e.message})`;
  } finally {
    client.release();                          // always give the connection back
  }
}

const balances = async () => (await pool.query("select owner, balance from accounts order by id")).rows.map(r => `${r.owner} ${r.balance}`).join(", ");
console.log("start:      ", await balances());
console.log("send 30:    ", await transfer(1, 2, 30), "|", await balances());
console.log("send 500:   ", await transfer(1, 2, 500), "|", await balances());
await pool.end();
'''}, 'A transfer with BEGIN, COMMIT and ROLLBACK', client='node bank.mjs', db=True),

    'lost': srv({'package.json': PKG, 'race.mjs': r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 4 });
const reset = () => pool.query("drop table if exists wallet; create table wallet (id int primary key, balance int); insert into wallet values (1, 100)");
const pause = ms => new Promise(r => setTimeout(r, ms));

// Read the balance, think for 50 ms, write the new balance. Two of these run at the same time.
async function withdraw(amount, lock) {
  const c = await pool.connect();
  try {
    await c.query("BEGIN");
    const { rows } = await c.query(`select balance from wallet where id = 1 ${lock ? "for update" : ""}`);
    const balance = rows[0].balance;
    await pause(50);
    if (balance < amount) { await c.query("ROLLBACK"); return `refused, saw ${balance}`; }
    await c.query("update wallet set balance = $1 where id = 1", [balance - amount]);
    await c.query("COMMIT");
    return `paid ${amount}, saw ${balance}`;
  } finally { c.release(); }
}

for (const lock of [false, true]) {
  await reset();
  const results = await Promise.all([withdraw(70, lock), withdraw(70, lock)]);
  const { rows } = await pool.query("select balance from wallet");
  console.log(lock ? "with FOR UPDATE:   " : "without a lock:    ", results.join(" | "), "| final balance", rows[0].balance);
}
await pool.end();
'''}, 'Two withdrawals at once: a lost update, then a row lock', client='node race.mjs', db=True),

    'dtx': srv({'package.json': PKG, 'schema.js': SCHEMA, 'drizzle.config.js': CONFIG, 'migrate.mjs': MIGRATE, 'db.js': DB, 'tx.mjs': r'''
import { eq, sql } from "drizzle-orm";
import { db, pool } from "./db.js";
import { accounts } from "./schema.js";

await db.insert(accounts).values([{ owner: "Asha", balance: 100 }, { owner: "Ravi", balance: 50 }]);

// db.transaction takes one connection, sends BEGIN, and COMMITs when the callback returns.
// If the callback throws, Drizzle sends ROLLBACK and rethrows.
async function transfer(from, to, amount) {
  return db.transaction(async tx => {
    const [src] = await tx.select().from(accounts).where(eq(accounts.id, from)).for("update");
    if (src.balance < amount) throw new Error(`only ${src.balance} available`);
    await tx.update(accounts).set({ balance: sql`${accounts.balance} - ${amount}` }).where(eq(accounts.id, from));
    await tx.update(accounts).set({ balance: sql`${accounts.balance} + ${amount}` }).where(eq(accounts.id, to));
    return `moved ${amount}`;
  });
}

const show = async () => (await db.select().from(accounts).orderBy(accounts.id)).map(a => `${a.owner} ${a.balance}`).join(", ");
console.log(await transfer(1, 2, 40), "|", await show());
try { await transfer(1, 2, 999); } catch (e) { console.log("failed:", e.message, "|", await show()); }
await pool.end();
'''}, 'The same transfer with db.transaction in Drizzle', client='drizzle-kit generate --name init > /dev/null && node migrate.mjs && node tx.mjs', db=True,
        show=['tx.mjs'], shown_cmd='$ npx drizzle-kit generate --name init && node migrate.mjs\n$ node tx.mjs'),

    'api': srv({'package.json': PKG, 'schema.js': SCHEMA, 'drizzle.config.js': CONFIG, 'migrate.mjs': MIGRATE, 'db.js': DB, 'http.mjs': CALL, 'notes-repo.mjs': r'''
import { eq, desc } from "drizzle-orm";
import { db } from "./db.js";
import { notes } from "./schema.js";

// The repository is the only file that knows about tables. Routes call these functions.
export const notesRepo = {
  list: () => db.select().from(notes).orderBy(desc(notes.id)),
  get: async id => (await db.select().from(notes).where(eq(notes.id, id)))[0],
  create: async data => (await db.insert(notes).values(data).returning())[0],
  remove: async id => (await db.delete(notes).where(eq(notes.id, id)).returning({ id: notes.id })).length > 0,
};
''', 'server.mjs': r'''
import express from "express";
import { z } from "zod";
import { pool } from "./db.js";
import { notesRepo } from "./notes-repo.mjs";

const app = express();
app.use(express.json());
const NewNote = z.object({ title: z.string().trim().min(1).max(80), body: z.string().max(2000).optional() }).strict();
const Id = z.coerce.number().int().positive();

app.get("/notes", async (req, res) => res.json(await notesRepo.list()));
app.get("/notes/:id", async (req, res) => {
  const note = await notesRepo.get(Id.parse(req.params.id));
  note ? res.json(note) : res.status(404).json({ error: "note not found" });
});
app.post("/notes", async (req, res) => res.status(201).json(await notesRepo.create(NewNote.parse(req.body))));
app.delete("/notes/:id", async (req, res) => res.sendStatus((await notesRepo.remove(Id.parse(req.params.id))) ? 204 : 404));

// Database errors carry a SQLSTATE code. Drizzle keeps the driver error in err.cause.
const PG = { "23505": [409, "already exists"], "23503": [409, "still referenced"], "23514": [422, "breaks a rule"] };
app.use((err, req, res, next) => {
  if (err.name === "ZodError") return res.status(400).json({ error: "invalid request", issues: err.issues.map(i => i.message) });
  const pgErr = err.cause ?? err;
  if (PG[pgErr.code]) return res.status(PG[pgErr.code][0]).json({ error: PG[pgErr.code][1], constraint: pgErr.constraint });
  console.error(err);
  res.status(500).json({ error: "internal error" });
});

const server = app.listen(Number(process.env.PORT ?? 3000));
process.on("SIGTERM", () => server.close(() => pool.end()));   // the next chapter does this properly
''', 'client.mjs': r'''
import { call } from "./http.mjs";

await call("POST", "/notes", { title: "Buy milk" });
await call("POST", "/notes", { title: "Buy milk" });
await call("POST", "/notes", { title: "" });
await call("GET", "/notes/1");
await call("GET", "/notes/abc");
await call("DELETE", "/notes/1");
await call("GET", "/notes");
'''}, 'An Express API on Postgres with a repository and SQLSTATE errors', pre='drizzle-kit generate --name init > /dev/null && node migrate.mjs',
        start='node server.mjs', client='node client.mjs', db=True, show=['notes-repo.mjs', 'server.mjs', 'client.mjs'],
        shown_cmd='$ npx drizzle-kit generate --name init && node migrate.mjs\n$ node server.mjs          # terminal 1: start the server\n$ node client.mjs          # terminal 2: send real requests'),
}


CODES['restart'] = srv({'package.json': PKG,'server.mjs':r'''
import express from "express";
const app = express();
const notes = new Map();                       // lives inside this one process
app.use(express.json());
app.post("/notes", (req, res) => { notes.set(notes.size + 1, req.body.title); res.status(201).json({ count: notes.size }); });
app.get("/notes", (req, res) => res.json([...notes.values()]));
const server = app.listen(0, "127.0.0.1", () => process.send(server.address().port));
''', 'try.mjs':r'''
import { fork } from "node:child_process";
async function start(name) {
  const child = fork("server.mjs");
  const port = await new Promise(resolve => child.once("message", resolve));
  const call = async (method, body) => {
    const res = await fetch(`http://127.0.0.1:${port}/notes`, { method, headers: { "content-type": "application/json" }, body: body && JSON.stringify(body) });
    console.log(name.padEnd(18), method.padEnd(5), JSON.stringify(await res.json()));
  };
  return { call, stop: () => new Promise(r => { child.once("exit", r); child.kill(); }) };
}
let a = await start("server A");
const b = await start("server B");
await a.call("POST", { title: "Buy milk" });
await a.call("GET");
await b.call("GET");                           // the second copy has its own Map
await a.stop();
a = await start("server A, again");
await a.call("GET");                           // and a restart forgets everything
await a.stop();
await b.stop();
'''},'A Map in memory, two servers and a restart', client='node try.mjs')

CODES['connect'] = srv({'package.json': PKG,'cost.mjs':r'''
import pg from "pg";
const url = process.env.DATABASE_URL, N = 200;
const time = async work => { const t = performance.now(); for (let i = 0; i < N; i++) await work(); return (performance.now() - t) / N; };

const fresh = await time(async () => {
  const c = new pg.Client({ connectionString: url });
  await c.connect(); await c.query("select 1"); await c.end();
});
const pool = new pg.Pool({ connectionString: url });
const pooled = await time(() => pool.query("select 1"));
console.log(`new connection each time: ${fresh.toFixed(2)} ms per query`);
console.log(`from the pool:            ${pooled.toFixed(2)} ms per query`);
console.log(`about ${Math.round(fresh / pooled)} times as long`);
await pool.end();
'''},'The price of opening a connection', client='node cost.mjs', db=True)

CODES['sortid'] = srv({'package.json': PKG,'sort.mjs':r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
await pool.query(`create table dishes (name text, price int); insert into dishes values ('Dosa', 120), ('Idli', 60), ('Vada', 80)`);

const names = async (text, values) => (await pool.query(text, values)).rows.map(r => r.name).join(", ");
console.log("order by $1:        ", await names("select name from dishes order by $1", ["price"]));   // sorts by a constant text

const SORTS = { price: "price", name: "name", newest: "price desc" };       // the only texts that may enter the SQL
const list = sort => names(`select name from dishes order by ${SORTS[sort] ?? "name"}`);
console.log("sort=price:         ", await list("price"));
console.log("sort=price; drop...:", await list("price; drop table dishes"));
console.log("ids in a list:      ", await names("select name from dishes where price = any($1)", [[60, 80]]));
await pool.end();
'''},'What a parameter cannot do, and a list that helps', client='node sort.mjs', db=True)

CODES['atomic'] = srv({'package.json': PKG,'atomic.mjs':r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
await pool.query("create table wallet (id int primary key, balance int not null, version int not null default 1); insert into wallet values (1, 100)");

// Way 1: one statement does the reading, the check and the writing
const atomic = async amount => {
  const { rowCount } = await pool.query("update wallet set balance = balance - $1 where id = 1 and balance >= $1", [amount]);
  return rowCount === 1 ? "paid" : "refused";
};
console.log("one statement:  ", (await Promise.all([atomic(70), atomic(70)])).join(", "), "| balance", (await pool.query("select balance from wallet")).rows[0].balance);

// Way 2: a version number, the write only counts when nobody else wrote in between
await pool.query("update wallet set balance = 100, version = 1");
const optimistic = async (amount, name) => {
  for (let attempt = 1; attempt <= 3; attempt++) {
    const { rows: [w] } = await pool.query("select balance, version from wallet where id = 1");
    await new Promise(r => setTimeout(r, 50));                         // the slow thinking in between
    if (w.balance < amount) return `${name}: refused at attempt ${attempt}, saw ${w.balance}`;
    const { rowCount } = await pool.query("update wallet set balance = $1, version = version + 1 where id = 1 and version = $2", [w.balance - amount, w.version]);
    if (rowCount === 1) return `${name}: paid at attempt ${attempt}`;
  }
  return `${name}: gave up`;
};
console.log("version column: ", (await Promise.all([optimistic(70, "A"), optimistic(70, "B")])).sort().join(" | "));
console.log("final row:      ", (await pool.query("select balance, version from wallet")).rows[0]);
await pool.end();
'''},'One statement, and a version column', client='node atomic.mjs', db=True)

CODES['deadlock'] = srv({'package.json': PKG,'deadlock.mjs':r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
await pool.query("create table accounts (id int primary key, balance int); insert into accounts values (1, 100), (2, 100)");
const pause = ms => new Promise(r => setTimeout(r, ms));

async function move(first, second) {
  const c = await pool.connect();
  try {
    await c.query("BEGIN");
    await c.query("select 1 from accounts where id = $1 for update", [first]);
    await pause(100);
    await c.query("select 1 from accounts where id = $1 for update", [second]);
    await c.query("COMMIT");
    return "done";
  } catch (e) {
    await c.query("ROLLBACK");
    return `${e.code} ${e.message}`;
  } finally { c.release(); }
}
console.log("opposite order:", (await Promise.all([move(1, 2), move(2, 1)])).sort().join(" | "));
console.log("same order:    ", (await Promise.all([move(1, 2), move(1, 2)])).join(" | "));
await pool.end();
'''},'Two locks in opposite order, and in the same order', client='node deadlock.mjs', db=True)

CODES['leakfix'] = srv({'package.json': PKG, 'broken.mjs': r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 1 });

const client = await pool.connect();
try {
  await client.query("BEGIN");
  await client.query("selec 1");                    // a typing mistake
} catch (e) {
  console.log("first user: ", e.code, e.message);
} finally {
  client.release();                                 // and nobody sent ROLLBACK
}
try { await pool.query("select 1"); }
catch (e) { console.log("second user:", e.code, e.message); }
await pool.end();
'''}, 'A connection given back in the middle of a broken transaction', client='node broken.mjs', db=True)

CODES['poolcrash'] = srv({'package.json': PKG, 'idle.mjs': r'''
import pg from "pg";
const connectionString = process.env.DATABASE_URL;
const pool = new pg.Pool({ connectionString });
if (process.argv[2] === "listen") pool.on("error", e => console.log("lost an idle connection:", e.code, e.message));

await pool.query("select 1");                       // the pool now keeps one idle connection
const admin = new pg.Client({ connectionString });  // stands for a restart of the database: it cuts all other connections
await admin.connect();
await admin.query("select pg_terminate_backend(pid) from pg_stat_activity where datname = current_database() and pid <> pg_backend_pid()");
await new Promise(r => setTimeout(r, 200));
console.log("next query:", (await pool.query("select 1 as ok")).rows[0]);
await pool.end();
await admin.end();
'''}, 'An idle connection is cut, with and without a listener', client='node idle.mjs listen; echo; node idle.mjs', db=True, expect='fail',
    shown_cmd='$ node idle.mjs listen\n$ node idle.mjs', until=r'^Emitted')

CODES['types'] = srv({'package.json': PKG,'types.mjs':r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
const { rows: [r] } = await pool.query(`select 7::int as int, count(*) as count, 9007199254740993::bigint as big, 19.90::numeric(10,2) as price,
  '2026-12-25 10:00+00'::timestamptz as at, '{"a":1}'::jsonb as doc, array[1,2] as list, null as nothing from generate_series(1, 3)`);
for (const [k, v] of Object.entries(r)) console.log(k.padEnd(8), v === null ? "null" : v.constructor.name.padEnd(7), v);
console.log("count + 1 =", r.count + 1);
await pool.end();
'''},'What each Postgres type becomes in JavaScript', client='node types.mjs', db=True)

CODES['nplus'] = srv({'package.json': PKG,'nplus.mjs':r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
await pool.query(`create table authors (id int primary key, name text); create table notes (id int primary key, author_id int references authors, title text);
  insert into authors select n, 'Author ' || n from generate_series(1, 200) n;
  insert into notes select n, n, 'Note ' || n from generate_series(1, 200) n`);

let sent = 0;
const q = (...args) => { sent++; return pool.query(...args); };      // counts what we send
const measure = async work => { sent = 0; const t = performance.now(), data = await work(); return { data, sent, ms: performance.now() - t }; };

const loop = await measure(async () => {
  const { rows } = await q("select id, author_id, title from notes order by id");
  for (const n of rows) n.author = (await q("select name from authors where id = $1", [n.author_id])).rows[0].name;
  return rows;
});
const join = await measure(async () => (await q(`select n.id, n.author_id, n.title, a.name as author
  from notes n join authors a on a.id = n.author_id order by n.id`)).rows);

console.log("loop:", loop.sent, "queries");
console.log("join:", join.sent, "query");
console.log("same data:", JSON.stringify(loop.data) === JSON.stringify(join.data));
console.log("the loop took more than 10 times as long:", loop.ms > 10 * join.ms);
await pool.end();
'''},'One question for each note, or one join', client='node nplus.mjs', db=True)

CODES['page'] = srv({'package.json': PKG,'pages.mjs':r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
await pool.query("create table notes (id serial primary key, title text); insert into notes (title) select 'Note ' || n from generate_series(1, 7) n");
const pageByNumber = async p => (await pool.query("select id from notes order by id desc limit 3 offset $1", [(p - 1) * 3])).rows.map(r => r.id);
const pageAfter = async last => (await pool.query("select id from notes where id < $1 order by id desc limit 3", [last ?? 2 ** 31 - 1])).rows.map(r => r.id);
const p1 = await pageByNumber(1), k1 = await pageAfter();
await pool.query("insert into notes (title) values ('A new note')");          // somebody writes between the two clicks
console.log("offset: ", p1, await pageByNumber(2));
console.log("cursor: ", k1, await pageAfter(k1.at(-1)));
await pool.end();
'''},'Pages by number, and pages after a note', client='node pages.mjs', db=True)

CODES['loose'] = srv({'package.json': PKG, 'loose.mjs': r'''
import pg from "pg";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 3 });
await pool.query("create table accounts (id int primary key, balance int); insert into accounts values (1, 100), (2, 50)");
await Promise.all([1, 2, 3].map(() => pool.query("select pg_sleep(0.05)")));       // now three connections are open

await pool.query("BEGIN");
await Promise.all([
  pool.query("select pg_sleep(0.05)"),                                             // somebody else's request
  pool.query("update accounts set balance = balance - 70 where id = 1"),           // ours, on another connection
]);
await pool.query("ROLLBACK");                                                      // we changed our mind
console.log("after ROLLBACK:", (await pool.query("select balance from accounts where id = 1")).rows[0]);
await pool.end();
'''}, 'BEGIN and ROLLBACK through the pool: nothing is undone', client='node loose.mjs', db=True)

SCHEMA2 = SCHEMA.replace('import { pgTable, serial, text, integer,','import { pgTable, serial, text, integer, boolean,').replace('  createdAt: timestamp','  pinned: boolean("pinned").notNull().default(false),          // new\n  createdAt: timestamp')

CODES['second'] = srv({'package.json': PKG,'schema.js':SCHEMA,'schema2.js':SCHEMA2,'drizzle.config.js':CONFIG,'migrate.mjs':r'''
import pg from "pg";
import { drizzle } from "drizzle-orm/node-postgres";
import { migrate } from "drizzle-orm/node-postgres/migrator";

const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
try { await migrate(drizzle({ client: pool }), { migrationsFolder: "./drizzle" }); }
catch (e) { console.log("migration failed:", e.cause.message); process.exitCode = 1; }
const { rows: [m] } = await pool.query("select count(*)::int as n from drizzle.__drizzle_migrations");
const { rows } = await pool.query("select column_name as c from information_schema.columns where table_name = 'notes' order by ordinal_position");
console.log(`applied: ${m.n}, notes has: ${rows.map(r => r.c).join(", ")}`);
await pool.end();
''','run.sh':r'''
drizzle-kit generate --name init > /dev/null
echo "--- 1. the first migration"; node migrate.mjs
cp schema2.js schema.js                                   # the schema now has a column pinned
drizzle-kit generate --name pinned > /dev/null
echo "--- 2. what drizzle-kit wrote"; cat drizzle/0001_pinned.sql; echo
node migrate.mjs
echo "--- 3. somebody edits the applied file 0000"
sed -i 's/"body" text/"text" text/' drizzle/0000_init.sql; node migrate.mjs
echo "--- 4. two new files, the second one is broken"
printf 'ALTER TABLE "notes" ADD COLUMN "colour" text;' > drizzle/0002_colour.sql
printf 'ALTER TABLE "nots" ADD COLUMN "size" integer;' > drizzle/0003_size.sql
node journal.mjs 0002_colour 0003_size
node migrate.mjs
''','journal.mjs':r'''
import { readFileSync, writeFileSync } from "node:fs";
const f = "drizzle/meta/_journal.json", j = JSON.parse(readFileSync(f, "utf8"));
for (const tag of process.argv.slice(2)) j.entries.push({ idx: j.entries.length, version: "7", when: Date.now() + j.entries.length, tag, breakpoints: true });
writeFileSync(f, JSON.stringify(j));
'''},'A second migration, an edited one and a broken one', client='sh run.sh', expect='fail', db=True, show=['schema2.js', 'migrate.mjs', 'run.sh'], shown_cmd='$ sh run.sh')

CODES['twice'] = srv({**CODES['api']['files'],'race.test.mjs':r'''
import { test } from "node:test";
import assert from "node:assert/strict";

const create = title => fetch(process.env.BASE + "/notes", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ title }) });

test("the same title twice at the same moment: one 201, one 409", async () => {
  for (let round = 1; round <= 20; round++) {
    const answers = await Promise.all([create("Note " + round), create("Note " + round)]);
    assert.deepEqual(answers.map(r => r.status).sort(), [201, 409]);
  }
});
'''},'The same title twice at the same moment', pre=CODES['api']['pre'], start='node server.mjs', client='node --test --test-reporter=spec race.test.mjs', db=True, show=['race.test.mjs'], replace=[(r'\(\d+(\.\d+)?ms\)', '(… ms)'), (r'duration_ms [\d.]+', 'duration_ms …')])

CODES['pool']['notes'] = {'pool.mjs': [
    ('max: 2', 'At most two connections. The default is 10.'),
    ('connectionTimeoutMillis: 500', 'How long a query may wait for a free connection before it fails.'),
    ('pool.query("select pg_sleep(0.2)', 'Borrows a connection, asks, and gives the connection back by itself.'),
    ('const a = await pool.connect()', 'Now the connection is yours until you call release().'),
    ('a.release()', 'In real code this stands in a finally block.')]}
CODES['transfer']['notes'] = {'bank.mjs': [
    ('const client = await pool.connect()', 'One connection for the whole transaction.'),
    ('query("BEGIN")', 'From here on the changes are private.'),
    ('the check may fail here', 'Ravi already has the money at this point, but only inside the transaction.'),
    ('query("ROLLBACK")', 'Undoes everything since BEGIN, also the update that worked.'),
    ('client.release()', 'Runs in every case, after COMMIT and after ROLLBACK.')]}
CODES['api']['notes'] = {'server.mjs': [
    ('Id.parse(req.params.id)', 'Throws a ZodError for abc, so the question never reaches Postgres.'),
    ('const PG = {', 'SQLSTATE codes that we expect, each with a status and a text for the client.'),
    ('err.cause ?? err', 'Drizzle keeps the error of the driver in cause.'),
    ('constraint: pgErr.constraint', 'The name of the broken rule, without any SQL.')]}

DG = {
    'layers': {'t': 'From a route to a row on disk', 'w': 900, 'h': 300, 'mw': 640,
               'n': [['route', 30, 120, 150, 60, 'Route handler', {'c': 1, 'sub': 'Express'}],
                     ['repo', 220, 120, 150, 60, 'Repository', {'c': 2, 'sub': 'notesRepo'}],
                     ['orm', 410, 120, 150, 60, 'Drizzle', {'c': 3, 'sub': 'builds SQL'}],
                     ['pool', 600, 120, 130, 60, 'pg Pool', {'c': 4, 'sub': 'max 10'}],
                     ['pgs', 760, 120, 120, 60, 'Postgres', {'c': 5, 'sub': 'port 5432'}],
                     ['mig', 410, 230, 150, 56, 'Migrations', {'c': 2, 'sub': 'drizzle/*.sql'}]],
               'e': [['route', 'repo', {'id': 'l1'}], ['repo', 'orm', {'id': 'l2'}], ['orm', 'pool', {'id': 'l3'}], ['pool', 'pgs', {'id': 'l4'}], ['mig', 'pgs', {'id': 'l5', 'd': 1}]],
               'st': [[['route'], 'The route handler knows HTTP: status codes, validation, JSON. It should not know table names.'],
                      [['repo', 'l1'], 'The repository is the only place that talks about tables. Tests can swap it for a fake.'],
                      [['orm', 'l2'], 'Drizzle turns typed method calls into SQL text plus a list of parameters.'],
                      [['pool', 'l3'], 'The pool lends an open connection, sends the query, and takes the connection back.'],
                      [['pgs', 'l4'], 'Postgres runs the query in its own process for that connection and returns rows.'],
                      [['mig', 'l5'], 'Migrations change the tables themselves, once, in order, before the new code serves traffic.']]},
}

PARTS = [
    part('why-db', '🗄️', 'Why the notes must leave the program', '''
<p>A small library starts with one friendly librarian who keeps everything in her head. She knows which books exist and who borrowed them. It works wonderfully until the evening when she falls ill. The next morning somebody else sits at the desk, just as friendly, and knows nothing at all. And if the library opens a second desk because the queue is long, the two people at the desks remember different things, and one of them lends out a book that the other gave away an hour ago.</p>
<p>So every real library has a catalogue. It stands in the building and not in a head. Everybody at every desk reads and writes the same one, and it is still there after the lights went out. A <b>database</b> is this catalogue for programs. It is a separate program with one job, to keep data safe and correct while many others use it. The desk is your Express server. The mapping has one weak point. A paper catalogue shows what is written in it to anyone who opens the drawer. A database answers questions, and it can also refuse a change that would break a rule. That makes it more like a very strict colleague than a drawer.</p>
<h3>What the Map forgets</h3>
<p>In {{ch:js-express}} the notes lived in a <code>Map</code>, a variable inside the program. That is the head of the librarian. This program starts two copies of such a server and then starts one of them again.</p>
[[restart]]
<p>Server A stored a note and could read it back. Server B, a copy with the same code, has an empty list, because its <code>Map</code> is another object in another process. After the restart even server A knows nothing. Now think of a normal week in production. A new version goes out on Tuesday, which is a restart. The service runs as three copies so that it survives a broken machine, which means three different truths. The data has to live outside.</p>
<p>You might write it to a file. That solves the restart, and then a row of new questions arrives. Two processes write at the same moment, and one overwrites the other. The power fails in the middle of a line. You want all notes with the word bank in them, and you read the whole file each time. People have solved these problems with great care over fifty years, and the result is called a relational database. It keeps data in <b>tables</b>. A table has columns with a name and a type, and each entry is a <b>row</b>. You talk to it in a language called <b>SQL</b>. This chapter uses <b>PostgreSQL 16</b>, usually called Postgres, which is free and used everywhere from hobby projects to banks.</p>
<h3>The way of one question</h3>
<p>Between a route and a row on the disk stand several parts, and it helps to know their names before you use them. Step through the picture.</p>
<div class="viz" data-viz="flow" data-k="layers"></div>
<p>The route knows HTTP and nothing about tables. The <b>repository</b> is a small file of your own that holds all questions about notes, so that they are not scattered over the routes. <b>Drizzle</b> is a library that builds SQL from JavaScript calls. A library that stands between objects and tables is called an <b>ORM</b>, object relational mapper. The <b>pool</b> keeps a few open connections and lends them out. The package <b>pg</b>, the <b>driver</b>, speaks the network language of Postgres, and both Drizzle and the pool rest on it. Then comes Postgres itself. The migrations stand beside this way, because they change the shape of the tables and run before the server starts.</p>
<p>You could leave out Drizzle and write all SQL yourself, and many good teams do. For this reason the lessons about the pool, about values and about races use only the driver. You will see what every query really does, and later you will see what Drizzle saves you.</p>
<h3>What it costs</h3>
<p>A <code>Map</code> answers in less than a microsecond. A question to a database on the same machine takes something like a tenth of a millisecond, and over a network half a millisecond or more. That is hundreds of times longer, and it is the reason for the pool, for asking one good question instead of a hundred small ones, and for the caches of a later chapter. You also have a second program that must be installed, watched and backed up.</p>
<p>The backup deserves a story. On 31 January 2017 an engineer at GitLab, late in the evening and in the middle of an incident, deleted the data directory on the wrong server, the one that was in use. Then it turned out that several ways of making backups had not been working, and nobody had noticed. The company lost about six hours of data. They wrote about it with unusual honesty in a <a href="https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/" target="_blank" rel="noopener">public report</a>. Its lesson fits into one sentence. A backup that you have never restored is only a hope.</p>
<p>When can you do without a database? If the data can be computed again, if losing it hurts nobody, and if there is only one process. A short lived cache is such a case. For anything that a user typed, use a database from the first day.</p>
<p>A common belief is that a database is a place to put things. That is the smaller half. The larger half is that it keeps promises while a hundred programs pull at it at once. The last lessons of this chapter are about those promises.</p>
''', kw=['database', 'PostgreSQL', 'Postgres', 'table', 'row', 'SQL', 'ORM', 'driver', 'pg', 'node-postgres', 'Drizzle ORM', 'persistence', 'repository', 'state in memory', 'GitLab outage 2017', 'backup', 'restore test']),

    part('setup', '💻', 'Install PostgreSQL and the packages', '''
<p>Postgres is a program that runs in the background and waits on port 5432. After the installation you create an empty database and put its address into an environment variable. The code reads the address from there, so the same code can talk to the database on your laptop, to the one for tests and to the real one.</p>
[[setup]]
<p>The address looks like a web address: <code>postgres://user:password@machine:5432/notes_dev</code>. The last piece is the name of the database. It contains a password in most places, so it never goes into the code or into git. <code>psql</code> is the small terminal program of Postgres. Type <code>\\dt</code> in it to list the tables, <code>\\d notes</code> to see the columns of one, and <code>\\q</code> to leave.</p>
<p>Make one database for each purpose. <code>notes_dev</code> is for playing. <code>notes_test</code> belongs to the tests, which may empty it at any time. The production database lives on another machine, with another password, and your laptop should not be able to reach it by accident. In the story of the last lesson, a command that was meant for one server ran on another.</p>
''', kw=['install PostgreSQL', 'createdb', 'psql', 'DATABASE_URL', 'npm install pg', 'drizzle-kit', 'environment variable', 'port 5432', 'Windows', 'macOS', 'Linux']),

    part('pool', '🏊', 'The connection pool: a few desks and a queue', '''
<p>Think of a bank with three counters and a row of chairs. When you come in, you take the first free counter. When all are busy, you sit down and wait, and usually it takes a minute. The bank does not build a new counter for each customer and tear it down afterwards. That would be absurd, because the building work would take longer than the business. It is also the reason why one impolite customer who falls asleep at a counter is felt by everybody on the chairs.</p>
<p>A counter is a <b>connection</b> to Postgres, a line that stays open and carries one question at a time. The bank hall is the <b>pool</b>, an object that keeps a few connections open and lends them out. The chairs are a queue inside your Node.js process. The comparison ends where the building starts. A bank decides the number of counters once. A pool starts with none and opens a new connection when somebody needs one, up to a limit that you set.</p>
<h3>Why not simply connect each time</h3>
<p>To open a connection, the two programs first shake hands over the network. Often they agree on encryption, then you log in, and then Postgres starts a whole process of the operating system just for you. Only then can you ask your question. Here is the price, measured with the smallest question there is.</p>
[[connect]]
<p>The exact numbers change with every machine and every run. The relation does not. Opening a connection takes several milliseconds even though both programs run on the same computer, and the question itself takes a small part of one. Across a network with encryption the difference grows. If each request opened its own connection, your server would spend nearly all of its time shaking hands.</p>
<h3>A pool with two counters</h3>
<p>With <code>pg</code>, you create a pool once and call <code>pool.query(...)</code>. That call takes a free connection, sends the question, and gives the connection back when the answer has arrived. This program uses a limit of 2, so that you can watch a queue form. The function <code>pg_sleep(0.2)</code> asks Postgres to wait for 0.2 seconds and stands for a slow question.</p>
[[pool]]
<p>At the start there is no connection at all. Then four questions arrive together. The pool opens two connections and has to let the other two wait, and the line says exactly that: total 2, idle 0, waiting 2. Each round takes 200 milliseconds and there are two rounds, so all are done after about 400. Afterwards both connections are idle. They stay open for the next customer.</p>
<p>The second half of the output is about falling asleep at the counter. <code>pool.connect()</code> is another way to borrow. It gives you the connection itself, and you keep it until you call <code>release()</code>. The program borrowed both and did not return them. The next ordinary question found no free connection, waited for half a second and failed with <code>timeout exceeded when trying to connect</code>. That limit is <code>connectionTimeoutMillis</code>. If you do not set it, the question waits for ever. After the two releases everything works again.</p>
<h3>Watch the queue</h3>
<p>In the animation each question holds a connection for two ticks of a clock. First give the pool enough connections. Then make request 1 forget its release and see what a single leak does to the others.</p>
<div class="viz" data-viz="jspool"></div>
<p>The leaked connection never comes back. A pool of three behaves like a pool of two from then on, and after the third leak it is a pool of zero. This is why such a fault is so confusing in production. The server runs well for hours, slows down, and then every request that needs the database fails, while the database itself has nothing to do. So <code>release()</code> belongs into a <code>finally</code> block, which runs also when an error was thrown. And use <code>pool.query</code> wherever you can, because it returns the connection for you.</p>
<h3>How large should it be</h3>
<p>The first instinct is a large pool, so that nobody waits. But a connection is only useful while Postgres can work on it, and Postgres has a few processor cores and a disk. A hundred questions at once on four cores get in each other's way. You can calculate what you need. If 300 questions arrive each second and each takes 20 milliseconds, then on average 300 × 0.02 = 6 connections are busy. This is called Little's law. Give it some room for bad moments, and 10, the default of <code>pg</code>, is a sound start.</p>
<p>There is also a hard limit on the other side. Postgres accepts 100 connections unless somebody changes <code>max_connections</code>. Ten copies of your server with <code>max: 20</code> want 200. In a quiet week nobody notices, and on the busiest day of the year half of them are refused. Multiply the pool size by the number of copies before you raise it, and remember that during a release the old and the new copies run at the same time.</p>
<h3>The connection that dies in its sleep</h3>
<p>An idle connection can be cut from outside, because the database restarts or a firewall loses patience. The pool notices this and reports it as an event named <code>error</code>. In Node.js an event with this name ends the process when nobody listens. The program below runs twice, first with a listener and then without.</p>
[[poolcrash]]
<p>With the listener the loss is one line in the log, and the next question gets a new connection as if nothing had happened. Without it the whole server ends, because of a connection that nobody was even using. One line, <code>pool.on("error", ...)</code>, is the difference, and it is missing in many tutorials.</p>
<p>The wrong belief to leave behind is that a waiting question means the pool is too small. More often a few slow questions hold the connections too long. When <code>waitingCount</code> grows, look at the slowest queries first and at the pool size last.</p>
''', qa=True, qa_why='Pool exhaustion is a top cause of load test failures. Knowing total, idle and waiting tells a performance tester what to watch.',
        kw=['connection pool', 'pg.Pool', 'pool.query', 'pool.connect', 'release', 'finally', 'max connections', 'max_connections', 'connectionTimeoutMillis', 'idleCount', 'waitingCount', 'pool exhaustion', 'connection leak', 'Little\'s law', 'pool size', 'pool on error', '57P01']),

    part('params', '💉', 'Questions and values travel apart', '''
<p>You leave a note for a colleague: please bring the file of, and then you let a stranger write the name. The stranger writes: Mr Smith, and also the files of everybody else. Your colleague reads the whole note as one request and brings the entire cabinet. Nobody broke a lock. The stranger only used the space that you left open, and the colleague could not see where your words ended and the foreign ones began.</p>
<p>Now do it with a form. The form says bring the file of the person in box 1, and beside it lies a box in which the stranger puts a name. Whatever is written in the box, it stays a name. If it says Mr Smith and everybody else, your colleague looks for a person called that and finds nobody. The note is a piece of SQL with a value glued into it. The form is a <b>parameterised query</b>. The comparison is exact in the point that matters: the safety does not come from reading the name more carefully, it comes from keeping two things apart.</p>
<h3>What gluing does</h3>
<p>JavaScript makes gluing very easy, with text in backticks and <code>${...}</code>. The next server has two routes that look for a user by name. One glues, the other one sends the value separately. The client asks both the same things: a normal name, a text with quotes in it, and an ordinary Irish surname. The attack runs against a table that was made for this page.</p>
[[inject]]
<p>With the name Asha both routes give one row. This is why the fault survives so many tests. With the text <code>x' or '1'='1</code> the first route returned every user with their email address. Write out the SQL by hand to see why. The route builds <code>where name = '</code>, then the text of the visitor, then <code>'</code>. The result is <code>where name = 'x' or '1'='1'</code>. The first quote of the visitor closed the name, and the rest became part of the question. The text 1 is always equal to the text 1, so every row fits. This is called <b>SQL injection</b>. The second route got the same input and returned an empty list, because no user has that odd name.</p>
<p>The last two lines are for everyone who thinks that this only concerns criminals. Mr O'Brien has a quote in his name. The gluing route produced broken SQL and answered him with status 500. The other one looked for him politely and found that he is not there.</p>
<h3>Type a name yourself</h3>
<p>Try some names in the animation and switch between the two ways. The coloured part is what came from the visitor. Watch at which point Postgres stops treating it as a name.</p>
<div class="viz" data-viz="ndsql"></div>
<h3>What really happens on the wire</h3>
<p>When you write <code>pool.query("... where name = $1", [name])</code>, the driver sends two things one after the other. First goes the text with the mark <code>$1</code>. Postgres reads it, checks it and decides how to find the rows. At this moment the plan is finished, and it has a gap for one value. Then the value arrives in a message of its own and is put into the gap. There is no point in this process at which the value is read as SQL. Nothing has to be escaped, and nothing can be forgotten.</p>
<p>This also explains what parameters cannot do. A gap can hold a value, but never the name of a table or a column, because Postgres must know those for its plan. People who want to sort by a column that the visitor chooses run into this.</p>
[[sortid]]
<p>The first line sorted by <code>$1</code> with the value <code>price</code>. There was no error, and the order is still wrong. Postgres sorted by the constant text <code>price</code>, which is the same for every row. The right way is a list of your own. The visitor sends a key, the program looks it up, and only texts that you wrote yourself ever reach the SQL. The attempt with <code>drop table</code> in it found no entry in the list and got the default order. The last line shows how to pass a whole list of values as a single parameter, with <code>= any($1)</code>.</p>
<h3>How bad it can get</h3>
<p>In October 2015 the British telephone company TalkTalk lost the data of about 157,000 customers through this fault, in old web pages that had come with a company it bought. The regulator fined the company 400,000 pounds. The driver itself can be at fault too. On 12 August 2017 the makers of <code>pg</code> reported <a href="https://node-postgres.com/announcements#2017-08-12-code-execution-vulnerability" target="_blank" rel="noopener">CVE-2017-16082</a>. A specially made name of a column in a result could run code inside the Node.js process, if an app executed SQL written by users or talked to a database it could not trust. Update the driver, and never run SQL that a user wrote.</p>
<p>A second line of defence costs little. Let the server log in to Postgres with a role that may read and write the tables of the app and nothing more. If a query is glued somewhere after all, the damage has a border.</p>
<p>A widespread wrong belief is that it is enough to double the quotes or to forbid certain words. Such filters are guesses about what an attacker will write, and they annoy Mr O'Brien. Another is that an ORM makes you immune. It does use parameters for everything it builds, but every ORM has a door for raw SQL, and through that door you can glue again. When you review code, search for <code>${</code> near the word select.</p>
''', qa=True, qa_why='Testers try quotes, comments and boolean tricks in every input field. A parameterised API returns an empty result or a validation error, never extra rows.',
        kw=['SQL injection', 'parameterised query', 'prepared statement', '$1 placeholder', 'order by parameter', 'any($1)', 'escaping', 'allowlist', 'least privilege', 'OWASP', 'CVE-2017-16082', 'TalkTalk']),

    part('migrations', '🧱', 'Migrations: the tables have a history too', '''
<p>A family has a cookbook, and five households have a copy. One day grandmother decides that the bread needs more salt. If she changes only her own copy, there are two truths from now on. So the family has a rule. Changes are never written into the old pages. Each change is a new numbered page that says what to alter, and every household keeps a list of the pages it has already put in. Whoever was away for a year adds the missing pages in order, and then all five books are the same again.</p>
<p>The households are your databases: the one on your laptop, those of your colleagues, the test database, the real one. The numbered page is a <b>migration</b>, a small file with SQL that changes the tables. The list of pages is a table in which the database notes what it has already applied. There is one difference. A recipe that is wrong for a day spoils one bread. A migration works on data that people have entered, and a wrong one can destroy it.</p>
<h3>Why typing the change is not enough</h3>
<p>Code travels with git. If you add a line, everybody gets it with the next pull. Tables do not travel. Suppose you add a column on your laptop by typing a command in <code>psql</code>. Your code works. Your colleague pulls it, and it fails with <code>column "pinned" does not exist</code>. You tell him the command. A week later the release fails in production for the same reason, at eleven at night, and nobody remembers the exact command. The change to the table and the change to the code belong together, so they must travel together.</p>
<h3>The schema in code, the SQL in files</h3>
<p>With Drizzle you describe your tables in a JavaScript file, the <b>schema</b>. A tool named <code>drizzle-kit</code> compares this file with a snapshot of the last state and writes the SQL for the difference. You read the SQL, commit it, and a short program applies it. Here are the three files and a complete first run.</p>
[[migrate]]
<p>Compare the schema with the SQL above. <code>serial</code> is a number that counts up by itself. <code>notNull()</code> became <code>NOT NULL</code>, and <code>unique()</code> became a rule with a name, <code>notes_title_unique</code>. We will meet that name again. The table <code>accounts</code> has a rule of its own, that the balance never falls below zero. The database watches over these rules no matter which program writes, and a rule that lives only in JavaScript is watched by nobody else.</p>
<p>Then <code>migrate.mjs</code> ran twice. The second run also says 1. It did nothing, because the table <code>drizzle.__drizzle_migrations</code> already contained the first file. This is the property that makes migrations pleasant: you can run the command at every start and every release without thinking about it.</p>
<h3>Which files run</h3>
<p>Before you see the second migration, play with the rule. Set the number of files and the number already applied, and then break the last file. Make a guess about what happens to the good files that ran before the broken one.</p>
<div class="viz" data-viz="ndmig"></div>
<h3>The same thing for real</h3>
<p>This session goes through four situations. A column is added to the schema. Then somebody edits the first file, although it was applied long ago. Then two new files arrive, and the second one has a typing mistake.</p>
[[second]]
<p>In step 2 <code>drizzle-kit</code> wrote one line. The new column has a default, so all existing notes get the value false. Without a default, <code>NOT NULL</code> would fail on a table that already has rows. In step 3 a column name was changed in the old file, and the output shows that nothing happened and nobody complained. Drizzle compares only the time stamps of the files with the last applied one. So this database still has <code>body</code>, and a new database, made tomorrow from the same files, would have <code>text</code>. Two databases with the same history are different. That is why the rule of the family is strict: an applied file is never edited.</p>
<p>In step 4 the file with the colour was fine, and it is still not there. All new files run in one transaction, a word that the next but one lesson explains, and an error undoes the whole run. The program ended with a failure code, the release stops, and the old version keeps working on tables that it knows.</p>
<h3>Changing tables while people use them</h3>
<p>During a release the old and the new version of your server run side by side for a while. If a migration renames <code>title</code> to <code>headline</code>, every request to the old version fails from that second on. So a rename is done in several releases. First add the new column. Then deploy code that writes both and reads the old one, and copy the old values over. Then read the new one. Only when nothing uses the old column any more, drop it. People call this <b>expand and contract</b>. It is more work, and nobody notices it, which is the point.</p>
<p>The second danger is a lock. Some changes hold the whole table while they work. On a table with a thousand rows that takes a moment, and on one with a hundred million everybody waits. An index on a large table should be made with <code>CREATE INDEX CONCURRENTLY</code>, which must run outside a transaction and therefore apart from the usual run. Try each migration on a copy of the real size before the release.</p>
<p>It is a common belief that generated SQL needs no reading. The tool sees only that one name is gone and another one is new. It cannot know whether you renamed a column or dropped one and added another. In the first case it should keep the data, and in the second it deletes it. <code>drizzle-kit</code> asks you when it is unsure, and you decide with one key press. Read the file afterwards.</p>
''', qa=True, qa_why='Test environments break when migrations are missing or out of order. Checking the migrations table is the first step when a test database behaves strangely.',
        kw=['migration', 'drizzle-kit generate', 'migrate', 'schema', 'pgTable', '__drizzle_migrations', 'ALTER TABLE', 'edited migration', 'failed migration', 'expand and contract', 'zero downtime', 'CREATE INDEX CONCURRENTLY', 'database schema change']),

    part('drizzle', '🌧️', 'Drizzle: SQL that your editor can check', '''
<p>Two people want directions in a foreign city. The first has learned the language. He can ask anything, but when he mispronounces a word, he only finds out from a puzzled face. The second has a phrase book with cards. She lays the cards in a row, where, is, the, station, and the finished sentence is always correct. If a card does not exist, she notices it while she is still sitting in the hotel. For a strange question she has to go back to the language itself.</p>
<p>Writing SQL as text is the first way. A typing mistake in a column is found when the query runs, perhaps by a customer. <b>Drizzle</b> is the phrase book. You call functions whose names are the words of SQL, <code>select</code>, <code>from</code>, <code>where</code>, and you name columns through the schema, so your editor completes them and a wrong one is an error at once. The image is weak in one place. A phrase book hides the language. Drizzle hides very little, and whoever knows no SQL will not get far with it.</p>
<h3>From calls to text</h3>
<p>The file <code>db.js</code> creates the pool and hands it to Drizzle. It is imported by everything that needs the database, and since a module runs only once, there is only one pool. The second file goes through the questions that you need every day.</p>
[[drizzle]]
<p>Take the lines in order. The insert returned the new rows with their numbers. This is <code>returning()</code>, a gift of Postgres. Without it you would have to ask again what number your note got. The search found every title with a b in it, no matter whether it is large or small, because <code>ilike</code> ignores the difference. The results come with the highest number first, and there are at most two. The count is the number 3, although Postgres sends counts as text, a detail that Drizzle takes care of. The relational query is a second style. You say what you want, <code>notes.findFirst</code> with these columns, and not how.</p>
<p>Translate the search by hand once, and the library loses its mystery. <code>select({ id: notes.id, title: notes.title })</code> becomes <code>select "id", "title"</code>. <code>from(notes)</code> becomes <code>from "notes"</code>. <code>where(ilike(notes.title, "%b%"))</code> becomes <code>where "title" ilike $1</code>, and the text <code>%b%</code> goes into the list of values. <code>orderBy(desc(notes.id))</code> becomes <code>order by "id" desc</code>, and <code>limit(2)</code> becomes <code>limit $2</code> with the value 2. Each call only remembers something. Nothing is sent until you write <code>await</code>, and at that moment the pieces are joined, handed to the pool, and the rows are turned into objects. This is also why a query without <code>await</code> does nothing at all, and without an error message.</p>
<p>The most useful line is the one with <code>toSQL()</code>. It shows what would be sent: a text with <code>$1</code> and a list with one value. The dangerous looking value from the last lesson is in the list and not in the text. Whenever a query is slow or gives odd results, print its SQL first and run it in <code>psql</code>. The last line uses the <code>sql</code> tag for a question that the builder does not offer. It looks like gluing, with <code>${2}</code> inside backticks, but the tag receives the pieces and the values separately and turns each value into a parameter.</p>
<h3>What a column becomes in JavaScript</h3>
<p>Postgres has more types than JavaScript, and somebody has to translate. The driver does it with care, and the care surprises people.</p>
[[types]]
<p>An ordinary integer becomes a number. A <code>count</code> becomes a text, and so does the price. The reason is precision. A JavaScript number is exact only up to 9,007,199,254,740,991, and the third value is larger than that. If the driver turned it into a number, the last digit would change in silence. Prices in the type <code>numeric</code> have decimal digits that JavaScript numbers cannot hold exactly either. So you get text, and the last line shows what happens if you forget it. The count was 3, and 3 plus 1 became 31. Convert on purpose, with <code>count(*)::int</code> in SQL or with <code>Number(...)</code> where you know that the value is small. Drizzle converts according to the schema.</p>
<h3>One question or two hundred</h3>
<p>The most expensive habit with any database library looks innocent. You load a list of notes, and then, in a loop, the author of each note.</p>
[[nplus]]
<p>For 200 notes the loop sent 201 questions, one for the list and one for each note. The other way sent a single question with a join, which lets Postgres put the two tables together, and it got the same data. The loop took more than ten times as long, and here the database runs on the same machine. If each question travels half a millisecond through a network, 201 of them cost about 100 milliseconds of pure waiting. This pattern is known as <b>N+1</b>. You find it by counting the queries of one request, not by looking at any single one, because each of them is fast.</p>
<h3>What the library costs</h3>
<p>Drizzle adds a little work for building the text, which is small beside the round trip. The real cost is one more thing to learn and to keep up to date, and Drizzle is still at version 0.45, so its makers change details between versions. The version is pinned on this page for that reason. If your app has eight queries, plain <code>pg</code> is enough. If it has eighty, the checks by the editor pay for themselves with the first renamed column.</p>
<p>Some teams choose a library of this kind to be able to change the database later. That hope is seldom fulfilled. Your queries will use what your database is good at, as <code>returning</code> and <code>ilike</code> do here, and that is right. Choose the tool for the clearer code and not for a move that never comes.</p>
''', kw=['Drizzle', 'drizzle-orm', 'query builder', 'select', 'insert returning', 'update', 'where eq', 'ilike', 'count', 'toSQL', 'sql template', 'relational query', 'N+1', 'join', 'numeric as string', 'bigint', 'type conversion']),

    part('transactions', '💸', 'Transactions: all of it, or nothing', '''
<p>You carry a full tray from the kitchen to the garden, and the way leads through a door. If you drop it, you clean up and start again. What must never happen is that half of the breakfast arrives, nobody knows where the other half is, and everybody goes on as if this were normal. Moving money has this danger. It is two steps, taking from one and giving to the other, and a computer can stop between any two steps.</p>
<p>A database offers you a tray. You say <code>BEGIN</code>, you make several changes, and you say <code>COMMIT</code>. Until that word, your changes are visible only to you. If anything goes wrong, you say <code>ROLLBACK</code>, or you simply disappear, and all of it is undone. Such a group of statements is a <b>transaction</b>. In one respect it is better than any tray. If the power fails in the same moment, Postgres sorts it out at the next start, and there is either the whole breakfast or none.</p>
<h3>See the half moved money</h3>
<p>In the animation Asha sends money to Ravi. Start with the loose updates and a server that dies in the middle. Then try the same with a transaction. After that let the server live, and send more than Asha has.</p>
<div class="viz" data-viz="ndtx"></div>
<p>The line at the bottom compares the total with what it should be. With loose updates even the good case has a moment in which the total is wrong, and a report that runs in exactly that moment prints a wrong number. With a transaction nobody else can ever see the in between.</p>
<h3>The trap with a pool</h3>
<p>From the code it seems obvious: send <code>BEGIN</code>, send the updates, send <code>COMMIT</code>. But think of the counters in the bank. A transaction belongs to one connection. Every call of <code>pool.query</code> takes whichever connection is free. This program sends its three statements through the pool, while another part of the app is also asking something. It decides against the change and rolls back.</p>
[[loose]]
<p>The balance should be 100 again, and it is 30. <code>BEGIN</code> went to one connection, the update to another. There it was a statement on its own and became final at once. <code>ROLLBACK</code> then undid nothing. No error, no warning, and in a quiet test with one request at a time it even works, because the pool keeps handing out the same connection. That is the worst kind of fault, the one that appears only when the shop is full.</p>
<p>The process number of the connection makes it visible. Postgres runs one process for each connection, and you can ask for its number.</p>
[[pids]]
<p>So a transaction needs a borrowed connection: <code>const client = await pool.connect()</code>, and then everything through <code>client</code>. Here is the pattern to learn by heart. Watch the places of <code>catch</code> and <code>finally</code>.</p>
[[transfer]]
<p>The first transfer moved 30, and both balances changed. The second wanted 500. Follow it step by step. Ravi got 500 more, inside the transaction. Then Asha should have gone from 70 to minus 430. The rule on the table refused, the driver threw an error, the <code>catch</code> sent <code>ROLLBACK</code>, and Ravi's 500 vanished too. The last line shows the same balances as before. The <code>finally</code> gave the connection back in both cases.</p>
<h3>If you forget the ROLLBACK</h3>
<p>Suppose the <code>catch</code> is missing and only the <code>release()</code> is there. The connection goes back into the pool in the middle of a broken transaction, and somebody else gets it.</p>
[[leakfix]]
<p>The second user asked for nothing more than <code>select 1</code> and got an error that belongs to somebody else's mistake. The code <code>25P02</code> means that the transaction has failed and waits for its end. When you see it in a log, the guilty code is not in the request that reports it. If you are not sure in which state a connection is, call <code>client.release(true)</code>, which closes it instead of handing it on.</p>
<h3>The same with less to forget</h3>
<p>Drizzle wraps the pattern. You give <code>db.transaction</code> a function. It borrows a connection, begins, runs your function, commits when it returns and rolls back when it throws.</p>
[[dtx]]
<p>The result is the same as with the longer code. The one rule left is to use <code>tx</code> inside the function and never <code>db</code>. A query through <code>db</code> takes another connection and stands outside the tray, which is the trap from above in new clothes.</p>
<h3>How Postgres can take everything back</h3>
<p>You may wonder where the private changes are while nobody else sees them. Postgres does not write over a row. An update adds a new version of it and notes which transaction made that version. Other connections look at the note, see that this transaction has not finished, and read the old version instead. So <code>ROLLBACK</code> is very cheap. Nothing has to be put back. The new versions are simply never accepted by anyone, and a cleaning process called VACUUM removes them later.</p>
<p>The promise about the power failure rests on a second trick. Before <code>COMMIT</code> answers, Postgres writes a short description of the changes to the end of a journal on the disk, the write ahead log. If the machine dies a moment later, the next start reads the journal and completes every transaction whose commit stands in it. The rest never happened. That write to the disk is also the main price of a commit. A thousand inserts with a commit each take far longer than a thousand inserts in one transaction.</p>
<h3>What it costs</h3>
<p>An open transaction holds a connection and, for the rows it has changed, a lock. Everybody who wants to change the same rows waits. So keep it short, and never wait for something slow in the middle of it. A call to a payment service that takes two seconds, made between <code>BEGIN</code> and <code>COMMIT</code>, keeps a connection busy for two seconds. With a pool of ten, five such payments a second are enough to stop the whole service. Ask first, then begin.</p>
<p>A transaction also protects only what is in the database. An email that was sent before the rollback stays sent. And there is a wrong belief that is so common that the whole next lesson is about it: that a transaction protects you from other requests running at the same time.</p>
''', qa=True, qa_why='Half finished writes are among the worst bugs to find. Tests that force a failure in the middle of a transaction prove nothing is left behind.',
        kw=['transaction', 'BEGIN', 'COMMIT', 'ROLLBACK', 'pool.connect', 'one client per transaction', 'pg_backend_pid', 'check constraint', 'db.transaction', 'atomicity', 'ACID', '25P02', 'client.release', 'long transaction']),

    part('races', '🏁', 'Two requests at once: the update that disappears', '''
<p>A shop has one cash box with 100 rupees in it and two people at the till. Both open the lid at the same moment and count 100. Each has a customer who gets 70 back. Each thinks 100 minus 70, that leaves 30, hands out the money and writes 30 on the slip on the lid. Two times 70 has left the shop. The slip says 30, and it looks perfectly right.</p>
<p>Nobody made a mistake in arithmetic. The mistake was that the thinking used a number that was no longer true when it was written down. In a program the two people are two requests, the slip is a row, and the thinking is your JavaScript. The loss has a name, <b>lost update</b>, because the first change is overwritten without a trace. The picture is a little unfair to people, who would see each other. Two requests never do.</p>
<h3>Watching it happen</h3>
<p>This program lets two withdrawals of 70 start together, from a balance of 100. Each one reads the balance, waits for 50 milliseconds as a busy handler might, checks, and writes. Both use a proper transaction. It runs twice, and the only difference is two words at the end of the question.</p>
[[lost]]
<p>Without the two words, both withdrawals saw 100, both were paid, and the final balance is 30. The shop paid out 140 and has 30 left of 100. The transactions did not help. By default Postgres gives each statement in a transaction the newest finished data, and at the time of reading, 100 was the newest. This default is called <b>read committed</b>. A transaction promises that your own changes arrive together. It does not promise that the world stands still while you think.</p>
<p>With <code>FOR UPDATE</code> the first one that reads also locks the row, and the other has to wait at its own reading. When it finally gets an answer, it is 30, and it refuses. The order of the two results can change from run to run, because either may be first. There is always exactly one that pays.</p>
<h3>Four ways, one picture</h3>
<p>Choose your own amounts and compare the four ways. Take 70 and 70 first, then 40 and 40, where both should be allowed.</p>
<div class="viz" data-viz="ndrace"></div>
<p>With 40 and 40 the unprotected way pays 80, and the row falls only by 40. Nothing looks suspicious, since even the balance is still positive. The three protected ways all end with 20. They differ in who waits and in who has to repeat.</p>
<h3>Let the database do the thinking</h3>
<p>The simplest protection is not to carry the number to JavaScript at all. One statement can read, check and write: <code>set balance = balance - 70 where balance &gt;= 70</code>. Postgres locks the row for the length of that statement. If the condition does not hold, no row changes, and the driver tells you how many rows were touched. The second way in the next program is a <b>version column</b>. Each write raises a number and is only valid if the number is still the one that was read. Nobody waits, and whoever comes too late starts again. This is called optimistic locking.</p>
[[atomic]]
<p>With one statement, the first withdrawal was paid and the second refused, and the balance is 30. With the version column, A won. B had read version 1, but its write found version 2 and changed nothing. B read again, saw 30 and refused at the second attempt. The version went up only once, because only one write happened.</p>
<p>How do you choose? If the new value can be computed in SQL, use one statement. It is the shortest and the fastest. If you need several rows or rules that SQL cannot express, take the lock, keep the time short, and let the others wait. If a person thinks for minutes between reading and saving, as in a form, a lock would be terrible, because it would last as long as the coffee break. There the version column is right, and the second person is told that somebody else was faster.</p>
<h3>When two locks wait for each other</h3>
<p>Locks bring a danger of their own. One request locks account 1 and wants account 2. Another has locked account 2 and wants account 1. Both would wait for ever. This is a <b>deadlock</b>.</p>
[[deadlock]]
<p>Postgres looks for such circles after one second of waiting, picks one of the two and ends its transaction with the code <code>40P01</code>. The other can go on. In the second line both requests took the locks in the same order, so the second simply waited for the first. That is the whole cure: always lock in the same order, for instance by the smaller number first. For the rare case that still happens, repeat the transaction from the beginning. It was rolled back completely, so repeating is safe.</p>
<p>These faults have one thing in common. They never appear when you click through the app alone. Write a test that sends two requests with <code>Promise.all</code>, as the lab does, and run it twenty times. The System Design subject treats the same ideas for many machines in its chapters on transactions and consistency, and <a href="../sql/sql-transactions.html">SQL transactions</a> explains the stricter isolation levels. Both are optional reads.</p>
<p>The wrong belief here is that this cannot happen because Node.js has only one thread. One thread runs your JavaScript, it is true. But between two <code>await</code>s any number of other requests can run, and the reading and the writing are separated by exactly such an <code>await</code>. And there may be a second copy of your server.</p>
''', qa=True, qa_why='Race conditions only appear under concurrency. Firing two identical requests at once is a cheap test that finds them before customers do.',
        kw=['lost update', 'race condition', 'read committed', 'SELECT FOR UPDATE', 'row lock', 'atomic update', 'rowCount', 'optimistic locking', 'version column', 'deadlock', '40P01', 'concurrency', 'isolation level']),

    part('express-db', '🔌', 'Wiring it into Express, with honest status codes', '''
<p>All parts are on the table, and now they go into the kitchen of {{ch:js-express}}. Two questions remain. Where does the SQL live, and what does the client hear when the database says no.</p>
<p>For the first, imagine that every waiter walked into the store room and searched the shelves himself. After a year nobody could rearrange a shelf. So there is one person for the store room, and the waiters ask. The file <code>notes-repo.mjs</code> is that person. It is the only file that mentions the table, and it offers four plain functions. A route calls <code>notesRepo.create(data)</code> and has no idea what happens behind it. If you later need a cache, or a different table, the routes stay as they are.</p>
<h3>Let the database be the judge</h3>
<p>Take the rule that a title may exist only once. The tempting code asks first whether the title exists, and inserts if it does not. You know from the last lesson what is wrong with it. Between the question and the insert, another request can do the same. The rule must be checked where the writing happens, and there it already stands, as <code>UNIQUE</code> on the column. So the code just inserts, and it listens for the refusal. Each refusal of Postgres carries a code of five characters, the <b>SQLSTATE</b>. <code>23505</code> means that a unique rule was broken.</p>
[[api]]
<p>The second request sent the same title and got 409, conflict, together with the name of the rule. This is the name that you saw in the migration. It tells a developer which rule it was, without showing any SQL. The empty title never reached the database, because the schema of zod stopped it at the door. The id <code>abc</code> was refused in the same way. Without that check, Postgres would have complained about it, and the client would have seen a 500 for a mistake of its own.</p>
<p>One detail costs people an afternoon. Drizzle puts an error of its own around that of the driver. The code is not in <code>err.code</code> but in <code>err.cause.code</code>. The line <code>const pgErr = err.cause ?? err</code> covers both. The table lists the codes that are worth handling. Everything that is not in it is a surprise and stays a 500.</p>
<div class="tw"><table class="jt"><tr><th>SQLSTATE</th><th>What the database says</th><th>What the client should hear</th></tr>
<tr><td><code>23505</code></td><td>this value exists already</td><td>409 Conflict</td></tr>
<tr><td><code>23503</code></td><td>the row it points to does not exist, or other rows still point to it</td><td>409 Conflict, or 422</td></tr>
<tr><td><code>23514</code></td><td>a check failed, such as a balance below zero</td><td>422 Unprocessable Content</td></tr>
<tr><td><code>40001</code>, <code>40P01</code></td><td>two transactions got in each other's way</td><td>nothing yet, repeat the transaction first</td></tr>
<tr><td><code>57014</code></td><td>the query was stopped because it took too long</td><td>503, and somebody should look at that query</td></tr></table></div>
<p>The last row needs a setting. <code>statement_timeout</code> tells Postgres to stop any query that runs longer than you allow, and you can pass it to the pool as an option. Without it one bad query can hold a connection for an hour. Five seconds is a generous limit for a web request.</p>
<p>The last lines of the server handle its end. On the signal to stop, the server takes no new requests, and then it closes the pool, so that the connections do not hang around in Postgres. {{Ch:js-express-ship}} does this properly.</p>
''', qa=True, qa_why='A duplicate create should be 409, not 500. Asserting the exact status for each database rule is a quick, valuable API test.',
        kw=['repository pattern', 'SQLSTATE', '23505', 'unique violation', '409 Conflict', '422', 'error mapping', 'DrizzleQueryError', 'err.cause', 'statement_timeout', 'pool.end']),

    part('lab', '🧪', 'Hands on lab and assignments', '''
<p>Move your notes from the <code>Map</code> into Postgres. Plan about an hour and a half. If something fails, read the code of the error first, the five characters, and only then the sentence.</p>
<div class="lab"><p><b>Lab: the notes API on Postgres.</b></p>
<ol><li>Create the database <code>notes_dev</code> and set <code>DATABASE_URL</code>.</li>
<li>Write <code>schema.js</code> with the table of notes. Run <code>npx drizzle-kit generate --name init</code>, read the SQL that it wrote, and then run <code>node migrate.mjs</code>.</li>
<li>Create <code>db.js</code> with one pool, a listener for its <code>error</code> event, and Drizzle. Write <code>notes-repo.mjs</code> with list, get, create and remove.</li>
<li>Change the routes so that they call the repository, and turn <code>23505</code> into 409 in the error handler.</li>
<li>Restart the server and check that your notes are still there.</li>
<li>Add a column <code>pinned</code> with a default of false. Generate the second migration and look at it before you apply it.</li>
<li>Look at both tables with <code>\\d notes</code> and <code>select * from drizzle.__drizzle_migrations</code> in psql.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was run against a real Postgres for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>Prove that the title rule holds when two people are quick. Write a test that sends the same title twice at the same moment, and expects one 201 and one 409, twenty times in a row.
<details class="sol"><summary>Solution</summary>[[twice]]<p><code>Promise.all</code> starts both requests before either has an answer, so they meet inside the server. Sorting the two statuses makes the test independent of who wins. Twenty rounds raise the chance of catching a fault that appears only sometimes. If you replace the unique rule with a question before the insert, this test is the one that turns red.</p></details></div>
<div><b class="lv">Hard</b>The list of notes gets long, so it needs pages of three. Build it with <code>limit</code> and <code>offset</code>, then add a note between reading page 1 and page 2. Explain what the reader sees, and find a way that does not have the fault.
<details class="sol"><summary>Solution</summary>[[page]]<p>With <code>offset</code> the reader saw note 5 twice. The new note moved every row one place down, and page 2 begins at a place and not at a note. If a note had been deleted, the reader would have missed one instead. The second way remembers the last id it has shown and asks for the notes below it. This is called keyset or cursor paging. It is also faster for late pages, because Postgres can jump to the id with the index, while <code>offset 100000</code> has to walk over 100,000 rows and throw them away. The price is that you cannot jump to page 17.</p></details></div>
</div>
''', qa=True, qa_why='The concurrent create test is exactly the kind of check that finds missing unique constraints.',
        kw=['lab', 'notes API', 'Postgres', 'migration', 'repository', 'concurrent test', 'keyset pagination', 'cursor pagination', 'offset', 'assignments', 'solutions']),

    part('recap', '🧭', 'The chapter in one walk', '''
<p>A note arrives at the server and has been checked at the door. The route hands it to the repository, which knows the table. Drizzle turns the call into a text with marks and a list with values, and the two travel apart, so no visitor can change the question. The pool lends a connection for a moment and gets it back. Postgres checks its own rules and says yes, or it says no with a code of five characters that becomes an honest status. The table has the right shape because numbered files changed it, in order and only once, before the server started.</p>
<p>When several changes belong together, they share one borrowed connection between <code>BEGIN</code> and <code>COMMIT</code>. When two requests want the same row, the decision is made with the number that is there at the moment of writing, in one statement, under a lock or with a version.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td><code>timeout exceeded when trying to connect</code></td><td>a client that was never released, then slow queries, then the pool size</td></tr>
<tr><td>the process ends when the database restarts</td><td>no listener for the <code>error</code> event of the pool</td></tr>
<tr><td><code>25P02</code>, current transaction is aborted</td><td>another piece of code that released a client without <code>ROLLBACK</code></td></tr>
<tr><td>a rollback that undid nothing</td><td><code>pool.query</code> or <code>db</code> inside a transaction instead of the borrowed client</td></tr>
<tr><td>a count of 31 instead of 4</td><td>a <code>count</code> or <code>numeric</code> that arrived as text</td></tr>
<tr><td>numbers that are wrong only on busy days</td><td>reading, thinking in JavaScript, and writing without a lock</td></tr></table></div>
<p>The service now remembers things. The next chapter gives it logins, limits, logs and a clean way to stop, so that it can meet the public.</p>
''', kw=['recap', 'summary', 'Postgres checklist', 'troubleshooting pg', 'connection errors']),
]

INFO = {'title': 'The library of a web server', 'panels': [
    panel([['e', '🏊'], ['t', 'new pg.Pool({ max })', {'b': 1, 'size': 11}]], 'Desks', 'A pool lends connections.', 'Always release them.'),
    panel([['e', '💉'], ['t', 'where name = $1', {'b': 1, 'size': 11}]], 'Slips', 'Values travel apart.', 'No injection.'),
    panel([['e', '🧱'], ['t', 'drizzle-kit generate', {'b': 1, 'size': 11}]], 'Shelves', 'Migrations change tables.', 'In order, once.'),
    panel([['e', '💸'], ['t', 'BEGIN ... COMMIT', {'b': 1, 'size': 11}]], 'All or nothing', 'One client per transaction.', 'Lock rows you will change.')],
    'remember': 'One pool per process with every client released, parameters for every value, numbered migrations in git, and transactions on one client with row locks where two requests can collide.'}

REAL = [
    ['🗄️', 'GitLab, 31 January 2017', 'A directory was deleted on the wrong server, several kinds of backup turned out not to work, and about six hours of data were lost. Their <a href="https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/" target="_blank" rel="noopener">public report</a> made many teams test their restores.'],
    ['🔐', 'node-postgres, 12 August 2017', 'A specially made column name could run code in the Node.js process. The <a href="https://node-postgres.com/announcements#2017-08-12-code-execution-vulnerability" target="_blank" rel="noopener">announcement</a> asked everybody to update, and it is a reason to treat the driver as a security sensitive package.'],
    ['💉', 'TalkTalk, October 2015', 'SQL injection in old web pages exposed the data of about 157,000 customers of a British telephone company, and the regulator fined it 400,000 pounds. A parameter for each value would have closed the door.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter connects Express to Postgres: the pg pool, parameterised queries, migrations with Drizzle, transactions and row locks.',
        'यह अध्याय Express को Postgres से जोड़ता है: pg pool, parameterised queries, Drizzle migrations, transactions और row locks।',
        'ಈ ಅಧ್ಯಾಯ Express ಅನ್ನು Postgres ಗೆ ಜೋಡಿಸುತ್ತದೆ: pool, queries, migrations, transactions.',
        'ଏହି ଅଧ୍ୟାୟ Express କୁ Postgres ସହ ଯୋଡ଼େ: pool, queries, migrations, transactions।',
        'يربط هذا الفصل Express بقاعدة Postgres: مجمع الاتصالات والاستعلامات ذات المعاملات والترحيل بـ Drizzle والمعاملات وأقفال الصفوف.',
        'Dieses Kapitel verbindet Express mit Postgres: pg Pool, parametrisierte Abfragen, Migrationen mit Drizzle, Transaktionen und Zeilensperren.'),
    say('why-db', 'Why a database', 'A Map loses its data on restart and is not shared between servers. A database keeps rows on disk and keeps them correct under many writers.',
        'Map restart पर data खो देता है और servers के बीच share नहीं होता। Database rows को disk पर रखता है और कई writers में भी सही रखता है।',
        'Map restart ನಲ್ಲಿ data ಕಳೆದುಕೊಳ್ಳುತ್ತದೆ. Database disk ನಲ್ಲಿ ಇಡುತ್ತದೆ.',
        'Map restart ରେ data ହରାଏ। Database disk ରେ ରଖେ।',
        'تفقد الخريطة بياناتها عند إعادة التشغيل ولا تُشارك بين الخوادم، أما قاعدة البيانات فتحفظ الصفوف على القرص وتبقيها صحيحة.',
        'Eine Map verliert beim Neustart ihre Daten. Eine Datenbank speichert Zeilen auf der Platte und hält sie bei vielen Schreibern korrekt.'),
    say('setup', 'Setup', 'Install PostgreSQL 16, create a development database, set DATABASE_URL and add pg, drizzle-orm and drizzle-kit.',
        'PostgreSQL 16 install करें, development database बनाएं, DATABASE_URL सेट करें और pg, drizzle-orm और drizzle-kit जोड़ें।',
        'PostgreSQL 16, createdb, DATABASE_URL, pg ಮತ್ತು drizzle.',
        'PostgreSQL 16, createdb, DATABASE_URL, pg ଓ drizzle।',
        'ثبّت PostgreSQL 16 وأنشئ قاعدة تطوير واضبط DATABASE_URL وأضف pg وdrizzle-orm وdrizzle-kit.',
        'Installiere PostgreSQL 16, lege eine Entwicklungsdatenbank an, setze DATABASE_URL und füge pg, drizzle-orm und drizzle-kit hinzu.'),
    say('pool', 'The pool', 'A pool keeps a few open connections and lends them out. Create one per process, release every client, and set a connection timeout.',
        'Pool कुछ खुले connections रखता है और उधार देता है। हर process में एक बनाएं, हर client release करें और connection timeout रखें।',
        'Pool ಕೆಲವು connections ಇಟ್ಟು ಸಾಲ ಕೊಡುತ್ತದೆ. ಪ್ರತಿ client release ಮಾಡಿ.',
        'Pool କିଛି connections ରଖି ଧାର ଦିଏ। ପ୍ରତି client release କରନ୍ତୁ।',
        'يحتفظ المجمع ببضعة اتصالات مفتوحة ويعيرها، فأنشئ واحدًا لكل عملية وحرّر كل عميل واضبط مهلة الاتصال.',
        'Ein Pool hält einige offene Verbindungen und verleiht sie. Einer pro Prozess, jeden Client freigeben, Verbindungs-Timeout setzen.'),
    say('params', 'Parameters', 'Never glue user text into SQL. Send the value as a parameter, so it can never change the query.',
        'User text को कभी SQL में न जोड़ें। Value को parameter के रूप में भेजें, ताकि वह query नहीं बदल सके।',
        'User text ಅನ್ನು SQL ಗೆ ಅಂಟಿಸಬೇಡಿ. Parameter ಆಗಿ ಕಳುಹಿಸಿ.',
        'User text କୁ SQL ରେ ଯୋଡ଼ନ୍ତୁ ନାହିଁ। Parameter ଭାବେ ପଠାନ୍ତୁ।',
        'لا تلصق نص المستخدم في SQL أبدًا، بل أرسل القيمة معاملًا حتى لا تغيّر الاستعلام.',
        'Klebe nie Benutzertext in SQL. Sende den Wert als Parameter, dann kann er die Abfrage nicht ändern.'),
    say('migrations', 'Migrations', 'Migrations are numbered SQL files in git. drizzle-kit writes them from the schema and migrate applies only the new ones.',
        'Migrations git में numbered SQL files हैं। drizzle-kit उन्हें schema से लिखता है और migrate केवल नई files चलाता है।',
        'Migrations git ನಲ್ಲಿ numbered SQL files. migrate ಹೊಸದನ್ನು ಮಾತ್ರ ಓಡಿಸುತ್ತದೆ.',
        'Migrations git ରେ numbered SQL files। migrate କେବଳ ନୂଆ ଚଲାଏ।',
        'الترحيلات ملفات SQL مرقمة في git، يكتبها drizzle-kit من المخطط وتطبّق migrate الجديدة منها فقط.',
        'Migrationen sind nummerierte SQL-Dateien in git. drizzle-kit schreibt sie aus dem Schema, migrate wendet nur neue an.'),
    say('drizzle', 'Drizzle', 'Drizzle builds SQL from typed calls, returns new rows with returning, and shows its SQL with toSQL.',
        'Drizzle typed calls से SQL बनाता है, returning से नई rows लौटाता है और toSQL से अपना SQL दिखाता है।',
        'Drizzle typed calls ನಿಂದ SQL ನಿರ್ಮಿಸುತ್ತದೆ.',
        'Drizzle typed calls ରୁ SQL ତିଆରି କରେ।',
        'يبني Drizzle استعلامات SQL من استدعاءات مكتوبة الأنواع، ويعيد الصفوف الجديدة بـ returning، ويعرض استعلامه بـ toSQL.',
        'Drizzle baut SQL aus typisierten Aufrufen, liefert neue Zeilen mit returning und zeigt sein SQL mit toSQL.'),
    say('transactions', 'Transactions', 'A transaction is all or nothing and lives on one connection, so take one client from the pool or use db transaction.',
        'Transaction सब कुछ या कुछ नहीं है और एक connection पर रहता है, इसलिए pool से एक client लें या db transaction इस्तेमाल करें।',
        'Transaction ಒಂದು connection ನಲ್ಲಿ ಇರುತ್ತದೆ. ಒಂದು client ತೆಗೆದುಕೊಳ್ಳಿ.',
        'Transaction ଗୋଟିଏ connection ରେ ରହେ। ଗୋଟିଏ client ନିଅନ୍ତୁ।',
        'المعاملة كل شيء أو لا شيء وتعيش على اتصال واحد، فخذ عميلًا واحدًا من المجمع أو استخدم db.transaction.',
        'Eine Transaktion ist alles oder nichts und lebt auf einer Verbindung. Nimm einen Client aus dem Pool oder db.transaction.'),
    say('races', 'Races', 'Two requests that read, compute and write can lose an update. Do the maths in SQL, lock the row with for update, or use a version column.',
        'पढ़कर, गणना करके लिखने वाले दो requests एक update खो सकते हैं। SQL में गणना करें, for update से row lock करें या version column रखें।',
        'ಎರಡು requests ಒಂದು update ಕಳೆದುಕೊಳ್ಳಬಹುದು. for update ಬಳಸಿ.',
        'ଦୁଇ requests ଗୋଟିଏ update ହରାଇପାରେ। for update ବ୍ୟବହାର କରନ୍ତୁ।',
        'قد يضيع تحديث بين طلبين يقرآن ويحسبان ويكتبان، فاحسب في SQL أو اقفل الصف بـ for update أو استخدم عمود إصدار.',
        'Zwei Anfragen, die lesen, rechnen und schreiben, können ein Update verlieren. Rechne in SQL, sperre mit for update oder nutze eine Versionsspalte.'),
    say('express-db', 'Wiring', 'Create the pool once, keep queries in a repository, and map SQLSTATE codes such as 23505 to proper HTTP answers.',
        'Pool एक बार बनाएं, queries repository में रखें और 23505 जैसे SQLSTATE codes को सही HTTP जवाबों में बदलें।',
        'Pool ಒಮ್ಮೆ, repository, SQLSTATE ಅನ್ನು HTTP ಗೆ.',
        'Pool ଥରେ, repository, SQLSTATE କୁ HTTP କୁ।',
        'أنشئ المجمع مرة واحدة واحفظ الاستعلامات في مستودع وحوّل رموز SQLSTATE مثل 23505 إلى ردود HTTP صحيحة.',
        'Erzeuge den Pool einmal, halte Abfragen in einem Repository und bilde SQLSTATE-Codes wie 23505 auf passende HTTP-Antworten ab.'),
    say('lab', 'Lab', 'Move the notes API to Postgres with a migration, a repository and a test that proves duplicate titles give 409.',
        'Notes API को migration, repository और duplicate titles पर 409 साबित करने वाले test के साथ Postgres पर ले जाएं।',
        'Notes API ಅನ್ನು Postgres ಗೆ ಸರಿಸಿ.',
        'Notes API କୁ Postgres କୁ ନିଅନ୍ତୁ।',
        'انقل واجهة الملاحظات إلى Postgres مع ترحيل ومستودع واختبار يثبت أن العناوين المكررة تعطي 409.',
        'Bringe die Notiz-API mit Migration, Repository und einem Test für 409 bei doppelten Titeln auf Postgres.'),
    say('recap', 'Recap', 'Values travel apart from the question. Connections go back to the pool. Changes that belong together share one transaction, and decisions are made with the number that is there when you write.',
        'Values सवाल से अलग चलती हैं। Connections pool में लौटते हैं। साथ के बदलाव एक transaction में होते हैं।',
        'Values ಪ್ರತ್ಯೇಕವಾಗಿ ಹೋಗುತ್ತವೆ. Connections pool ಗೆ ಮರಳುತ್ತವೆ. ಒಟ್ಟಿನ ಬದಲಾವಣೆಗಳು ಒಂದು transaction ನಲ್ಲಿ.',
        'Values ଅଲଗା ଯାଏ। Connections pool କୁ ଫେରେ। ଏକାଠି ବଦଳ ଗୋଟିଏ transaction ରେ।',
        'تسافر القيم منفصلة عن السؤال، وتعود الاتصالات إلى المجمع، والتغييرات المترابطة تتشارك معاملة واحدة.',
        'Werte reisen getrennt von der Frage. Verbindungen gehen in den Pool zurück. Zusammengehörige Änderungen teilen eine Transaktion.'),
    say('practice', 'Hands-on', 'Practise a tiny pool, a placeholder builder, a migration planner and a transfer that rolls back.',
        'छोटा pool, placeholder builder, migration planner और rollback होने वाला transfer का अभ्यास करें।',
        'Pool, placeholders, migrations, transfer ಅಭ್ಯಾಸ.',
        'Pool, placeholders, migrations, transfer ଅଭ୍ୟାସ।',
        'تدرّب على مجمع صغير ومنشئ عناصر نائبة ومخطط ترحيل وتحويل يتراجع.',
        'Übe einen kleinen Pool, einen Platzhalter-Builder, einen Migrationsplaner und eine Überweisung mit Rollback.'),
]

QUIZ = spread([
    quiz('e', 'Why does a server keep a pool of connections?', ['Opening a connection is slow, so a few stay open and are lent out', 'Postgres allows only one connection', 'A pool makes each query return more rows', 'A pool encrypts the data'], 0, 'Counters in a bank.', 'Each new connection needs a handshake, a login and a new process in Postgres. Postgres allows 100 connections by default, not one. The number of rows and the encryption have nothing to do with the pool.'),
    quiz('e', 'Which query is safe from SQL injection?', ['pool.query("... where name = $1", [name])', "pool.query(`... where name = '${name}'`)", 'pool.query("... where name = \'" + name + "\'")', 'All of them, if the name is short'], 0, 'Values travel apart.', 'With $1 the text is read and planned before the value arrives. The two others glue the value into the text, one with backticks and one with plus signs. A dangerous text can be very short.'),
    quiz('e', 'What is a migration?', ['A numbered file with SQL that changes the tables, kept in git', 'A copy of the database on another server', 'A nightly backup', 'A move from one database product to another'], 0, 'A new page for the cookbook.', 'The database remembers which files it has applied, so each runs once. The word sounds like moving house, which makes the last answer tempting. Copies and backups keep data and do not change the shape of the tables.'),
    quiz('m', 'A pool has max 2. Four queries of 200 ms start together. When are all of them finished?', ['After about 400 ms', 'After about 200 ms', 'After about 800 ms', 'After about 100 ms'], 0, 'Two at a time.', 'Two rounds of 200 ms. It would be 200 with four connections, and 800 with only one. Sharing never makes a single query faster.'),
    quiz('m', 'A function takes a client with pool.connect() and returns early without release(). What happens?', ['That connection stays taken for ever, and enough of these leaks stop every query', 'The connection returns when the function ends', 'Postgres closes it after one query', 'The pool opens one more to make up for it'], 0, 'Asleep at the counter.', 'The pool cannot know that you are finished. The end of a function means nothing to it, and it never goes above max. A finally block with release() is the cure.'),
    quiz('m', 'BEGIN, an update and ROLLBACK are sent with three calls of pool.query on a busy server. The update stays. Why?', ['The calls ran on different connections, so the update was not part of the transaction', 'ROLLBACK works only for inserts', 'The update was too fast', 'Postgres needs COMMIT before ROLLBACK'], 0, 'A transaction lives on one connection.', 'On its new connection the update stood alone and became final at once. ROLLBACK undoes every kind of change, but only on its own connection. With little traffic the pool often picks the same one, and then the fault hides.'),
    quiz('m', 'Someone edits a migration file that has already been applied. What does Drizzle do at the next run?', ['Nothing. It skips the file and reports no problem', 'It applies the file again', 'It stops with an error about the change', 'It undoes the old version first'], 0, 'It looks only at the time stamps.', 'The recorded session showed this. The old database keeps its old shape, and a new one gets the edited shape. An error would be kinder, and some other tools do compare the content.'),
    quiz('h', 'Two requests both read 100, and each writes 100 minus 70. Both use BEGIN and COMMIT. What is in the row afterwards?', ['30, although 140 were paid out', '-40', '100', '30, and one of them was refused'], 0, 'Read committed.', 'Each computed with an old number, and the second write covered the first. Minus 40 would need the subtraction to happen in SQL. A refusal happens only with a lock, a condition or a version.'),
    quiz('h', 'What does SELECT ... FOR UPDATE do?', ['It locks the rows it returns until the transaction ends', 'It changes the rows', 'It makes the query faster', 'It stops all others from reading the table'], 0, 'Others who want to lock must wait.', 'Only the chosen rows are locked, and ordinary reading goes on. It changes nothing by itself, in spite of its name. It can make things slower, because others wait.'),
    quiz('h', 'A log shows error 25P02, current transaction is aborted, for a plain select. Where is the fault?', ['In other code that gave back a client without ROLLBACK', 'In this select', 'In the network', 'In a pool that is too small'], 0, 'Somebody else left the mess.', 'The connection came back into the pool in the middle of a failed transaction. The select is innocent and only happened to get it. A small pool gives timeouts, and a lost network gives other codes.'),
    quiz('h', 'An unknown sort column comes from the visitor. How do you use it safely?', ['Look it up in a list of your own and put your own text into the SQL', 'Send it as $1', 'Double the quotes in it', 'Refuse names longer than 20 characters'], 0, 'A gap takes values, not names.', 'As $1 it is a constant, and the rows come back unsorted without an error. Doubling quotes and counting characters are guesses about what an attacker writes.'),
    quiz('h', 'Ten copies of a server each use a pool with max 20, and Postgres has its default limit. What happens on the busiest day?', ['Connections above 100 are refused, and some requests fail', 'Everything works, only slower', 'Postgres raises its limit', 'The copies share their pools'], 0, '10 × 20.', 'They want 200 and get about 100. The limit never moves by itself, and a pool belongs to one process. Smaller pools, or a separate pooler such as PgBouncer in front of Postgres, solve it.'),
])

CALC = [
    calc('e', 'A pool has max 5, and each connection carries one question at a time. How many questions can Postgres work on for this server at once?', '5', 'One for each connection.', ['<span class="eq">5 × 1 = 5</span>', 'All others wait inside Node.js.']),
    calc('m', 'A pool of 4 connections runs queries of 50 ms without a pause. How many queries a second can it serve at most?', '80', 'First for one connection.', ['<span class="eq"><span class="fr"><i>1000</i><i>50</i></span> = 20</span> for one connection', '<span class="eq">20 × 4 = 80</span>']),
    calc('m', 'A pool of 2 gets 6 queries of 200 ms at the same moment. After how many milliseconds is the last one done?', '600', 'Rounds of two.', ['<span class="eq"><span class="fr"><i>6</i><i>2</i></span> = 3</span> rounds', '<span class="eq">3 × 200 = 600 ms</span>']),
    calc('m', 'A page loads 50 notes and then the author of each note in a loop. Every query needs 0.6 ms on the network. How many milliseconds does the page spend waiting?', '30.6', 'One query for the list, one for each note.', ['<span class="eq">50 + 1 = 51</span> queries', '<span class="eq">51 × 0.6 = 30.6 ms</span>', 'A join needs one query and 0.6 ms.']),
    calc('h', 'Postgres allows 100 connections and keeps 3 for its administrators. Each copy of your server has a pool with max 12. How many copies fit?', '8', 'Divide what is left and round down.', ['<span class="eq">100 − 3 = 97</span>', '<span class="eq"><span class="fr"><i>97</i><i>12</i></span> ≈ 8.08</span>, so 8 copies', 'During a release the old and the new copies run together, so in practice plan for half.']),
    calc('h', '300 queries arrive each second, and each holds a connection for 20 ms. How many connections are busy on average?', '6', 'Little\'s law: rate times time.', ['20 ms = 0.02 s', '<span class="eq">300 × 0.02 = 6</span>']),
    calc('h', 'A handler calls a payment service for 2 seconds inside a transaction. The pool has 10 connections. How many payments a second bring it to its limit?', '5', 'Connections divided by the time each is held.', ['<span class="eq"><span class="fr"><i>10</i><i>2</i></span> = 5</span>', 'With the call outside the transaction, the same pool serves hundreds.']),
]

EX = [
    ex('minipool', 'e', 'A tiny pool', '<p>Write <code>makePool(max)</code> that returns an object with <code>acquire()</code> and <code>release()</code>. <code>acquire()</code> returns <code>true</code> and counts one more busy connection when fewer than <code>max</code> are busy, otherwise <code>false</code>. <code>release()</code> frees one. Add a <code>busy</code> getter.</p>',
       'function makePool(max) {\n  \n}\n',
       [('(() => { const p = makePool(2); return [p.acquire(), p.acquire(), p.acquire(), p.busy]; })()', [True, True, False, 2]),
        ('(() => { const p = makePool(1); p.acquire(); p.release(); return [p.acquire(), p.busy]; })()', [True, 1]),
        ('makePool(3).busy', 0)],
       'function makePool(max) {\n  let busy = 0;\n  return {\n    acquire() { if (busy < max) { busy++; return true; } return false; },\n    release() { if (busy > 0) busy--; },\n    get busy() { return busy; },\n  };\n}',
       hint='Keep a counter in a closure.', why='Every real pool, pg included, is this counter plus a queue of waiting requests.'),
    ex('placeholders', 'm', 'Build a parameterised insert', '<p>Write <code>insertSql(table, row)</code> that returns <code>{ text, values }</code> for a Postgres insert. Columns come from <code>Object.keys(row)</code> in order, placeholders are <code>$1</code>, <code>$2</code> and so on. Example: <code>insertSql("notes", { title: "a", body: "b" })</code> gives text <code>insert into notes (title, body) values ($1, $2)</code>.</p>',
       'function insertSql(table, row) {\n  \n}\n',
       [('insertSql("notes", { title: "a", body: "b" })', {'text': 'insert into notes (title, body) values ($1, $2)', 'values': ['a', 'b']}),
        ('insertSql("t", { x: "it\'s" })', {'text': 'insert into t (x) values ($1)', 'values': ["it's"]}),
        ('insertSql("t", { a: 1, b: 2, c: 3 }).text', 'insert into t (a, b, c) values ($1, $2, $3)')],
       'function insertSql(table, row) {\n  const cols = Object.keys(row);\n  return { text: `insert into ${table} (${cols.join(", ")}) values (${cols.map((_, i) => `$${i + 1}`).join(", ")})`, values: cols.map(c => row[c]) };\n}',
       hint='Map the column list twice: once for names, once for <code>$n</code>.', why='This is what Drizzle does for every insert: the values never touch the SQL text, so a quote in the data is harmless.'),
    ex('plan', 'h', 'Which migrations to run', '<p>Write <code>pending(files, applied)</code>. <code>files</code> is a list of names such as <code>"0002_pinned.sql"</code> in any order, <code>applied</code> the names already run. Return the names not yet applied, sorted by name.</p>',
       'function pending(files, applied) {\n  \n}\n',
       [('pending(["0001_b.sql", "0000_a.sql", "0002_c.sql"], ["0000_a.sql"])', ['0001_b.sql', '0002_c.sql']),
        ('pending(["0000_a.sql"], ["0000_a.sql"])', []), ('pending(["0010_x.sql", "0002_y.sql"], [])', ['0002_y.sql', '0010_x.sql'])],
       'function pending(files, applied) {\n  const done = new Set(applied);\n  return files.filter(f => !done.has(f)).sort();\n}',
       hint='A Set for the applied names, then filter and sort.', why='Zero padded numbers sort correctly as text, which is why migration tools name files 0000, 0001 and so on.'),
    ex('tx', 'x', 'A transfer that rolls back', '<p>Write <code>transfer(accounts, from, to, amount)</code>. <code>accounts</code> is an object of balances. Work on a copy: add to <code>to</code>, then subtract from <code>from</code>. If any balance becomes negative or an account does not exist, return the ORIGINAL object unchanged (roll back). Otherwise return the new copy (commit).</p>',
       'function transfer(accounts, from, to, amount) {\n  \n}\n',
       [('transfer({ asha: 100, ravi: 50 }, "asha", "ravi", 30)', {'asha': 70, 'ravi': 80}),
        ('transfer({ asha: 100, ravi: 50 }, "asha", "ravi", 500)', {'asha': 100, 'ravi': 50}),
        ('transfer({ asha: 100 }, "asha", "nobody", 10)', {'asha': 100})],
       'function transfer(accounts, from, to, amount) {\n  if (!(from in accounts) || !(to in accounts)) return accounts;\n  const next = { ...accounts };\n  next[to] += amount;\n  next[from] -= amount;\n  return Object.values(next).some(b => b < 0) ? accounts : next;\n}',
       hint='Copy with spread, change the copy, and decide at the end which object to return.', why='A database transaction works the same way: changes stay private until COMMIT, and ROLLBACK throws the copy away.'),
]

T = {
    'slug': 'js-express-data', 'title': 'Express with Postgres: pg pool, Drizzle, migrations and transactions', 'short': 'Express with Postgres', 'emoji': '🐘',
    'module': MODULE, 'minutes': 70, 'css': ['spring.css'], 'widgets': ['nodeviz.js'], 'added': '2026-12-25',
    'lead': 'A real service keeps its data in a database that many servers share. This chapter connects Express to PostgreSQL 16: the pg connection pool and how it runs out, parameterised queries that stop SQL injection, migrations written by drizzle-kit, queries with Drizzle ORM, transactions on one client, a lost update fixed with a row lock, and an Express API that turns database errors into proper HTTP answers. Every program ran against a real Postgres database.',
    'desc': 'Express and PostgreSQL: pg Pool with max, idle and waiting counts, connection leaks, parameterised queries and SQL injection, drizzle-kit generate and the drizzle-orm migrator, Drizzle select, insert returning, update and the sql template, BEGIN, COMMIT and ROLLBACK on one client, db.transaction, lost updates and SELECT FOR UPDATE, SQLSTATE error mapping, CVE-2017-16082 and the GitLab 2017 outage.',
    'summary': 'A pool of 2 running out with real total, idle and waiting counts, SQL injection next to the parameterised fix, a drizzle-kit migration applied twice, Drizzle queries with their SQL, why a transaction needs one client, a rolled back transfer, a lost update and a row lock on real Postgres, an Express API with a repository and SQLSTATE mapping, and two real incidents.',
    'keywords': ['Postgres', 'PostgreSQL', 'pg', 'connection pool', 'SQL injection', 'parameterised query', 'Drizzle', 'drizzle-kit', 'migration', 'transaction', 'ROLLBACK', 'SELECT FOR UPDATE', 'lost update', 'SQLSTATE', 'repository'],
    'qa_intro': 'Database bugs hide behind green unit tests: leaked connections, injection, half finished writes and races. The pool, parameters, transactions and races parts show what to test and the exact answers to expect.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
