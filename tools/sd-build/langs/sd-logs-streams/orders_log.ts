//@note This client library can work with the names of KafkaJS, the best-known Kafka client of Node.js. It hands over the events one by one and does not say when a partition is at its end, so the program asks how many events are still in front of the group and waits for that many. The producer is told to choose the partition with CRC32, as the lesson describes it.
// Orders on a real Kafka broker: three partitions, a key, two independent readers, and reading again.
import { setTimeout as sleep } from "node:timers/promises";
import { KafkaJS } from "@confluentinc/kafka-javascript";

const kafka = new KafkaJS.Kafka({
  kafkaJS: { brokers: [process.env.SD_KAFKA ?? "localhost:9092"], logLevel: KafkaJS.logLevel.NOTHING },
});
const admin = kafka.admin();
await admin.connect();
//@ The topic consists of three logs.
await admin.createTopics({ topics: [{ topic: "orders", numPartitions: 3 }] });

type Row = { partition: number; offset: number; key: string; value: string };

/** Read as a member of this group until every partition is at its end, then save the positions. */
async function readAll(group: string): Promise<Row[]> {
  const seen: Row[] = [];
  const c = kafka.consumer({
    kafkaJS: {
      groupId: group,                          //@ The place of the reader is stored under this name.
      fromBeginning: true,                     //@ A group without a saved place starts at the oldest event and not at the newest.
      autoCommit: false,                       //@ We decide ourselves when the place is saved.
    },
  });
  await c.connect();
  await c.subscribe({ topic: "orders" });
  await c.run({
    eachMessage: async ({ partition, message }) => {
      seen.push({ partition, offset: Number(message.offset), key: String(message.key), value: String(message.value) });
    },
  });
  while (c.assignment().length < 3) await sleep(50);           // the group gives us the partitions
  const ends = await admin.fetchTopicOffsets("orders");
  const saved = new Map((await c.committed()).map(p => [p.partition, Number(p.offset ?? 0)]));
  //@ The distance between the end of a partition and the saved place is what is still to come.
  const count = ends.reduce((sum, end) => sum + Number(end.high) - (saved.get(end.partition) ?? 0), 0);
  while (seen.length < count) await sleep(20);
  //@ Save the place of this group in the broker.
  if (count > 0) await c.commitOffsets();
  await c.disconnect();
  return seen.sort((a, b) => a.partition - b.partition || a.offset - b.offset);
}

async function write(events: string[]): Promise<void> {
  const p = kafka.producer({ partitioner: "consistent_random" });
  await p.connect();
  const messages = events.map(event => {
    const [order, what] = event.split(" ");
    return { key: order, value: what };        //@ The key decides which partition gets the event.
  });
  //@ send comes back when the broker has answered for all of them.
  await p.send({ topic: "orders", messages });         // wait until the broker has everything
  await p.disconnect();
}

await write(["A placed", "B placed", "C placed", "A paid", "B paid", "A sent", "C cancelled", "B sent"]);

console.log("partition  offset  key  event");
for (const { partition, offset, key, value } of await readAll("invoices")) {
  console.log(`${String(partition).padStart(9)}  ${String(offset).padStart(6)}  ${key.padEnd(3)}  ${value}`);
}

console.log("invoices reads again:   ", (await readAll("invoices")).length, "events");
console.log("statistics starts late: ", (await readAll("statistics")).length, "events");
await write(["A returned"]);
console.log("invoices, after one more:", (await readAll("invoices")).map(Object.values));
await admin.disconnect();
