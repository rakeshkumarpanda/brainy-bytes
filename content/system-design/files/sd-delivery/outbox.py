# 5.2 Idempotency, the outbox, CDC and exactly once
# Program "outbox.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# An order must be in the database and an event about it in the log. The shop crashes between the two at order 2.
import os
import uuid

import psycopg
from confluent_kafka import Consumer, KafkaError, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic

KAFKA = os.environ.get("SD_KAFKA", "localhost:9092")
db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
admin = AdminClient({"bootstrap.servers": KAFKA})
producer = Producer({"bootstrap.servers": KAFKA})


class Crash(Exception):
    pass


def save(order):
    db.execute("INSERT INTO orders VALUES (%s)", (order,))


def send(topic, order):
    producer.produce(topic, key=str(order), value=f"order {order} placed")
    producer.flush()


def database_first(order, crash, topic):
    save(order)
    if crash:
        raise Crash
    send(topic, order)


def log_first(order, crash, topic):
    send(topic, order)
    if crash:
        raise Crash
    save(order)


def with_outbox(order, crash, topic):
    with db.transaction():                          # the order and the note about it, together
        save(order)
        if crash:
            raise Crash
        db.execute("INSERT INTO outbox (id, key, event) VALUES (%s, %s, %s)",
                   (uuid.uuid4(), str(order), f"order {order} placed"))


def relay(topic):
    """Carry the notes from the table to the log, oldest first. Run it again and again."""
    with db.transaction():
        rows = db.execute("SELECT nr, id, key, event FROM outbox ORDER BY nr LIMIT 100 FOR UPDATE").fetchall()
        for nr, event_id, key, event in rows:
            producer.produce(topic, key=key, value=event, headers={"id": str(event_id)})
        producer.flush()                            # first the log has them for certain
        db.execute("DELETE FROM outbox WHERE nr = ANY(%s)", ([r[0] for r in rows],))


def events(topic):
    c = Consumer({"bootstrap.servers": KAFKA, "group.id": "check", "enable.partition.eof": True})
    c.assign([TopicPartition(topic, 0, 0)])
    found = []
    while True:
        m = c.poll(1)
        if m is not None and m.error() and m.error().code() == KafkaError._PARTITION_EOF:
            c.close()
            return found
        if m is not None and not m.error():
            found.append(int(m.key()))


for way in (database_first, log_first, with_outbox):
    topic = way.__name__
    admin.create_topics([NewTopic(topic, 1)])[topic].result()
    db.execute("DROP TABLE IF EXISTS orders, outbox")
    db.execute("CREATE TABLE orders (id int PRIMARY KEY)")
    db.execute("CREATE TABLE outbox (nr bigint GENERATED ALWAYS AS IDENTITY, id uuid, key text, event text)")
    for order in (1, 2, 3):
        try:
            way(order, order == 2, topic)
        except Crash:
            pass
    if way is with_outbox:
        relay(topic)
    in_db, in_log = {r[0] for r in db.execute("SELECT id FROM orders")}, events(topic)
    print(f"{topic:15s} database {sorted(in_db)}  log {in_log}  without an event: {sorted(in_db - set(in_log))}"
          f"  about nothing: {sorted(set(in_log) - in_db)}")
