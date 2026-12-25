# 2.5 Queues and async work
# Program "redisq.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A queue on a real Redis stream: receive, acknowledge, a crashed worker, and a message that never works.
import os
import time

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
QUEUE, TEAM, DEAD = "mail", "senders", "mail:dead"
VISIBILITY = 300                      # milliseconds a worker may be silent before others may take its message
MAX_TRIES = 3
r.xgroup_create(QUEUE, TEAM, id="0", mkstream=True)
for text in ("welcome asha", "welcome ben", "BROKEN {{name}}", "welcome chen"):
    r.xadd(QUEUE, {"text": text})


def receive(worker):
    """First a message whose worker went silent, else a new one."""
    _, old, _ = r.xautoclaim(QUEUE, TEAM, worker, VISIBILITY, count=1)
    if old:
        return old[0]
    fresh = r.xreadgroup(TEAM, worker, {QUEUE: ">"}, count=1)
    return fresh[0][1][0] if fresh else None


def work(worker):
    message = receive(worker)
    if message is None:
        return False
    mid, body = message
    tries = r.xpending_range(QUEUE, TEAM, mid, mid, 1)[0]["times_delivered"]
    if tries > MAX_TRIES:
        r.xadd(DEAD, {"text": body["text"], "tries": tries - 1})
        r.xack(QUEUE, TEAM, mid)
        print(f"{worker}: '{body['text']}' failed {tries - 1} times, moved to the dead letter queue")
    elif "{{" in body["text"]:
        print(f"{worker}: '{body['text']}' try {tries} fails, no ack")
    else:
        r.xack(QUEUE, TEAM, mid)
        print(f"{worker}: '{body['text']}' sent on try {tries}, ack")
    return True


mid, body = receive("ana")
print(f"ana: takes '{body['text']}' and crashes before the ack")
print("messages without an ack:", r.xpending(QUEUE, TEAM)["pending"])
while work("bo"):
    pass
print("bo: nothing to do")
while r.xpending(QUEUE, TEAM)["pending"]:
    time.sleep(VISIBILITY / 1000 + 0.05)      # silent messages become visible again
    while work("bo"):
        pass
print("without an ack:", r.xpending(QUEUE, TEAM)["pending"], "  in the dead letter queue:", r.xlen(DEAD))
