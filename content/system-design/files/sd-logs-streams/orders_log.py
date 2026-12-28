# 5.1 Logs, Kafka and brokers
# Program "orders_log.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Orders on a real Kafka broker: three partitions, a key, two independent readers, and reading again.
import os

from confluent_kafka import Consumer, KafkaError, Producer
from confluent_kafka.admin import AdminClient, NewTopic

KAFKA = os.environ.get("SD_KAFKA", "localhost:9092")
admin = AdminClient({"bootstrap.servers": KAFKA})
admin.create_topics([NewTopic("orders", num_partitions=3)])["orders"].result()


def read_all(group):
    """Read as a member of this group until every partition is at its end, then save the positions."""
    c = Consumer({"bootstrap.servers": KAFKA, "group.id": group, "auto.offset.reset": "earliest",
                  "enable.auto.commit": False, "enable.partition.eof": True})
    c.subscribe(["orders"])
    seen, at_end = [], set()
    while len(at_end) < 3:
        m = c.poll(1)
        if m is None:
            continue
        if m.error() and m.error().code() == KafkaError._PARTITION_EOF:
            at_end.add(m.partition())
        elif not m.error():
            seen.append((m.partition(), m.offset(), m.key().decode(), m.value().decode()))
    if seen:
        c.commit(asynchronous=False)
    c.close()
    return sorted(seen)


def write(events):
    p = Producer({"bootstrap.servers": KAFKA})
    for event in events:
        order, what = event.split()
        p.produce("orders", key=order, value=what)
    p.flush()                                        # wait until the broker has everything


write(["A placed", "B placed", "C placed", "A paid", "B paid", "A sent", "C cancelled", "B sent"])

print("partition  offset  key  event")
for partition, offset, key, value in read_all("invoices"):
    print(f"{partition:9d}  {offset:6d}  {key:3s}  {value}")

print("invoices reads again:   ", len(read_all("invoices")), "events")
print("statistics starts late: ", len(read_all("statistics")), "events")
write(["A returned"])
print("invoices, after one more:", read_all("invoices"))
