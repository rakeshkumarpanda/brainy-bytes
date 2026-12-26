# 8.3 Chat and presence
# Program "gateways.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Finding the phones of a group on a real Redis: a table of sessions, one call for each gateway, and a gateway that dies.
import os
import time

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
members = {f"u{i}": f"g{i % 4 + 1}" for i in range(1, 201)}              # 200 members on 4 gateways
offline = {f"u{i}" for i in range(1, 201) if i % 5 == 0}
log = []                                                                 # the log of the chat, stored once


def connect(user, gate):
    r.set(f"where:{user}", gate, px=400)                                 # a session is a promise with an end


lines = {}
for gate in ("g1", "g2", "g3", "g4"):
    lines[gate] = r.pubsub(ignore_subscribe_messages=True)
    lines[gate].subscribe(gate)
    lines[gate].get_message(timeout=1)
for user, gate in members.items():
    if user not in offline:
        connect(user, gate)


def send(text):
    log.append(text)
    where = dict(zip(members, r.mget([f"where:{u}" for u in members])))   # one question for all members
    by_gate = {}
    for user, gate in where.items():
        if gate:
            by_gate.setdefault(gate, []).append(user)
    reached, calls = 0, 0
    for gate, users in sorted(by_gate.items()):
        calls += 1
        if r.publish(gate, f"{len(log)}|{text}|{len(users)}"):            # how many gateways listened: 1 or 0
            reached += len(users)
        else:
            print(f"    nobody listens on {gate}: {len(users)} phones wait for their next connection")
    asleep = sum(gate is None for gate in where.values())
    print(f"  no. {len(log)}: 1 write, {calls} calls, {reached} phones reached, {asleep} get a push")


print("all four gateways are up")
send("Dinner at eight?")
print("gateway 2 dies, and its sessions are still in the table")
lines["g2"].close()
time.sleep(0.05)
send("Or at nine?")
print("a moment later the old sessions have ended, and the living gateways have renewed theirs")
time.sleep(0.45)
for user, gate in members.items():
    if user not in offline and gate != "g2":
        connect(user, gate)
send("Fine, nine.")
print("the phones of gateway 2 connect to gateway 3 and ask for everything after no. 1")
back = [u for u, g in members.items() if g == "g2" and u not in offline]
for user in back:
    connect(user, "g3")
print(f"  {len(back)} phones get {log[1:]}")
send("See you!")
