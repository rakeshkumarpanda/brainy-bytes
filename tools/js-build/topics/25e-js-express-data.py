# Chapter: Express with Postgres. The pg driver and its connection pool (with a real pool running out of connections),
# parameterised queries and SQL injection, migrations with drizzle-kit and the drizzle-orm migrator, Drizzle queries,
# transactions on one client, a lost update fixed with SELECT ... FOR UPDATE, and an Express API wired to it all.
# Every program runs against a real Postgres 16 database that the build creates for it and drops afterwards.
from kit import part, run, show, say, quiz, calc, ex, panel, srv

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
'''}, 'SQL injection, and the parameterised query that stops it', start='node server.mjs', client='node client.mjs', db=True,
        show=['server.mjs', 'client.mjs']),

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

LANES = {
    'tx': {'t': 'Two withdrawals of 70 from a balance of 100',
           'code': 'BEGIN;\nSELECT balance FROM wallet WHERE id = 1;          -- add FOR UPDATE to lock\n-- the app thinks for 50 ms\nUPDATE wallet SET balance = $1 WHERE id = 1;\nCOMMIT;',
           'lanes': ['Request A', 'Request B', 'Row in Postgres'], 'tone': [1, 3, 4],
           'steps': [
               {'l': 1, 'v': [['BEGIN'], ['BEGIN'], ['balance 100']], 'm': 'Both requests start a transaction at almost the same moment.'},
               {'l': 2, 'v': [['read 100'], ['read 100'], ['balance 100']], 'm': 'Without a lock both read 100. Plain reads never wait for each other.'},
               {'l': 4, 'v': [['write 30', 'COMMIT'], ['waits for A'], ['balance 30']], 'm': 'A writes 100 minus 70 and commits. B wanted to write the same row, so it waited for A.'},
               {'l': 4, 'v': [['paid 70'], ['write 30', 'COMMIT'], ['balance 30']], 'm': 'B writes its own 100 minus 70. The shop paid out 140, but the balance only went down by 70. That is a lost update.'},
               {'l': 2, 'v': [['FOR UPDATE: lock'], ['FOR UPDATE: waits'], ['balance 100, locked by A']], 'm': 'With SELECT FOR UPDATE, A locks the row while reading it. B has to wait at its read.'},
               {'l': 5, 'v': [['write 30', 'COMMIT'], ['now reads 30'], ['balance 30']], 'm': 'A commits and the lock is released. Only now does B read, and it sees 30.'},
               {'l': 5, 'v': [['paid 70'], ['refused'], ['balance 30']], 'm': 'B finds 30 is less than 70 and refuses. Money and balance agree again.'}]},
}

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
    part('why-db', '🗄️', 'From a Map in memory to a real database', '''
<p>The notes API of {{ch:js-express}} kept its notes in a <code>Map</code>. Restart the server and every note is gone. Start two copies of the server and each has different notes. A real service keeps its data in a <b>database</b>, a separate program that stores rows on disk, lets many servers share them, and keeps them correct when many requests write at once.</p>
<p>Think of a library. The books (rows) live on shelves (tables). A librarian (Postgres) fetches and files them. You do not walk into the stacks yourself. You hand a request slip (a SQL query) to the desk. And because there are only a few desks, readers queue for a free one. That queue is the <b>connection pool</b>, and it is the most important number in this chapter.</p>
<div class="viz" data-viz="flow" data-k="layers"></div>
<p>This chapter uses <b>PostgreSQL 16</b>, the <b>pg</b> driver (node-postgres) and <b>Drizzle ORM</b>. Every program on this page ran against a real Postgres database that the build created for it. The SQL itself is taught in the SQL subject: see <a href="../sql/sql-transactions.html">transactions</a> and <a href="../sql/sql-indexes.html">indexes</a> there.</p>
''', kw=['database', 'PostgreSQL', 'Postgres', 'pg', 'node-postgres', 'Drizzle ORM', 'persistence', 'repository']),

    part('setup', '💻', 'Set up PostgreSQL and the packages', '''
