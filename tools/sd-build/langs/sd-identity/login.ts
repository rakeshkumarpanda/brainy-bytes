//@note The package @node-rs/argon2 uses Argon2id if you do not name a method, and verify answers with true or false instead of an exception.
// A login that does not talk too much. Unknown names cost the same time, and guesses are counted for each account and address.
import { hash, verify } from "@node-rs/argon2";
import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
const COSTS = { memoryCost: 19 * 1024, timeCost: 2, parallelism: 1 };
const users = new Map([["asha", await hash("tea-and-rain-7", COSTS)]]);
//@ A hash for all names that do not exist. It costs as much as a real check.
const NOBODY = await hash("a password that belongs to nobody", COSTS);
const SAME = "Name or password is wrong.";

async function failure(key: string, seconds: number): Promise<void> {
  //@ The first failure starts a clock of 15 minutes. After that, the counter is gone.
  if (await r.incr(key) === 1) await r.expire(key, seconds);    // the count forgets itself
}

async function login(name: string, password: string, address: string): Promise<[status: number, words: string]> {
  const pair = `fail:${name}:${address}`, from = `fail:from:${address}`;
  //@ Look at both counters before the expensive hash, so that guessing does not cost you computing time.
  if (Number(await r.get(pair)) >= 5 || Number(await r.get(from)) >= 20) {
    return [429, "Too many tries. Please wait a few minutes."];
  }
  const stored = users.get(name) ?? NOBODY;                     // unknown names are checked against nobody's password
  //@ Even if somebody finds the password of nobody, nobody has no account.
  const good = await verify(stored, password) && users.has(name);
  if (!good) {
    await failure(pair, 900);
    await failure(from, 900);
    return [401, SAME];
  }
  await r.del(pair);
  return [200, "Welcome."];
}

async function time(name: string): Promise<number> {
  const start = performance.now();
  for (let i = 0; i < 5; i++) await login(name, "wrong", `test-${name}-${i}`);
  return performance.now() - start;
}

console.log("right password:   ", ...await login("asha", "tea-and-rain-7", "203.0.113.5"));
console.log("wrong password:   ", ...await login("asha", "nope", "203.0.113.5"));
console.log("unknown name:     ", ...await login("zoe", "nope", "203.0.113.5"));
const ratio = await time("asha") / await time("zoe");
console.log("the times differ by less than half:", 0.5 < ratio && ratio < 2);

let answers: number[] = [];
for (let i = 0; i < 7; i++) answers.push((await login("asha", `guess ${i}`, "198.51.100.9"))[0]);
console.log("seven guesses from one address:", `[${answers.join(", ")}]`);
console.log("Asha herself, from her own home:", ...await login("asha", "tea-and-rain-7", "203.0.113.5"));

answers = [];
for (let i = 0; i < 22; i++) answers.push((await login(`user${i}`, "sunshine", "198.51.100.77"))[0]);
const count = (status: number) => answers.filter((answer) => answer === status).length;
console.log("one password, 22 names, one address:", count(401), "refused,", count(429), "stopped");
await r.close();
