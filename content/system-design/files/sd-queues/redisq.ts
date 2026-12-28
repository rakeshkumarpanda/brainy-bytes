// 2.5 Queues and async work
// Program "redisq" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node redisq.ts (Node.js 22.18 or newer).

// A queue on a real Redis stream: receive, acknowledge, a crashed worker, and a message that never works.
import { setTimeout as sleep } from "node:timers/promises";
import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
const QUEUE = "mail", TEAM = "senders", DEAD = "mail:dead";
const VISIBILITY = 300;               // milliseconds a worker may be silent before others may take its message
const MAX_TRIES = 3;
await r.xGroupCreate(QUEUE, TEAM, "0", { MKSTREAM: true });
for (const text of ["welcome asha", "welcome ben", "BROKEN {{name}}", "welcome chen"]) {
  await r.xAdd(QUEUE, "*", { text });
}

type Message = { id: string; text: string };

// First a message whose worker went silent, else a new one.
async function receive(worker: string): Promise<Message | null> {
  const claimed = await r.xAutoClaim(QUEUE, TEAM, worker, VISIBILITY, "0", { COUNT: 1 });
  const old = claimed.messages[0];
  if (old) return { id: old.id, text: old.message.text };
  const streams = await r.xReadGroup(TEAM, worker, { key: QUEUE, id: ">" }, { COUNT: 1 });
  const fresh = streams?.[0].messages[0];
  return fresh ? { id: fresh.id, text: fresh.message.text } : null;
}

async function work(worker: string): Promise<boolean> {
  const message = await receive(worker);
  if (message === null) return false;
  const { id, text } = message;
  const tries = (await r.xPendingRange(QUEUE, TEAM, id, id, 1))[0].deliveriesCounter;
  if (tries > MAX_TRIES) {
    await r.xAdd(DEAD, "*", { text, tries: String(tries - 1) });
    await r.xAck(QUEUE, TEAM, id);
    console.log(`${worker}: '${text}' failed ${tries - 1} times, moved to the dead letter queue`);
  } else if (text.includes("{{")) {
    console.log(`${worker}: '${text}' try ${tries} fails, no ack`);
  } else {
    await r.xAck(QUEUE, TEAM, id);
    console.log(`${worker}: '${text}' sent on try ${tries}, ack`);
  }
  return true;
}

const pending = async () => (await r.xPending(QUEUE, TEAM)).pending;

const first = await receive("ana");
console.log(`ana: takes '${first?.text}' and crashes before the ack`);
console.log("messages without an ack:", await pending());
while (await work("bo"));
console.log("bo: nothing to do");
while ((await pending()) > 0) {
  await sleep(VISIBILITY + 50);       // silent messages become visible again
  while (await work("bo"));
}
console.log("without an ack:", await pending(), "  in the dead letter queue:", await r.xLen(DEAD));
await r.close();
