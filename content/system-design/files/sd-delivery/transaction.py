# 5.2 Idempotency, the outbox, CDC and exactly once
# Program "transaction.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Read orders, write invoices, save the place: all in one Kafka transaction. A crash in the middle, and a zombie.
import os
import subprocess
import sys

from confluent_kafka import Consumer, KafkaError, KafkaException, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic

KAFKA = os.environ.get("SD_KAFKA", "localhost:9092")


def writer():
    p = Producer({"bootstrap.servers": KAFKA, "transactional.id": "invoice-maker", "log_level": 0})
    p.init_transactions()                                 # ends what an earlier writer of this name left open
    return p


def make_invoices(crash_after=None):
    p = writer()
    c = Consumer({"bootstrap.servers": KAFKA, "group.id": "invoice-maker", "auto.offset.reset": "earliest",
                  "enable.auto.commit": False, "enable.partition.eof": True, "session.timeout.ms": 6000})
    c.subscribe(["orders"])
    done = 0
    while True:
        m = c.poll(1)
        if m is None:
            continue
        if m.error():
            if m.error().code() == KafkaError._PARTITION_EOF:
                c.close()
                return done
            continue
        p.begin_transaction()
        p.produce("invoices", value=m.value().decode().replace("order", "invoice"))
        p.flush()                                         # the invoice is in the log now
        if done == crash_after:
            os._exit(1)                                   # and the place is not saved
        place = [TopicPartition("orders", 0, m.offset() + 1)]
        p.send_offsets_to_transaction(place, c.consumer_group_metadata())
        p.commit_transaction()
        done += 1


def read(level):
    c = Consumer({"bootstrap.servers": KAFKA, "group.id": "look", "enable.partition.eof": True, "isolation.level": level})
    c.assign([TopicPartition("invoices", 0, 0)])
    rows = []
    while True:
        m = c.poll(1)
        if m is not None and m.error():
            c.close()
            return rows
        if m is not None:
            rows.append(m.value().decode())


if sys.argv[1:] == ["crash"]:
    make_invoices(crash_after=1)

admin = AdminClient({"bootstrap.servers": KAFKA})
for f in admin.create_topics([NewTopic("orders", 1), NewTopic("invoices", 1)]).values():
    f.result()
p = Producer({"bootstrap.servers": KAFKA})
for n in (1, 2, 3):
    p.produce("orders", value=f"order {n}")
p.flush()

subprocess.run([sys.executable, __file__, "crash"])
print("the first maker crashed at order 2")
print("the second maker did", make_invoices(), "orders")
print("read_uncommitted sees:", read("read_uncommitted"))
print("read_committed sees:  ", read("read_committed"))

old = writer()
old.begin_transaction()
old.produce("invoices", value="invoice from a zombie")
old.flush()
new = writer()                                            # the same name: the old one must stop
try:
    old.commit_transaction()
except KafkaException as e:
    print("the old writer wants to commit:", e.args[0].name())
print("read_committed sees:  ", len(read("read_committed")), "invoices")
