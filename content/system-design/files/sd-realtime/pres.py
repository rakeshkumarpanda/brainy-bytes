# 6.2 Realtime: long polling, SSE, WebSockets and presence
# Program "pres.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Who is online? Every device sends a sign of life each 10 seconds. Redis keeps the last one of each device.
import os

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
BEAT, GRACE = 10, 25                                           # a device may miss one beat and still counts as here

SWEEP = r.register_script("""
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
""")


def beat(device, now):
    if r.zadd("seen", {device: now}):                          # 1 when the device is new
        person = device.split("/")[0]
        if r.hincrby("devices", person, 1) == 1:
            print(f"{now:4d} s  {person} comes online with {device}")


def sweep(now):
    for person in SWEEP(keys=["seen", "devices"], args=[now - GRACE]):
        print(f"{now:4d} s  {person} goes offline")


silent = {"ben/phone": range(20, 35), "asha/phone": range(30, 999), "asha/laptop": range(60, 999)}
for now in range(0, 121):                                      # we play two minutes, second by second
    if now % BEAT == 0:
        for device in ("asha/phone", "asha/laptop", "ben/phone"):
            if now not in silent[device]:
                beat(device, now)
    if now % 5 == 0:
        sweep(now)
    if now == 34:
        print("  34 s  Ben is in a tunnel, last sign", int(r.zscore("seen", "ben/phone")), "s, still shown as online")
print("online at the end:", r.hkeys("devices"))
