# 5.1 Logs, Kafka and brokers
# Program "kraft.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Three servers that are brokers and controllers at once. The active controller dies, then a second one.
import re
import time

from confluent_kafka import KafkaException
from confluent_kafka.admin import AdminClient, NewTopic

from brokers import Family

family = Family({1: "broker,controller", 2: "broker,controller", 3: "broker,controller"})
try:
    def quorum():
        while True:
            try:
                text = family.tool("kafka-metadata-quorum.sh", "--bootstrap-server", family.address(), "describe", "--status")
                break
            except RuntimeError:
                pass
        return {k: int(re.search(k + r":\s+(\d+)", text).group(1)) for k in ("LeaderId", "LeaderEpoch")}

    def create(name):
        end = time.time() + 25
        while time.time() < end:
            admin = AdminClient({"bootstrap.servers": family.address(), "log_level": 0})
            try:
                admin.create_topics([NewTopic(name, 1)], operation_timeout=6, request_timeout=6)[name].result()
                return "created"
            except KafkaException as e:
                if e.args[0].name() == "TOPIC_ALREADY_EXISTS":
                    return "created"                # an earlier try had worked, only its answer was lost
        return "no decision in 25 seconds"

    before = quorum()
    print("a controller leads:", before["LeaderId"] in (1, 2, 3), "  new topic:", create("orders"))
    family.kill(before["LeaderId"])
    after = quorum()
    print("another one leads:", after["LeaderId"] != before["LeaderId"], "  epoch went up:", after["LeaderEpoch"] > before["LeaderEpoch"],
          "  new topic:", create("refunds"))
    family.kill(after["LeaderId"])
    print("one of three left, new topic:", create("complaints"))
finally:
    family.close()
