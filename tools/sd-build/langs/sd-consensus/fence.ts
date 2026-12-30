//@note Node.js starts the worker as a second process with fork, which runs this same file again with other arguments and gives both sides a channel for messages. A thread would not do here, because the operating system freezes a whole process.
// A lock with a time limit, a worker that is really frozen, and a storage that can or cannot count.
import { fork, type ChildProcess } from "node:child_process";
import { on, once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";
import { createClient } from "redis";

const db = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await db.connect();

const GET_LOCK = `
//@ Only if nobody has the lock, and with an end after so many milliseconds.
if redis.call('SET', KEYS[1], ARGV[1], 'NX', 'PX', ARGV[2]) then
  //@ The number goes up with every lock, in the same step as the lock itself.
  return redis.call('INCR', 'token')
end
return 0
`;
const CHECKED_WRITE = `
local newest = tonumber(redis.call('HGET', KEYS[1], 'token') or '0')
//@ The storage does the check and the write in one step, so nothing can come in between.
if tonumber(ARGV[1]) < newest then return 0 end
redis.call('HSET', KEYS[1], 'token', ARGV[1], 'text', ARGV[2])
return 1
`;

/** Runs in a process of its own and tells its parent what happens. */
async function worker(name: string, checked: boolean): Promise<void> {
  const tell = (what: unknown) => process.send?.(String(what));
  const token = await db.eval(GET_LOCK, { keys: ["lock"], arguments: [name, "300"] });    // the lock lives for 300 ms
  tell(token);
  if (!token) return void tell("no lock, no write");
  await sleep(50);                                                                        // prepare the new text
  const text = `written by ${name}`;
  const ok = checked
    ? await db.eval(CHECKED_WRITE, { keys: ["file"], arguments: [String(token), text] })
    : (await db.hSet("file", "text", text)) >= 0;
  tell(ok ? "saved" : "refused");
}

type Worker = { process: ChildProcess; hear: () => Promise<string> };

function start(name: string, checked: boolean): Worker {
  const child = fork(import.meta.filename, [name, String(checked)]);
  const messages = on(child, "message");       // keeps every message until somebody asks for it
  return { process: child, hear: async () => (await messages.next()).value![0] };
}

async function story(checked: boolean): Promise<void> {
  await db.flushDb();
  const asha = start("Asha", checked);
  console.log("   Asha gets the lock, token", await asha.hear());
  //@ The operating system freezes the process between two lines.
  asha.process.kill("SIGSTOP");                // frozen between two lines of her program
  await sleep(500);
  console.log("   Asha is frozen, and her lock has run out:", (await db.get("lock")) === null);
  const bilal = start("Bilal", checked);
  console.log("   Bilal gets the lock, token", await bilal.hear());
  console.log("   Bilal's write:", await bilal.hear());
  asha.process.kill("SIGCONT");
  console.log("   Asha wakes up, her write:", await asha.hear());
  for (const w of [asha, bilal]) if (w.process.exitCode === null) await once(w.process, "exit");
  console.log("   the file says:", await db.hGet("file", "text"));
}

const [name, checked] = process.argv.slice(2);
if (name) {
  await worker(name, checked === "true");
  process.disconnect?.();
} else {
  console.log("storage that takes everything");
  await story(false);
  console.log("storage that remembers the highest token");
  await story(true);
}
await db.close();
