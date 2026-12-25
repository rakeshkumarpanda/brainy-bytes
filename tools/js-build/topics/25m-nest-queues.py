# Chapter: queues, events, the outbox and planned jobs in NestJS 12. @nestjs/bullmq 12.1.0 with BullMQ 6.9.1 on a real Redis,
# @nestjs/event-emitter, @nestjs/schedule, an outbox in PostgreSQL by hand and with @nestjs/outbox 1.0.1.
# Every program is compiled and run. Widgets: assets/nodeviz3.js (ndqueue, ndretry, ndkill, ndoutbox, ndcron).
from kit import part, show, say, quiz, calc, ex, panel, srv, nest, spread

MODULE = ('🚂', 'Node backends: Express and NestJS', 'js-node-backends',
          'Real servers on Node.js: Express 5 done properly, Postgres with pg and Drizzle, production hardening, then NestJS 12 from modules and dependency injection to shipping.')

CODES = {}
CONN = r'''
const url = new URL(process.env.REDIS_URL ?? "redis://localhost:6379/0");
export const connection = { host: url.hostname, port: Number(url.port), db: Number(url.pathname.slice(1)) };
export const sleep = (ms: number) => new Promise<void>(done => setTimeout(done, ms));
'''
CODES['first'] = nest({'src/connection.ts': CONN, 'src/mail.service.ts': r'''
import { Injectable } from "@nestjs/common";
import { sleep } from "./connection.js";

@Injectable()
export class MailService {
  readonly sent: string[] = [];
  async send(to: string) { await sleep(1500); this.sent.push(to); }      // a mail server that takes its time
}
''', 'src/mail.processor.ts': r'''
import { Processor, WorkerHost } from "@nestjs/bullmq";
import type { Job } from "bullmq";
import { MailService } from "./mail.service.js";

@Processor("mail")                                                       // the cook at the rail
export class MailProcessor extends WorkerHost {
  constructor(private readonly mail: MailService) { super(); }

  async process(job: Job<{ to: string }>) {
    await this.mail.send(job.data.to);
    return "sent";                                                       // kept in Redis with the job
  }
}
''', 'src/orders.controller.ts': r'''
import { InjectQueue } from "@nestjs/bullmq";
import { Controller, Get, HttpCode, Param, Post } from "@nestjs/common";
import type { Queue } from "bullmq";
import { MailService } from "./mail.service.js";

@Controller("orders")
export class OrdersController {
  constructor(private readonly mail: MailService, @InjectQueue("mail") private readonly queue: Queue) {}

  @Post("slow") async slow() { await this.mail.send("ravi@menu.test"); return { ordered: true }; }

  @HttpCode(202) @Post() async quick() {
    const job = await this.queue.add("receipt", { to: "ravi@menu.test" });
    return { ordered: true, job: job.id };
  }
  @Get("mail/:id") async state(@Param("id") id: string) {
    const job = await this.queue.getJob(id);
    return { state: await job?.getState(), result: job?.returnvalue ?? null };
  }
}
''', 'src/app.module.ts': r'''
import { BullModule } from "@nestjs/bullmq";
import { Module } from "@nestjs/common";
import { connection } from "./connection.js";
import { MailProcessor } from "./mail.processor.js";
import { MailService } from "./mail.service.js";
import { OrdersController } from "./orders.controller.js";

@Module({
  imports: [BullModule.forRoot({ connection }), BullModule.registerQueue({ name: "mail" })],
  controllers: [OrdersController],
  providers: [MailService, MailProcessor],                               // the worker lives in the same process for now
})
export class AppModule {}
''', 'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module.js";

const app = await NestFactory.create(AppModule);
app.enableShutdownHooks();
await app.listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
const call = async (method, path) => {
  const start = performance.now(), res = await fetch(process.env.BASE + path, { method }), body = await res.text();
  const ms = Math.round((performance.now() - start) / 500) * 500;
  console.log(`${method} ${path}`.padEnd(20), res.status, body.padEnd(36), ms ? `about ${ms} ms` : "at once");
};
await call("POST", "/orders/slow");
await call("POST", "/orders");
await call("GET", "/orders/mail/1");
await new Promise(done => setTimeout(done, 1700));
await call("GET", "/orders/mail/1");
'''}, 'The same mail, in front of the guest and behind the counter', client='node client.mjs', redis=True,
  show=['src/mail.service.ts', 'src/mail.processor.ts', 'src/orders.controller.ts', 'src/app.module.ts', 'client.mjs'])

CODES['retry'] = nest({'src/connection.ts': CONN, 'src/main.ts': r'''
import "reflect-metadata";
import { BullModule, getQueueToken, OnWorkerEvent, Processor, WorkerHost } from "@nestjs/bullmq";
import { Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { type Job, type Queue, UnrecoverableError } from "bullmq";
import { connection, sleep } from "./connection.js";

let start = performance.now();
const say = (...words: unknown[]) => console.log(`${((performance.now() - start) / 1000).toFixed(1)} s`, ...words);

@Processor("mail")
class MailProcessor extends WorkerHost {
  async process(job: Job<{ to: string }>) {
    const attempt = job.attemptsMade + 1;                                // counted by BullMQ, not by us
    if (job.data.to === "ravi@menu") throw new UnrecoverableError("this is not an address");
    if (job.data.to === "asha@menu.test" && attempt < 3) throw new Error("mail server is busy");
    if (job.data.to === "old@menu.test") throw new Error("mailbox is full");
    return attempt;
  }
  @OnWorkerEvent("completed") done(job: Job) { say(job.data.to, "sent, attempt", job.returnvalue); }
  @OnWorkerEvent("failed") failed(job: Job, error: Error) {
    const over = job.finishedOn !== undefined;                           // set when BullMQ will not try again
    say(job.data.to, "failed,", error.message, over ? "| given up after attempt " + job.attemptsMade : "");
  }
}
@Module({
  imports: [BullModule.forRoot({ connection }), BullModule.registerQueue({
    name: "mail",
    defaultJobOptions: { attempts: 4, backoff: { type: "exponential", delay: 500 }, removeOnComplete: 1000, removeOnFail: false },
  })],
  providers: [MailProcessor],
})
class AppModule {}

const app = await NestFactory.createApplicationContext(AppModule, { logger: false });
const queue = app.get<Queue>(getQueueToken("mail"));
start = performance.now();
for (const to of ["asha@menu.test", "ravi@menu", "old@menu.test"]) { await queue.add("receipt", { to }); }
await sleep(4500);
console.log(await queue.getJobCounts("completed", "failed", "delayed"));
await app.close();
'''}, 'Three mails, and three ways to fail', redis=True, show=['src/main.ts'])

KWORK = r'''
import "reflect-metadata";
import { BullModule, Processor, WorkerHost } from "@nestjs/bullmq";
import { Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import type { Job } from "bullmq";
import { Pool } from "pg";
import { connection, sleep } from "./connection.js";

const name = process.argv[2]!, careful = process.argv[3] === "careful";
const db = new Pool({ connectionString: process.env.DATABASE_URL });
// One second, so that this page does not take long. The defaults are 30 seconds for both.
@Processor("points", { lockDuration: 1000, stalledInterval: 1000 })
class PointsProcessor extends WorkerHost {
  async process(job: Job<{ guest: string; points: number }>) {
    const { guest, points } = job.data;
    console.log(`${name}: starts job ${job.id}`);
    const tx = await db.connect();
    try {
      await tx.query("begin");
      const { rowCount } = careful
        ? await tx.query("insert into done_jobs (id) values ($1) on conflict do nothing", [job.id])      // the note
        : { rowCount: 1 };
      if (rowCount) await tx.query("update guests set points = points + $2 where name = $1", [guest, points]);
      await tx.query("commit");
      console.log(`${name}: ${rowCount ? `${guest} gets ${points} points` : "was done before, nothing to do"}`);
    } finally { tx.release(); }
    if (name === "worker 1") { console.log("worker 1: power cut"); process.kill(process.pid, "SIGKILL"); await sleep(100); }
  }
}
@Module({ imports: [BullModule.forRoot({ connection }), BullModule.registerQueue({ name: "points" })], providers: [PointsProcessor] })
class WorkerModule {}
await NestFactory.createApplicationContext(WorkerModule, { logger: false });
'''
KRUN = r'''
import { spawn } from "node:child_process";
import { once } from "node:events";
import { Queue } from "bullmq";
import pg from "pg";
import { connection, sleep } from "./dist/connection.js";

const db = new pg.Client(process.env.DATABASE_URL); await db.connect();
await db.query("create table guests (name text primary key, points integer not null); create table done_jobs (id text primary key)");
const queue = new Queue("points", { connection });
const worker = (...args) => spawn("node", ["dist/worker.js", ...args], { stdio: "inherit" });

for (const mode of ["careless", "careful"]) {
  console.log(`--- ${mode}`);
  await db.query("delete from guests; insert into guests values ('Ravi', 0)");
  await queue.add("order", { guest: "Ravi", points: 10 });
  await once(worker("worker 1", mode), "exit");                          // dies after the commit, before BullMQ hears of it
  const second = worker("worker 2", mode);
  while ((await queue.getJobCounts("active", "waiting", "completed")).completed < 1) await sleep(100);
  console.log("Ravi has", (await db.query("select points from guests")).rows[0].points, "points");
  second.kill("SIGKILL"); await once(second, "exit");
  await queue.obliterate({ force: true });
}
await queue.close(); await db.end();
'''
CODES['kill'] = nest({'src/connection.ts': CONN, 'src/worker.ts': KWORK, 'run.mjs': KRUN}, 'A worker dies in the middle of its work', db=True, redis=True, show=['src/worker.ts', 'run.mjs'])
CODES['kill'].update(pre='tsc -p . && node run.mjs', shown_cmd='$ npx tsc -p .\n$ node run.mjs')

CODES['speed'] = nest({'src/connection.ts': CONN, 'src/main.ts': r'''
import { Queue, QueueEvents, Worker, type WorkerOptions } from "bullmq";
import { connection, sleep } from "./connection.js";

const ask = () => sleep(100);                                            // waits for somebody else, like a mail server
const compute = async () => { const end = performance.now() + 100; while (performance.now() < end); };      // keeps the only thread busy

async function measure(what: string, jobs: number, work: () => Promise<void>, options: Omit<WorkerOptions, "connection">) {
  const name = `q${Math.random()}`.replace(".", "");
  const queue = new Queue(name, { connection }), events = new QueueEvents(name, { connection });
  await events.waitUntilReady();
  await queue.addBulk(Array.from({ length: jobs }, (_, i) => ({ name: "job", data: i })));
  let left = jobs;
  const finished = new Promise<void>(done => events.on("completed", () => { if (--left === 0) done(); }));
  const start = performance.now(), worker = new Worker(name, work, { connection, ...options });
  await finished;
  console.log(what.padEnd(46), ((performance.now() - start) / 1000).toFixed(1), "s");
  await worker.close(); await events.close(); await queue.obliterate({ force: true }); await queue.close();
}
await measure("20 jobs that wait, one at a time", 20, ask, { concurrency: 1 });
await measure("20 jobs that wait, 5 at a time", 20, ask, { concurrency: 5 });
await measure("20 jobs that wait, 20 at a time", 20, ask, { concurrency: 20 });
await measure("20 jobs that calculate, one at a time", 20, compute, { concurrency: 1 });
await measure("20 jobs that calculate, 5 at a time", 20, compute, { concurrency: 5 });
await measure("20 jobs, at most 5 in each second", 20, ask, { concurrency: 20, limiter: { max: 5, duration: 1000 } });
'''}, 'How many hands help', redis=True, show=['src/main.ts'])

CODES['events'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { Injectable, Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { EventEmitter2, EventEmitterModule, OnEvent } from "@nestjs/event-emitter";

export class OrderPlaced { static readonly key = "order.placed"; constructor(readonly id: number, readonly guest: string) {} }
const sleep = (ms: number) => new Promise<void>(done => setTimeout(done, ms));

@Injectable() class Kitchen { @OnEvent(OrderPlaced.key) cook(e: OrderPlaced) { console.log("  kitchen: slip for order", e.id); } }
@Injectable() class Points { @OnEvent(OrderPlaced.key) add() { throw new Error("points table is locked"); } }
@Injectable() class Mail { @OnEvent(OrderPlaced.key) async send(e: OrderPlaced) { await sleep(200); console.log("  mail: thank you,", e.guest); } }

@Injectable()
class Orders {
  constructor(private readonly events: EventEmitter2) {}
  place(id: number) {
    this.events.emit(OrderPlaced.key, new OrderPlaced(id, "Ravi"));      // Orders knows nobody of those who listen
    console.log("  order", id, "answered");
  }
  async placeAndWait(id: number) {
    await this.events.emitAsync(OrderPlaced.key, new OrderPlaced(id, "Asha"));
    console.log("  order", id, "answered");
  }
}
@Module({ imports: [EventEmitterModule.forRoot()], providers: [Kitchen, Points, Mail, Orders] }) class AppModule {}

const app = await NestFactory.createApplicationContext(AppModule, { logger: ["error"] }), orders = app.get(Orders);
console.log("emit"); orders.place(1); await sleep(300);
console.log("emitAsync"); await orders.placeAndWait(2);
console.log("emit, and the process ends"); orders.place(3);
process.exit(0);                                                         // a deploy, a crash, a power cut
'''}, 'Three listeners, one of them broken', drop=r'^    at |^\s*$', replace=[(r'(?m)^\[Nest\].*?(ERROR)', r'\1')])

OSQL = r'''
create table stock (dish text primary key, portions integer not null check (portions >= 0));
create table orders (id integer generated always as identity primary key, guest text not null, dish text not null, count integer not null);
create table outbox (
  id uuid primary key default gen_random_uuid(),
  position bigint generated always as identity,                          -- the order in which the notes were written
  topic text not null, payload jsonb not null,
  sent_at timestamptz                                                    -- empty until the note is in the queue
);
create index on outbox (position) where sent_at is null;
insert into stock values ('Vada', 5);
'''
SEED = r'''
import pg from "pg"; import { readFileSync } from "node:fs";
const db = new pg.Client(process.env.DATABASE_URL); await db.connect(); await db.query(readFileSync("schema.sql", "utf8")); await db.end();
'''
CODES['gap'] = nest({'src/connection.ts': CONN, 'schema.sql': OSQL, 'seed.mjs': SEED, 'src/order.ts': r'''
import { Queue } from "bullmq";
import { Client } from "pg";
import { connection } from "./connection.js";

const [way, count] = [process.argv[2]!, Number(process.argv[3])];
const db = new Client(process.env.DATABASE_URL), queue = new Queue("mail", { connection });
await db.connect();
try {
  await db.query("begin");
  const { rows: [{ id }] } = await db.query("insert into orders (guest, dish, count) values ('Ravi', 'Vada', $1) returning id", [count]);
  if (way === "queue-first") await queue.add("receipt", { id });         // inside the transaction
  await db.query("update stock set portions = portions - $1 where dish = 'Vada'", [count]);
  await db.query("commit");
  if (way === "commit-first") {
    if (count === 2) process.kill(process.pid, "SIGKILL");               // the power goes off right here
    await queue.add("receipt", { id });
  }
} catch (e) { await db.query("rollback"); console.log("refused:", (e as Error).message); }
await queue.close(); await db.end();
''', 'run.mjs': r'''
import { spawnSync } from "node:child_process";
import { Queue } from "bullmq";
import pg from "pg";
import { connection } from "./dist/connection.js";

const db = new pg.Client(process.env.DATABASE_URL); await db.connect();
const queue = new Queue("mail", { connection });
async function show(what) {
  const { rows } = await db.query("select id from orders order by id");
  const jobs = (await queue.getJobs(["waiting"])).map(j => j.data.id).sort();
  console.log(what.padEnd(46), "orders:", rows.map(r => r.id).join(" ") || "none", "| mails for:", jobs.join(" ") || "none");
  await db.query("delete from orders"); await queue.obliterate({ force: true });
}
const order = (...args) => spawnSync("node", ["dist/order.js", ...args], { stdio: "inherit" });
order("commit-first", "1"); await show("commit, then the queue");
order("commit-first", "2"); await show("commit, power cut, no queue");
order("queue-first", "9");  await show("the queue, then the stock says no");
await queue.close(); await db.end();
'''}, 'Two places to write to, and a gap between them', db=True, redis=True, show=['schema.sql', 'src/order.ts', 'run.mjs'])
CODES['gap'].update(pre='tsc -p . && node seed.mjs && node run.mjs', shown_cmd='$ npx tsc -p .\n$ psql "$DATABASE_URL" -f schema.sql\n$ node run.mjs')

CODES['outbox'] = nest({'src/connection.ts': CONN, 'schema.sql': OSQL, 'seed.mjs': SEED, 'src/orders.service.ts': r'''
import { ConflictException, Inject, Injectable } from "@nestjs/common";
import { Pool } from "pg";

@Injectable()
export class OrdersService {
  constructor(@Inject(Pool) private readonly db: Pool) {}

  async place(guest: string, dish: string, count: number) {
    const tx = await this.db.connect();
    try {
      await tx.query("begin");
      const { rows: [order] } = await tx.query("insert into orders (guest, dish, count) values ($1, $2, $3) returning id, guest", [guest, dish, count]);
      await tx.query("insert into outbox (topic, payload) values ('order.placed', $1)", [order]);      // the note, on the same line
      await tx.query("update stock set portions = portions - $2 where dish = $1", [dish, count]);
      await tx.query("commit");
      return order as { id: number };
    } catch (e) { await tx.query("rollback"); throw new ConflictException("not enough left", { cause: e }); }
    finally { tx.release(); }
  }
}
''', 'src/outbox.relay.ts': r'''
import { InjectQueue } from "@nestjs/bullmq";
import { Inject, Injectable } from "@nestjs/common";
import type { Queue } from "bullmq";
import { Pool } from "pg";

@Injectable()
export class OutboxRelay {                                               // carries notes from the table to the queue
  constructor(@Inject(Pool) private readonly db: Pool, @InjectQueue("mail") private readonly queue: Queue) {}

  /** Moves up to 10 notes and returns how many there were. */
  async run(name: string, crashBeforeCommit = false): Promise<number> {
    const tx = await this.db.connect();
    try {
      await tx.query("begin");
      const { rows } = await tx.query(`select id, topic, payload from outbox where sent_at is null
        order by position limit 10 for update skip locked`);             // notes in the hands of another relay are skipped
      for (const note of rows) await this.queue.add(note.topic, note.payload, { jobId: note.id });
      if (crashBeforeCommit) throw new Error("power cut");
      await tx.query("update outbox set sent_at = now() where id = any($1)", [rows.map(r => r.id)]);
      await tx.query("commit");
      if (rows.length) console.log(`${name} carried the notes of order`, rows.map(r => r.payload.id).join(", "));
      return rows.length;
    } catch (e) { await tx.query("rollback"); console.log(`${name}:`, (e as Error).message); return 0; }
    finally { tx.release(); }
  }
}
''', 'src/main.ts': r'''
import "reflect-metadata";
import { BullModule, getQueueToken } from "@nestjs/bullmq";
import { Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import type { Queue } from "bullmq";
import { Pool } from "pg";
import { connection } from "./connection.js";
import { OrdersService } from "./orders.service.js";
import { OutboxRelay } from "./outbox.relay.js";

@Module({
  imports: [BullModule.forRoot({ connection }), BullModule.registerQueue({ name: "mail" })],
  providers: [OrdersService, OutboxRelay, { provide: Pool, useFactory: () => new Pool({ connectionString: process.env.DATABASE_URL }) }],
})
class AppModule {}

const app = await NestFactory.createApplicationContext(AppModule, { logger: false });
const orders = app.get(OrdersService), relay = app.get(OutboxRelay), db = app.get(Pool), queue = app.get<Queue>(getQueueToken("mail"));
const waiting = async () => console.log("  open notes:", (await db.query("select count(*)::int as n from outbox where sent_at is null")).rows[0].n, "| jobs in the queue:", await queue.getWaitingCount());

await orders.place("Ravi", "Vada", 2);
await orders.place("Asha", "Vada", 9).catch(e => console.log("Asha:", e.message));
await orders.place("Meena", "Vada", 1);
await waiting();
await relay.run("relay 1", true);                                        // both jobs are in Redis, and the table does not know it
await waiting();
await relay.run("relay 1");
await waiting();

await db.query("update stock set portions = 100");
for (let i = 0; i < 20; i++) await orders.place(`guest ${i}`, "Vada", 1);
const [a, b] = await Promise.all([relay.run("relay 1"), relay.run("relay 2")]);
console.log("two relays at once carried", a + b, "notes, together");
await waiting();
await db.end(); await app.close();
'''}, 'One transaction for the order and the note', db=True, redis=True, show=['src/orders.service.ts', 'src/outbox.relay.ts', 'src/main.ts'])
CODES['outbox'].update(pre='tsc -p . && node seed.mjs && node dist/main.js', shown_cmd='$ npx tsc -p .\n$ psql "$DATABASE_URL" -f schema.sql      # the tables from above\n$ node dist/main.js')

CODES['official'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { Injectable, Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { OnOutboxMessage, Outbox, OutboxModule, OutboxStorage } from "@nestjs/outbox";
import { fromPg, PostgresOutboxStore } from "@nestjs/outbox/postgres";
import { Pool, type PoolClient } from "pg";

const pool = new Pool({ connectionString: process.env.DATABASE_URL });
let tries = 0;

@Injectable()
class ReceiptHandler {
  @OnOutboxMessage("order.placed", { consumer: "receipt-mail" })
  async send(order: { id: number; guest: string }) {
    if (++tries === 1) throw new Error("mail server is busy");
    console.log(`receipt for order ${order.id} sent to ${order.guest}, try ${tries}`);
  }
}
@Module({
  imports: [OutboxModule.forRoot({ relay: { pollInterval: 100 }, retry: { attempts: 5, backoff: { delay: 200 } } })],
  providers: [ReceiptHandler, {
    provide: PostgresOutboxStore, inject: [OutboxStorage],
    useFactory: (storage: OutboxStorage) => new PostgresOutboxStore({ executor: fromPg(pool), migrate: true }, storage),
  }],
})
class AppModule {}

const app = await NestFactory.createApplicationContext(AppModule, { logger: ["error"] }), outbox = app.get<Outbox<PoolClient>>(Outbox);
await pool.query("create table orders (id integer primary key, guest text not null)");

async function place(id: number, guest: string, fail = false) {
  const tx = await pool.connect();
  try {
    await tx.query("begin");
    await tx.query("insert into orders values ($1, $2)", [id, guest]);
    await outbox.add(tx, { topic: "order.placed", payload: { id, guest } });
    if (fail) throw new Error("not enough left");
    await tx.query("commit");
  } catch (e) { await tx.query("rollback"); console.log(`order ${id}:`, (e as Error).message); }
  finally { tx.release(); }
}
await place(1, "Ravi");
await place(2, "Asha", true);
await new Promise(done => setTimeout(done, 1500));
console.log("orders:", (await pool.query("select id from orders")).rows.map(r => r.id), "| notes left:", (await pool.query("select count(*)::int as n from nest_outbox.messages")).rows[0].n);
await app.close(); await pool.end();
'''}, 'The same idea with @nestjs/outbox', db=True)

CODES['cron'] = nest({'src/connection.ts': CONN, 'src/server.ts': r'''
import "reflect-metadata";
import { BullModule, InjectQueue, Processor, WorkerHost } from "@nestjs/bullmq";
import { Injectable, Module, OnApplicationBootstrap } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { Cron, ScheduleModule } from "@nestjs/schedule";
import type { Job, Queue } from "bullmq";
import { connection } from "./connection.js";

const name = process.argv[2]!;
const tell = (what: string, at: number) => process.send!({ name, what, second: Math.round(at / 1000) });

@Injectable()
class Reports implements OnApplicationBootstrap {
  constructor(@InjectQueue("report") private readonly queue: Queue) {}

  @Cron("* * * * * *", { name: "report", timeZone: "Asia/Kolkata" })     // every second, a real one says 0 6 * * *
  byClock() { tell("@Cron", Date.now()); }

  async onApplicationBootstrap() {                                       // every server says it, and Redis keeps one plan
    await this.queue.upsertJobScheduler("every-second", { every: 1000 }, { name: "report" });
  }
}
@Processor("report")
class ReportProcessor extends WorkerHost {
  async process(job: Job) { tell("job scheduler", Number(job.id!.split(":").at(-1))); }
}
@Module({
  imports: [ScheduleModule.forRoot(), BullModule.forRoot({ connection }), BullModule.registerQueue({ name: "report" })],
  providers: [Reports, ReportProcessor],
})
class AppModule {}
await NestFactory.createApplicationContext(AppModule, { logger: false });
process.send!({ name, what: "ready" });
''', 'run.mjs': r'''
import { fork } from "node:child_process";

const seen = { "@Cron": {}, "job scheduler": {} };
let ready = 0, from = Infinity;
const servers = ["server 1", "server 2"].map(name => fork("dist/server.js", [name]).on("message", m => {
  if (m.what === "ready") { if (++ready === 2) from = Math.floor(Date.now() / 1000) + 2; }
  else (seen[m.what][m.second] ??= []).push(m.name);
}));
while (Date.now() / 1000 < from + 3.5) await new Promise(done => setTimeout(done, 100));
servers.forEach(s => s.kill("SIGKILL"));
for (const [what, seconds] of Object.entries(seen)) {
  for (let s = from; s < from + 3; s++) console.log(what.padEnd(14), "second", s - from + 1, "ran", (seconds[s] ?? []).length, "times");
}
'''}, 'Two servers and one report', redis=True, show=['src/server.ts', 'run.mjs'])
CODES['cron'].update(pre='tsc -p . && node run.mjs', shown_cmd='$ npx tsc -p .\n$ node run.mjs')

# assignments
CODES['dead'] = nest({'src/connection.ts': CONN, 'src/main.ts': r'''
import { Queue, QueueEvents, Worker } from "bullmq";
import { connection } from "./connection.js";

const queue = new Queue("receipts", { connection }), events = new QueueEvents("receipts", { connection });
await events.waitUntilReady();
let printerWorks = false;
const sent: string[] = [];
const worker = new Worker("receipts", async job => {
  if (job.data.guest === "") throw new Error("a receipt needs a name");
  if (!printerWorks) throw new Error("out of paper");
  sent.push(job.data.guest);
}, { connection });

const jobs = await queue.addBulk(["Ravi", "", "Asha"].map(guest => ({ name: "print", data: { guest }, opts: { attempts: 2 } })));
await Promise.allSettled(jobs.map(job => job.waitUntilFinished(events)));
const table = async () => {
  const groups = Object.groupBy(await queue.getFailed(), job => job.failedReason);
  for (const [reason, list] of Object.entries(groups)) console.log(`  ${reason}: job ${list!.map(j => j.id).sort().join(", ")}`);
};
console.log("in the box for failed jobs"); await table();

printerWorks = true;                                                     // somebody has brought paper
for (const job of await queue.getFailed()) {
  if (job.failedReason !== "out of paper") continue;                     // the empty name will not get better
  await job.retry("failed", { resetAttemptsMade: true });
  await job.waitUntilFinished(events);
}
console.log("printed:", sent.sort().join(", "));
console.log("still in the box"); await table();
await worker.close(); await events.close(); await queue.close();
'''}, 'Look into the box, repair, and send again', redis=True, show=['src/main.ts'])
CODES['flow'] = nest({'src/connection.ts': CONN, 'src/main.ts': r'''
import "reflect-metadata";
import { BullModule, getFlowProducerToken, Processor, WorkerHost } from "@nestjs/bullmq";
import { Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import type { FlowProducer, Job } from "bullmq";
import { connection, sleep } from "./connection.js";

let finish!: () => void;
const finished = new Promise<void>(done => { finish = done; });
const TIMES: Record<string, number> = { Idli: 100, "Masala dosa": 400, Vada: 250 };

@Processor("cook", { concurrency: 3 })
class Cook extends WorkerHost {
  async process(job: Job<{ dish: string }>) {
    await sleep(TIMES[job.data.dish]!);
    console.log("cooked:", job.data.dish);
    return job.data.dish;
  }
}
@Processor("serve")
class Waiter extends WorkerHost {
  async process(job: Job<{ table: number }>) {
    const dishes = Object.values(await job.getChildrenValues<string>());
    console.log(`table ${job.data.table} gets everything at once:`, dishes.sort().join(", "));
    finish();
  }
}
@Module({
  imports: [BullModule.forRoot({ connection }), BullModule.registerQueue({ name: "cook" }, { name: "serve" }), BullModule.registerFlowProducer({ name: "tables" })],
  providers: [Cook, Waiter],
})
class AppModule {}
const app = await NestFactory.createApplicationContext(AppModule, { logger: false });
await app.get<FlowProducer>(getFlowProducerToken("tables")).add({
  name: "serve", queueName: "serve", data: { table: 4 },                 // waits until all children are done
  children: Object.keys(TIMES).map(dish => ({ name: "cook", queueName: "cook", data: { dish } })),
});
await finished;
await sleep(50);
await app.close();
'''}, 'One table, three cooks', redis=True, show=['src/main.ts'])
CODES['drain'] = nest({'src/connection.ts': CONN, 'src/worker.ts': r'''
import "reflect-metadata";
import { BullModule, Processor, WorkerHost } from "@nestjs/bullmq";
import { Injectable, Module, OnApplicationShutdown } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import type { Job } from "bullmq";
import { connection, sleep } from "./connection.js";

@Processor("slow")
class SlowProcessor extends WorkerHost {
  async process(job: Job) {
    console.log("starts job", job.id); process.send!("started");
    await sleep(800);
    console.log("finishes job", job.id);
  }
}
@Injectable()
class Last implements OnApplicationShutdown { onApplicationShutdown(signal: string) { console.log("closed after", signal); } }

@Module({ imports: [BullModule.forRoot({ connection }), BullModule.registerQueue({ name: "slow" })], providers: [SlowProcessor, Last] })
class WorkerModule {}
const app = await NestFactory.createApplicationContext(WorkerModule, { logger: false });
if (process.argv[2] === "hooks") app.enableShutdownHooks();
''', 'run.mjs': r'''
import { fork } from "node:child_process";
import { once } from "node:events";
import { Queue } from "bullmq";
import { connection } from "./dist/connection.js";

const queue = new Queue("slow", { connection });
for (const mode of ["no-hooks", "hooks"]) {
  console.log(`--- ${mode}`);
  await queue.addBulk([{ name: "a", data: {} }, { name: "b", data: {} }]);
  const worker = fork("dist/worker.js", [mode]);
  await once(worker, "message");
  worker.kill("SIGTERM");                                                // a deploy, in the middle of the first job
  await once(worker, "exit");
  const { completed, active, waiting } = await queue.getJobCounts("completed", "active", "waiting");
  console.log({ completed, active, waiting });
  await queue.obliterate({ force: true });
}
await queue.close();
'''}, 'A deploy in the middle of a job', redis=True, show=['src/worker.ts', 'run.mjs'])
CODES['drain'].update(pre='tsc -p . && node run.mjs', shown_cmd='$ npx tsc -p .\n$ node run.mjs')

CODES['missed'] = nest({'src/connection.ts': CONN, 'src/main.ts': r'''
import { type Job, Queue, Worker } from "bullmq";
import { connection, sleep } from "./connection.js";

const timeOf = (job: Job) => Number(job.id!.split(":").at(-1));             // the job number ends with the planned time
const PATTERN = "*/4 * * * * *";                                         // every 4 seconds, a real one says 0 6 * * *

async function planAlways(queue: Queue) {
  await queue.upsertJobScheduler("report", { pattern: PATTERN }, { name: "report" });
}
async function planIfNew(queue: Queue) {
  const old = await queue.getJobScheduler("report");
  if (old?.pattern !== PATTERN) await planAlways(queue);
}
for (const plan of [planAlways, planIfNew]) {
  const queue = new Queue(plan.name, { connection });
  await sleep(4000 - Date.now() % 4000 + 200);                           // begin right after a full 4 seconds
  await plan(queue);                                                     // version 1 starts, and then it is switched off
  const [next] = await queue.getDelayed();
  const planned = timeOf(next!);
  await sleep(planned + 1000 - Date.now());                              // the time of the report goes by, nobody is there
  await plan(queue);                                                     // version 2 starts and plans again
  let first = 0;
  const worker = new Worker(plan.name, async job => { first ||= timeOf(job); }, { connection });
  while (!first) await sleep(50);
  console.log(plan.name.padEnd(12), first === planned ? "the missed report is sent, a little late" : `the missed report is gone, the next one comes ${(first - planned) / 1000} seconds after it`);
  await worker.close(); await queue.obliterate({ force: true }); await queue.close();
}
'''}, 'A deploy at the minute of the report', redis=True, show=['src/main.ts'])

CODES['setup'] = show(r'''
npm install @nestjs/bullmq@12.1.0 bullmq@6.9.1 ioredis@6.2.0
npm install @nestjs/event-emitter@12.0.4 @nestjs/schedule@12.0.5 @nestjs/outbox@1.0.1

# Redis on macOS
brew install redis && brew services start redis
# Redis on Ubuntu, Debian, and on Windows inside WSL
sudo apt install redis-server && sudo service redis-server start
# Redis anywhere with Docker
docker run --name redis -p 6379:6379 -d redis:7

redis-cli ping                                       # answers PONG
export REDIS_URL="redis://localhost:6379/0"          # macOS and Linux
$env:REDIS_URL = "redis://localhost:6379/0"          # PowerShell on Windows
''', 'The packages, and a Redis', lang='bash', note='Commands to type on your own computer',
    result='Redis itself has no Windows version that its makers support for servers, so on Windows it runs inside WSL or Docker. The programs on this page ran against a real Redis on Linux.')

PARTS = [
    part('setup', '💻', 'What you need', '''
<p>You need a Redis and the PostgreSQL from the last chapters. <b>Redis</b> is a server that keeps data in memory and answers in a fraction of a millisecond. You met it in {{ch:js-express-ship}} and {{ch:nest-auth}}, where it counted requests. Here it holds a list of work. The package that does the difficult parts is <b>BullMQ</b>, and <code>@nestjs/bullmq</code> connects it to modules and constructors.</p>
[[setup]]
<p>If you want to see the idea of a queue without any framework first, with its mathematics and the big systems that are built on it, read the chapter on message queues in the subject System Design. It is not needed for this page.</p>
''', kw=['install BullMQ', '@nestjs/bullmq', 'Redis', 'WSL', 'Docker', 'REDIS_URL', 'Windows', 'macOS', 'Linux']),

    part('rail', '🧾', 'The rail over the stove', '''
<p>In a good restaurant the waiter does not walk to the stove and wait there until the food is ready. He writes a slip, clips it to a rail above the stove, and goes back to his guests. The cook takes the slips from the rail one after another. If twenty people order at the same moment, the rail gets long. The waiter is as quick as always. If the cook goes to the door for a minute, the slips are still hanging there when he comes back.</p>
<p>The rail is a <b>queue</b>. The waiter is called the <b>producer</b>, since he puts something in. The cook is the <b>worker</b> or consumer. A slip is a <b>job</b>, a small piece of data that says what has to be done. In our service the slow work is not cooking. It is the receipt by mail, the picture of the dish in three sizes, the report for the tax office. One difference is important, and half of this chapter is about it. A cook who has served a dish throws the slip away himself. In a computer, the cook can fall down exactly between the two.</p>
<h3>The guest who waits for a mail server</h3>
<p>Suppose the order is saved in 5 milliseconds, and sending the receipt takes a second and a half, because the mail server of somebody else is slow. The guest sees a spinning wheel for one and a half seconds, although his order was safe almost at once. On a bad day the mail server takes thirty seconds. Then the guest presses the button again. On a worse day it is down, the request fails, and the guest thinks that he has no food. A thing that he does not even look at has broken the thing that he wants.</p>
<p>You could start the mail and not wait for it, without <code>await</code>. The guest would be happy. But the mail is then only a promise in the memory of one process. If the process ends, it is gone, and nobody knows. If it fails, there is no second try. So we need a place outside of the process where the slip hangs until the work is really done. That place is Redis.</p>
[[first]]
<h3>Reading the numbers</h3>
<p>The first request sends the mail in front of the guest and takes about one and a half seconds. The second one writes a slip and answers at once. Its status is 202, which means accepted. The work is planned and not done yet. The answer has the number of the job, 1. Right after that, the third request asks for this job, and the state is <code>active</code>. A worker has it in his hands. After a short time it is <code>completed</code>, and the result <code>sent</code> stands beside it.</p>
<h3>Three pieces of code</h3>
<p><code>BullModule.registerQueue({ name: "mail" })</code> gives the rail a name. Everybody who uses this name with the same Redis uses the same rail, also from other processes. <code>@InjectQueue("mail")</code> brings it into the constructor, and <code>queue.add("receipt", { to })</code> clips a slip to it. The first word is the kind of the job, the second the data.</p>
<p><code>MailProcessor</code> is the cook. <code>@Processor("mail")</code> says which rail he watches, and <code>process</code> is called for each job. If the method returns, the job is done, and the value is stored. If it throws, the job has failed. There is no route to it, and nobody calls it. It has to stand in the <code>providers</code>, otherwise nobody cooks, and the rail gets longer without any message. This is the most frequent mistake at the beginning. The state then stays <code>waiting</code> for ever.</p>
<p>The data of the job is turned into JSON and travels through Redis. So put small, plain things into it. An id is best. If you put the whole order with its address into the job, the worker sends a letter to the old address when the guest has changed it in the meantime. With the id, it reads the newest state. A date becomes a text on the way, and a class loses its methods.</p>
<h3>A rush, worked out by hand</h3>
<p>One worker sends a mail in two seconds, so 30 in a minute. In the evening rush, 90 orders come in a minute, for three minutes. With two mails side by side, 60 are done in each minute, and 30 stay on the rail. After three minutes, 90 are waiting. Then it gets quiet, and after one and a half minutes the rail is empty. No guest has noticed anything. The last mail came a minute and a half late.</p>
<div class="viz" data-viz="ndqueue"></div>
<p>Set the number of mails side by side to one, and look at the last step. When more comes in than goes out, the rail grows as long as the rush lasts. This is the honest limit of a queue. It moves work to a later time. It does not make it less. If the rush lasts all day, you need more hands and not a longer rail.</p>
<h3>Inside Redis</h3>
<p>A job is a small record with a number, its data and its state. The numbers of the waiting jobs are in a list, the active ones in another. A worker takes a number from one list and puts it into the other in one step, with a script that runs inside Redis. No two workers can get the same job. When the list is empty, the worker does not ask again and again. It sends one command that waits inside Redis until something comes.</p>
<p>Because all of this lives in Redis, Redis must not lose it. Often Redis is used as a cache, and then it may throw things out when memory is short. For a queue this would be a disaster. The BullMQ guide for production asks for two settings, writing to the disk (<code>appendonly yes</code>) and <code>maxmemory-policy noeviction</code>. Use a separate Redis for caches.</p>
<h3>What it costs, and when to leave it out</h3>
<p>You now run a second kind of server, and you need to watch it. The answer to the guest becomes weaker, too. It says that you will do it, and not that it is done. A page that needs the result has to ask later. So do not put work into a queue if the guest cannot go on without it. Whether the card was accepted belongs into the request.</p>
<p>In 2017 Slack described its own queue, which handled over 1.4 billion jobs on its busiest days. During one outage, the database became slow, jobs took longer, and the rail in Redis grew until the memory was full. Then no new jobs could be added. And taking one out needed a little free memory as well, so the queue <a href="https://slack.engineering/scaling-slacks-job-queue/" target="_blank" rel="noopener">stayed stuck after the database was well again</a>. People had to free it by hand. The wrong belief that this story corrects is that a queue has no end. It has the size of its memory, and you want an alarm long before that.</p>
''', qa=True, qa_why='Stop the worker, place an order, and start the worker again. The mail has to come. This one test shows that the slip hangs outside of the process.',
        kw=['queue', 'producer', 'worker', 'job', '@Processor', 'WorkerHost', '@InjectQueue', 'BullModule', '202 Accepted', 'background job', 'noeviction', 'appendonly', 'Slack job queue', 'load levelling']),

    part('retry', '🔂', 'Trying again, and when to stop', '''
<p>You ring at a friend's door and nobody opens. You do not turn around and go home at once. You wait a moment and ring again. You also do not press the bell forty times in a minute. After a while you leave a note. And if you see that the house was torn down, you do not ring at all. This is a complete plan for failures, and most people follow it without thinking. A program has to be told.</p>
<p>In the kitchen the bell is the mail server. It says that it is busy, and ten seconds later it works. Such a failure is called <b>temporary</b>. The torn down house is an address without a dot in it. It will be wrong in an hour as well. That is a <b>permanent</b> failure. The comparison stops at the friend. He notices that you were there. A mail server that is overloaded gets worse when everybody rings again at the same moment.</p>
<h3>Three guests and three endings</h3>
<p>The queue gets default options now. <code>attempts: 4</code> allows four tries in all. <code>backoff</code> says how long to wait between them. With <code>exponential</code> and 500 milliseconds, the pauses are about 0.5, 1 and 2 seconds. Asha's mail server is busy twice. Ravi has given an address that cannot work. And one old mailbox is full and stays full.</p>
[[retry]]
<h3>Follow the clock</h3>
<p>All three fail at the start. For Ravi, the line says <i>given up after attempt 1</i>. The processor threw an <code>UnrecoverableError</code>, and this tells BullMQ that no further try makes sense. The other two come again after half a second. Asha fails once more. A second later her third attempt works, and the mail is sent. The old mailbox fails at 0, at about 0.5, at 1.5 and at 3.5 seconds, and then its four attempts are used up.</p>
<p>The last line counts. One job is completed, and two are failed. The failed ones are not gone. They hang on a second rail and wait for a person, with their data and the text of the error. This place is often called a <b>dead letter queue</b>. An assignment at the end shows how to look into it and send the jobs again.</p>
<h3>Why the pauses grow</h3>
<p>Calculate how far four attempts reach. With a fixed pause of 2 seconds, the last one comes at second 6. With a pause that doubles, 2, 4 and 8, it comes at second 14. With eight attempts it is second 14 for the fixed pause and second 254 for the one that doubles. The number of requests is the same. The time that you can survive is eighteen times as long.</p>
<div class="viz" data-viz="ndretry"></div>
<p>Set the outage to 40 seconds. Four attempts with a fixed pause of two seconds give up after six. Now choose the pause that doubles and find the smallest number of attempts that is enough. It is six, with the last one at second 62. This is how to choose the numbers. Think of the longest failure that you want to survive without a person. For mail this may be an hour, so ten attempts and a first pause of ten seconds would be fine. They reach to 10 times 511, which is about 85 minutes.</p>
<h3>A little disorder</h3>
<p>When the mail server fails at eight in the evening, five hundred jobs fail within the same second. With equal rules they all come back in the same second, fail together, and come back together again. The server sees waves. The option <code>jitter</code> in <code>backoff</code> makes each pause a bit shorter by chance, so the jobs spread out. A value of 0.5 lets a pause be anything from half to full length. If you call one outside service with many jobs, switch it on.</p>
<h3>Which errors deserve a second try</h3>
<p>You have to decide this, and the decision is worth ten minutes. A timeout, a broken connection, a 429 and a 503 deserve one. A 400 or a 404 from the other side does not, and neither does data that your own schema refuses. If you do not know the error, let it try again. An attempt too much costs a second, and an attempt too few costs a mail.</p>
<p>A mistake in your own code also looks like a failure. Then every job fails, four times each, and the log is full. This is loud, and that is good. After the repair you can send the failed jobs again. That is why <code>removeOnFail</code> is off here, while finished jobs are kept only up to the last thousand. Without a limit, finished jobs stay in Redis for ever, and one day the memory is full.</p>
<h3>Under the surface</h3>
<p>A job that waits for its next attempt is not in the memory of a worker. It lies in a third list in Redis, sorted by the time at which it is due. If all workers stop and start again, the plan is still there. <code>attemptsMade</code> counts in Redis as well, so a job can fail in one process and succeed in another.</p>
<p>The timer is not exact. The output shows 0.6 where you would expect 0.5. A job is due at a certain moment, and after that it has to wait until a worker is free. The time says not before this, and never exactly at this.</p>
<h3>The price, and a wrong belief</h3>
<p>Retries multiply. If a job calls a library that itself tries three times, and the job has four attempts, the poor server gets twelve requests. Let one place decide about trying again, and switch the others off. Also set a time limit for each attempt, because a request that hangs for ever never fails, and so it never gets a second chance.</p>
<p>The wrong belief is that retries are a free gift. A second try is only allowed if it does no harm when the first one had worked after all. Your mail program hears nothing for ten seconds and gives up. But the mail server had already sent the mail, and only the answer was lost. With the second try, the guest gets two. For a mail this is a small shame. For a payment it is not. The next part is about exactly this.</p>
''', qa=True, qa_why='Let the outside service fail for a while, come back, and fail for good. Check all three endings, and check that somebody is told about the third.',
        kw=['retry', 'attempts', 'exponential backoff', 'jitter', 'UnrecoverableError', 'failed jobs', 'dead letter queue', 'temporary failure', 'permanent failure', 'removeOnComplete', 'removeOnFail', 'attemptsMade', '@OnWorkerEvent']),

    part('twice', '2️⃣', 'Every job may happen twice', '''
<p>A nurse gives a patient a pill at night. Then she goes to the desk to write it down. On the way there is an alarm in another room, and she runs. At midnight her colleague comes, looks at the sheet, and finds no entry for this pill. She has two choices. She can give it, and maybe the patient gets it twice. Or she can leave it out, and maybe he gets none. She cannot find out what happened by thinking harder. The information is missing.</p>
<p>A queue has the same problem, and it cannot be programmed away. The work and the note that it was done are two steps, and a power cut fits between any two steps. So a queue has to choose. It can forget the job when it gives it out. Then work is lost sometimes. That is called <b>at most once</b>. Or it keeps the job until somebody reports the end, and gives it out again if no report comes. That is <b>at least once</b>. BullMQ, like nearly all of them, does the second. A job is never lost, and it may happen twice. A nurse would solve it with a sheet that hangs on the bed. We will do something very similar.</p>
<h3>Points for Ravi</h3>
<p>For each order Ravi gets 10 points. The next program starts a real worker as its own process. It adds the points in PostgreSQL, and right after the commit the process kills itself, before BullMQ hears that the job is done. Then a second worker starts. This is done twice, once without care and once with it.</p>
[[kill]]
<h3>What the output says</h3>
<p>In the careless run, worker 1 starts job 1, stores the points, and dies. After about a second, worker 2 starts <i>the same</i> job 1. It does its work perfectly. Ravi has 20 points for one order. Look for the mistake in the output, and you will not find a line that is wrong. No error was reported, and none will ever be.</p>
<p>In the careful run, worker 1 does one thing more. In the same transaction as the points, it writes the number of the job into the table <code>done_jobs</code>. Worker 2 tries to write the same number, and the primary key refuses it. <code>on conflict do nothing</code> turns this into a count of zero rows, and the program knows that somebody was here before. It touches nothing and reports that the job is done. Ravi has 10 points.</p>
<div class="viz" data-viz="ndkill"></div>
<p>Let the worker die before the commit, too. In this case the note and the points vanish together, and the second worker does both. This is why they belong into one transaction. If the note were written first, in its own transaction, a crash in between would leave a note without points. If it came last, you would have the careless version again.</p>
<h3>The word for it</h3>
<p>Work that can be repeated without changing the result is called <b>idempotent</b>. Some work is like this from the start. Setting the price to 120 can be done five times. Deleting row 7 as well. Adding 10 cannot. So the first question for each job is whether you can write it as setting instead of adding. A report that is written to the file <code>2026-12-24.pdf</code> replaces itself. One that is written to <code>report-(3).pdf</code> does not.</p>
<p>If this is not possible, use a note with a number. In our example the number is the id of the job. In a real service I would take something from the business, such as <code>points-for-order-17</code>. The ids of BullMQ start again at 1 when somebody empties Redis, and then the note of an old job would block a new one.</p>
<p>What about the mail, which is not in our database. You cannot put a mail server into your transaction. Many services for mail and payments accept a number for each request, often in a header called <code>Idempotency-Key</code>. Send the same number again, and they give you the old answer and do nothing. For payments, choose only a provider that has this. For a mail without it, you have to live with a rare double.</p>
<h3>How BullMQ notices a death</h3>
<p>When a worker takes a job, it also puts a <b>lock</b> on it, with an end in 30 seconds. While it works, it renews the lock every 15 seconds. If the process dies, nobody renews. Another worker looks from time to time for active jobs without a lock. Such a job is called <b>stalled</b>, and it goes back to the waiting ones. In our program both times are set to one second, so that you do not have to wait.</p>
<p>From this follows a trap that has nothing to do with power cuts. The renewal is done by a timer in the same process. If your job calculates for a minute without a break, the timer cannot run. The lock ends while the job is still alive. A second worker begins the same job, and now two do it at the same time. By default, a job may stall once, and at the second time it is counted as failed. If you see the message <i>job stalled more than allowable limit</i>, look for code that never lets go of the processor.</p>
<h3>By hand</h3>
<p>How often will this happen. Suppose you have 50,000 jobs a day, and each keeps its worker for 200 milliseconds. You deploy three times a day, and 5 jobs are running at that moment. Without a clean stop, up to 15 jobs a day are cut off, and each of them runs twice. In a month that is 450, and a few of them were past the commit. That is not rare. With a clean stop, as in the third assignment, only real crashes remain.</p>
<h3>What it costs, and a wrong belief</h3>
<p>The table of notes gets a row per job. Delete rows that are older than your oldest possible retry, for example after 30 days. The insert costs less than a millisecond, since it travels with the transaction that you have anyway.</p>
<p>You will read about systems that promise <b>exactly once</b>. Read the small letters. Inside of one system, with one kind of storage, this can be kept, and our note does it for PostgreSQL. As soon as the effect is outside, such as a mail, a phone call or a pill, there is always a moment between doing and writing down. Plan for at least once, and make the second time harmless.</p>
''', qa=True, qa_why='Run each job twice in a test, with the same number, and compare the database after the first and after the second time. Nothing may have changed.',
        kw=['at least once', 'at most once', 'exactly once', 'idempotent', 'idempotency key', 'stalled job', 'lockDuration', 'stalledInterval', 'maxStalledCount', 'SIGKILL', 'deduplication', 'on conflict do nothing', 'inbox table']),

    part('hands', '👐', 'How many hands help', '''
<p>A man bakes bread in a large oven. While the bread is inside, he has nothing to do. So he can look after five ovens at the same time and gets five times as much bread. His brother grinds flour by hand. If you give him five bowls, he grinds a little in each, runs from one to the other, and at the end of the day there is not one gram more. The two jobs look alike from the outside. Both take an hour. The difference is where the time goes.</p>
<p>Waiting for an oven is what a program does when it asks a mail server, a database or a disk. Grinding is calculating, such as making a picture smaller or adding up a million rows. You know from the chapters on Node.js that JavaScript runs on one thread. While one job waits, others can go on. While one job calculates, nobody else can move. In the kitchen a second person would help the brother, and it is the same here. The second person is another process.</p>
<h3>The option concurrency</h3>
<p>By default a worker takes one job after the other. With <code>concurrency: 5</code> in <code>@Processor</code>, it takes up to five at once. The next program has twenty jobs of a tenth of a second and measures how long all of them take.</p>
[[speed]]
<h3>Two kinds of work, two results</h3>
<p>Twenty jobs that wait need about two seconds one after another, which is 20 times 0.1. Five at a time bring it to about 0.4, and twenty at a time to about 0.1. This is as good as it can get, and it costs one word. Then come the jobs that calculate. One at a time they need two seconds. Five at a time, they need two seconds as well. Five bowls and one pair of arms.</p>
<p>It is even worse than no gain. While one of them calculates, the lock of the other four cannot be renewed, as you saw in the last part. So for heavy calculation set the concurrency to 1, and start more processes, as many as there are processor cores. BullMQ can also run the function of a job in a process or thread of its own, if you give it the name of a file instead of a function. Then the main thread stays free for the locks.</p>
<h3>How to find the number</h3>
<p>There is a simple law behind it, called Little's law. The number of jobs that are being worked on is the number that come in per second times the seconds that each one takes. If 12 mails come per second and each takes 2 seconds, then 24 are on their way at any time. You need at least 24 places, for example three processes with a concurrency of 8 each. With 20 places, the rail would grow by 2 mails every second. Take a third more than the calculation says, so that a rush can be worked off.</p>
<p>The number has a limit on the other side as well. If each job takes a connection to PostgreSQL and the pool has ten, then a concurrency of 50 lets 40 jobs stand in front of the pool. They hold a lock in Redis and do nothing. Concurrency, pool and the limits of the other service belong together. Write them down side by side.</p>
<h3>When you must be slower</h3>
<p>Often the problem is the other way round. The mail service allows five mails per second, and for the sixth it answers 429. The last line of the output shows the option <code>limiter: { max: 5, duration: 1000 }</code>. Twenty jobs need four portions of five. The first portion starts at once, and the others at second 1, 2 and 3. So the total is a little over three seconds, although twenty hands were ready. The limit is counted in Redis, and it holds for all workers of this queue together. Compare this with the limit for logins in {{ch:nest-auth}}, which was wrong as long as each server counted alone.</p>
<h3>Not all slips are equal</h3>
<p>One rail for everything has a weakness. On the first of the month, 10,000 reports are clipped to it, and behind them hangs the mail for a forgotten password. The user waits an hour. BullMQ knows a <code>priority</code> for jobs, and it helps a little. I prefer separate queues, one for quick things that somebody waits for and one for large things. Each has workers of its own, so the reports can never use up the hands for the mails. It is like the lane for people with three things in the supermarket.</p>
<p>Be careful with the wish that jobs are done in their order. With a concurrency of 5, job 2 can be finished before job 1. With retries, job 1 may come much later. If the message that an order was cancelled overtakes the message that it was placed, strange things happen. Write each job so that it reads the current state from the database and does what is right now. Then the order does not matter.</p>
<h3>Where the workers live</h3>
<p>In the first program, server and worker shared a process. For a small app this is fine. But a job that calculates also blocks the web requests in the same process. The next step is a second entry point, <code>worker.ts</code>, which starts <code>NestFactory.createApplicationContext(WorkerModule)</code>. It is a Nest app without HTTP. It shares the services and repositories with the web app, and only the processors stand in its module. The program in the last part was built like this. You can then start two web servers and six workers, and restart them on their own.</p>
<h3>What to watch</h3>
<p>The price of a queue is that failures become quiet. An error in a request is seen by a guest within a second. An error in a job is seen by nobody. So watch two numbers. The first is the age of the oldest waiting job. The second is how many jobs have failed. The number of waiting jobs says less than people think. Ten thousand that are done in a minute are fine, and three that have been waiting since yesterday are not.</p>
<p>The wrong belief is that a higher concurrency always makes things faster. It moves the crowd from your rail to somebody else's door. If the database is the slow part, fifty jobs at once make it slower for all, also for the guests who are looking at the menu.</p>
''', qa=True, qa_why='Measure with real jobs before you choose a number. Double it, measure again, and stop when the total time does not fall any more.',
        kw=['concurrency', 'limiter', 'rate limit', 'priority', 'Little law', 'CPU bound', 'IO bound', 'separate worker process', 'createApplicationContext', 'job order', 'sandboxed processor', 'queue monitoring', 'oldest job age']),

    part('events', '📣', 'A bell for everybody in the house', '''
<p>In a school a bell rings at eight. The person who presses the button does not know who hears it. The teacher begins, the cook puts the milk on, the caretaker locks the gate. If a new teacher comes next year, the button stays as it is. The bell has a weakness as well. It rings once, into the air. Who was out in the yard with music in his ears has not heard it, and the bell does not know.</p>
<p>When an order is placed in our restaurant, the kitchen needs a slip, the guest gets points, and a mail goes out. You could write three calls into <code>OrdersService</code>. Next month the statistics need a fourth. The service grows, it knows everybody, and its constructor needs nine parts. An <b>event</b> turns this around. The service says what has happened, <code>order.placed</code>, in the past tense. Who is interested listens. With <code>@nestjs/event-emitter</code> the bell is an object in memory, and the listeners are methods with <code>@OnEvent</code>. In contrast to a queue there is no Redis, no list and no second process.</p>
[[events]]
<h3>Four things to see in the output</h3>
<p>First, look at the order of the lines after <code>emit</code>. The slip for the kitchen comes before <i>order 1 answered</i>. A listener without <code>async</code> runs at once, inside of the call. The bell does not make anything faster. If this listener calculates for a second, the guest waits for a second.</p>
<p>Second, the mail comes after the answer. The listener is asynchronous, and <code>emit</code> does not wait for its promise. With <code>emitAsync</code> it is different. There, <i>order 2 answered</i> stands last, because the service has waited for all listeners.</p>
<p>Third, the listener for the points is broken in all three cases. Nest catches the error and writes it to the log. The order goes on, and the caller does not learn about it. That is mostly what you want, since a problem with points must not stop an order. It also means that a missing <code>try</code> in a listener does not make anything red. If nobody reads the log, Ravi never gets points, and nobody knows. You can change this for a single listener with the option <code>{ suppressErrors: false }</code>.</p>
<p>And fourth, look at the last block. Order 3 is answered, and then the process ends. <i>mail: thank you, Ravi</i> is missing. The listener had begun and was waiting. The memory went away with the process. This is the pupil with music in his ears. No one will ever send this mail, because no one knows that it is missing.</p>
<h3>Which of the two do you need</h3>
<p>So event and queue answer different questions. An event separates parts of the code from each other, inside of one process. A queue separates in time and brings safety against a crash. You often want both. The listener of an event then does only one thing, it puts a job into a queue. The order service does not know about mails, and the mail survives a restart.</p>
<p>Take a simple event when it does not matter if it is lost. Clearing a cache, counting a number for a screen, writing something into the log are good examples. As soon as a person would complain, it has to be a job. And if the order and the job must never come apart, not even this is enough. That is the subject of the next part.</p>
<h3>Reading a program without calls</h3>
<p>Events have a price that you pay when you read code. With a call, you press a key in your editor and see where it goes. With an event, you see that a bell is rung. To find out what happens, you have to search for the name in the whole project. With three listeners this is fine. With thirty events that ring other events, nobody can say any more what an order causes. I have two rules. A listener rings no further bells. And each event has its own class, like <code>OrderPlaced</code> here, with its name as a constant. Then a typing mistake in the name does not compile, and the search finds all places.</p>
<p>By default the names can also contain patterns if you switch on <code>wildcard</code>, so that <code>order.*</code> hears everything about orders. For a log this is practical. For business rules it makes the search even harder.</p>
<h3>Under the surface</h3>
<p>There is no magic here. The object is a map from a name to a list of functions, as in the exercise at the end. At the start, Nest looks through all providers for methods with the label <code>@OnEvent</code> and enters them. This has an effect that surprises people. An event that is rung in the constructor of a service, before the app has started completely, meets an empty list. Use <code>onApplicationBootstrap</code> for the first event.</p>
<p>And since it is only a map in memory, it ends at the wall of the process. If two servers run, an event in server 1 is not heard in server 2. People who clear a cache with an event learn this on the day when they start the second server. For news to all servers, Redis has a function called publish and subscribe. You will use it in the next chapter for the screens in the kitchen.</p>
<h3>By hand: what is lost in a day</h3>
<p>A mail takes 200 milliseconds after the answer. The service gets 10 orders per second at noon. At any moment, 10 times 0.2, so 2 mails, are on their way in memory. Each hard restart loses about two. With three restarts a day this is six guests without a mail, and in a year more than 2,000. The number looks small as long as you are not one of them.</p>
<p>The wrong belief is that events make a program asynchronous and therefore quick and robust. They make it loosely coupled, and this is already a lot. Quick and robust are two other things, and each has its own tool.</p>
''', qa=True, qa_why='Let one listener fail and check that the order still works and that the failure is visible somewhere. A listener that fails in silence is worse than none.',
        kw=['@nestjs/event-emitter', 'EventEmitter2', '@OnEvent', 'emit', 'emitAsync', 'suppressErrors', 'domain event', 'loose coupling', 'wildcard events', 'publish subscribe', 'lost event']),

    part('outbox', '📤', 'The outbox: one promise for two places', '''
<p>An old office had a tray on each desk with the word <i>out</i> on it. When a clerk made a decision, he wrote it into the book, and in the same minute he wrote the letter and laid it into the tray. He did not go to the post office himself. Twice a day a messenger came, took everything from the trays and carried it away. If the messenger was ill, the letters lay there until tomorrow. No decision was without its letter, since both were written with the same pen, on the same desk.</p>
<p>We need this tray. In {{ch:nest-data}} you saw that a mail cannot be rolled back, and the solution was promised for this chapter. The order goes into PostgreSQL. The job goes into Redis. These are two systems, and there is no <code>commit</code> that covers both. Whatever comes first, the power can go off before the second. The messenger of the old office had one weakness that ours will share. Once in a while he dropped his list and brought the same letter twice.</p>
<h3>Both orders are wrong</h3>
<p>Let us not believe this but try it. The program places orders in both ways, each in a process of its own, and one of these processes is killed at the worst moment.</p>
[[gap]]
<p>In the first line everything goes well, and there is a mail for order 1. In the second line the process dies between the commit and the queue. Order 2 is in the table, and there is no mail. Nothing in the database says that something is missing, so no repair is possible. In the third line the job goes first, from inside of the transaction. Then the stock refuses nine portions, and the order is rolled back. The mail for order 3 stays in the queue. Someone gets a thank you for food that he will never see.</p>
<p>These two mistakes have different faces. The first is quiet, and the second is embarrassing. You cannot choose an order of steps that avoids both.</p>
<h3>The note on the same desk</h3>
<p>What we do have is one transaction in PostgreSQL. So the message has to go into PostgreSQL as well. We make a table <code>outbox</code>, and the message is a row in it. It is written with the order, in the same transaction. Either both are there or neither. This is the letter in the tray. Afterwards a messenger, the <b>relay</b>, reads open notes, puts them into the queue, and marks them as sent.</p>
<div class="viz" data-viz="ndoutbox"></div>
[[outbox]]
<h3>Walk through the output</h3>
<p>Ravi orders two, Asha wants nine and is refused, and Meena orders one. There are two open notes, not three. The note for Asha was rolled back together with her order. Nothing is in the queue yet.</p>
<p>Now relay 1 runs, and we let the power fail at its worst moment. Both jobs are in Redis already. The mark in the table is not. After the restart there are two open notes and two jobs. So relay 1 carries both notes again. And the queue still has two jobs and not four. The reason is the option <code>{ jobId: note.id }</code>. BullMQ ignores a job with a number that it already has. This is the third time in this chapter that a number saves us.</p>
<p>This trick has a limit that you need to know. BullMQ only knows the number while it still has the job. When the finished job has been deleted, for example with <code>removeOnComplete</code>, the same number counts as new. So keep finished jobs for longer than the relay could be late, or put the check into the worker as well, as with the points. I do both.</p>
<h3>Two messengers at once</h3>
<p>If the service runs on two servers, there are two relays. In the second half of the output both run at the same time over twenty notes. Each one takes ten, and none is taken twice. The words that do this are <code>for update skip locked</code>. The first relay locks the ten rows that it reads. The second one does not wait for these rows. It skips them and takes the next ten. Without <code>skip locked</code>, the second would stand still until the first is finished. Without <code>for update</code>, both would carry the same notes.</p>
<p>One thing is lost with two relays, and that is the order. Notes 14 to 23 may arrive before notes 4 to 13. For mails nobody cares. If you need the order, let only one relay run, or let one at a time work on all notes of the same guest.</p>
<h3>Who wakes the messenger</h3>
<p>The relay in our program is called by hand. In a real service it runs in a loop, for example every second with <code>@Interval(1000)</code> from the next part, and once right after each commit, so that the mail usually leaves at once. The query is cheap, because the index contains only open notes. Old notes are deleted after a few days.</p>
<p>Calculate the delay. With a loop of one second, a note waits half a second on average. If 100 notes come per second and the relay takes 10 at a time, it needs ten rounds per second. So let it go on without a pause as long as it finds a full portion.</p>
<h3>Build it or take it</h3>
<p>Since autumn 2026 there is an official package, <code>@nestjs/outbox</code>. After writing the table yourself you will recognise all of it.</p>
[[official]]
<p><code>outbox.add(tx, message)</code> wants the transaction as its first argument, so the pool cannot be used by mistake. The store makes its own tables in the schema <code>nest_outbox</code>. The method with <code>@OnOutboxMessage</code> gets the message, and the name of the <code>consumer</code> stands for a table of notes about what this consumer has done already. The mail server fails at the first try, and at the second the receipt goes out. Order 2 was rolled back, and nobody received anything. The package needs no Redis for this, since the relay calls the method itself. According to its <a href="https://docs.nestjs.com/reliability/outbox" target="_blank" rel="noopener">documentation</a>, a message that never succeeds moves to a table for dead letters.</p>
<p>For a new service I would take the package, and I would keep BullMQ for work that is heavy or has to be spread over many workers. You could write your own if you already have a different database library, or if you want to carry the notes to a system that the package does not know. It is about 40 lines, as you have seen.</p>
<h3>What it costs</h3>
<p>Each message is written twice and read once, and the table needs somebody who tidies up. The message comes a little later. And the worker must be ready for a message that comes twice, but this was true before. If your message can be lost without harm, leave the outbox out. A mail with news does not need it. An order for the kitchen does.</p>
<p>A wrong belief says that a <code>try</code> around <code>queue.add</code> is enough. If Redis is down, you catch the error and write it down somewhere. But a process that has lost its power catches nothing. The gap is not an error in the code. It is the moment between two lines.</p>
''', qa=True, qa_why='Kill the process between the commit and the queue in a test, start it again, and count. There has to be exactly one message for each order, and none for a refused one.',
        kw=['transactional outbox', 'dual write', 'relay', 'for update skip locked', 'jobId', 'deduplication', '@nestjs/outbox', '@OnOutboxMessage', 'inbox', 'message lost', 'commit then publish', 'polling publisher']),

    part('cron', '🕕', 'Every morning at six', '''
<p>A father says that somebody must wake the baby's grandmother at six, because she has to take a pill. Three grown children live in the house. All are good people, and all three set an alarm. At six the grandmother is woken three times. The next evening they talk about it, and each one relies on the others. Nobody sets an alarm. What this family needs is one alarm clock in the hall, and a rule that whoever hears it first goes.</p>
<p>Our restaurant wants a report every morning, with the sales of the day before. Work that starts by the clock and not by a request is called a <b>scheduled job</b>. The old tool on Unix for it is named <b>cron</b>, and its way of writing times has survived. Five fields stand for minute, hour, day of the month, month and day of the week. <code>0 6 * * *</code> means minute 0, hour 6, on every day. <code>*/15 9-17 * * 1-5</code> means every 15 minutes from nine to a quarter to six, Monday to Friday. The library in Nest accepts a sixth field in front, for seconds.</p>
<h3>The simple way, and two servers</h3>
<p><code>@nestjs/schedule</code> gives you <code>@Cron</code> for a method. When the time comes, Nest calls it. It is one line and works at once. The clock lives in the memory of the process. If there are two servers, there are two clocks. BullMQ has another way. A <b>job scheduler</b> is an entry in Redis that makes jobs by a plan. The program starts two real servers. Both use both ways, with one second instead of one day.</p>
[[cron]]
<p>With <code>@Cron</code>, each second had two runs. With the scheduler it had one, although both servers told Redis about the plan at their start. The word <code>upsert</code> explains it. It means insert or update. The name <code>every-second</code> exists once, no matter how many servers write it. When the time comes, one job is made, and like every other job it is given to one worker.</p>
<p>If you see double mails in the morning and only since last week, ask what changed last week. Very often the answer is that a second server was started. The code did not change at all.</p>
<h3>The deploy at one minute to six</h3>
<p>The other mistake is quieter. A clock in memory is gone when the process is gone. If the new version is started at 5:59 and is ready at 6:01, no clock was running at 6:00. The new process sets its clock for the next 6:00, and that is tomorrow. No error, no log, no report. In Redis the plan should survive this. I believed that this was so for every scheduler, until I tried it.</p>
[[missed]]
<p>The program plans a job, lets the time go by while no worker is running, then starts again and plans a second time, as an app does in <code>onApplicationBootstrap</code>. With <code>planAlways</code> the missed report is gone. The job was waiting in Redis and was due. Then the new start wrote the plan again, BullMQ calculated the next time from now on, and threw the old job away. With <code>planIfNew</code> the app looks first. The plan is there and has the same times, so it leaves it alone. The job that was due is found by the worker, and the report goes out a little late.</p>
<div class="viz" data-viz="ndcron"></div>
<p>Compare the three ways in the animation, with and without the deploy. In the way in the middle, the plan was in a safe place, and we destroyed it ourselves with good intentions. So write a plan only when it changes. Or do it in the deploy, as a step like a migration, and not at each start.</p>
<h3>Times are harder than they look</h3>
<p>Whose six o'clock. A server mostly runs on world time, and six in Bengaluru is half past midnight there. Give the zone, with <code>timeZone: "Asia/Kolkata"</code> for <code>@Cron</code> or <code>tz</code> for BullMQ. India has no summer time. In Berlin, on one night in spring there is no half past two at all, and in autumn there are two. Never plan something important between two and three in the morning in such a country.</p>
<p>Do not let a job calculate its period from the clock. The report that says <i>yesterday</i> and runs three hours late may be right by luck. If it runs after midnight, it takes the wrong day. Put the day into the job. Better still, let the job ask which days have no report yet, and make all of them. Then a missed morning repairs itself at the next run, and a second run on the same day does nothing. This is the same idea as setting instead of adding.</p>
<h3>By hand: when the work is longer than the pause</h3>
<p>A task runs every minute and usually needs 20 seconds. As the table grows, it needs 70. With <code>@Cron</code>, the second run starts while the first is working. After an hour there have been 60 starts, and each run is slowed by the others. The option <code>waitForCompletion: true</code> skips a start while one is running, in this one process. With the scheduler of BullMQ, the next job is made when the last one begins, and with a concurrency of 1 the runs come one after the other. In both cases the task now runs every 70 or 120 seconds and not every 60. That is honest. You see it in the numbers and can repair it.</p>
<h3>Which way for what</h3>
<p>I use <code>@Cron</code> and <code>@Interval</code> for housekeeping that each server has to do for itself, such as writing its own numbers into the log or clearing its own memory. There, a run per server is right. It is also fine for work that does no harm when done twice, such as the relay of the outbox with its <code>skip locked</code>. Everything that a person notices gets a scheduler, or the clock of the platform, for example a CronJob in Kubernetes.</p>
<p>Whatever you choose, watch for the thing that does <i>not</i> happen. An error is written down. A report that nobody has started leaves no trace. Let the job write the time of its last success into a table, and let an alarm ring when this time is older than a day and an hour. A wrong belief says that a planned job runs because it is in the code. It runs because somebody checks that it has run.</p>
''', qa=True, qa_why='Start two copies of the app before you trust a planned job. Then stop both over the planned minute, start them again, and see what happened to the run in between.',
        kw=['cron', '@Cron', '@Interval', '@nestjs/schedule', 'upsertJobScheduler', 'job scheduler', 'repeatable job', 'time zone', 'missed run', 'waitForCompletion', 'two servers', 'daylight saving time', 'heartbeat', 'planned job']),

    part('lab', '🧰', 'Hands on lab and assignments', '''
<p>Your notes service learns to work behind the counter. Plan three to four hours. Kill things on purpose, that is where you learn most.</p>
<div class="lab"><p><b>Lab: the notes that write a letter.</b></p>
<ol><li>When a note is shared, send a mail. Do it inside of the request first, with a pause of two seconds, and measure.</li>
<li>Move it into a queue. Stop the worker, share three notes, start the worker, and see all three mails go out.</li>
<li>Let the mail fail for ten seconds. Choose attempts and pauses so that it goes out in the end.</li>
<li>Throw an <code>UnrecoverableError</code> for an address without an @ and find the job among the failed ones.</li>
<li>Kill the worker with <code>kill -9</code> in the middle of a job. Watch the job come back after 30 seconds, and make the second run harmless.</li>
<li>Add an outbox table with a migration and write the note there in the same transaction. Kill the process right after the commit.</li>
<li>Plan a summary for every morning. Start the app twice and count the mails.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was compiled and run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>The printer had no paper for an hour, and all receipts failed for good. Show what lies in the box for failed jobs, sorted by reason, and send again only what can work now.
<details class="sol"><summary>Solution</summary>[[dead]]<p><code>getFailed()</code> returns the jobs with their data and <code>failedReason</code>. Grouped by the reason, the list is short and says what happened, two without paper and one without a name. After the repair, only the first group is sent again with <code>retry</code>. The option <code>resetAttemptsMade</code> gives the job its full number of attempts back. The receipt without a name stays in the box, because trying again cannot give it a name. Somebody has to look at the order. The tempting solution is to send everything again. Then the one that cannot work fails again, and after a few rounds nobody reads the box any more.</p></details></div>
<div><b class="lv">Medium</b>Table 4 has ordered three dishes, and three cooks work at the same time. The waiter goes only when everything is ready.
<details class="sol"><summary>Solution</summary>[[flow]]<p>BullMQ calls this a <b>flow</b>. A parent job waits until all its children are done. The three dishes were finished in the order of their cooking times, 100, 250 and 400 milliseconds, and the waiter went once. <code>getChildrenValues()</code> brings the results of the children. You could also count in the program. Then you need a counter that three workers change at the same time, and a rule for the case that a cook dies. Here Redis does both. If a child fails for good, the parent waits for ever by default. The option <code>failParentOnFailure</code> on the child changes this, and you should decide it for each flow.</p></details></div>
<div><b class="lv">Hard</b>A deploy sends SIGTERM to the worker while it is in the middle of a job. Show what happens with and without a clean stop.
<details class="sol"><summary>Solution</summary>[[drain]]<p>Without the hooks, the process dies at once. Job 1 is still marked as active, although nobody works on it. After 30 seconds it counts as stalled and starts again from the beginning. With <code>enableShutdownHooks()</code>, Nest closes the worker before it leaves. The worker takes no new job, finishes job 1, and then the process ends. Job 2 stays in the queue for the next version. A single line decides between the two. The platform must give the process enough time, though. Kubernetes waits for 30 seconds by default and then kills. If your jobs take longer than this, make them smaller or raise the number.</p></details></div>
</div>
''', qa=True, qa_why='The three things to kill in a test are the worker, Redis and the process between commit and message. Each of them shows a different weakness.',
        kw=['lab', 'failed jobs', 'job.retry', 'FlowProducer', 'flow', 'getChildrenValues', 'failParentOnFailure', 'graceful shutdown worker', 'SIGTERM', 'enableShutdownHooks', 'assignments', 'solutions']),

    part('recap', '📌', 'The chapter in one walk', '''
<p>The waiter clips a slip to the rail and goes back to his guests. The slip hangs in Redis and survives a restart. A job that fails comes back after pauses that grow, and a job that can never work goes to a person at once. Because a worker can die between the work and the report, each job may happen twice, and a note in the same transaction makes the second time harmless. More hands help when a job waits, and more processes when it calculates. An event in memory is a bell, and a job is a letter. The order and its message are written with the same pen into one database, and a relay carries the message. Planned work has one clock for all servers, and somebody watches that it has run.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td>jobs stay in the state waiting</td><td>the processor is missing in the providers, or no worker runs</td></tr>
<tr><td>something is counted twice</td><td>a worker died after the commit, or a retry came after a lost answer</td></tr>
<tr><td>job stalled more than allowable limit</td><td>a calculation that never lets go of the thread</td></tr>
<tr><td>a mail about an order that does not exist</td><td><code>queue.add</code> inside of the transaction</td></tr>
<tr><td>an order without a mail</td><td>a crash between commit and queue. Use an outbox</td></tr>
<tr><td>two reports in the morning</td><td><code>@Cron</code> on two servers</td></tr>
<tr><td>no report after a deploy</td><td>the plan was only in memory, or was written again at the start</td></tr>
<tr><td>Redis is full</td><td>finished jobs without a limit, or a rail that grows all day</td></tr></table></div>
<p>Work now goes on behind the counter, and the guest would like to know when his food is ready. Until now he has to ask. In the next chapter the server speaks first, over connections that stay open.</p>
''', kw=['recap', 'summary', 'troubleshooting queues', 'BullMQ checklist']),
]

INFO = {'title': 'From the counter to the stove', 'panels': [
    panel([['e', '🧾'], ['t', 'queue.add("receipt")', {'b': 1, 'size': 11}]], 'The slip', 'The guest gets an answer at once.', 'The work hangs in Redis.'),
    panel([['e', '🔂'], ['t', '0.5 s, 1 s, 2 s', {'b': 1, 'size': 11}]], 'The bell', 'Pauses that grow, and an end.', 'Then a person looks.'),
    panel([['e', '2️⃣'], ['t', 'on conflict do nothing', {'b': 1, 'size': 11}]], 'The sheet on the bed', 'A job may come twice.', 'A note makes it harmless.'),
    panel([['e', '📤'], ['t', 'order + note, one commit', {'b': 1, 'size': 11}]], 'The outbox', 'One pen for both.', 'A relay carries the note.')],
    'remember': 'Move work behind the counter, and plan for its failures. Try again with growing pauses, make the second run harmless, write the message with the data into one transaction, and let one clock plan for all servers.'}

REAL = [
    ['🧱', 'The rail that was full', 'In December 2017 Slack described <a href="https://slack.engineering/scaling-slacks-job-queue/" target="_blank" rel="noopener">an outage of its job queue</a>. Slow jobs filled the memory of Redis, and then nothing could be added or taken out, even after the cause was gone.'],
    ['⚙️', 'Advice from the makers', 'The <a href="https://docs.bullmq.io/guide/going-to-production" target="_blank" rel="noopener">BullMQ guide for production</a> asks for Redis with a file on the disk and with a policy that throws nothing away.'],
    ['📤', 'An official outbox', 'Nest has <a href="https://docs.nestjs.com/reliability/outbox" target="_blank" rel="noopener">a package for the outbox</a>, which writes messages in the transaction of the order and delivers them afterwards.'],
]

SAY = [
    say('top', 'Welcome', 'The guest does not have to wait until the mail is sent. In this chapter the slow work moves behind the counter, and nothing gets lost there.',
        'Mail जाने तक guest को रुकना ज़रूरी नहीं। इस chapter में धीमा काम counter के पीछे जाता है, और वहाँ कुछ खोता नहीं।',
        'Mail ಹೋಗುವವರೆಗೆ guest ಕಾಯಬೇಕಿಲ್ಲ. ಈ chapter ನಲ್ಲಿ ನಿಧಾನ ಕೆಲಸ counter ಹಿಂದೆ ಹೋಗುತ್ತದೆ, ಅಲ್ಲಿ ಏನೂ ಕಳೆಯುವುದಿಲ್ಲ.',
        'Mail ଯିବା ପର୍ଯ୍ୟନ୍ତ guest ଅପେକ୍ଷା କରିବା ଦରକାର ନାହିଁ। ଏହି chapter ରେ ଧୀର କାମ counter ପଛକୁ ଯାଏ, ଏବଂ ସେଠାରେ କିଛି ହଜେ ନାହିଁ।',
        'لا يحتاج الضيف إلى الانتظار حتى يُرسل البريد. في هذا الفصل ينتقل العمل البطيء إلى خلف المنضدة ولا يضيع منه شيء.',
        'Der Gast muss nicht warten, bis die Mail verschickt ist. In diesem Kapitel zieht die langsame Arbeit hinter die Theke, und dort geht nichts verloren.'),
    say('setup', 'Setup', 'You need Redis, BullMQ and the PostgreSQL from before. On Windows, Redis runs inside WSL or Docker.',
        'आपको Redis, BullMQ और पहले वाला PostgreSQL चाहिए। Windows पर Redis WSL या Docker में चलता है।',
        'Redis, BullMQ ಮತ್ತು ಹಿಂದಿನ PostgreSQL ಬೇಕು. Windows ನಲ್ಲಿ Redis, WSL ಅಥವಾ Docker ಒಳಗೆ ನಡೆಯುತ್ತದೆ.',
        'Redis, BullMQ ଓ ଆଗର PostgreSQL ଦରକାର। Windows ରେ Redis, WSL କିମ୍ବା Docker ଭିତରେ ଚାଲେ।',
        'تحتاج إلى Redis و BullMQ وقاعدة PostgreSQL السابقة. على Windows يعمل Redis داخل WSL أو Docker.',
        'Du brauchst Redis, BullMQ und das PostgreSQL von vorher. Unter Windows läuft Redis in WSL oder Docker.'),
    say('rail', 'The rail', 'The waiter clips a slip to the rail and goes back to his guests. A queue does not make work less. It moves it to a later time.',
        'Waiter पर्ची rail पर लगाता है और guests के पास लौटता है। Queue काम कम नहीं करती, उसे बाद के लिए रखती है।',
        'Waiter ಚೀಟಿಯನ್ನು rail ಗೆ ಸಿಕ್ಕಿಸಿ guests ಬಳಿ ಹಿಂತಿರುಗುತ್ತಾನೆ. Queue ಕೆಲಸ ಕಡಿಮೆ ಮಾಡುವುದಿಲ್ಲ, ನಂತರಕ್ಕೆ ಇಡುತ್ತದೆ.',
        'Waiter ଚିଠା rail ରେ ଲଗାଇ guests ପାଖକୁ ଫେରେ। Queue କାମ କମାଏ ନାହିଁ, ପରକୁ ରଖେ।',
        'يعلق النادل الورقة على السكة ويعود إلى ضيوفه. الطابور لا يقلل العمل، بل يؤجله.',
        'Der Kellner klemmt einen Zettel an die Schiene und geht zurück zu seinen Gästen. Eine Queue macht die Arbeit nicht kleiner, sie verschiebt sie.'),
    say('retry', 'Trying again', 'Ring again after a pause, and let the pause grow. If the house is gone, do not ring at all.',
        'थोड़ा रुककर फिर घंटी बजाएँ, और रुकना बढ़ाते जाएँ। घर ही न रहा हो तो घंटी न बजाएँ।',
        'ಸ್ವಲ್ಪ ಕಾದು ಮತ್ತೆ ಗಂಟೆ ಬಾರಿಸಿ, ಕಾಯುವ ಸಮಯ ಹೆಚ್ಚಿಸಿ. ಮನೆಯೇ ಇಲ್ಲದಿದ್ದರೆ ಬಾರಿಸಬೇಡಿ.',
        'ଟିକେ ଅପେକ୍ଷା କରି ପୁଣି ଘଣ୍ଟି ବଜାନ୍ତୁ, ଅପେକ୍ଷା ବଢ଼ାନ୍ତୁ। ଘର ନଥିଲେ ଘଣ୍ଟି ବଜାନ୍ତୁ ନାହିଁ।',
        'اقرع الجرس ثانية بعد توقف، ودع التوقف يطول. وإذا لم يعد البيت موجوداً فلا تقرع.',
        'Klingle nach einer Pause noch einmal, und lass die Pause wachsen. Steht das Haus nicht mehr, klingle gar nicht.'),
    say('twice', 'Every job twice', 'The work and the note about it are two steps, and the power can fail between them. Write both in one transaction.',
        'काम और उसका note दो कदम हैं, और बीच में बिजली जा सकती है। दोनों एक transaction में लिखें।',
        'ಕೆಲಸ ಮತ್ತು ಅದರ note ಎರಡು ಹೆಜ್ಜೆ, ನಡುವೆ ವಿದ್ಯುತ್ ಹೋಗಬಹುದು. ಎರಡನ್ನೂ ಒಂದೇ transaction ನಲ್ಲಿ ಬರೆಯಿರಿ.',
        'କାମ ଓ ତାର note ଦୁଇଟି ପାହାଚ, ମଝିରେ ବିଜୁଳି ଯାଇପାରେ। ଦୁଇଟିକୁ ଗୋଟିଏ transaction ରେ ଲେଖନ୍ତୁ।',
        'العمل والملاحظة عنه خطوتان، وقد تنقطع الكهرباء بينهما. اكتبهما في معاملة واحدة.',
        'Die Arbeit und die Notiz darüber sind zwei Schritte, und dazwischen kann der Strom ausfallen. Schreib beides in einer Transaktion.'),
    say('hands', 'How many hands', 'Five ovens help the baker, because he only waits. Five bowls do not help the man who grinds by hand.',
        'पाँच oven baker की मदद करते हैं, क्योंकि वह बस इंतज़ार करता है। हाथ से पीसने वाले को पाँच कटोरे मदद नहीं करते।',
        'ಐದು oven ಗಳು baker ಗೆ ಸಹಾಯ, ಅವನು ಕಾಯುತ್ತಾನೆ ಅಷ್ಟೇ. ಕೈಯಿಂದ ಬೀಸುವವನಿಗೆ ಐದು ಬಟ್ಟಲು ಸಹಾಯ ಮಾಡುವುದಿಲ್ಲ.',
        'ପାଞ୍ଚଟି oven baker କୁ ସାହାଯ୍ୟ କରେ, କାରଣ ସେ କେବଳ ଅପେକ୍ଷା କରେ। ହାତରେ ପେଷୁଥିବା ଲୋକକୁ ପାଞ୍ଚ ପାତ୍ର ସାହାଯ୍ୟ କରେ ନାହିଁ।',
        'خمسة أفران تفيد الخباز لأنه ينتظر فقط. وخمسة أوعية لا تفيد من يطحن بيده.',
        'Fünf Öfen helfen dem Bäcker, weil er nur wartet. Fünf Schüsseln helfen dem nicht, der von Hand mahlt.'),
    say('events', 'Events', 'A bell rings once, into the air. It keeps parts of the code apart, but it forgets everything when the process ends.',
        'घंटी एक बार हवा में बजती है। वह code के हिस्सों को अलग रखती है, पर process खत्म होते ही सब भूल जाती है।',
        'ಗಂಟೆ ಒಮ್ಮೆ ಗಾಳಿಯಲ್ಲಿ ಬಾರಿಸುತ್ತದೆ. Code ಭಾಗಗಳನ್ನು ಬೇರೆ ಇಡುತ್ತದೆ, ಆದರೆ process ಮುಗಿದರೆ ಎಲ್ಲ ಮರೆಯುತ್ತದೆ.',
        'ଘଣ୍ଟି ଥରେ ପବନରେ ବାଜେ। ଏହା code ର ଅଂଶକୁ ଅଲଗା ରଖେ, କିନ୍ତୁ process ସରିଲେ ସବୁ ଭୁଲିଯାଏ।',
        'يرن الجرس مرة واحدة في الهواء. يفصل أجزاء الشيفرة، لكنه ينسى كل شيء عندما تنتهي العملية.',
        'Eine Glocke läutet einmal in die Luft. Sie hält Teile des Codes auseinander, vergisst aber alles, wenn der Prozess endet.'),
    say('outbox', 'The outbox', 'Write the order and the letter with the same pen, on the same desk. A messenger carries the letter later.',
        'Order और चिट्ठी एक ही कलम से, एक ही मेज़ पर लिखें। संदेशवाहक चिट्ठी बाद में ले जाता है।',
        'Order ಮತ್ತು ಪತ್ರವನ್ನು ಒಂದೇ ಪೆನ್ನಿಂದ, ಒಂದೇ ಮೇಜಿನ ಮೇಲೆ ಬರೆಯಿರಿ. ದೂತ ನಂತರ ಪತ್ರ ಒಯ್ಯುತ್ತಾನೆ.',
        'Order ଓ ଚିଠି ଗୋଟିଏ କଲମରେ, ଗୋଟିଏ ଟେବୁଲରେ ଲେଖନ୍ତୁ। ଦୂତ ପରେ ଚିଠି ନେଇଯାଏ।',
        'اكتب الطلب والرسالة بالقلم نفسه وعلى المكتب نفسه. يحمل الرسول الرسالة لاحقاً.',
        'Schreib die Bestellung und den Brief mit demselben Stift am selben Tisch. Ein Bote trägt den Brief später weg.'),
    say('cron', 'The clock', 'Three alarm clocks wake the grandmother three times. Hang one clock in the hall, and check that somebody really went.',
        'तीन alarm दादी को तीन बार जगाते हैं। Hall में एक घड़ी लगाएँ, और देखें कि कोई सच में गया या नहीं।',
        'ಮೂರು alarm ಗಳು ಅಜ್ಜಿಯನ್ನು ಮೂರು ಬಾರಿ ಎಬ್ಬಿಸುತ್ತವೆ. Hall ನಲ್ಲಿ ಒಂದು ಗಡಿಯಾರ ಇಡಿ, ಯಾರಾದರೂ ನಿಜವಾಗಿ ಹೋದರೇ ನೋಡಿ.',
        'ତିନୋଟି alarm ଜେଜେମାଙ୍କୁ ତିନି ଥର ଉଠାଏ। Hall ରେ ଗୋଟିଏ ଘଣ୍ଟା ରଖନ୍ତୁ, ଏବଂ କେହି ସତରେ ଗଲେ କି ଦେଖନ୍ତୁ।',
        'ثلاثة منبهات توقظ الجدة ثلاث مرات. علق ساعة واحدة في الممر، وتأكد أن أحداً ذهب فعلاً.',
        'Drei Wecker wecken die Großmutter dreimal. Häng eine Uhr in den Flur, und prüfe, ob wirklich jemand gegangen ist.'),
    say('lab', 'Lab', 'Give your notes a mail, and then kill the worker, the process and Redis on purpose.',
        'अपने notes को mail दें, फिर worker, process और Redis को जानबूझकर बंद करें।',
        'Notes ಗೆ mail ಕೊಡಿ, ನಂತರ worker, process ಮತ್ತು Redis ಅನ್ನು ಬೇಕೆಂದೇ ನಿಲ್ಲಿಸಿ.',
        'Notes କୁ mail ଦିଅନ୍ତୁ, ତାପରେ worker, process ଓ Redis କୁ ଜାଣିଶୁଣି ବନ୍ଦ କରନ୍ତୁ।',
        'أضف بريداً إلى ملاحظاتك، ثم أوقف العامل والعملية و Redis عمداً.',
        'Gib deinen Notizen eine Mail, und töte dann absichtlich den Worker, den Prozess und Redis.'),
    say('recap', 'Recap', 'A slip, a growing pause, a note, an outbox and one clock. Together they let work happen later without getting lost.',
        'पर्ची, बढ़ता pause, note, outbox और एक घड़ी। इनसे काम बाद में होता है और खोता नहीं।',
        'ಚೀಟಿ, ಹೆಚ್ಚುವ pause, note, outbox ಮತ್ತು ಒಂದು ಗಡಿಯಾರ. ಇವುಗಳಿಂದ ಕೆಲಸ ನಂತರ ಆಗುತ್ತದೆ, ಕಳೆಯುವುದಿಲ್ಲ.',
        'ଚିଠା, ବଢ଼ୁଥିବା pause, note, outbox ଓ ଗୋଟିଏ ଘଣ୍ଟା। ଏଥିରେ କାମ ପରେ ହୁଏ, ହଜେ ନାହିଁ।',
        'ورقة وتوقف يطول وملاحظة وصندوق صادر وساعة واحدة. بها يتم العمل لاحقاً من غير أن يضيع.',
        'Ein Zettel, eine wachsende Pause, eine Notiz, ein Postausgang und eine Uhr. Zusammen lassen sie Arbeit später geschehen, ohne dass sie verloren geht.'),
    say('practice', 'Practice', 'Calculate pauses, make a second run harmless, build a small bell and a relay that takes a portion.',
        'Pauses गिनें, दूसरी बार को बेअसर बनाएँ, एक छोटी घंटी और हिस्सा उठाने वाला relay बनाएँ।',
        'Pauses ಲೆಕ್ಕಿಸಿ, ಎರಡನೇ ಓಟ ಹಾನಿರಹಿತ ಮಾಡಿ, ಚಿಕ್ಕ ಗಂಟೆ ಮತ್ತು relay ಕಟ್ಟಿರಿ.',
        'Pauses ଗଣନ୍ତୁ, ଦ୍ୱିତୀୟ ଥରକୁ କ୍ଷତିହୀନ କରନ୍ତୁ, ଛୋଟ ଘଣ୍ଟି ଓ relay ତିଆରି କରନ୍ତୁ।',
        'احسب التوقفات، واجعل التشغيل الثاني بلا ضرر، وابن جرساً صغيراً وناقلاً يأخذ دفعة.',
        'Berechne Pausen, mach den zweiten Lauf harmlos, bau eine kleine Glocke und ein Relay, das eine Portion nimmt.'),
]

QUIZ = spread([
    quiz('e', 'Why does the order answer with 202 and not with 201 when the receipt goes into a queue?', ['The mail is accepted and not sent yet', 'Redis allows only 202', 'The order failed', '201 is only for lists'], 0, 'What can the server honestly say at this moment?', '202 means accepted. The work is planned. A guest who needs to know when it is done can ask with the number of the job.'),
    quiz('e', 'Jobs are added, and all of them stay in the state waiting. What do you check first?', ['Whether the processor is in the providers and a worker runs', 'Whether PostgreSQL is running', 'Whether the jobs have a priority', 'Whether the lock is too short'], 0, 'Who takes the slips from the rail?', 'Without a running worker nobody takes a job. A class with @Processor that stands in no module is never created, and nobody complains.'),
    quiz('e', 'An address has no dot in it, and the mail server says that it cannot exist. What should the job do?', ['Throw an UnrecoverableError', 'Try again four times', 'Wait an hour', 'Return without an error'], 0, 'Will it be different in an hour?', 'The failure is permanent, so more attempts are wasted. Returning without an error would mark the job as done, and nobody would ever see the wrong address.'),
    quiz('m', 'A job has attempts 5 and an exponential backoff of 1 second. How long after the first try does the last one start, if the tries themselves take no time?', ['15 seconds', '5 seconds', '31 seconds', '16 seconds'], 0, 'How many pauses are there between five tries?', 'There are four pauses, 1, 2, 4 and 8 seconds, and together they make 15.'),
    quiz('m', 'A worker commits the points and dies before BullMQ hears about it. What happens with a note in the same transaction?', ['The job runs again and finds the note', 'The job is lost', 'The points are rolled back', 'The job runs again and adds the points'], 0, 'What is already on the disk?', 'The commit is done, so points and note stay. The lock runs out, another worker gets the job, and the primary key of the note stops the second booking.'),
    quiz('m', 'Twenty jobs each calculate for 0.1 seconds. What does concurrency 5 change about the total time?', ['Almost nothing, it stays about 2 seconds', 'It falls to 0.4 seconds', 'It falls to 0.1 seconds', 'It rises to 10 seconds'], 0, 'How many threads calculate?', 'JavaScript runs on one thread, so the calculations follow one another. More processes on more cores would help.'),
    quiz('m', 'The listener for the points throws an error after <code>emit</code>. What does the guest see?', ['His normal answer', 'A 500', 'A 409', 'Nothing, the process ends'], 0, 'Who catches the error?', 'Nest catches it and writes it to the log. So somebody has to read the log, otherwise the points are missing in silence.'),
    quiz('m', '<code>queue.add</code> stands inside of the transaction, before the commit. Which mistake can happen?', ['A mail for an order that was rolled back', 'An order is stored twice', 'The queue waits for the commit', 'PostgreSQL refuses the job'], 0, 'Does Redis know about the rollback?', 'The job is in Redis at once. If the transaction fails afterwards, the order disappears and the job stays.'),
    quiz('h', 'Two relays read the outbox at the same time with <code>for update</code>, but without <code>skip locked</code>. What happens?', ['The second waits until the first has finished', 'Both carry the same notes at the same time', 'The second gets an error', 'The first is interrupted'], 0, 'What does a locked row do to somebody who wants it?', 'The second one stands still at the locked rows. It is correct, but two relays are then as slow as one. skip locked lets it take the next rows.'),
    quiz('h', 'The relay uses the note id as jobId, and finished jobs are removed at once. The relay crashes after adding and before marking. What may happen?', ['The mail is sent twice', 'The mail is lost', 'The note is lost', 'Nothing, the jobId always protects'], 0, 'How long does BullMQ know a number?', 'The job may be finished and removed when the relay comes back. Then the number counts as new, and the job is added again. Keep finished jobs for a while, or check in the worker.'),
    quiz('h', 'A shop starts a second server. Since then the morning mail comes twice. Which change repairs it?', ['One job scheduler in Redis in place of @Cron', 'A longer pause in @Cron', 'A bigger server', 'Another time zone'], 0, 'How many clocks are there?', 'Each process has its own clock with @Cron. A scheduler with one name exists once in Redis, and each job goes to one worker.'),
    quiz('x', 'A job calculates for 70 seconds without a break, with the default settings. Another worker is running. What do you see?', ['The same job starts in the second worker while the first is still busy', 'The job is stopped after 30 seconds', 'The first worker gives the job back', 'Nothing special'], 0, 'Who renews the lock?', 'The timer that renews the lock cannot run during the calculation. After 30 seconds the lock is gone, the job counts as stalled, and the second worker takes it. Nobody stops the first one.'),
])

CALC = [
    calc('e', 'A mail takes 2 seconds. One worker sends 4 at a time. How many mails does it send in a minute?', '120', 'How many rounds fit into a minute?', ['<span class="eq">60 / 2 = 30</span> rounds', '<span class="eq">30 × 4 = 120</span>']),
    calc('e', 'Jobs come in at 90 a minute for 3 minutes, and 60 a minute are done. How many wait at the end?', '90', 'How many stay each minute?', ['<span class="eq">90 − 60 = 30</span>', '<span class="eq">30 × 3 = 90</span>']),
    calc('m', 'Backoff starts at 10 seconds and doubles. There are 7 attempts. After how many seconds does the last attempt start?', '630', 'Seven attempts have six pauses.', ['<span class="eq">10 + 20 + 40 + 80 + 160 + 320 = 630</span>', 'Shorter, <span class="eq">10 × (2⁶ − 1) = 630</span>.']),
    calc('m', '12 jobs come per second, and each takes 2 seconds of waiting. Each process has a concurrency of 5. How many processes do you need at least?', '5', 'First find how many jobs are being worked on at the same time.', ['<span class="eq">12 × 2 = 24</span> places', '<span class="eq">24 / 5 = 4.8</span>, so 5 processes']),
    calc('m', 'A limiter allows 5 jobs per second, in portions at the start of each second. 23 jobs wait. In which second after the start, counted from 0, is the last job started?', '4', 'How many portions are there?', ['23 jobs need 5 portions, 5, 5, 5, 5 and 3.', 'They start at second 0, 1, 2, 3 and 4.']),
    calc('h', 'An outbox gets 200 notes per second. The relay takes 50 at a time, and a round takes 20 ms. How many percent of the time is it busy?', '8', 'How many rounds per second are needed?', ['<span class="eq">200 / 50 = 4</span> rounds', '<span class="eq">4 × 20 = 80</span> ms of 1000 ms, that is 8 percent']),
]

EX = [
    ex('pauses', 'e', 'When does it ring', '<p>Write <code>tries(attempts, first)</code>. It returns the times at which the attempts start, in milliseconds after the first one, when each pause is double the one before and each attempt takes no time.</p>',
       'function tries(attempts, first) {\n  \n}\n',
       [('tries(4, 500)', [0, 500, 1500, 3500]), ('tries(1, 500)', [0]), ('tries(6, 2000)', [0, 2000, 6000, 14000, 30000, 62000])],
       'function tries(attempts, first) {\n  const times = [0];\n  for (let i = 1; i < attempts; i++) times.push(times[i - 1] + first * 2 ** (i - 1));\n  return times;\n}',
       hint='Each time is the one before plus the pause.', why='With four attempts and 500 milliseconds you get the plan of the old mailbox in this chapter.'),
    ex('once', 'm', 'Harmless the second time', '<p>Write <code>makePoints()</code>. It returns a function <code>give(key, name, points)</code> that adds points for a name and returns the new total. If the same <code>key</code> comes again, nothing is added, and the current total is returned.</p>',
       'function makePoints() {\n  \n}\n',
       [('(() => { const g = makePoints(); return [g("order-1", "Ravi", 10), g("order-1", "Ravi", 10), g("order-2", "Ravi", 5)]; })()', [10, 10, 15]),
        ('(() => { const g = makePoints(); g("order-1", "Ravi", 10); return [g("order-2", "Asha", 3), g("order-1", "Ravi", 10)]; })()', [3, 10])],
       'function makePoints() {\n  const seen = new Set();\n  const totals = {};\n  return function give(key, name, points) {\n    if (!seen.has(key)) {\n      seen.add(key);\n      totals[name] = (totals[name] ?? 0) + points;\n    }\n    return totals[name] ?? 0;\n  };\n}',
       hint='Remember the keys in a Set.', why='In a real service the Set is a table with a primary key, written in the same transaction as the points.'),
    ex('bell', 'm', 'A bell that nobody can break', '<p>Write <code>makeBell()</code> with <code>on(name, fn)</code> and <code>emit(name, data)</code>. <code>emit</code> calls all listeners of this name in their order. If one throws, the others are called all the same. It returns the list of the error messages.</p>',
       'function makeBell() {\n  \n}\n',
       [('(() => { const b = makeBell(), log = []; b.on("placed", o => log.push("kitchen " + o)); b.on("placed", () => { throw new Error("no points"); }); b.on("placed", o => log.push("mail " + o)); const e = b.emit("placed", 7); return [log, e]; })()', [['kitchen 7', 'mail 7'], ['no points']]),
        ('makeBell().emit("nobody", 1)', [])],
       'function makeBell() {\n  const listeners = new Map();\n  return {\n    on(name, fn) {\n      listeners.set(name, [...(listeners.get(name) ?? []), fn]);\n    },\n    emit(name, data) {\n      const errors = [];\n      for (const fn of listeners.get(name) ?? []) {\n        try { fn(data); } catch (e) { errors.push(e.message); }\n      }\n      return errors;\n    },\n  };\n}',
       hint='Put try and catch inside of the loop.', why='This is the core of an event emitter. Nest writes the errors to the log in place of returning them.'),
    ex('carry', 'h', 'A relay that can crash', '<p>Write <code>relay(notes, queue, limit, crash)</code>. <code>notes</code> is a list of <code>{ id, sent }</code>, <code>queue</code> is a <code>Map</code> from id to job. Take the first <code>limit</code> notes that are not sent and put each into the queue under its id, but only if this id is not there yet. If <code>crash</code> is true, return <code>-1</code> now. Otherwise mark the notes as sent and return how many you carried.</p>',
       'function relay(notes, queue, limit, crash) {\n  \n}\n',
       [('(() => { const n = [1, 2, 3].map(id => ({ id, sent: false })), q = new Map(); const r = [relay(n, q, 2, true), relay(n, q, 2, false), relay(n, q, 2, false), relay(n, q, 2, false)]; return [r, [...q.keys()], n.every(x => x.sent)]; })()', [[-1, 2, 1, 0], [1, 2, 3], True]),
        ('(() => { const n = [{ id: 5, sent: false }], q = new Map([[5, "first"]]); relay(n, q, 10, false); return q.get(5); })()', 'first')],
       'function relay(notes, queue, limit, crash) {\n  const open = notes.filter(n => !n.sent).slice(0, limit);\n  for (const note of open) {\n    if (!queue.has(note.id)) queue.set(note.id, { id: note.id });\n  }\n  if (crash) return -1;\n  for (const note of open) note.sent = true;\n  return open.length;\n}',
       hint='First the queue, then the crash, then the mark.', why='Carrying comes before marking, so a crash leads to a second delivery and never to a lost one. The id makes the second one harmless.'),
]

T = {
    'slug': 'nest-queues', 'title': 'Queues, events, planned jobs and the outbox in NestJS', 'short': 'NestJS queues', 'emoji': '🧾',
    'module': MODULE, 'minutes': 80, 'css': ['spring.css'], 'widgets': ['nodeviz.js', 'nodeviz3.js'], 'added': '2026-12-25',
    'lead': 'A guest waits a second and a half because a mail server is slow, although his order was safe long ago. In this chapter the slow work moves behind the counter. You will see a mail that arrives at the third try, a worker that dies between the work and the report, a guest with double points, an order without a mail and a mail without an order, and a morning report that disappears during a deploy.',
    'desc': 'Background work in NestJS 12: BullMQ 6 with @nestjs/bullmq, retries with exponential backoff, stalled jobs and idempotent workers, concurrency and rate limits, events with @nestjs/event-emitter, the transactional outbox by hand and with @nestjs/outbox, @Cron and job schedulers on several servers, failed jobs, flows and a clean stop.',
    'summary': 'An answer after 1.5 seconds and one at once, three guests with three endings, a worker that is killed after the commit, twenty jobs with one and with five hands, a bell that loses a mail, an outbox with two relays, two servers and one clock, a report that a restart throws away, a box of failed receipts, a table that is served together and a worker that finishes its job.',
    'keywords': ['NestJS queue', 'BullMQ', '@nestjs/bullmq', 'Redis', 'background job', 'retry', 'exponential backoff', 'idempotent', 'stalled job', 'transactional outbox', '@nestjs/outbox', '@nestjs/schedule', 'cron', '@nestjs/event-emitter', 'dead letter queue'],
    'qa_intro': 'Work behind the counter fails in silence, so it needs testers most of all. Read the parts on doing a job twice and on the outbox first. Both can be tested by killing a process at the right moment.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
