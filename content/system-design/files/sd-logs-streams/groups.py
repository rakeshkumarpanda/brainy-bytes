# 5.1 Logs, Kafka and brokers
# Program "groups.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# One group of consumers on four partitions: who reads what, and what a crash repeats.
import os
import subprocess
import sys
import time

from confluent_kafka import Consumer, Producer
from confluent_kafka.admin import AdminClient, NewTopic

KAFKA = os.environ.get("SD_KAFKA", "localhost:9092")


def member():
    c = Consumer({"bootstrap.servers": KAFKA, "group.id": "invoices", "auto.offset.reset": "earliest",
                  "enable.auto.commit": False, "session.timeout.ms": 6000})
    c.subscribe(["orders"])
    return c


def take(c, count):
    got = []
    while len(got) < count:
        m = c.poll(0.5)
        if m is not None and not m.error():
            got.append(m)
    return got


if sys.argv[1:] == ["crash"]:                       # this part runs in a process of its own
    c = member()
    c.poll(0)
    first = take(c, 3)
    print("worker 1 handles", [m.value().decode() for m in first], flush=True)
    c.commit(message=first[1], asynchronous=False)  # the position after the second event is saved
    os._exit(1)                                     # power failure: no goodbye to the broker

admin = AdminClient({"bootstrap.servers": KAFKA})
admin.create_topics([NewTopic("orders", num_partitions=4)])["orders"].result()

team = []
for size in (1, 2, 4, 5):
    while len(team) < size:
        team.append(member())
    want = sorted(4 // size + (i < 4 % size) for i in range(size))
    while sorted(len(c.assignment()) for c in team) != want:
        for c in team:
            c.poll(0.05)
    print(f"{size} in the group, partitions for each:", sorted((len(c.assignment()) for c in team), reverse=True), flush=True)
for c in team:
    c.close()

p = Producer({"bootstrap.servers": KAFKA})
for n in range(1, 7):
    p.produce("orders", value=f"event {n}", partition=0)
p.flush()
subprocess.run([sys.executable, __file__, "crash"])
start = time.time()
c = member()
print("worker 2 handles", [m.value().decode() for m in take(c, 4)])
print(f"worker 2 had to wait about {round((time.time() - start) / 3) * 3} seconds")
c.close()
