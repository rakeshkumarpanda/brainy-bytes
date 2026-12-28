// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "transaction" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install @confluentinc/kafka-javascript.
// Run it with node transaction.ts (Node.js 22.18 or newer).

// Read orders, write invoices, save the place: all in one Kafka transaction. A crash in the middle, and a zombie.
import { fork } from "node:child_process";
import { once } from "node:events";
import { KafkaJS, RdKafka } from "@confluentinc/kafka-javascript";

const KAFKA = process.env.SD_KAFKA ?? "localhost:9092";
const kafka = new KafkaJS.Kafka({ kafkaJS: { brokers: [KAFKA], logLevel: KafkaJS.logLevel.NOTHING } });
const admin = kafka.admin();
await admin.connect();

async function writer(): Promise<KafkaJS.Producer> {
  const p = kafka.producer({ kafkaJS: { transactionalId: "invoice-maker" } });
  await p.connect();                                      // ends what an earlier writer of this name left open
  return p;
}

async function makeInvoices(crashAfter?: number): Promise<number> {
  const p = await writer();
  const [{ high }] = await admin.fetchTopicOffsets("orders");
  const c = kafka.consumer({
    kafkaJS: {
      groupId: "invoice-maker", fromBeginning: true, sessionTimeout: 6000,
      autoCommit: false,                                  //@ The place must be saved inside the transaction and nowhere else.
    },
  });
  await c.connect();
  await c.subscribe({ topic: "orders" });
  let done = 0;
  await new Promise<void>(resolve => c.run({
    eachMessage: async ({ message }) => {
      const t = await p.transaction();
      await t.send({ topic: "invoices", messages: [{ value: String(message.value).replace("order", "invoice") }] });
      if (done === crashAfter) process.kill(process.pid, "SIGKILL");
      const place = { partition: 0, offset: String(Number(message.offset) + 1) };
      await t.sendOffsets({ consumer: c, topics: [{ topic: "orders", partitions: [place] }] });
      await t.commit();
      done += 1;
      if (place.offset === high) resolve();               // that was the last order
    },
  }));
  await c.disconnect();
  await p.disconnect();
  return done;
}

async function read(level: "read_committed" | "read_uncommitted"): Promise<string[]> {
  const c = new RdKafka.KafkaConsumer({
    "bootstrap.servers": KAFKA, "group.id": "look", "enable.partition.eof": true,
    "isolation.level": level,                             //@ The reader decides whether it cares.
  }, {});
  const rows: string[] = [];
  c.on("ready", () => {
    c.assign([{ topic: "invoices", partition: 0, offset: 0 }]);
    c.consume();
  });
  c.on("data", message => rows.push(String(message.value)));
  c.connect();
  await once(c, "partition.eof");
  c.disconnect();
  await once(c, "disconnected");
  return rows;
}

if (process.argv[2] === "crash") await makeInvoices(1);

await admin.createTopics({ topics: [{ topic: "orders", numPartitions: 1 }, { topic: "invoices", numPartitions: 1 }] });
const p = kafka.producer();
await p.connect();
await p.send({ topic: "orders", messages: [1, 2, 3].map(n => ({ value: `order ${n}` })) });
await p.disconnect();

await once(fork(import.meta.filename, ["crash"]), "exit");
console.log("the first maker crashed at order 2");
console.log("the second maker did", await makeInvoices(), "orders");
console.log("read_uncommitted sees:", await read("read_uncommitted"));
console.log("read_committed sees:  ", await read("read_committed"));

const old = await writer();
const late = await old.transaction();
await late.send({ topic: "invoices", messages: [{ value: "invoice from a zombie" }] });
const fresh = await writer();                             // the same name: the old one must stop
try {
  await late.commit();
} catch (error) {
  console.log("the old writer wants to commit:", (error as Error).message);
}
console.log("read_committed sees:  ", (await read("read_committed")).length, "invoices");
await Promise.all([fresh.disconnect(), old.disconnect(), admin.disconnect()]);
