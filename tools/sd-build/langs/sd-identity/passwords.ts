//@note The package @node-rs/argon2 uses Argon2id if you do not name a method, and it does the hashing on another thread, so other requests go on during an await. The function parseOptions reads the costs from a stored text, and we compare them with ours.
// Passwords in Argon2id: store, check, and move an old account to the stronger form when its owner logs in.
import { hash as sha, timingSafeEqual } from "node:crypto";
import { hash, parseOptions, verify } from "@node-rs/argon2";

//@ The smallest costs that OWASP recommends. Raise them until a login takes as long as you can afford.
const COSTS = { memoryCost: 19 * 1024, timeCost: 2, parallelism: 1 };       // 19 MiB, two rounds, one lane
const old = "sha1$" + sha("sha1", "tea-and-rain-7");                        // how this company stored it in 2009
const weak = await hash("river-stone-42", { memoryCost: 8 * 1024, timeCost: 1, parallelism: 1 });
const users = new Map([["asha", old], ["ben", weak]]);

function needsRehash(stored: string): boolean {
  if (stored.startsWith("sha1$")) return true;
  const { memoryCost, timeCost, parallelism } = parseOptions(stored);
  return memoryCost !== COSTS.memoryCost || timeCost !== COSTS.timeCost || parallelism !== COSTS.parallelism;
}

async function check(name: string, password: string): Promise<boolean> {
  const stored = users.get(name) ?? "";
  const good = stored.startsWith("sha1$")
    //@ Compares without stopping at the first difference, so the time tells nothing.
    ? timingSafeEqual(Buffer.from(stored.slice(5), "hex"), sha("sha1", password, "buffer"))
    //@ Reads salt and costs from the stored text, hashes again and compares.
    : await verify(stored, password);                                       // salt and costs stand inside the stored text
  if (good && needsRehash(stored)) {
    //@ The only moment in which an old entry can be made stronger.
    users.set(name, await hash(password, COSTS));                           // now we know the password, so use the moment
    console.log(`   ${name}: moved to the new form`);
  }
  return good;
}

console.log("the parts of a stored password:", (await hash("anything", COSTS)).split("$").slice(1, 4));
const [a, b] = [await hash("same", COSTS), await hash("same", COSTS)];
console.log("the same password twice gives the same text:", a === b, "| both can be checked:", await verify(a, "same"), await verify(b, "same"));
for (const [name, password] of [["asha", "wrong"], ["asha", "tea-and-rain-7"], ["asha", "tea-and-rain-7"], ["ben", "river-stone-42"]]) {
  const good = await check(name, password);
  const [first, second] = (users.get(name) ?? "").split("$");
  console.log(name, "->", good, "| stored as", first || second);
}

let start = performance.now();
for (let i = 0; i < 200_000; i++) sha("sha1", `guess${i}`, "buffer");
const fast = (performance.now() - start) / 200_000;
start = performance.now();
for (let i = 0; i < 10; i++) await hash("guess", COSTS);
const slow = (performance.now() - start) / 10;
console.log("Argon2id costs at least 10,000 times as much as SHA-1 here:", slow / fast > 10_000);
console.log("and one login still takes less than half a second:", slow < 500);
