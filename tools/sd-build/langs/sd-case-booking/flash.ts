//@note The forty workers are async functions, each with a connection of its own. No lock is needed around the list of buyers, since Node.js runs one piece of JavaScript at a time.
// A flash sale: 5,000 people, 100 phones, one real Redis. First the careless way, then one script that cannot be interrupted.
import { createClient } from "redis";

async function connect() {
  const line = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
  await line.connect();
  return line;
}

type Redis = Awaited<ReturnType<typeof connect>>;
type Way = (line: Redis, buyer: string) => Promise<string>;

const r = await connect();
const TAKE = await r.scriptLoad(`
//@ One phone for each person, also when somebody presses twice.
if redis.call('SISMEMBER', KEYS[2], ARGV[1]) == 1 then return 'already' end
//@ Look at the stock.
if tonumber(redis.call('GET', KEYS[1])) < 1 then return 'sold out' end
//@ Lower it. Nobody can have come between these two lines.
redis.call('DECR', KEYS[1])
redis.call('SADD', KEYS[2], ARGV[1])
//@ The order is safe in the stream before the buyer hears yes.
redis.call('XADD', KEYS[3], '*', 'buyer', ARGV[1])
return 'yes'
`);

async function careless(line: Redis, buyer: string): Promise<string> {
  //@ The careless way: two commands, and a gap between them.
  if (Number(await line.get("stock")) > 0) {                   // others look at the same moment
    await line.decr("stock");
    await line.xAdd("orders", "*", { buyer });
    return "yes";
  }
  return "sold out";
}

async function script(line: Redis, buyer: string): Promise<string> {
  return String(await line.evalSha(TAKE, { keys: ["stock", "buyers", "orders"], arguments: [buyer] }));
}

async function sale(way: Way, buyers: string[]): Promise<string[]> {
  await r.flushAll();
  await r.set("stock", 100);
  const answers: string[] = [], line = buyers.values();
  const crowd = await Promise.all(Array.from({ length: 40 }, connect));

  async function worker(con: Redis): Promise<void> {
    for (const buyer of line) answers.push(await way(con, buyer));   // all workers take from the same line
  }

  await Promise.all(crowd.map(worker));
  await Promise.all(crowd.map((con) => con.close()));
  return answers;
}

const people = Array.from({ length: 5000 }, (_, n) => `p${n}`);
await sale(careless, people);
console.log("careless: more than 100 phones sold?", await r.xLen("orders") > 100, "  stock below zero?", Number(await r.get("stock")) < 0);

const answers = await sale(script, [...people, ...people.slice(0, 300)]);   // 300 people press twice
const count = (text: string) => answers.filter((a) => a === text).length;
console.log("script:   sold", await r.xLen("orders"), "  stock", await r.get("stock"), "  answers:",
  { "yes": count("yes"), "sold out": count("sold out") }, "  different buyers", await r.sCard("buyers"));
console.log("asked again:", await script(r, await r.sRandMember("buyers") ?? ""));

const first = (await r.xRange("orders", "-", "+", { COUNT: 1 }))?.[0];
console.log("the first order waits in the stream:", first?.message.buyer.startsWith("p"), "and", await r.xLen("orders"), "orders are ready for the workers");
await r.close();