<p>Install PostgreSQL 16, create an empty database for development, and add the driver, the ORM and the migration tool to the project from {{ch:js-express}}.</p>
[[setup]]
<div class="note">Use one database per purpose: <code>notes_dev</code> for trying things, <code>notes_test</code> that tests can wipe, and production somewhere else entirely. The code reads the address from <code>DATABASE_URL</code>, so the same code runs against all three.</div>
''', kw=['install PostgreSQL', 'createdb', 'psql', 'DATABASE_URL', 'npm install pg', 'drizzle-kit', 'environment variable']),

    part('pool', '🏊', 'The connection pool: a few desks, many readers', '''
<p>Opening a connection to Postgres is slow work: a TCP handshake, often TLS, a login, and Postgres starts a whole new process for it. Doing that for every request would waste most of the time. A <b>pool</b> opens a few connections, keeps them, and lends one to each query. <code>pool.query()</code> borrows a connection, runs the query and gives it back by itself.</p>
[[pool]]
<div class="viz" data-viz="jspool"></div>
<p>The output shows three numbers that matter in production. <code>total</code> is how many connections exist, <code>idle</code> how many are free, and <code>waiting</code> how many queries are queued for a connection. With <code>max: 2</code>, four queries of 200 ms take about 400 ms, because they go two at a time. Then the leak: two clients taken with <code>pool.connect()</code> and never released keep both desks busy for ever, and the next query fails after <code>connectionTimeoutMillis</code>. A forgotten <code>release()</code> is the classic way a Node.js service freezes under load.</p>
<ul><li>Create <b>one</b> pool per process, at start up, never one per request.</li>
<li>Every <code>pool.connect()</code> needs a <code>release()</code> in a <code>finally</code> block.</li>
<li>Set <code>connectionTimeoutMillis</code> so a full pool fails fast with an error you can see, instead of hanging.</li>
<li>Postgres allows 100 connections by default (<code>max_connections</code>). Ten servers with <code>max: 20</code> each already ask for 200.</li></ul>
''', qa=True, qa_why='Pool exhaustion is a top cause of load test failures. Knowing total, idle and waiting tells a performance tester what to watch.',
        kw=['connection pool', 'pg.Pool', 'pool.query', 'pool.connect', 'release', 'max connections', 'connectionTimeoutMillis', 'idleCount', 'waitingCount', 'pool exhaustion', 'connection leak']),

    part('params', '💉', 'Parameterised queries and SQL injection', '''
<p>A query is an instruction, and a value from a user is just data. If you glue user text into the SQL string, the text can become part of the instruction. That is <b>SQL injection</b>, and it is still one of the most common serious bugs on the web. The example below shows the bug on a test database so you can recognise it, and then the fix.</p>
[[inject]]
<p>In the safe route, the SQL has a placeholder <code>$1</code> and the value is sent in a separate list. Postgres parses the SQL first and only then fills in the value, so the value can never change the shape of the query. The tricky input simply finds no user called <code>x' or '1'='1</code>. Drizzle and every other good library use parameters for every value. Only identifiers, such as a column name to sort by, can never be parameters, so check those against an allowlist.</p>
''', qa=True, qa_why='Testers try quotes, comments and boolean tricks in every input field. A parameterised API returns an empty result or a validation error, never extra rows.',
        kw=['SQL injection', 'parameterised query', 'prepared statement', '$1 placeholder', 'escaping', 'allowlist', 'OWASP']),

    part('migrations', '🧱', 'Migrations with drizzle-kit', '''
