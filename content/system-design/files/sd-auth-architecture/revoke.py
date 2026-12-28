# 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
# Program "revoke.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Taking a right back: a version number for each user, pushed to every service, so that tokens stay checkable without questions.
import base64
import hashlib
import hmac
import json
import os
import threading
import time

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
KEY, TTL = b"only for this example", 600


def token(user, now):                                           # made by the login server
    body = base64.urlsafe_b64encode(json.dumps({"sub": user, "ver": int(r.get(f"ver:{user}") or 1), "exp": now + TTL}).encode()).decode()
    return body + "." + hmac.new(KEY, body.encode(), hashlib.sha256).hexdigest()


def revoke(user, now):
    version = r.incr(f"ver:{user}") if r.exists(f"ver:{user}") else (r.set(f"ver:{user}", 2) and 2)
    r.zadd("revoked", {user: now + TTL})                        # after that time all old tokens are dead anyway
    r.publish("revoked", json.dumps({"user": user, "ver": version}))


class Service:
    def __init__(self, listens):
        self.least, self.questions = {}, 0
        if listens:
            self.bus = r.pubsub()
            self.bus.subscribe("revoked")                       # first listen, then load, so that nothing falls between
            threading.Thread(target=self.hear, daemon=True).start()
            for user in r.zrange("revoked", 0, -1):
                self.least[user] = int(r.get(f"ver:{user}"))

    def hear(self):
        for m in self.bus.listen():
            if m["type"] == "message":
                e = json.loads(m["data"])
                self.least[e["user"]] = max(e["ver"], self.least.get(e["user"], 0))

    def check(self, t, now):
        body, seal = t.rsplit(".", 1)
        if not hmac.compare_digest(seal, hmac.new(KEY, body.encode(), hashlib.sha256).hexdigest()):
            return "401 seal"
        c = json.loads(base64.urlsafe_b64decode(body))
        if now >= c["exp"]:
            return "401 too old"
        if c["ver"] < self.least.get(c["sub"], 0):              # a look into local memory, no question over the network
            return "401 taken back"
        return "200"


deaf, orders = Service(listens=False), Service(listens=True)
time.sleep(0.2)
asha, ben = token("asha", 0), token("ben", 0)
print("minute 0   deaf:", deaf.check(asha, 0), "| listening:", orders.check(asha, 0))
revoke("asha", 60)
time.sleep(0.2)
print("minute 1   Asha is dismissed. deaf:", deaf.check(asha, 61), "| listening:", orders.check(asha, 61), "| ben:", orders.check(ben, 61))
late = Service(listens=True)
print("a service that starts now:", late.check(asha, 62))
new = token("asha", 120)
print("minute 2   she is hired again, new token:", orders.check(new, 121), "| the old one:", orders.check(asha, 121))
print("minute 10  the old one is dead anyway. deaf:", deaf.check(asha, 600))
print("entries that can be forgotten at minute 12:", r.zremrangebyscore("revoked", "-inf", 720))
