//@note The programming interface of KafkaJS knows no reader without a group. Each read here uses a group that never saves a place, so it starts at offset 0 every time.
// A topic that keeps the last value of each key. Prices change, one product is removed.
import { setTimeout as sleep } from "node:timers/promises";
import { KafkaJS } from "@confluentinc/kafka-javascript";

const kafka = new KafkaJS.Kafka({
  kafkaJS: { brokers: [process.env.SD_KAFKA ?? "localhost:9092"], logLevel: KafkaJS.logLevel.NOTHING },
});
const admin = kafka.admin();
await admin.connect();
await admin.createTopics({
  topics: [{
    topic: "prices", numPartitions: 1,
    configEntries: [
      { name: "cleanup.policy", value: "compact" },          //@ Clean by key and not by age. The other two settings only make the demo quick.
      { name: "segment.ms", value: "200" },
      { name: "min.cleanable.dirty.ratio", value: "0.01" },  // for a demo only
    ],
  }],
});
const p = kafka.producer();
await p.connect();

const write = (key: string, value: string | null) => p.send({ topic: "prices", messages: [{ key, value }] });

async function read(): Promise<string[]> {
  const c = kafka.consumer({ kafkaJS: { groupId: "nobody", fromBeginning: true, autoCommit: false } });
  await c.connect();
  await c.subscribe({ topic: "prices" });
  const [{ high }] = await admin.fetchTopicOffsets("prices");
  const rows: string[] = [];
  //@ Read the partition from its first event until the last one is here.
  await new Promise<void>(resolve => c.run({
    eachMessage: async ({ message: { offset, key, value } }) => {
      rows.push(`${offset}:${key}=${value ?? "gone"}`);
      if (Number(offset) === Number(high) - 1) resolve();
    },
  }));
  await c.disconnect();
  return rows;
}

const prices: [string, string | null][] = [
  ["tea", "40"], ["rice", "90"], ["tea", "42"], ["salt", "20"], ["tea", "45"], ["rice", "88"],
  ["salt", null],                                            //@ No value: salt was removed.
];
for (const [key, value] of prices) await write(key, value);
console.log("before:", ...await read());
await sleep(500);                                            // let the segment get old enough
//@ The newest file is never cleaned, so we need a new one.
await write("milk", "30");                                   // a new segment begins, the old one may be cleaned
while ((await read()).length > 5) await sleep(500);
console.log("after: ", ...await read());
const table: Record<string, string> = {};
for (const row of await read()) {
  const [key, value] = row.split(":")[1].split("=");
  //@ Later values overwrite earlier ones, and we have the table.
  table[key] = value;
}
console.log("the current prices:", Object.fromEntries(Object.entries(table).filter(([, value]) => value !== "gone")));
await p.disconnect();
await admin.disconnect();
