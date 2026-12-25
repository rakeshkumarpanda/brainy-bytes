# 8.12 Design an LLM gateway and the path to the GPU
# Program "quota.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# One team may use 30,000 tokens in this minute. Twenty requests arrive at the same moment.
import os
import random
import threading

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
rnd = random.Random(4)
LIMIT, PROMPT, MAX = 30_000, 2_000, 1_000                       # a prompt has 2,000 tokens, an answer has 1,000 at most
answers = [rnd.randrange(50, 450) for _ in range(20)]           # what the model will really write, nobody knows it yet

reserve = r.register_script("""
local left = tonumber(redis.call('GET', KEYS[1]))
local need = tonumber(ARGV[2])
if left < need then return 0 end
redis.call('DECRBY', KEYS[1], need)
redis.call('HSET', KEYS[2], ARGV[1], need)                      -- an open loan, with the name of the request
return 1""")
settle = r.register_script("""
local lent = redis.call('HGET', KEYS[2], ARGV[1])
if not lent then return 0 end                                   -- settled before, so do nothing
redis.call('HDEL', KEYS[2], ARGV[1])
redis.call('INCRBY', KEYS[1], tonumber(lent) - tonumber(ARGV[2]))
return 1""")
KEYS = ["left:team-tea", "open:team-tea"]


def together(work):                                             # all twenty at the same moment
    ready = threading.Barrier(20)
    crew = [threading.Thread(target=lambda n=n: (ready.wait(), work(n))) for n in range(20)]
    [t.start() for t in crew]
    [t.join() for t in crew]


r.set("used", 0)
gate = threading.Barrier(20)


def careless(n):                                                # look first, count when the answer is complete
    allowed = int(r.get("used")) < LIMIT
    gate.wait()                                                 # all of them have looked, now the model works
    if allowed:
        r.incrby("used", PROMPT + answers[n])


together(careless)
print("look first, count later:  ", f"{int(r.get('used')):,} tokens used of {LIMIT:,}")

r.set(KEYS[0], LIMIT)
passed = []
together(lambda n: reserve(KEYS, [n, PROMPT + MAX]) and passed.append(n))
print("reserve the largest case: ", len(passed), "requests pass,", 20 - len(passed), "are told to wait, left:", r.get(KEYS[0]))

cost = {n: PROMPT + answers[i] for i, n in enumerate(passed)}   # the first one that passed gets the first answer
for n in passed:
    settle(KEYS, [n, cost[n]])
settle(KEYS, [passed[0], cost[passed[0]]])                      # the message comes a second time
used = sum(cost.values())
print("after settling:           ", f"used {used:,}, left {int(r.get(KEYS[0])):,}, together {used + int(r.get(KEYS[0])):,}")

waiting, more = [n for n in range(20) if n not in passed], 0
for n in waiting:
    more += reserve(KEYS, [n, PROMPT + MAX])
print("now also pass:            ", more, "more, open loans:", r.hlen(KEYS[1]))
