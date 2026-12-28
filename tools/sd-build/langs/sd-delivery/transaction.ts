//@note The first maker is a second process, started with fork. The interface called KafkaJS does the transactions. It cannot say when the end of a partition is reached, so the function read uses the older interface KafkaConsumer of the same package, which can.
// Read orders, write invoices, save the place: all in one Kafka transaction. A crash in the middle, and a zombie.
import { fork } from "node:child_process";
import { once } from "node:events";
import { KafkaJS, RdKafka } from "@confluentinc/kafka-javascript";

const KAFKA = process.env.SD_KAFKA ?? "localhost:9092";
const kafka = new KafkaJS.Kafka({ kafkaJS: { brokers: [KAFKA], logLevel: KafkaJS.logLevel.NOTHING } });
const admin = kafka.admin();
await admin.connect();

async function writer(): Promise<KafkaJS.Producer> {
  //@ The name that survives a restart. It is not the producer id.
  const p = kafka.producer({ kafkaJS: { transactionalId: "invoice-maker" } });
  //@ Ends an open transaction of the same name and shuts out older writers.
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
      //@ From here everything belongs together.
      const t = await p.transaction();
      //@ When send is done, the invoice is in the log.
      await t.send({ topic: "invoices", messages: [{ value: String(message.value).replace("order", "invoice") }] });
      //@ The invoice is written, the place is not saved, the program is gone.
      if (done === crashAfter) process.kill(process.pid, "SIGKILL");
      const place = { partition: 0, offset: String(Number(message.offset) + 1) };
      //@ The new place of the group becomes a part of the transaction.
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
//@ A second writer with the same name. From now on the first one is a zombie.
const fresh = await writer();                             // the same name: the old one must stop
try {
  await late.commit();
} catch (error) {
  console.log("the old writer wants to commit:", (error as Error).message);
}
console.log("read_committed sees:  ", (await read("read_committed")).length, "invoices");
await Promise.all([fresh.disconnect(), old.disconnect(), admin.disconnect()]);
