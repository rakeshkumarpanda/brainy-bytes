# 5.1 Logs, Kafka and brokers
# Program "compact.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A topic that keeps the last value of each key. Prices change, one product is removed.
import os
import time

from confluent_kafka import Consumer, KafkaError, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic

KAFKA = os.environ.get("SD_KAFKA", "localhost:9092")
fast = {"cleanup.policy": "compact", "segment.ms": "200", "min.cleanable.dirty.ratio": "0.01"}   # for a demo only
admin = AdminClient({"bootstrap.servers": KAFKA})
admin.create_topics([NewTopic("prices", 1, config=fast)])["prices"].result()
p = Producer({"bootstrap.servers": KAFKA})


def write(key, value):
    p.produce("prices", key=key, value=value)
    p.flush()


def read():
    c = Consumer({"bootstrap.servers": KAFKA, "group.id": "nobody", "enable.partition.eof": True})
    c.assign([TopicPartition("prices", 0, 0)])                # start at offset 0, without any group
    rows = []
    while True:
        m = c.poll(1)
        if m is not None and m.error() and m.error().code() == KafkaError._PARTITION_EOF:
            c.close()
            return rows
        if m is not None and not m.error():
            rows.append(f"{m.offset()}:{m.key().decode()}={m.value().decode() if m.value() is not None else 'gone'}")


for key, value in (("tea", "40"), ("rice", "90"), ("tea", "42"), ("salt", "20"), ("tea", "45"), ("rice", "88"), ("salt", None)):
    write(key, value)
print("before:", *read())
time.sleep(0.5)                                              # let the segment get old enough
write("milk", "30")                                          # a new segment begins, the old one may be cleaned
while len(read()) > 5:
    time.sleep(0.5)
print("after: ", *read())
table = {}
for row in read():
    key, value = row.split(":")[1].split("=")
    table[key] = value
print("the current prices:", {k: v for k, v in table.items() if v != "gone"})
