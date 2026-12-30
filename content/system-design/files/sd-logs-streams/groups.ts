// 5.1 Logs, Kafka and brokers
// Program "groups" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install @confluentinc/kafka-javascript.
// Run it with node groups.ts (Node.js 22.18 or newer).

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
  await c.commitOffsets([{ topic: "orders", partition: 0, offset: String(Number(first[1].offset) + 1) }]);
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
  while (String(have()) !== String(want)) await sleep(50);
  console.log(`${size} in the group, partitions for each:`, have());
}
for (const c of team) await c.disconnect();

const p = kafka.producer();
await p.connect();
await p.send({ topic: "orders", messages: [1, 2, 3, 4, 5, 6].map(n => ({ value: `event ${n}`, partition: 0 })) });
await p.disconnect();
await once(fork(import.meta.filename, ["crash"]), "exit");
const start = Date.now();
const c = await member();
console.log("worker 2 handles", texts(await take(c, 4)));
console.log(`worker 2 had to wait about ${Math.round((Date.now() - start) / 3000) * 3} seconds`);
await c.disconnect();
await admin.disconnect();
