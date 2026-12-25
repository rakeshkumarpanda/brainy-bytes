# 5.4 Batch and stream processing
# Program "stream.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A stream job on a real Kafka: sums per minute of event time. It is killed twice and must still be right.
import json
import os
import random
import subprocess
import sys

import psycopg
from confluent_kafka import Consumer, KafkaError, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic

KAFKA = os.environ.get("SD_KAFKA", "localhost:9092")
db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"))
PARTITIONS, SLACK = 2, 8                                    # an event may be 8 seconds late in its partition


def job(safe, die_after=None):
    """Read, add up, and every 200 events write a checkpoint: state, places and results."""
    row = db.execute("SELECT state FROM checkpoint").fetchone()
    s = row[0] if row else {"place": {}, "seen": {}, "open": {}}
    readers = []
    for p in range(PARTITIONS):
        c = Consumer({"bootstrap.servers": KAFKA, "group.id": "job", "enable.auto.commit": False, "enable.partition.eof": True})
        c.assign([TopicPartition("sales", p, s["place"].get(str(p), 0))])
        readers.append(c)
    done = 0

    def close(mark):
        for w in [w for w in s["open"] if int(w) + 60 <= mark]:
            db.execute("INSERT INTO result VALUES (%s, %s) ON CONFLICT (minute) DO UPDATE SET rupees = result.rupees + excluded.rupees",
                       (int(w), s["open"].pop(w)))
        if not safe:
            db.commit()                                     # results at once, state later: two moments

    while readers:
        c = readers.pop(0)                                  # the partitions take turns
        m = c.poll(1)
        if m is not None and m.error() and m.error().code() == KafkaError._PARTITION_EOF:
            c.close()
            continue
        if m is None or m.error():
            readers.insert(0, c)                            # nothing yet, ask the same one again
            continue
        readers.append(c)
        event, p = json.loads(m.value()), str(m.partition())
        w = str(event["at"] - event["at"] % 60)
        s["open"][w] = s["open"].get(w, 0) + event["rupees"]
        s["seen"][p] = max(s["seen"].get(p, 0), event["at"])
        s["place"][p] = m.offset() + 1
        if len(s["seen"]) == PARTITIONS:
            close(min(s["seen"].values()) - SLACK)          # the watermark: the slowest partition decides
        done += 1
        if done == die_after:
            os._exit(1)
        if done % 200 == 0:
            save(s)
    close(float("inf"))
    save(s)


def save(s):
    db.execute("DELETE FROM checkpoint")
    db.execute("INSERT INTO checkpoint VALUES (%s)", (json.dumps(s),))
    db.commit()                                             # results, places and state become valid together


if len(sys.argv) > 1:
    job(sys.argv[1] == "safe", int(sys.argv[2]) or None)
    sys.exit()

admin = AdminClient({"bootstrap.servers": KAFKA})
admin.create_topics([NewTopic("sales", PARTITIONS)])["sales"].result()
rng, producer, right = random.Random(5), Producer({"bootstrap.servers": KAFKA}), {}
for n in range(3000):
    at, rupees = max(0, n // 5 - rng.randrange(8)), rng.randrange(1, 100)      # up to 7 seconds out of order
    right[at - at % 60] = right.get(at - at % 60, 0) + rupees
    producer.produce("sales", partition=n % PARTITIONS, value=json.dumps({"at": at, "rupees": rupees}))
producer.flush()
print("a batch run over everything:", sum(right.values()), "rupees in", len(right), "minutes")

for how in ("careless", "safe"):
    db.execute("DROP TABLE IF EXISTS checkpoint, result")
    db.execute("CREATE TABLE checkpoint (state jsonb)")
    db.execute("CREATE TABLE result (minute int PRIMARY KEY, rupees int)")
    db.commit()
    for die_after in (990, 790, 0):                         # two deaths, then a run to the end
        subprocess.run([sys.executable, __file__, how, str(die_after)])
    got = dict(db.execute("SELECT minute, rupees FROM result").fetchall())
    wrong = [f"{m // 60}: {got.get(m, 0) - right[m]:+d}" for m in sorted(right) if got.get(m) != right[m]]
    print(f"{how:9s} {sum(got.values())} rupees, wrong minutes: {wrong}")
    db.commit()
