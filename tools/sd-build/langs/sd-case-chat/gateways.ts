//@note In the package redis a client that has subscribed can only listen, so each gateway gets a client of its own. The method destroy cuts its line at once, as a crash would do.
// Finding the phones of a group on a real Redis: a table of sessions, one call for each gateway, and a gateway that dies.
import { setTimeout as sleep } from "node:timers/promises";
import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
const GATES = ["g1", "g2", "g3", "g4"];
const members = Array.from({ length: 200 }, (_, i) => ({             // 200 members on 4 gateways
  user: `u${i + 1}`,
  gate: `g${(i + 1) % 4 + 1}`,
  offline: (i + 1) % 5 === 0,
}));
const log: string[] = [];                                            // the log of the chat, stored once

async function connect(user: string, gate: string): Promise<void> {
  //@ A session ends after 400 ms unless it is renewed. In real life it would be about a minute.
  await r.set(`where:${user}`, gate, { expiration: { type: "PX", value: 400 } });       // a session is a promise with an end
}

const lines = await Promise.all(GATES.map(async (gate) => {
  const line = createClient({ url: r.options.url });
  await line.connect();
  await line.subscribe(gate, () => {});
  return line;
}));
for (const { user, gate, offline } of members) {
  if (!offline) await connect(user, gate);
}

async function send(text: string): Promise<void> {
  log.push(text);
  //@ The sessions of all members are fetched in one question.
  const where = await r.mGet(members.map((m) => `where:${m.user}`));           // one question for all members
  let reached = 0, calls = 0;
  for (const gate of GATES) {
    const users = where.filter((g) => g === gate).length;
    if (users === 0) continue;
    calls += 1;
    //@ The answer is the number of listeners. Zero means that the gateway is gone.
    const listeners = await r.publish(gate, JSON.stringify({ n: log.length, text, users }));
    if (listeners > 0) reached += users;
    else console.log(`    nobody listens on ${gate}: ${users} phones wait for their next connection`);
  }
  const asleep = where.filter((gate) => gate === null).length;
  console.log(`  no. ${log.length}: 1 write, ${calls} calls, ${reached} phones reached, ${asleep} get a push`);
}

console.log("all four gateways are up");
await send("Dinner at eight?");
console.log("gateway 2 dies, and its sessions are still in the table");
//@ Gateway 2 dies. Its sessions stay in the table for a moment.
lines[1].destroy();
await sleep(50);
await send("Or at nine?");
console.log("a moment later the old sessions have ended, and the living gateways have renewed theirs");
await sleep(450);
for (const { user, gate, offline } of members) {
  if (!offline && gate !== "g2") await connect(user, gate);
}
await send("Fine, nine.");
console.log("the phones of gateway 2 connect to gateway 3 and ask for everything after no. 1");
const back = members.filter((m) => m.gate === "g2" && !m.offline);
//@ The phones come back on another gateway, with the last number that they have.
for (const { user } of back) await connect(user, "g3");
console.log(`  ${back.length} phones get`, log.slice(1));
await send("See you!");
for (const line of [lines[0], lines[2], lines[3]]) line.destroy();
await r.close();
