# 2.6 Rate limiting and load shedding
# Program "drill.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Two parts of the drill: fewer trips to Redis with small loans of tokens, and what happens when Redis is gone.
import os
import time

import redis
from redis.backoff import NoBackoff
from redis.retry import Retry

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"))
LIMIT = 1000                                              # requests per minute for one customer


class Server:
    """An app server that borrows tokens in packets and spends them from its own memory."""
    def __init__(self, packet):
        self.packet, self.mine, self.trips = packet, 0, 0

    def allow(self, customer):
        if self.mine == 0:
            self.trips += 1
            taken = r.incrby(f"minute:{self.packet}:{customer}", self.packet)
            self.mine = max(0, min(self.packet, LIMIT - (taken - self.packet)))
        if self.mine > 0:
            self.mine -= 1
            return True
        return False


print("packet   allowed of 990   trips to Redis   tokens left unused in servers")
for packet in (1, 10, 100):
    fleet = [Server(packet) for _ in range(8)]
    allowed = sum(fleet[i % 8].allow("asha") for i in range(990))
    print(f"{packet:6d} {allowed:16d} {sum(s.trips for s in fleet):16d} {sum(s.mine for s in fleet):16d}")

gone = redis.Redis(port=1, socket_connect_timeout=0.05, socket_timeout=0.05, retry=Retry(NoBackoff(), 0))


def guarded(customer):
    try:
        return gone.incr(f"minute:{customer}") <= LIMIT, "decided by Redis"
    except redis.exceptions.RedisError as e:
        return True, "let through, " + type(e).__name__        # fail open, and count it for the alarm


start = time.perf_counter()
print("Redis is gone:", *guarded("asha"), "  in less than 60 ms:", time.perf_counter() - start < 0.06)