<p>The tables change as the app grows: a new column, a new index, a renamed field. A <b>migration</b> is one small, numbered SQL file that makes one change. The files are committed to git, run in order, and the database remembers which ones it has already applied, so running them twice is safe.</p>
<p>With Drizzle you describe the tables in code. <code>drizzle-kit generate</code> compares the code with the last snapshot and writes the SQL for the difference. The <code>migrate()</code> function from drizzle-orm applies the new files at deploy time.</p>
[[migrate]]
<p>Run 2 applied nothing new, because the table <code>drizzle.__drizzle_migrations</code> already holds the hash of the first file. In a team, review the generated SQL like any other code. Two rules keep deploys safe while old and new versions of the app run side by side: <b>expand</b> first (add a nullable column, add a table), deploy the code that uses it, and only <b>contract</b> (drop or rename the old column) in a later release.</p>
<div class="note">Never edit a migration that has already run anywhere. Write a new one. Editing an applied file changes its hash and leaves the databases in different states.</div>
''', qa=True, qa_why='Test environments break when migrations are missing or out of order. Checking the migrations table is the first step when a test database behaves strangely.',
        kw=['migration', 'drizzle-kit generate', 'migrate', 'schema', 'pgTable', '__drizzle_migrations', 'expand and contract', 'database schema change']),

    part('drizzle', '🌧️', 'Queries with Drizzle ORM', '''
<p>Drizzle is a thin layer over SQL. You write <code>db.select().from(notes).where(...)</code>, it builds the SQL text and the parameter list, and the pg pool runs it. You keep the full power of SQL, and the column names are checked by the editor, because the schema is code.</p>
[[drizzle]]
<p>Three habits from this example matter at work. <code>returning()</code> gets the new rows back without a second query. <code>toSQL()</code> shows exactly what will run, which is the fastest way to debug a slow or wrong query. And when the builder cannot express something, the <code>sql</code> tagged template still sends every <code>${value}</code> as a parameter.</p>
''', kw=['Drizzle', 'drizzle-orm', 'query builder', 'select', 'insert returning', 'update', 'where eq', 'ilike', 'count', 'toSQL', 'sql template', 'relational query']),

    part('transactions', '💸', 'Transactions: all or nothing', '''
<p>Moving money is two updates: take from one account, add to the other. If the server crashes between them, money appears or disappears. A <b>transaction</b> groups statements so that either all of them happen (<code>COMMIT</code>) or none do (<code>ROLLBACK</code>). Postgres guarantees it even if the power goes out.</p>
<p>There is one trap that is special to pools. A transaction lives on <b>one connection</b>. Each <code>pool.query()</code> can land on a different connection, so <code>BEGIN</code> sent with one call and <code>UPDATE</code> sent with the next are not in the same transaction at all.</p>
[[pids]]
[[transfer]]
<p>The second transfer would make Asha's balance negative. The <code>check</code> constraint refuses the update, the code rolls back, and the first update (Ravi plus 500) is undone too. Drizzle wraps the same pattern in <code>db.transaction()</code>: it takes one connection, commits when your callback returns, and rolls back when it throws.</p>
[[dtx]]
''', qa=True, qa_why='Half finished writes are among the worst bugs to find. Tests that force a failure in the middle of a transaction prove nothing is left behind.',
        kw=['transaction', 'BEGIN', 'COMMIT', 'ROLLBACK', 'pool.connect', 'one client per transaction', 'check constraint', 'db.transaction', 'atomicity', 'ACID']),

    part('races', '🏁', 'Two requests at once: lost updates and row locks', '''
<p>A transaction alone does not stop every race. When two requests read a value, compute a new one in JavaScript and write it back, the second write can silently undo the first. This is a <b>lost update</b>. It happens with real money, stock counts and seat bookings whenever two people click at the same moment.</p>
[[lost]]
<div class="viz" data-viz="lanes" data-k="tx"></div>
<p>There are three common fixes. Let the database do the maths in one statement (<code>set balance = balance - 70 where balance &gt;= 70</code>), so no value is read into JavaScript at all. Lock the row while you read it with <code>SELECT ... FOR UPDATE</code>, as above, so the second request waits. Or use a version column and refuse the write when the version changed, which is called optimistic locking. Stronger isolation levels such as <code>SERIALIZABLE</code> are covered in the SQL transactions chapter.</p>
''', qa=True, qa_why='Race conditions only appear under concurrency. Firing two identical requests at once is a cheap test that finds them before customers do.',
        kw=['lost update', 'race condition', 'SELECT FOR UPDATE', 'row lock', 'optimistic locking', 'version column', 'concurrency', 'isolation level']),

    part('express-db', '🔌', 'Wiring it into Express', '''
