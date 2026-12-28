// An order must be in the database and an event about it in the log. The shop crashes between the two at order 2.
import { randomUUID } from "node:crypto";
import { KafkaJS } from "@confluentinc/kafka-javascript";
import pg from "pg";

const kafka = new KafkaJS.Kafka({
  kafkaJS: { brokers: [process.env.SD_KAFKA ?? "localhost:9092"], logLevel: KafkaJS.logLevel.NOTHING },
});
const admin = kafka.admin();
const producer = kafka.producer();
const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await Promise.all([admin.connect(), producer.connect(), db.connect()]);

class Crash extends Error {}

async function save(order: number): Promise<void> {
  await db.query("INSERT INTO orders VALUES ($1)", [order]);
}

async function send(topic: string, order: number): Promise<void> {
  await producer.send({ topic, messages: [{ key: String(order), value: `order ${order} placed` }] });
}

/** Everything that the work writes is committed together, or taken back after an error. */
async function transaction(work: () => Promise<void>): Promise<void> {
  await db.query("BEGIN");
  try {
    await work();
    await db.query("COMMIT");
  } catch (error) {
    await db.query("ROLLBACK");
    throw error;
  }
}

//@ The common way. It works in every test.
async function databaseFirst(order: number, crash: boolean, topic: string): Promise<void> {
  await save(order);
  if (crash) throw new Crash();
  await send(topic, order);
}

//@ The same two steps, turned round.
async function logFirst(order: number, crash: boolean, topic: string): Promise<void> {
  await send(topic, order);
  if (crash) throw new Crash();
  await save(order);
}

async function withOutbox(order: number, crash: boolean): Promise<void> {
  //@ One transaction for the order and the note.
  await transaction(async () => {                    // the order and the note about it, together
    await save(order);
    if (crash) throw new Crash();
    //@ An id for the reader, a key for the partition, and the event itself.
    await db.query("INSERT INTO outbox (id, key, event) VALUES ($1, $2, $3)",
      [randomUUID(), String(order), `order ${order} placed`]);
  });
}

/** Carry the notes from the table to the log, oldest first. Run it again and again. */
async function relay(topic: string): Promise<void> {
  await transaction(async () => {
    //@ Lock the rows, so that a second relay cannot take the same ones.
    const { rows } = await db.query("SELECT nr, id, key, event FROM outbox ORDER BY nr LIMIT 100 FOR UPDATE");
    //@ Wait until Kafka has confirmed everything.
    await producer.send({                            // first the log has them for certain
      topic, messages: rows.map(({ id, key, event }) => ({ key, value: event, headers: { id } })),
    });
    //@ Only now the notes may go. A crash one line above sends them again.
    await db.query("DELETE FROM outbox WHERE nr = ANY($1)", [rows.map(row => row.nr)]);
  });
}

async function events(topic: string): Promise<number[]> {
  const [{ high }] = await admin.fetchTopicOffsets(topic);
  const c = kafka.consumer({ kafkaJS: { groupId: "check", fromBeginning: true, autoCommit: false } });
  await c.connect();
  await c.subscribe({ topic });
  const found: number[] = [];
  await new Promise<void>(resolve => c.run({
    eachMessage: async ({ message }) => {
      found.push(Number(message.key));
      if (Number(message.offset) === Number(high) - 1) resolve();      // that was the last one
    },
  }));
  await c.disconnect();
  return found;
}

for (const way of [databaseFirst, logFirst, withOutbox]) {
  const topic = way.name;
  await admin.createTopics({ topics: [{ topic, numPartitions: 1 }] });
  await db.query("DROP TABLE IF EXISTS orders, outbox");
  await db.query("CREATE TABLE orders (id int PRIMARY KEY)");
  await db.query("CREATE TABLE outbox (nr bigint GENERATED ALWAYS AS IDENTITY, id uuid, key text, event text)");
  for (const order of [1, 2, 3]) {
    try {
      await way(order, order === 2, topic);
    } catch (error) {
      if (!(error instanceof Crash)) throw error;
    }
  }
  if (way === withOutbox) await relay(topic);
  const inDb: number[] = (await db.query("SELECT id FROM orders ORDER BY id")).rows.map(row => row.id);
  const inLog = await events(topic);
  const silent = inDb.filter(order => !inLog.includes(order)), ghosts = inLog.filter(order => !inDb.includes(order));
  console.log(topic.padEnd(15), "database", inDb, " log", inLog, " without an event:", silent, " about nothing:", ghosts);
}
await Promise.all([admin.disconnect(), producer.disconnect(), db.end()]);
