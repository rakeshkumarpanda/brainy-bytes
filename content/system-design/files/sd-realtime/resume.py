# 6.2 Realtime: long polling, SSE, WebSockets and presence
# Program "resume.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Numbers and a short memory: a client that was away for a moment gets exactly what it missed.
import os

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
KEEP = 5                                                       # the memory for each user: the last 5 events

ADD = r.register_script("""
local n = redis.call('INCR', KEYS[1])                          -- the next number of this user
redis.call('XADD', KEYS[2], 'MAXLEN', ARGV[2], n .. '-0', 'text', ARGV[1])
return n
""")


def push(user, text):
    return ADD(keys=[f"seq:{user}", f"events:{user}"], args=[text, KEEP])


def resume(user, last):
    newest = int(r.get(f"seq:{user}") or 0)
    if last > newest:
        return "unknown number, load everything", []
    oldest = r.xrange(f"events:{user}", count=1)
    if last < newest and int(oldest[0][0].split("-")[0]) > last + 1:
        return "too long away, load everything", []
    missed = r.xrange(f"events:{user}", min=f"({last}-0")      # everything after the last number
    return "resumed", [(int(i.split("-")[0]), e["text"]) for i, e in missed]


for text in ("hello", "are you there", "see you at 8"):
    push("asha", text)
print("Asha has seen up to number 3, then her line breaks")
for text in ("bring tea", "and cups"):
    push("asha", text)
print("back after a short tunnel:", *resume("asha", 3))
print("nothing was missed:       ", *resume("asha", 5))
for i in range(6, 13):
    push("asha", f"message {i}")
print("back after a long flight: ", *resume("asha", 5))
print("events in memory:", [i.split("-")[0] for i, _ in r.xrange("events:asha")])
print("a number from nowhere:    ", *resume("asha", 99))
