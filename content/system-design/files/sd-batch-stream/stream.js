// 5.4 Batch and stream processing
// Program "stream" in JavaScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install @confluentinc/kafka-javascript pg.
// Run it with node stream.js (Node.js 22 or newer).

// A stream job on a real Kafka: sums per minute of event time. It is killed twice and must still be right.
import { fork } from "node:child_process";
import { once } from "node:events";
import { KafkaJS, RdKafka } from "@confluentinc/kafka-javascript";
import pg from "pg";

const KAFKA = process.env.SD_KAFKA ?? "localhost:9092";
const PARTITIONS = 2, SLACK = 8;                            // an event may be 8 seconds late in its partition

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();

/** Gives the events of one partition one after another, from a place up to the end. */
async function* readFrom(partition, offset) {
  const c = new RdKafka.KafkaConsumer({
    "bootstrap.servers": KAFKA, "group.id": "job", "enable.auto.commit": false, "enable.partition.eof": true,
  }, {});
  let end = false;
  c.on("partition.eof", () => { end = true; });
  c.connect();
  await once(c, "ready");
  c.assign([{ topic: "sales", partition, offset }]);
  c.setDefaultConsumeTimeout(100);
  while (!end) {
    yield* await new Promise((resolve, reject) =>
      c.consume(500, (error, messages) => (error ? reject(error) : resolve(messages))));
  }
  c.disconnect();
  await once(c, "disconnected");
}

/** Read, add up, and every 200 events write a checkpoint: state, places and results. */
async function job(safe, dieAfter) {
  const { rows } = await db.query("SELECT state FROM checkpoint");
  const s = rows[0]?.state ?? { place: {}, seen: {}, open: {} };
  const readers = Array.from({ length: PARTITIONS }, (_, p) => readFrom(p, s.place[p] ?? 0));
  let done = 0;
  await db.query("BEGIN");

  async function close(mark) {
    for (const w of Object.keys(s.open).filter(w => Number(w) + 60 <= mark)) {
      await db.query("INSERT INTO result VALUES ($1, $2) ON CONFLICT (minute) DO UPDATE SET rupees = result.rupees + excluded.rupees",
        [Number(w), s.open[w]]);
      delete s.open[w];
    }
    if (!safe) await db.query("COMMIT; BEGIN");             // results at once, state later: two moments
  }

  for (let reader = readers.shift(); reader; reader = readers.shift()) {     // the partitions take turns
    const { value: message, done: atEnd } = await reader.next();
    if (atEnd) continue;                                    // this partition has nothing more
    readers.push(reader);
    const event = JSON.parse(String(message.value));
    const p = message.partition, w = event.at - event.at % 60;
    s.open[w] = (s.open[w] ?? 0) + event.rupees;
    s.seen[p] = Math.max(s.seen[p] ?? 0, event.at);
    s.place[p] = message.offset + 1;
    const seen = Object.values(s.seen);
    if (seen.length === PARTITIONS) await close(Math.min(...seen) - SLACK);  // the watermark: the slowest partition decides
    done += 1;
    if (done === dieAfter) process.kill(process.pid, "SIGKILL");
    if (done % 200 === 0) await save(s);
  }
  await close(Infinity);
  await save(s);
}

async function save(s) {
  await db.query("DELETE FROM checkpoint");
  await db.query("INSERT INTO checkpoint VALUES ($1)", [s]);
  await db.query("COMMIT; BEGIN");                          // results, places and state become valid together
}

function mulberry32(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

async function main() {
  const kafka = new KafkaJS.Kafka({ kafkaJS: { brokers: [KAFKA], logLevel: KafkaJS.logLevel.NOTHING } });
  const admin = kafka.admin(), producer = kafka.producer();
  await Promise.all([admin.connect(), producer.connect()]);
  await admin.createTopics({ topics: [{ topic: "sales", numPartitions: PARTITIONS }] });
  const random = mulberry32(5), below = (end) => Math.floor(random() * end);
  const right = {}, messages = [];
  for (let n = 0; n < 3000; n++) {
    const at = Math.max(0, Math.floor(n / 5) - below(8)), rupees = 1 + below(99);     // up to 7 seconds out of order
    const minute = at - at % 60;
    right[minute] = (right[minute] ?? 0) + rupees;
    messages.push({ partition: n % PARTITIONS, value: JSON.stringify({ at, rupees }) });
  }
  await producer.send({ topic: "sales", messages });
  await Promise.all([admin.disconnect(), producer.disconnect()]);
  const sum = (counts) => Object.values(counts).reduce((a, b) => a + b, 0);
  console.log("a batch run over everything:", sum(right), "rupees in", Object.keys(right).length, "minutes");

  for (const how of ["careless", "safe"]) {
    await db.query("DROP TABLE IF EXISTS checkpoint, result");
    await db.query("CREATE TABLE checkpoint (state jsonb)");
    await db.query("CREATE TABLE result (minute int PRIMARY KEY, rupees int)");
    for (const dieAfter of [990, 790, 0]) {                 // two deaths, then a run to the end
      await once(fork(import.meta.filename, [how, String(dieAfter)]), "exit");
    }
    const { rows } = await db.query("SELECT minute, rupees FROM result");
    const got = Object.fromEntries(rows.map(row => [row.minute, row.rupees]));
    const wrong = Object.keys(right).filter(m => got[m] !== right[m]).map(m => {
      const off = (got[m] ?? 0) - right[m];
      return `${Number(m) / 60}: ${off > 0 ? "+" : ""}${off}`;
    });
    console.log(how.padEnd(9), sum(got), "rupees, wrong minutes:", wrong);
  }
}

if (process.argv.length > 3) await job(process.argv[2] === "safe", Number(process.argv[3]));
else await main();
await db.end();
