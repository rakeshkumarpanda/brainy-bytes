# 4.4 Consensus, leases and coordination
# Program "fence.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A lock with a time limit, a worker that is really frozen, and a storage that can or cannot count.
import multiprocessing
import os
import signal
import time

import redis

db = redis.Redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)

GET_LOCK = """
if redis.call('SET', KEYS[1], ARGV[1], 'NX', 'PX', ARGV[2]) then
  return redis.call('INCR', 'token')
end
return 0
"""
CHECKED_WRITE = """
local newest = tonumber(redis.call('HGET', KEYS[1], 'token') or '0')
if tonumber(ARGV[1]) < newest then return 0 end
redis.call('HSET', KEYS[1], 'token', ARGV[1], 'text', ARGV[2])
return 1
"""


def worker(name, checked, ready):
    token = db.eval(GET_LOCK, 1, "lock", name, 300)     # the lock lives for 300 ms
    ready.send(token)
    if not token:
        ready.send("no lock, no write")
        return
    time.sleep(0.05)                                    # prepare the new text
    text = f"written by {name}"
    if checked:
        ok = db.eval(CHECKED_WRITE, 1, "file", token, text)
    else:
        ok = db.hset("file", "text", text) >= 0
    ready.send("saved" if ok else "refused")


def story(checked):
    db.flushdb()
    pipes, workers = {}, {}
    for name in ("Asha", "Bilal"):
        pipes[name], end = multiprocessing.Pipe()
        workers[name] = multiprocessing.Process(target=worker, args=(name, checked, end))
    workers["Asha"].start()
    print("   Asha gets the lock, token", pipes["Asha"].recv())
    os.kill(workers["Asha"].pid, signal.SIGSTOP)        # frozen between two lines of her program
    time.sleep(0.5)
    print("   Asha is frozen, and her lock has run out:", db.get("lock") is None)
    workers["Bilal"].start()
    print("   Bilal gets the lock, token", pipes["Bilal"].recv())
    print("   Bilal's write:", pipes["Bilal"].recv())
    os.kill(workers["Asha"].pid, signal.SIGCONT)
    print("   Asha wakes up, her write:", pipes["Asha"].recv())
    for w in workers.values():
        w.join()
    print("   the file says:", db.hget("file", "text"))


multiprocessing.set_start_method("fork")
print("storage that takes everything")
story(False)
print("storage that remembers the highest token")
story(True)
