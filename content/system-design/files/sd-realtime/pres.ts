// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Program "pres" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node pres.ts (Node.js 22.18 or newer).

// Who is online? Every device sends a sign of life each 10 seconds. Redis keeps the last one of each device.
import { createClient } from "redis";

const redis = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await redis.connect();
const BEAT = 10, GRACE = 25;                                // a device may miss one beat and still counts as here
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
