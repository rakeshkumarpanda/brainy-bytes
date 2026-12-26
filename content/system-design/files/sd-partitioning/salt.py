# 3.6 Partitioning and sharding
# Program "salt.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

import hashlib
from collections import Counter

def machine(key, machines=8):
    return int(hashlib.md5(key.encode()).hexdigest(), 16) % machines

# writes in one second: 7,000 for ordinary channels, one each, and 3,000 for one channel with a famous match
ordinary = [f"channel-{i}" for i in range(7000)]
LIMIT = 2000                                   # what one machine can take in a second

for pieces in (1, 4, 16, 64):
    load = Counter(machine(c) for c in ordinary)
    for n in range(3000):
        load[machine(f"final#{n % pieces}")] += 1
    touched = len({machine(f"final#{p}") for p in range(pieces)})
    top = max(load.values())
    print(f"{pieces:3d} pieces: fullest machine {top:5d} writes {'too much' if top > LIMIT else 'fine    '}",
          f"reading the channel asks {pieces} keys on {touched} machines")
