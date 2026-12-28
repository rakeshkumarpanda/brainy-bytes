//@note Node.js starts the worker that crashes as a second process with fork, which runs this same file again with another argument. This client library asks the broker in the background and calls a function for each event.
// One group of consumers on four partitions: who reads what, and what a crash repeats.
import { fork } from "node:child_process";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";
import { KafkaJS } from "@confluentinc/kafka-javascript";

const kafka = new KafkaJS.Kafka({
  kafkaJS: { brokers: [process.env.SD_KAFKA ?? "localhost:9092"], logLevel: KafkaJS.logLevel.NOTHING },
});

async function member(): Promise<KafkaJS.Consumer> {
  const c = kafka.consumer({
    kafkaJS: {
      groupId: "invoices", fromBeginning: true, autoCommit: false,
      sessionTimeout: 6000,                    //@ If the broker hears nothing for 6 seconds, the member counts as dead. The usual value is 45 seconds.
    },
  });
  await c.connect();
  await c.subscribe({ topic: "orders" });
  return c;
}

function take(c: KafkaJS.Consumer, count: number): Promise<KafkaJS.KafkaMessage[]> {
  const got: KafkaJS.KafkaMessage[] = [];
  return new Promise(resolve => c.run({
    eachMessage: async ({ message, pause }) => {
      got.push(message);
      if (got.length < count) return;
      pause();                                 // nothing more after these
      resolve(got);
    },
  }));
}

const texts = (messages: KafkaJS.KafkaMessage[]) => messages.map(m => String(m.value));

if (process.argv[2] === "crash") {             // this part runs in a process of its own
  const c = await member();
  const first = await take(c, 3);
  console.log("worker 1 handles", texts(first));
  //@ The saved place is behind the second event, so it says: next is event 3.
  await c.commitOffsets([{ topic: "orders", partition: 0, offset: String(Number(first[1].offset) + 1) }]);
  //@ The process ends at once and leaves the group without a word.
  process.kill(process.pid, "SIGKILL");        // power failure: no goodbye to the broker
}

const admin = kafka.admin();
await admin.connect();
await admin.createTopics({ topics: [{ topic: "orders", numPartitions: 4 }] });

const team: KafkaJS.Consumer[] = [];
const falling = (a: number, b: number) => b - a;
for (const size of [1, 2, 4, 5]) {
  while (team.length < size) {
    const c = await member();
    await c.run({ eachMessage: async () => {} });
    team.push(c);
  }
  const want = Array.from({ length: size }, (_, i) => Math.floor(4 / size) + (i < 4 % size ? 1 : 0));
  const have = () => team.map(c => c.assignment().length).sort(falling);
  //@ Every member asks regularly in the background. The assignment arrives while it asks.
  while (String(have()) !== String(want)) await sleep(50);
  console.log(`${size} in the group, partitions for each:`, have());
}
for (const c of team) await c.disconnect();

const p = kafka.producer();
await p.connect();
await p.send({ topic: "orders", messages: [1, 2, 3, 4, 5, 6].map(n => ({ value: `event ${n}`, partition: 0 })) });
await p.disconnect();
//@ The crash happens in a second process.
await once(fork(import.meta.filename, ["crash"]), "exit");
const start = Date.now();
const c = await member();
//@ The next worker gets the partition after the timeout.
console.log("worker 2 handles", texts(await take(c, 4)));
console.log(`worker 2 had to wait about ${Math.round((Date.now() - start) / 3000) * 3} seconds`);
await c.disconnect();
await admin.disconnect();
