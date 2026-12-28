# 5.1 Logs, Kafka and brokers
# Program "isr.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# One partition on three brokers. Brokers die one after another, and the topic asks for two copies of each write.
import time

from confluent_kafka import KafkaException, Producer
from confluent_kafka.admin import AdminClient, NewTopic

from brokers import Family

family = Family({1: "broker", 2: "broker", 3: "broker", 9: "controller"})
try:
    admin = AdminClient({"bootstrap.servers": family.address(), "log_level": 0})
    topic = NewTopic("payments", num_partitions=1, replication_factor=3, config={"min.insync.replicas": "2"})
    admin.create_topics([topic])["payments"].result()

    def state():
        while True:                    # a dead broker does not answer, and a new topic takes a moment, so ask again
            try:
                p = admin.list_topics("payments", timeout=3).topics["payments"].partitions[0]
                return p.leader, sorted(p.isrs)
            except (KafkaException, KeyError):
                time.sleep(0.1)

    def wait_until(copies):
        while len(state()[1]) != copies or state()[0] == -1:
            time.sleep(0.2)

    def write(text, acks="all"):
        answer = []
        p = Producer({"bootstrap.servers": family.address(), "acks": acks, "enable.idempotence": False,
                      "retries": 0, "message.timeout.ms": 5000, "log_level": 0})
        p.produce("payments", value=text, on_delivery=lambda e, m: answer.append(e.name() if e else f"saved at offset {m.offset()}"))
        p.flush()
        leader, isr = state()
        print(f"in sync {len(isr)} of 3   write with acks={acks}: {answer[0]}")

    wait_until(3)
    write("first")
    first_leader = state()[0]
    follower, other = [n for n in (1, 2, 3) if n != first_leader]

    family.kill(follower)
    wait_until(2)
    write("second")

    family.kill(first_leader)
    wait_until(1)
    print("the leader died, a follower took over:", state()[0] == other)
    write("third")
    write("third", acks="1")

    family.start(first_leader)
    wait_until(2)
    print("the old leader is back, as a follower:", state()[0] == other)
    write("fourth")
finally:
    family.close()