<p>Now put the pieces together. The pool and Drizzle are created once in <code>db.js</code>. A <b>repository</b> holds every query for notes, so routes never mention tables. The error handler turns database errors into proper HTTP answers by reading the <b>SQLSTATE</b> code that Postgres attaches to every error.</p>
[[api]]
<div class="tw"><table class="jt"><tr><th>SQLSTATE</th><th>Meaning</th><th>Good HTTP answer</th></tr>
<tr><td><code>23505</code></td><td>unique violation (the title already exists)</td><td>409 Conflict</td></tr>
<tr><td><code>23503</code></td><td>foreign key violation</td><td>409 Conflict, or 422</td></tr>
<tr><td><code>23514</code></td><td>check constraint failed</td><td>422 Unprocessable Content</td></tr>
<tr><td><code>40001</code></td><td>serialization failure</td><td>retry the transaction</td></tr>
<tr><td><code>57014</code></td><td>query cancelled, for example by <code>statement_timeout</code></td><td>503, and look at the slow query</td></tr></table></div>
<p>Drizzle wraps driver errors, so the code is on <code>err.cause.code</code>. The constraint name tells the client which rule failed without leaking the SQL. On <code>SIGTERM</code> the server stops taking requests and then ends the pool. The next chapter turns that one line into a proper graceful shutdown.</p>
''', qa=True, qa_why='A duplicate create should be 409, not 500. Asserting the exact status for each database rule is a quick, valuable API test.',
        kw=['repository pattern', 'SQLSTATE', '23505', 'unique violation', '409 Conflict', 'error mapping', 'DrizzleQueryError', 'err.cause', 'pool.end']),

    part('incidents', '📰', 'Real incidents: a driver advisory and a lost database', '''
<div class="tw"><table class="jt"><tr><th>When</th><th>What happened</th><th>The lesson</th></tr>
<tr><td>12 August 2017</td><td>node-postgres published a <a href="https://node-postgres.com/announcements#2017-08-12-code-execution-vulnerability" target="_blank" rel="noopener">code execution vulnerability</a> (CVE-2017-16082). A crafted column name in a query result could run code in the Node.js process, when an app ran unsafe user supplied SQL or connected to an untrusted database.</td><td>Keep the driver patched, never run SQL text that users wrote, and only connect to databases you control.</td></tr>
<tr><td>31 January 2017</td><td>GitLab.com lost several hours of production database data when a directory was deleted on the primary database server during an incident, and several backup methods turned out not to work. Their <a href="https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/" target="_blank" rel="noopener">postmortem</a> is a classic.</td><td>A backup you have never restored is not a backup. Test restores, and keep production and test databases clearly apart.</td></tr></table></div>
''', kw=['CVE-2017-16082', 'node-postgres advisory', 'GitLab outage 2017', 'backup', 'restore test', 'postmortem']),

    part('lab', '🧪', 'Hands on lab: the notes API on Postgres', '''
