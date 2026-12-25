# 5.1 Logs, Kafka and brokers
# Program "inside.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# What a partition is on the disk, and what sending in batches is worth.
import glob
import os
import re
import subprocess
import time

from confluent_kafka import Producer
from confluent_kafka.admin import AdminClient, ConfigResource, NewTopic

KAFKA = os.environ.get("SD_KAFKA", "localhost:9092")
HOME = os.environ.get("SD_KAFKA_HOME", os.path.expanduser("~/kafka"))
admin = AdminClient({"bootstrap.servers": KAFKA})
for f in admin.create_topics([NewTopic("views", 1, config={"segment.bytes": "4194304"}), NewTopic("single", 1)]).values():
    f.result()
event = b'{"page": "/product/88", "user": "u-1042", "country": "IN", "ms": 1735123456789}'.ljust(100)

p = Producer({"bootstrap.servers": KAFKA, "linger.ms": 5, "queue.buffering.max.messages": 200000})
start = time.time()
for _ in range(100_000):
    p.produce("views", event)
p.flush()
together = 100_000 / (time.time() - start)

p = Producer({"bootstrap.servers": KAFKA, "linger.ms": 0})
start = time.time()
for _ in range(2_000):
    p.produce("single", event)
    p.flush()                                      # wait for the answer after each single event
alone = 2_000 / (time.time() - start)
print(f"one by one {alone:,.0f} per second, in batches {together:,.0f} per second")

box = ConfigResource(ConfigResource.Type.BROKER, "1")
folder = admin.describe_configs([box])[box].result()["log.dirs"].value
for path in sorted(glob.glob(f"{folder}/views-0/*")):
    if path.endswith((".log", ".index")):
        print(f"{os.path.basename(path):28s} {os.path.getsize(path):>10,} bytes")
one = glob.glob(f"{folder}/views-0/00000000000000000000.log")[0]
text = subprocess.run([f"{HOME}/bin/kafka-dump-log.sh", "--files", one], capture_output=True, text=True).stdout
print(re.findall(r"baseOffset: \d+ lastOffset: \d+ count: \d+", text)[1])
