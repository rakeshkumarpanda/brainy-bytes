// 5.1 Logs, Kafka and brokers
// Program "inside" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install @confluentinc/kafka-javascript.
// Run it with node inside.ts (Node.js 22.18 or newer).

// What a partition is on the disk, and what sending in batches is worth.
import { execFileSync } from "node:child_process";
import { readdirSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { KafkaJS } from "@confluentinc/kafka-javascript";

const KAFKA = process.env.SD_KAFKA ?? "localhost:9092";
const HOME = process.env.SD_KAFKA_HOME ?? `${homedir()}/kafka`;
const kafka = new KafkaJS.Kafka({ kafkaJS: { brokers: [KAFKA], logLevel: KafkaJS.logLevel.NOTHING } });
const admin = kafka.admin();
await admin.connect();
await admin.createTopics({
  topics: [
    { topic: "views", numPartitions: 1, configEntries: [{ name: "segment.bytes", value: "4194304" }] },   //@ Small files of 4 MB, so that we get to see several.
    { topic: "single", numPartitions: 1 },
  ],
});
await admin.disconnect();
const event = { value: '{"page": "/product/88", "user": "u-1042", "country": "IN", "ms": 1735123456789}'.padEnd(100) };
const text = (n: number) => Math.round(n).toLocaleString("en-US");

let p = kafka.producer({ "linger.ms": 5, "queue.buffering.max.messages": 200_000 });
await p.connect();
let start = performance.now();
await p.send({ topic: "views", messages: new Array(100_000).fill(event) });
const together = 100_000 / (performance.now() - start) * 1000;
await p.disconnect();

p = kafka.producer({ "linger.ms": 0 });
await p.connect();
start = performance.now();
for (let n = 0; n < 2_000; n++) {
  await p.send({ topic: "single", messages: [event] });       // wait for the answer after each single event
}
const alone = 2_000 / (performance.now() - start) * 1000;
await p.disconnect();
console.log(`one by one ${text(alone)} per second, in batches ${text(together)} per second`);

const tool = (name: string, ...args: string[]) =>
  execFileSync(`${HOME}/bin/${name}`, args, { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"], maxBuffer: 1 << 28 });
const answer = tool("kafka-log-dirs.sh", "--bootstrap-server", KAFKA, "--describe", "--topic-list", "views");
const folder = JSON.parse(answer.split("\n").find(line => line.startsWith("{"))!).brokers[0].logDirs[0].logDir;
for (const name of readdirSync(`${folder}/views-0`).sort()) {
  if (/\.(log|index)$/.test(name)) {
    console.log(`${name.padEnd(28)} ${text(statSync(`${folder}/views-0/${name}`).size).padStart(10)} bytes`);
  }
}
const dump = tool("kafka-dump-log.sh", "--files", `${folder}/views-0/00000000000000000000.log`);
console.log(dump.match(/baseOffset: \d+ lastOffset: \d+ count: \d+/g)![1]);
