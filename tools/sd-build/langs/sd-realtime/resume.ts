//@note The number of a stream entry is a text such as 4-0. parseInt reads the part before the dash. The script runs inside Redis, so it is the same text in every language.
// Numbers and a short memory: a client that was away for a moment gets exactly what it missed.
import { createClient } from "redis";

const redis = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await redis.connect();
//@ The drawer holds five events. Real systems choose some minutes.
const KEEP = 5;                                             // the memory for each user: the last 5 events
//@ INCR gives the next number of this user, and XADD stores the event under it.
const ADD = await redis.scriptLoad(`
local n = redis.call('INCR', KEYS[1])                          -- the next number of this user
redis.call('XADD', KEYS[2], 'MAXLEN', ARGV[2], n .. '-0', 'text', ARGV[1])
return n
`);

async function push(user: string, text: string): Promise<void> {
  await redis.evalSha(ADD, { keys: [`seq:${user}`, `events:${user}`], arguments: [text, String(KEEP)] });
}

async function events(user: string, from: string): Promise<[number, string][]> {        // from this place in the stream on
  const entries = (await redis.xRange(`events:${user}`, from, "+")) ?? [];
  return entries.map(({ id, message }) => [parseInt(id, 10), message.text]);
}

async function resume(user: string, last: number): Promise<[verdict: string, missed: [number, string][]]> {
  const newest = Number((await redis.get(`seq:${user}`)) ?? 0);
  //@ The client knows more than we do. That happens when the server has lost its data and began to count again.
  if (last > newest) return ["unknown number, load everything", []];
  const [oldest] = await events(user, "-");
  //@ The first one she needs is older than the oldest we have.
  if (last < newest && oldest[0] > last + 1) return ["too long away, load everything", []];
  //@ The round bracket means: greater than this number, without it.
  return ["resumed", await events(user, `(${last}-0`)];     // everything after the last number
}

for (const text of ["hello", "are you there", "see you at 8"]) await push("asha", text);
console.log("Asha has seen up to number 3, then her line breaks");
for (const text of ["bring tea", "and cups"]) await push("asha", text);
console.log("back after a short tunnel:", ...(await resume("asha", 3)));
console.log("nothing was missed:       ", ...(await resume("asha", 5)));
for (let i = 6; i < 13; i++) await push("asha", `message ${i}`);
console.log("back after a long flight: ", ...(await resume("asha", 5)));
console.log("events in memory:", (await events("asha", "-")).map(([number]) => number));
console.log("a number from nowhere:    ", ...(await resume("asha", 99)));
await redis.close();
