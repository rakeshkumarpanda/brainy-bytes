//@note The script runs inside Redis, so it is the same text in every language. scriptLoad sends it once, and evalSha then sends only its short fingerprint.
// Who is online? Every device sends a sign of life each 10 seconds. Redis keeps the last one of each device.
import { createClient } from "redis";

const redis = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await redis.connect();
//@ The patience is two and a half pauses, so one lost sign does no harm.
const BEAT = 10, GRACE = 25;                                // a device may miss one beat and still counts as here
//@ The script looks for all devices with an old last sign in one step, because the set is sorted by the time.
//@ Then it counts the devices of the person. Only when the last one is gone, the person is gone.
const SWEEP = await redis.scriptLoad(`
-- remove devices that were silent too long, and tell which people have no device left
local gone, dead = {}, redis.call('ZRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])
for _, device in ipairs(dead) do
  redis.call('ZREM', KEYS[1], device)
  local person = string.match(device, '^[^/]+')
  if redis.call('HINCRBY', KEYS[2], person, -1) == 0 then
    redis.call('HDEL', KEYS[2], person)
    gone[#gone + 1] = person
  end
end
return gone
`);

const second = (now: number) => String(now).padStart(4);

async function beat(device: string, now: number): Promise<void> {
  //@ ZADD answers 1 for a new entry and 0 for a renewed one, so we know whether this is a change.
  if (await redis.zAdd("seen", { value: device, score: now })) {      // 1 when the device is new
    const person = device.split("/")[0];
    if ((await redis.hIncrBy("devices", person, 1)) === 1) {
      console.log(`${second(now)} s  ${person} comes online with ${device}`);
    }
  }
}

async function sweep(now: number): Promise<void> {
  const gone = await redis.evalSha(SWEEP, { keys: ["seen", "devices"], arguments: [String(now - GRACE)] });
  for (const person of gone as string[]) console.log(`${second(now)} s  ${person} goes offline`);
}

// the seconds in which a device sends nothing
const silent: Record<string, [from: number, to: number]> = { "ben/phone": [20, 35], "asha/phone": [30, 999], "asha/laptop": [60, 999] };
for (let now = 0; now <= 120; now++) {                      // we play two minutes, second by second
  if (now % BEAT === 0) {
    for (const device of ["asha/phone", "asha/laptop", "ben/phone"]) {
      const [from, to] = silent[device];
      if (now < from || now >= to) await beat(device, now);
    }
  }
  if (now % 5 === 0) await sweep(now);
  if (now === 34) {
    console.log("  34 s  Ben is in a tunnel, last sign", await redis.zScore("seen", "ben/phone"), "s, still shown as online");
  }
}
console.log("online at the end:", await redis.hKeys("devices"));
await redis.close();