<p>Move the lab from {{ch:js-express}} onto Postgres, step by step.</p>
<ol><li>Create <code>notes_dev</code> and set <code>DATABASE_URL</code>.</li>
<li>Write <code>schema.js</code> with the notes table, run <code>npx drizzle-kit generate --name init</code>, read the SQL it wrote, then run <code>node migrate.mjs</code>.</li>
<li>Create <code>db.js</code> with one pool and Drizzle, and a <code>notes-repo.mjs</code> with list, get, create and remove.</li>
<li>Change the routes to call the repository. Map <code>23505</code> to 409 in the error handler.</li>
<li>Add a <code>pinned</code> boolean column with a default of false. Generate a second migration and look at the <code>ALTER TABLE</code> it wrote.</li>
<li>Write a test that creates the same title twice at the same moment with <code>Promise.all</code>, and assert that one answer is 201 and the other is 409.</li></ol>
<p>Stretch goals: add <code>?limit=</code> and <code>?after=</code> for keyset paging, and add an index on <code>created_at</code>, then compare <code>EXPLAIN</code> before and after with the SQL plans chapter.</p>
''', qa=True, qa_why='The concurrent create test in step 6 is exactly the kind of check that finds missing unique constraints.',
        kw=['lab', 'notes API', 'Postgres', 'migration', 'repository', 'concurrent test', 'keyset pagination']),
]

INFO = {'title': 'The library of a web server', 'panels': [
    panel([['e', '🏊'], ['t', 'new pg.Pool({ max })', {'b': 1, 'size': 11}]], 'Desks', 'A pool lends connections.', 'Always release them.'),
    panel([['e', '💉'], ['t', 'where name = $1', {'b': 1, 'size': 11}]], 'Slips', 'Values travel apart.', 'No injection.'),
    panel([['e', '🧱'], ['t', 'drizzle-kit generate', {'b': 1, 'size': 11}]], 'Shelves', 'Migrations change tables.', 'In order, once.'),
    panel([['e', '💸'], ['t', 'BEGIN ... COMMIT', {'b': 1, 'size': 11}]], 'All or nothing', 'One client per transaction.', 'Lock rows you will change.')],
    'remember': 'One pool per process with every client released, parameters for every value, numbered migrations in git, and transactions on one client with row locks where two requests can collide.'}

REAL = [
    ['🏊', 'A ticket shop on sale day', 'Froze at 9:00 because a code path took a client with pool.connect and returned early without release. A finally block fixed it.'],
    ['🔐', 'node-postgres, August 2017', 'Its <a href="https://node-postgres.com/announcements#2017-08-12-code-execution-vulnerability" target="_blank" rel="noopener">code execution announcement</a> is why teams pin and patch the database driver like any other security sensitive package.'],
    ['🎟️', 'A cinema booking API', 'Sold the same seat twice until the booking moved to SELECT FOR UPDATE and a unique constraint on show and seat.'],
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
    say('incidents', 'Incidents', 'A node-postgres advisory in August 2017 and the GitLab database loss in January 2017 teach patching, untrusted SQL and tested restores.',
        'अगस्त 2017 की node-postgres advisory और जनवरी 2017 का GitLab database नुकसान patching, untrusted SQL और tested restores सिखाते हैं।',
        '2017 ರ ಎರಡು ಘಟನೆಗಳು patching ಮತ್ತು restore ಕಲಿಸುತ್ತವೆ.',
        '2017 ର ଦୁଇଟି ଘଟଣା patching ଓ restore ଶିଖାନ୍ତି।',
        'تعلّمنا نشرة node-postgres في أغسطس 2017 وفقدان قاعدة GitLab في يناير 2017 التحديث وتجنّب SQL غير الموثوق واختبار الاستعادة.',
        'Ein node-postgres Hinweis im August 2017 und der GitLab Datenverlust im Januar 2017 lehren Patchen, kein fremdes SQL und getestete Wiederherstellung.'),
    say('lab', 'Lab', 'Move the notes API to Postgres with a migration, a repository and a test that proves duplicate titles give 409.',
        'Notes API को migration, repository और duplicate titles पर 409 साबित करने वाले test के साथ Postgres पर ले जाएं।',
        'Notes API ಅನ್ನು Postgres ಗೆ ಸರಿಸಿ.',
        'Notes API କୁ Postgres କୁ ନିଅନ୍ତୁ।',
        'انقل واجهة الملاحظات إلى Postgres مع ترحيل ومستودع واختبار يثبت أن العناوين المكررة تعطي 409.',
        'Bringe die Notiz-API mit Migration, Repository und einem Test für 409 bei doppelten Titeln auf Postgres.'),
    say('practice', 'Hands-on', 'Practise a tiny pool, a placeholder builder, a migration planner and a transfer that rolls back.',
        'छोटा pool, placeholder builder, migration planner और rollback होने वाला transfer का अभ्यास करें।',
        'Pool, placeholders, migrations, transfer ಅಭ್ಯಾಸ.',
        'Pool, placeholders, migrations, transfer ଅଭ୍ୟାସ।',
        'تدرّب على مجمع صغير ومنشئ عناصر نائبة ومخطط ترحيل وتحويل يتراجع.',
        'Übe einen kleinen Pool, einen Platzhalter-Builder, einen Migrationsplaner und eine Überweisung mit Rollback.'),
]

QUIZ = [
    quiz('e', 'Why use a connection pool instead of a new connection per request?', ['Opening a connection is slow, so open a few and reuse them', 'Pools make queries return more rows', 'Postgres only allows one connection', 'Pools encrypt the data'], 0, 'Handshake, login, a new process.', 'The pool pays that cost once per connection, not once per request.'),
    quiz('e', 'Which query is safe from SQL injection?', ['pool.query("... where name = $1", [name])', 'pool.query(`... where name = \'${name}\'`)', 'pool.query("... where name = \'" + name + "\'")', 'all of them'], 0, 'Values travel apart.', 'The placeholder keeps the value out of the SQL text.'),
    quiz('e', 'What is a migration?', ['A numbered SQL change to the tables, kept in git', 'A copy of the database', 'A backup to another server', 'A JavaScript test'], 0, 'One change, in order.', 'The database records which migrations it already applied.'),
    quiz('m', 'A pool has max 2. Four queries of 200 ms start together. About how long until all finish?', ['400 ms', '200 ms', '800 ms', '100 ms'], 0, 'Two at a time.', 'Two rounds of 200 ms.'),
    quiz('m', 'What happens when code calls <code>pool.connect()</code> and never calls <code>release()</code>?', ['That connection stays busy, and enough leaks block every later query', 'Nothing, it is released at the end of the function', 'Postgres closes it after one query', 'The pool doubles its size'], 0, 'A desk that is never freed.', 'With connectionTimeoutMillis the next query fails with a timeout error.'),
    quiz('m', 'Why must BEGIN and the UPDATEs of a transaction use the same client?', ['A transaction lives on one connection, and pool.query may pick another one', 'BEGIN is slow', 'Postgres needs one query per connection', 'The pool forbids BEGIN'], 0, 'Look at the backend pids.', 'Three pool.query calls ran on three different connections.'),
    quiz('m', 'What does SQLSTATE 23505 mean?', ['Unique violation', 'Syntax error', 'Deadlock', 'Connection lost'], 0, 'Class 23 is integrity.', 'Map it to 409 Conflict.'),
    quiz('h', 'Two requests each read balance 100 and write 100 minus 70. What is the final balance?', ['30, and 70 was paid out twice', '-40', '100', 'the database refuses both'], 0, 'Lost update.', 'Each write is based on an old read.'),
    quiz('h', 'What does <code>SELECT ... FOR UPDATE</code> do?', ['Locks the selected rows until the transaction ends, so other lockers wait', 'Updates the rows', 'Reads without a transaction', 'Makes the query faster'], 0, 'A row lock.', 'The second withdrawal waited and then saw 30.'),
    quiz('h', 'Where does Drizzle 0.45 keep the Postgres error code of a failed query?', ['err.cause.code', 'err.code', 'err.sqlState', 'err.message only'], 0, 'It wraps the driver error.', 'DrizzleQueryError keeps the original error as its cause.'),
    quiz('h', 'Which order is safe for renaming a column while old and new app versions both run?', ['Add the new column, deploy code that writes both, then drop the old one later', 'Rename it in one migration and deploy', 'Drop the old column first', 'Edit the first migration'], 0, 'Expand, then contract.', 'Old code keeps working during the rollout.'),
    quiz('x', 'Ten app servers each set <code>max: 20</code>. Postgres has the default max_connections of 100. What happens at peak?', ['Connections beyond 100 are refused, so some servers get errors', 'Everything works', 'Postgres raises the limit itself', 'The pools share connections'], 0, '10 × 20.', '200 wanted, 100 allowed. Use smaller pools or a pooler such as PgBouncer.'),
]

CALC = [
    calc('e', 'A pool has max 5. How many queries can run at the same moment?', '5', 'One per connection.', ['Each connection runs one query at a time.']),
    calc('m', 'A pool of 4 connections runs queries of 50 ms each, back to back. How many queries per second can it serve at most?', '80', 'Per connection per second, times connections.', ['<span class="eq"><span class="fr"><i>1000</i><i>50</i></span> = 20</span> per connection', '<span class="eq">20 × 4 = 80</span>']),
    calc('m', 'A pool of 2 gets 6 queries of 200 ms at once. How many milliseconds until the last one finishes?', '600', 'Rounds of 2.', ['<span class="eq"><span class="fr"><i>6</i><i>2</i></span> = 3 rounds</span>', '<span class="eq">3 × 200 = 600 ms</span>']),
    calc('h', 'Postgres allows 100 connections and keeps 3 for admin use. Each app server uses a pool of max 12. How many servers fit?', '8', 'Divide what is left by the pool size, round down.', ['<span class="eq">100 − 3 = 97</span>', '<span class="eq"><span class="fr"><i>97</i><i>12</i></span> = 8.08</span>, so 8 servers']),
    calc('h', 'Little\'s law: queries arrive at 300 per second and each holds a connection for 20 ms. How many connections are busy on average?', '6', 'L = λ × W.', ['<span class="eq">300 × 0.02 = 6</span>']),
    calc('x', 'Two withdrawals of 70 hit a balance of 100 without a lock. How much money is paid out in total, and by how much is the balance wrong? Give the error.', '70', 'Paid out minus what the balance shows.', ['Paid out: <span class="eq">2 × 70 = 140</span>', 'The balance went from 100 to 30, so it shows only 70 paid', '<span class="eq">140 − 70 = 70</span> of money unaccounted for']),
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
    'module': MODULE, 'minutes': 36, 'added': '2026-12-25',
    'lead': 'A real service keeps its data in a database that many servers share. This chapter connects Express to PostgreSQL 16: the pg connection pool and how it runs out, parameterised queries that stop SQL injection, migrations written by drizzle-kit, queries with Drizzle ORM, transactions on one client, a lost update fixed with a row lock, and an Express API that turns database errors into proper HTTP answers. Every program ran against a real Postgres database.',
    'desc': 'Express and PostgreSQL: pg Pool with max, idle and waiting counts, connection leaks, parameterised queries and SQL injection, drizzle-kit generate and the drizzle-orm migrator, Drizzle select, insert returning, update and the sql template, BEGIN, COMMIT and ROLLBACK on one client, db.transaction, lost updates and SELECT FOR UPDATE, SQLSTATE error mapping, CVE-2017-16082 and the GitLab 2017 outage.',
    'summary': 'A pool of 2 running out with real total, idle and waiting counts, SQL injection next to the parameterised fix, a drizzle-kit migration applied twice, Drizzle queries with their SQL, why a transaction needs one client, a rolled back transfer, a lost update and a row lock on real Postgres, an Express API with a repository and SQLSTATE mapping, and two real incidents.',
    'keywords': ['Postgres', 'PostgreSQL', 'pg', 'connection pool', 'SQL injection', 'parameterised query', 'Drizzle', 'drizzle-kit', 'migration', 'transaction', 'ROLLBACK', 'SELECT FOR UPDATE', 'lost update', 'SQLSTATE', 'repository'],
    'qa_intro': 'Database bugs hide behind green unit tests: leaked connections, injection, half finished writes and races. The pool, parameters, transactions and races parts show what to test and the exact answers to expect.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
