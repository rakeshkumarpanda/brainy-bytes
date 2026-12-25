# Data in motion 5.1: logs, Kafka and brokers. Checked against the documentation of Apache Kafka 4.4.0 that ships inside
# the release archive kafka_2.13-4.4.0 (design: persistence, efficiency, consumer position, share groups, replication, ISR,
# unclean election, log compaction; implementation: log, segments; operations: KRaft, adding partitions, rebalance
# protocol; generated defaults: retention.ms 7 days, segment.bytes 1 GiB, replica.lag.time.max.ms 30 s,
# max.poll.interval.ms 5 min, session.timeout.ms 45 s, auto commit every 5 s, delete.retention.ms 1 day, acks all), the
# Kafka 4.0.0 announcement (18 March 2025, no ZooKeeper), the upgrade notes (share groups ready for production in 4.2),
# "Kafka: a Distributed Messaging System for Log Processing" (Kreps, Narkhede, Rao, NetDB 2011), the librdkafka
# configuration page (partitioner consistent_random is CRC32, murmur2_random matches the Java client), the RabbitMQ page
# "RabbitMQ vs. Apache Kafka", "Publishing with Apache Kafka at The New York Times" (Svingen, 6 September 2017) and
# PagerDuty's report on 28 August 2025. All programs named "real" ran on Apache Kafka 4.4.0. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-logs-streams')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('tinylog', r'''
# A model of a log broker in plain Python. It is not Kafka, but the rules are the same.
class Log:
    def __init__(self):
        self.events = []
        self.first = 0                       # the offset of the oldest event that is still kept
        self.places = {}                     # reader -> next offset

    def write(self, event):
        self.events.append(event)
        return self.first + len(self.events) - 1

    def read(self, reader, most=3):
        place = max(self.places.get(reader, 0), self.first)
        batch = self.events[place - self.first:][:most]
        self.places[reader] = place + len(batch)
        return place, batch

    def keep_only(self, count):
        gone = max(0, len(self.events) - count)
        del self.events[:gone]
        self.first += gone

log = Log()
for n in range(1, 8):
    log.write(f"order {n}")
print("invoices  ", log.read("invoices"))
print("invoices  ", log.read("invoices"))
print("statistics", log.read("statistics"))
log.keep_only(4)
print("after the clean-up the log starts at offset", log.first)
print("invoices  ", log.read("invoices"))
print("newcomer  ", log.read("newcomer"))
print("written at", log.write("order 8"))
''')

K.code('moved', r'''
# How many keys move to another partition when the number of partitions changes?
from zlib import crc32

keys = [f"order-{n}" for n in range(12000)]

def moved(old, new):
    return sum(crc32(k.encode()) % old != crc32(k.encode()) % new for k in keys)

for old, new in ((6, 7), (6, 8), (6, 12)):
    print(f"from {old} to {new:2d} partitions: {moved(old, new) / len(keys):.0%} of the keys move")
''', long=True)

ORDERS = r'''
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
'''
GROUPS = r'''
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
'''
BROKERS = r'''
# Starts and stops a small family of Kafka servers on this machine. The other programs import it.
import os, shutil, signal, subprocess, tempfile, time

HOME = os.environ.get("SD_KAFKA_HOME", os.path.expanduser("~/kafka"))
PORTS = [int(p) for p in os.environ.get("SD_KAFKA_PORTS", "9192 9193 9194 9195 9196 9197").split()]
ENV = dict(os.environ, KAFKA_HEAP_OPTS="-Xmx384m -Xms128m")

class Family:
    def __init__(self, roles):
        """roles: {1: 'controller', 2: 'broker', 3: 'broker,controller'}"""
        self.dir, self.roles, self.proc = tempfile.mkdtemp(prefix="kafka-family-"), roles, {}
        self.port = {n: PORTS[i] for i, n in enumerate(roles)}
        self.cport = {n: PORTS[i + 3] for i, n in enumerate(roles)} if len(roles) < 4 else {n: PORTS[i] for i, n in enumerate(roles)}
        voters = ",".join(f"{n}@127.0.0.1:{self.cport[n]}" for n in roles if "controller" in roles[n])
        for n, role in roles.items():
            listeners = [f"PLAINTEXT://127.0.0.1:{self.port[n]}"] * ("broker" in role)
            listeners += [f"CONTROLLER://127.0.0.1:{self.cport[n]}"] * ("controller" in role)
            with open(self.conf(n), "w") as f:
                f.write(f"process.roles={role}\nnode.id={n}\ncontroller.quorum.voters={voters}\n"
                        f"listeners={','.join(listeners)}\ncontroller.listener.names=CONTROLLER\n"
                        f"log.dirs={self.dir}/data-{n}\ncontrolled.shutdown.enable=false\n")
            self.tool("kafka-storage.sh", "format", "-t", "c3lzdGVtZGVzaWduMTIzNA", "-c", self.conf(n))
        for n in roles:
            self.start(n)
        for n in roles:
            self.ready(n)

    def conf(self, n):
        return f"{self.dir}/server-{n}.properties"

    def tool(self, name, *args):
        r = subprocess.run([f"{HOME}/bin/{name}", *args], capture_output=True, text=True, env=dict(ENV, LOG_DIR=self.dir))
        if r.returncode:
            raise RuntimeError(r.stdout + r.stderr)
        return r.stdout

    def start(self, n):
        out = open(f"{self.dir}/out-{n}.log", "w")
        self.proc[n] = subprocess.Popen([f"{HOME}/bin/kafka-server-start.sh", self.conf(n)], stdout=out, stderr=out,
                                        env=dict(ENV, LOG_DIR=f"{self.dir}/logs-{n}"))

    def ready(self, n):
        while "Kafka Server started" not in open(f"{self.dir}/out-{n}.log").read():
            time.sleep(0.2)

    def kill(self, n):
        self.proc.pop(n).send_signal(signal.SIGKILL)      # like pulling the plug

    def address(self):
        return ",".join(f"127.0.0.1:{self.port[n]}" for n in self.roles if "broker" in self.roles[n])

    def close(self):
        for n in list(self.proc):
            self.kill(n)
        shutil.rmtree(self.dir, ignore_errors=True)

if __name__ == "__main__":
    family = Family({1: "broker,controller"})
    print("a Kafka server is ready at", family.address())
    family.close()
    print("stopped, and its files are gone")
'''
ISR = r'''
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
'''
KRAFT = r'''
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
'''
COMPACT = r'''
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
'''
INSIDE = r'''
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
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('log', 'A notebook instead of a to-do list', f'''
<h3>Two ways to run a hotel desk</h3>
<p>At the desk of a small hotel lies a pad of sticky notes. A guest asks for a towel, the clerk writes a note, a maid takes the note, does the job and throws the paper away. In the evening the desk is empty, and that is how it should be. This is a queue. We built one in the chapter on queues, with workers that take messages, confirm them and make them disappear.</p>
<p>Next to the pad lies a thick book. The clerk writes down everything that happens, one line after another: room 12 arrived, room 7 asked for a towel, room 12 paid. No line is ever removed or changed. The cook reads the book in the morning to know how many breakfasts to make. The accountant reads the same book on Friday and starts where his own bookmark lies. The owner, who was away for two weeks, sits down on Sunday and reads all of it. None of them disturbs the others, because reading does not take anything out.</p>
<p>The book is a log. In this chapter the word never means the error messages of a program. A log is a list of records to which one can only add at the end, and in which every record has a number that never changes. This number is called the offset. The first record has offset 0, the next one 1, and so on. The bookmark of a reader is also just one number, the offset of the record it wants to read next. In one point the picture is too friendly. A paper book is never full, while a log that is written thousands of times per second must be cut at some point, and we will come to that.</p>
<h3>What goes wrong with sticky notes only</h3>
<p>Take a shop that has grown. When an order is placed, four programs want to know: the invoices, the mail, the stock and the statistics. With queues, the shop writes four messages. One day a fifth team builds a search for old orders. Somebody must change the shop, and the new team gets only the orders from that day on. The two million older ones are gone, because a queue forgets what is done.</p>
<p>Then the statistics team finds a mistake. For three weeks it has counted returned orders as sold. The program is repaired in an hour, but the numbers are still wrong, since the messages of these weeks no longer exist. So the team asks the shop for an export of its database, somebody writes a script for it, and the script has a mistake of its own.</p>
<p>Both troubles have one cause. The message was treated as an errand, something that ends when it is done. But that order 12 was placed is a fact. Facts do not end when the first reader has seen them. So we need a place where facts are kept in the order in which they happened, and where everybody may read at his own pace.</p>
{wwh('A log broker is a server that keeps append only logs and lets many programs write to and read from them. A named log, such as orders, is called a topic. A record in it is called an event or a message. Apache Kafka is the best known log broker.',
     'It separates the one who tells from those who listen. The writer does not know its readers. A new reader can begin at any time, also in the past, and a reader with a repaired mistake can go back and read again.',
     'The broker adds each event at the end of a file and gives it the next offset. A reader asks for everything from offset 5,000 on, gets a batch and remembers where it stopped. The broker deletes old events by age or size, not because somebody has read them.')}
<h3>Watch two readers and a pair of scissors</h3>
<p>In the player one event is written in each step. Invoices reads along at once. Statistics comes later. First keep everything. Then play the second example, in which only five events are kept, and look closely at the moment when Statistics arrives.</p>
{viz('sdmlog')}
<p>In the first example Statistics arrived in step 7, found six older events waiting and caught up with three events per step. The reader of the invoices did not notice anything. In the second example the log kept only five events. When Statistics asked for offset 0 in step 9, the log already began at offset 4, so four events were lost for it. Nobody made an error in that moment. The time for which events are kept, called the retention, had been chosen too short for this reader. The third example shows a reader that is exactly as fast as the writer. The distance between them, the lag, stays the same for ever, because there is no spare speed to catch up with.</p>
<h3>The whole idea in thirty lines</h3>
<p>The next program is a model of such a broker, written in plain Python so that you can run and change it here. It keeps one list, the offset of its first record and one place for each reader. It is going to show that reading leaves the log untouched, and what a clean-up does to the numbers.</p>
{run('tinylog')}
<p>Go through the output with a finger. Invoices reads twice, first from offset 0 and then from offset 3, three events each time. Statistics starts at 0, although invoices has already been there. Then the clean-up keeps only four events, orders 4 to 7, and these did not get new numbers. The log simply starts at offset 3 now. Invoices stood at offset 6 and gets order 7 as if nothing had happened. The newcomer asks for offset 0 and is moved to 3, the oldest one that still exists. The next event is written at offset 7 and not at 4. An offset is a name for life. If you change the clean-up to keep only one event, the newcomer starts at 6 and gets a single order.</p>
<h3>The same on a real Kafka</h3>
<p>Now a real one. The program below talks to an Apache Kafka 4.4.0 broker that was started for this page. It makes a topic with three partitions, which are three logs that belong together, and the next lesson explains why one is not enough. Each event has a key, here the letter of the order. A group is the name under which a reader keeps its place. Look for three things: the order within each partition, what a second read by the same group brings, and what a group gets that comes late.</p>
{real('orders_log', ORDERS, at(ORDERS, ('num_partitions=3', 'The topic consists of three logs.'), ('"group.id": group', 'The place of the reader is stored under this name.'), ('"auto.offset.reset"', 'A group without a saved place starts at the oldest event and not at the newest.'), ('"enable.auto.commit": False', 'We decide ourselves when the place is saved.'), ('at_end.add', 'The client tells us when a partition has nothing more at the moment.'), ('c.commit(', 'Save the place of this group in the broker.'), ('p.produce(', 'The key decides which partition gets the event.'), ('p.flush()', 'produce only puts the event into a buffer. flush waits for the answers.')),
       needs=('kafka',), why='It needs a Kafka broker, see the setup at the end of the chapter.')}
<p>The order A lies in partition 2 with offsets 0, 2 and 3: placed, paid, sent. That is the order in which it was written. C shares this partition, and B has partition 1 for itself. Partition 0 is empty, because none of the three letters happened to lead there. When invoices reads again, it gets nothing, since its place is behind the last event. Statistics comes under a new name and gets all eight. After one more event is written, invoices gets exactly this one, at offset 5 of partition 2. The events were read twice in total and are still there for the next team.</p>
<h3>Under the lid</h3>
<p>A log is a pleasant thing for a machine, too. In the chapter on storage engines we saw that a disk is quickest when it writes one long line and does not jump. A log does nothing else. And because the broker does not have to remember for each message who has it and who has confirmed it, its bookkeeping is tiny. For each group and partition there is one number. The people who built Kafka at LinkedIn described this in 2011 as the main difference to the older message systems: how much was read is known by the reader, and the broker deletes by time, typically after seven days. Seven days is still what Kafka does when you do not choose.</p>
<h3>The price</h3>
<p>You pay with disk space for things that everybody has already read. At 5 MB per second a week of events is 5 × 604,800 = 3,024,000 MB, about 3 TB, and three copies of it are 9 TB. You also lose the comfort of the sticky note. A log cannot give a single event to another worker, delay it or put it at the end of the line. If event 57 cannot be handled, the reader must decide what to do before it goes on to 58. And you must watch the lag, because a reader that is slower than the retention loses events, quietly, as the player has shown.</p>
<h3>A log is not a queue with a memory</h3>
<p>Many people first meet Kafka as a faster queue and are then surprised that messages do not go away after the acknowledgement, or that one stubborn message stops everything behind it. In a queue the state belongs to the message: waiting, taken, done. In a log the state belongs to the reader: I am at 57. Nearly everything else in this chapter follows from this one difference.</p>
<p>Remember it with the hotel. The note says do this. The book says this happened.</p>
''', kw=['log', 'append only', 'offset', 'topic', 'event', 'retention', 'lag', 'replay', 'Apache Kafka', 'broker', 'publish subscribe'])

K.lesson('partitions', 'Many logs, and a key that keeps the order', f'''
<h3>The school with one attendance book</h3>
<p>A village school has one attendance book, and it lies in the entrance hall. With forty children this is fine. When the school has grown to two thousand, a line forms in front of the book every morning that reaches out to the street. More pens do not help, because only one hand can write on a page. So the head teacher buys ten books and hangs a sign over each: names from A to C, names from D to F, and so on. Ten children can write at the same time, and for each child all entries are still in one book, in their order.</p>
<p>What is lost is the order between the books. From two entries in different books nobody can tell which child arrived first, unless they wrote the time. For a school this does not matter. What matters is that the entries of one child are in order. In Kafka the books are called partitions, the name of the child is the key, and the sign over the table is a small calculation. The comparison ends at one point. A teacher can hang up new signs over the holidays and copy the old pages. Kafka never moves an old event.</p>
<h3>Why one log is not enough</h3>
<p>One log lives on one machine and is written by one hand. Say a machine can take 50 MB per second and your shop produces 120. Then one log is too small, whatever you do. The readers have the same trouble. If an event needs 2 ms of work and 3,000 arrive in each second, you need six seconds of work per second. That is six workers at least. But if six workers read one log together, the order is gone, as we have seen in the queue chapter: A pays, A cancels, and the quicker worker handles the cancellation first.</p>
<p>So we cut the topic into several logs and give each reader some of them. Now we must decide for each event into which log it goes. By turns would be even, but it would tear the events of one order apart. So the writer puts a key on the event, for example the number of the order, and the partition is calculated from it.</p>
{fx('Which partition gets the event', '<p>partition = hash(key) mod number of partitions</p>', 'A hash turns any text into a number that looks random but is always the same for the same text. The remainder after dividing by the number of partitions is a number from 0 to partitions − 1.', key=True)}
<p>Take it by hand with a toy hash, the number of the letter in the alphabet. A is 1, B is 2, D is 4. With three partitions, A goes to 1 mod 3 = 1, B goes to 2, C is 3 and goes to 0, and D goes to 4 mod 3 = 1, together with A. That two orders share a partition is normal. What counts is that no order is ever split.</p>
<h3>Watch the events fall into place</h3>
<p>The player uses this toy hash. First four orders on three partitions. In the second example one order makes most of the noise. In the third a partition is added in the middle of the day. There keep your eye on the letter C.</p>
{viz('sdmpart')}
<p>In the first example every letter stayed in its row, and the numbers behind it grew from left to right. That is all that Kafka promises about order: within a partition, and nowhere else. The second example had four partitions, and still eight of eleven events landed in one, because they had the same key. More partitions do not help a single busy key, which we called a hot key in the chapter on partitioning. The third example is the dangerous one. After the fourth partition was added, the calculation gave other results, and all three letters now have events in two places. C went from partition 0 to partition 3. A worker that reads the new partition may handle C3 while C2 still waits in the old one.</p>
<h3>How many keys move</h3>
<p>This is not a rare accident. The next program uses a real hash function, CRC32, on 12,000 order numbers and counts how many change their partition when the number of partitions changes. Before you look, guess for the step from 6 to 7.</p>
{run('moved')}
<p>When only one partition is added to six, 86 percent of all keys go somewhere else. Doubling is the kindest step, and even there every second key moves. The reason is that the remainder depends on the divisor for nearly all numbers. In the chapter on partitioning we cured this with a hash ring, where only a small share of the keys moves. Kafka does not do this for topics. Its documentation says that events with the same key may go to other partitions after such a change and that old data is not moved. It also cannot take partitions away again.</p>
<p>So the number is a decision for years. If you need more later, the clean way is a new topic with more partitions, to which a small program copies the old one, and to which the writers and readers then move.</p>
<h3>How many to choose</h3>
<p>Two calculations give the lower limit. The first is about writing: the peak in MB per second divided by what one partition can take on your machines, which you must measure. The second is about reading: events per second multiplied by the seconds of work for one event, because each partition is read by one worker at a time. Take the larger one and add room for growth.</p>
{steps('Partitions for a payment topic', [
    'In the peak 2,000 payments per second arrive, 1 KB each. That is 2 MB per second, which a single partition can take.',
    'A worker needs 5 ms for one payment, so it handles 1 ÷ 0.005 = 200 per second.',
    '2,000 ÷ 200 = 10 workers must work at the same time, so at least 10 partitions.',
    'The company expects to triple in three years, so 30.',
    'Workers should not be busy all the time. With 70 percent as the limit: 30 ÷ 0.7 = 43.',
    'You choose 48. It can be shared evenly by 2, 3, 4, 6, 8, 12, 16 or 24 workers.'])}
<p>Why not simply take a thousand. Each partition is a set of files, a leader and several followers that must be watched, and a failed machine means that all partitions it was leading need a new leader. Small batches also become smaller when they are spread over more partitions, and we will see in the lesson on speed what this costs. For most topics a number between 6 and 50 is fine.</p>
<h3>What to use as the key</h3>
<p>The key answers one question: whose events must stay in order. For a shop it is the order or the customer, for a chat the conversation, for a bank the account. A key with only a few values, such as the country, makes a few huge partitions and many empty ones. The time of day as a key sends everybody to the same place. If no order is needed at all, send no key, and the client spreads the events by itself.</p>
{field('keys and partitions', [
    ['One partition has a lag of millions, the others have none', 'A hot key. Find it, give it a topic of its own, or add a second part to the key if the order allows it'],
    ['After adding partitions some orders are handled in the wrong order', 'The keys moved. Stop the writers, let the readers empty the old events, then go on, or change to a new topic'],
    ['A Python service and a Java service write the same key to different partitions', 'The clients use different hash functions. Set the same partitioner in both']])}
<p>The last row surprises many teams. The Java client of Kafka hashes keys with a function named murmur2. The library behind most other clients, librdkafka, uses CRC32 unless you tell it otherwise, and it has a setting, <code>murmur2_random</code>, that does the same as Java. Two programs can both be correct and still tear an order apart.</p>
<h3>Kafka does not keep everything in order</h3>
<p>People say that Kafka keeps the order. It does so for a partition. If you truly need one order for everything, take one partition, and accept that one machine must carry it and one reader must handle it. This is sometimes the right choice. The newspaper in the last lesson of this chapter does it with everything it has ever printed.</p>
<p>So choose the key by asking whose story must be told in order, and choose the number of partitions as if you could never change it.</p>
{see('system-design', 'sd-partitioning', 'Partitioning and sharding', 'Hash rings, hot keys and moving data between machines, from the section on storage.')}
''', kw=['partition', 'key', 'hash', 'ordering', 'hot key', 'number of partitions', 'murmur2', 'CRC32', 'partitioner', 'throughput'])

K.lesson('groups', 'Consumer groups: sharing the work', f'''
<h3>Four sisters and four field books</h3>
<p>A farm has four fields, and for each field there is a book with what must be done. Two sisters divide them, two books each. In summer two more come to help, and now each has one. A fifth arrives. There is no book left for her, so she sits on the bench, and it would only cause trouble if two people worked through the same book. When one sister falls ill, the one on the bench takes her book. She does not begin at page one. In each book lies a ribbon, and she starts where the ribbon is.</p>
<p>The sisters are a consumer group: several copies of one program that read a topic together. The books are partitions, and the ribbon is the committed offset, the place that was saved last. The picture has one honest flaw that we will need. If a sister works on for half a page and falls ill before she moves the ribbon, the next one does this half page again.</p>
<h3>Two needs that pull in different directions</h3>
<p>We want two things from the readers of a topic. The invoices and the statistics must both see every event. That is copying. But the six workers of the invoice team must share the events, and each event should be handled by one of them. That is dividing. Queues need two different set-ups for these. Kafka has one idea for both, a name. Workers that use the same group name divide the partitions among themselves. Workers with a different group name know nothing of them and get everything again.</p>
<p>Within a group, each partition has exactly one reader at any time. This rule gives two things for free. The order within a partition is kept, because no colleague can overtake. And the state is small: one number for each partition and group. The price is written in the same rule. You can never have more busy workers than partitions.</p>
<h3>Play the farm</h3>
<p>In the player workers join one after another. Watch how the partitions are dealt out again each time. Then follow worker 1 through its partition. It saves its place after every third event, and it crashes after the fifth. Before you press on, decide which event the next worker will start with.</p>
{viz('sdmgroup')}
<p>Worker 1 had handled events 0 to 4, and its last saved place was 3. So worker 2 started with event 3 and did 3 and 4 again. Two events were handled twice. The next worker could not know better. It sees only the ribbon. With six workers for four partitions, two sat on the bench from the start. And when the place was saved after every single event, nothing was repeated, but this was partly luck. A crash between the work and the saving would still repeat one event.</p>
<h3>Which comes first, the work or the ribbon</h3>
<p>We met this question with the acknowledgement in the queue chapter, and it is the same one. If you save the place first and crash during the work, the event is never handled: at most once. If you work first and save afterwards, it may be handled twice: at least once. For most systems the second is right, together with work that does no harm when it is repeated.</p>
<p>There is a trap in the settings. By default a Kafka client saves its place by itself every five seconds, in the background. It saves the place of what it has handed to your program, not of what your program has finished. In a simple loop that handles each event before it asks for the next ones, this is fine, because the saving happens inside the asking. If you pass the events to other threads and go on asking, the ribbon runs ahead of the work, and a crash loses events. Then switch the automatic saving off and commit yourself, after the work.</p>
<h3>The same with real workers and a real crash</h3>
<p>The program starts one, two, four and then five members of a group on a topic with four partitions and prints how many partitions each one got. Then a worker in a process of its own handles three events, saves its place after the second and is ended without a goodbye. Finally another worker takes over.</p>
{real('groups', GROUPS, at(GROUPS, ('"session.timeout.ms"', 'If the broker hears nothing for 6 seconds, the member counts as dead. The usual value is 45 seconds.'), ('c.commit(message=first[1]', 'The saved place is behind the second event, so it says: next is event 3.'), ('os._exit(1)', 'The process ends at once and leaves the group without a word.'), ('while sorted(len(c.assignment())', 'Every member must ask regularly. The assignment arrives while it asks.'), ('subprocess.run(', 'The crash happens in a second process.'), ('take(c, 4)', 'The next worker gets the partition after the timeout.')),
       needs=('kafka',), why='It needs a Kafka broker.')}
<p>With one member all four partitions are in one hand. With two it is two each, with four one each, and the fifth gets none. Then the crash. Worker 1 handled the events 1, 2 and 3, and the saved place was behind 2. Worker 2 therefore begins with event 3, and that event was handled twice. It also had to wait about six seconds before it got anything. This is the session timeout, the time after which the broker stops believing in a silent member. In these seconds the partition stood still. A shorter timeout finds a crash sooner, and it also throws out members that were only slow for a moment. This is the same dilemma as the visibility timeout of a queue.</p>
<h3>Rebalancing</h3>
<p>Dealing out the partitions again is called a rebalance. It happens when a member joins, leaves, dies or when the topic gets more partitions. In the older protocol all members stop, give everything back and wait until the new plan is there. In a group with hundreds of members this can take long, and a new version that is rolled out one server at a time causes one rebalance after another. Since Kafka 4.0 there is a new protocol in which the broker makes the plan and only the partitions that really move are stopped. A client must ask for it with the setting <code>group.protocol=consumer</code>. Another help is a fixed name for each member. A server that restarts under the same name within the timeout gets its old partitions back without a rebalance.</p>
<p>A second clock causes many mysterious rebalances. The client must ask for new events at least once every five minutes, the default of <code>max.poll.interval.ms</code>. If one batch takes longer, because a database is slow, the group takes the partitions away from a worker that is alive and busy. The next worker starts at the ribbon, does the same slow batch, and is thrown out, too. The group is then busy for hours and does not move at all. The cure is to take fewer events per request with <code>max.poll.records</code>, or to raise the limit.</p>
<h3>The number to put on the wall</h3>
<p>For a reader the most important number is the lag: the offset of the end of the partition minus the saved place. As with queues, the time is easier to judge than the count.</p>
{fx('How late a group is', '<p>lag = end of the partition − saved place</p><p>time to catch up = lag ÷ (events handled per second − events arriving per second)</p>', 'Look at each partition alone. A healthy average can hide one that stands still.', key=True)}
<p>For example, a partition has a lag of 90,000. The worker handles 500 events per second and 350 arrive. It needs 90,000 ÷ 150 = 600 seconds, ten minutes. If the retention is seven days, there is no danger. If 490 arrive, it needs 9,000 seconds, two and a half hours.</p>
{field('consumer groups', [
    ['The lag of one partition grows, the others are fine', 'One event fails again and again, or a hot key. Look at the event at the saved place'],
    ['The lag of all partitions grows', 'The workers are too slow or too few. Add workers up to the number of partitions, or make the work quicker'],
    ['Rebalances every few minutes', 'Batches take longer than max.poll.interval.ms. Take smaller batches'],
    ['After a holiday a group starts again at the very beginning', 'Saved places are deleted when a group has been empty for longer than offsets.retention.minutes, 7 days by default'],
    ['An event cannot be handled at all', 'After a few tries write it to a second topic for dead letters, move on and raise an alarm']])}
<h3>More workers do not always help</h3>
<p>When the lag grows, the first reflex is to start more copies of the program. Up to the number of partitions this helps. Beyond it the new ones sit on the bench and cost money. If you already have one worker for each partition, only quicker work or more partitions help, and the last lesson has shown what more partitions cost.</p>
<p>What stays: the same name divides, another name copies, and after a crash the work goes on from the ribbon.</p>
''', kw=['consumer group', 'committed offset', 'rebalance', 'lag', 'max.poll.interval.ms', 'session timeout', 'auto commit', 'static membership', 'group.protocol', 'dead letter topic', 'at least once'])

K.lesson('replicas', 'Copies, acks and the death of a broker', f'''
<h3>The notary and the two clerks</h3>
<p>A notary writes contracts into a large book. Two clerks sit beside him, each with a book of his own, and copy every line. If the notary drops his book into the river, one of the clerks takes his chair, and the business goes on. The value of this arrangement depends on one small habit. When does the notary say to the customer that the contract is recorded. If he says it as soon as his own pen has dried, there is a moment in which the line exists only once. If the river takes his book in this moment, the customer holds a promise for a contract that nobody has.</p>
<p>So a careful notary waits until both clerks nod. But then there is a new weakness. If one clerk falls asleep, the notary waits for ever. He therefore keeps a list of the clerks who are awake and waits only for those. The notary is the leader of a partition, the clerks are its followers, and the list is called the set of in sync replicas, in short ISR. The picture fails in one thing. A sleeping clerk can be seen. A silent machine may be dead, slow or cut off, as we know from the chapter on replication.</p>
<h3>What the producer may ask for</h3>
<p>Each partition of a Kafka topic is stored on several brokers. The usual number of copies is three. All writes go to the leader, and the followers fetch the new events from it, almost like ordinary readers. The producer, the program that writes, chooses how much certainty it wants before it goes on. This setting is named <code>acks</code>.</p>
<p>With <code>acks=0</code> it does not wait for any answer. With <code>acks=1</code> the leader answers when the event is in its own log. With <code>acks=all</code> the leader answers when every replica on the list has it. That is the default today. The word all misleads. It means all on the list, not all three. If two of the three have fallen off the list, then all is one, and the promise is worth as little as with <code>acks=1</code>.</p>
<p>That is why the topic has a second setting, <code>min.insync.replicas</code>. It says how long the list must be at least for a write with <code>acks=all</code> to be accepted. With three copies and a minimum of two, a write is confirmed only if at least two machines have it. If only one is left, the leader refuses. It says no, although it is healthy itself, because it cannot keep the promise.</p>
{wwh('An event is committed when all replicas in the in sync set have it and this set is at least as long as min.insync.replicas. Only committed events are given to consumers.',
     'A committed event survives as long as one replica of the set is alive. And no consumer ever acts on an event that disappears later.',
     'The followers ask the leader for new events and thereby tell it how far they are. The leader moves a marker, the high watermark, up to the offset that all in sync replicas have reached. A follower that has not caught up for 30 seconds is taken off the list.')}
<h3>Four events and a bad day</h3>
<p>The player has three brokers. The trouble comes with the third event. Play the first three examples and compare what the producer is told. Then the fourth, with <code>acks=1</code>, is the notary at the river. Watch the row with the promises at the bottom.</p>
{viz('sdmisr')}
<p>With one dead follower nothing changed for the producer. With both followers dead and a minimum of two, events m3 and m4 were refused. That is an outage for writers, and it is honest: nothing that was confirmed got lost. With a minimum of one, the same day looked fine, everything was accepted, and the last two events lay on a single disk. In the fourth example the leader answered at once and died before the copy. The producer had heard saved, and m3 no longer existed anywhere. The last example is the same death with <code>acks=all</code>. The producer had heard nothing. So it sent m3 again to the new leader, and all was well.</p>
<p>That last step hides a question. If the old leader had died a moment later, after the copy and before the answer, the second m3 would be a double. Kafka producers number their events, so that a broker recognises a repetition. The next chapter takes this apart.</p>
<h3>Three real brokers, one after another</h3>
<p>To see it without a drawing, we need several brokers. The first program is only a helper that starts and kills Kafka servers on your own machine. The second one imports it, makes a topic with three copies and a minimum of two, and pulls the plug of one broker after another. A fourth server, the controller, stays alive. It keeps the list of who leads what.</p>
{real('brokers', BROKERS, at(BROKERS, ('"""roles:', 'A server can be a broker, a controller or both.'), ('controller.quorum.voters', 'The servers that decide together who leads.'), ('controlled.shutdown.enable', 'We want crashes, no polite goodbyes.'), ('"kafka-storage.sh"', 'Each server gets an empty data folder with the same cluster id.'), ('SIGKILL', 'The process is ended from outside and cannot tidy up.')),
       needs=('kafkas',), title='brokers.py, a helper', why='Run alone, it starts one server and stops it again.')}
{real('isr', ISR, at(ISR, ('"min.insync.replicas": "2"', 'Three copies, and each confirmed write must be on two of them.'), ('"message.timeout.ms"', 'Give up after five seconds, so that a refusal becomes visible. A real producer would go on trying for two minutes.'), ('answer.append', 'The broker answers with an offset or an error name.'), ('family.kill(follower)', 'First a follower dies.'), ('family.kill(first_leader)', 'Then the leader. Only one broker is left.'), ('acks="1"', 'The same event without the promise.'), ('family.start(first_leader)', 'The old leader comes back and must follow now.')),
       needs=('kafkas',), uses=('brokers',), why='It starts four Kafka servers with about 400 MB of memory each.')}
<p>With three in sync the first event is saved at offset 0. With two it still works. Then the leader dies, the remaining follower takes over, and the list has one member. The write with <code>acks=all</code> gets the answer NOT_ENOUGH_REPLICAS. The same event with <code>acks=1</code> is accepted by the same broker in the same second. It lies on one machine, and consumers will not see it until a second replica has it. Finally the old leader returns. It does not get its chair back at once. It becomes a follower, copies what it has missed, and with two in sync the writes work again.</p>
<p>If you change the minimum to 1 and run it again, the refusal disappears. This is the whole decision in one number. Two is the choice for money and orders. One is the choice for page views, where a gap is better than a stop.</p>
<h3>Numbers for the usual set-up</h3>
<p>Three copies and a minimum of two survive one dead broker without any loss and without a stop. With two dead brokers writing stops, and reading goes on for what was committed. Why not a minimum of three. Then every restart of a single broker, for example for an update, stops all writers. The rule is short: copies minus minimum is the number of brokers that may be away while you still write, and minimum minus one is the number of disks you may lose for good in the worst moment without losing a confirmed event.</p>
<h3>When the last one on the list is gone</h3>
<p>Suppose all in sync replicas are dead, and one broker comes back that was off the list for an hour. Kafka can wait for a better one or let this one lead. If it leads, everything that was written in this hour is gone, and the readers find a log that is shorter than their own places. This is called an unclean leader election. It is switched off by default, so Kafka prefers to stand still. For a topic with measurements from machines you may switch it on. For orders leave it alone.</p>
<h3>Who writes the list</h3>
<p>Somebody must know which broker leads which partition and who is on the list, and this somebody must not be a single machine. For many years Kafka used a separate system for it, ZooKeeper. Newer versions keep this knowledge in a log of their own, which a small group of servers, the controllers, agrees on with a protocol of the Raft family. We studied Raft in the chapter on consensus: a majority must agree, and each leader has a number, the epoch, that only goes up. This mode is called KRaft. Kafka 4.0, released on 18 March 2025, is the first large version without ZooKeeper.</p>
<p>The next program starts three servers that are brokers and controllers at the same time, kills the active controller and then the next one. It tries to make a new topic each time, since this needs a decision of the controllers.</p>
{real('kraft', KRAFT, at(KRAFT, ('kafka-metadata-quorum.sh', 'This tool of Kafka shows who leads the controllers.'), ('"LeaderEpoch"', 'The number of the reign. A larger one wins over a smaller one.'), ('TOPIC_ALREADY_EXISTS', 'After a time out we do not know whether the topic was made. This error is the proof that it was.'), ('create("refunds")', 'Two of three are a majority, so decisions go on.'), ('create("complaints")', 'One of three is not.')),
       needs=('kafkas',), uses=('brokers',), why='It starts three Kafka servers.')}
<p>After the first death another controller led with a higher epoch, and a new topic could be made. After the second death one of three was left. That is no majority, so for 25 seconds nobody could decide anything, although a healthy broker was there. With three controllers you may lose one, with five you may lose two. In a serious installation the controllers are separate machines, so that a busy broker does not disturb them.</p>
<h3>Written does not mean on the disk</h3>
<p>One fact surprises people who come from databases. Kafka does not force each event onto the disk before it answers. It hands the event to the operating system, which writes it a little later. The safety comes from several machines and not from one careful disk. If one machine loses its power, the others have the event. If a whole building loses its power in the same second, the last moment may be gone on all of them. So place the copies in different buildings.</p>
<p>The lesson: do not ask whether an event was saved, ask on how many machines, and let the topic refuse when the answer is one.</p>
{see('system-design', 'sd-replication', 'Replication', 'The same questions for databases: synchronous standbys, lag, failover and two leaders by mistake.')}
''', kw=['replica', 'leader', 'follower', 'ISR', 'in sync replicas', 'acks', 'min.insync.replicas', 'high watermark', 'committed', 'unclean leader election', 'KRaft', 'controller', 'ZooKeeper', 'Raft', 'epoch'])

K.lesson('inside', 'Files, batches and compaction', f'''
<h3>The post van and the taxi</h3>
<p>A letter could be driven to the next town by taxi. It would arrive in half an hour and cost as much as a dinner. The post waits until a van is full, drives once, and each letter costs a few coins. The van is not quicker for a single letter. It is quicker for ten thousand. Nearly all of the speed of Kafka comes from the van, and very little from clever tricks.</p>
<p>Where the comparison ends: a van needs half a day to fill. A producer with a lot to say fills its van in five thousandths of a second.</p>
<h3>What a partition is on the disk</h3>
<p>If you look into the data folder of a broker, you find no secret. Each partition is a folder, for example <code>views-0</code>. In it lie files with names such as <code>00000000000000037108.log</code>. The name is the offset of the first event in this file. Such a file is called a segment. New events go to the end of the last one. When it is full, by default at 1 GB, a new one is begun. Deleting old events means deleting whole old files, which costs nothing, however many events are in them.</p>
<p>Beside each segment lies a small index. To find offset 50,000, the broker looks at the names of the files, picks the one that begins at 37,108, looks into its index for a nearby place and reads on from there. There is no tree and no search through the whole log. The segments and the sparse index are old friends from the chapter on storage engines.</p>
<h3>Measure the van</h3>
<p>The program sends 100,000 small events and lets the client collect them for up to 5 milliseconds. Then it sends 2,000 events of the same size one at a time and waits for the answer after each. Finally it looks at the files. Guess the factor between the two speeds first.</p>
{real('inside', INSIDE, at(INSIDE, ('"segment.bytes"', 'Small files of 4 MB, so that we get to see several.'), ('"linger.ms": 5', 'Wait up to 5 ms for more events before a batch leaves.'), ('wait for the answer after each', 'One request and one answer for each event.'), ('admin.describe_configs', 'Ask the broker where it keeps its files.'), ('kafka-dump-log.sh', 'A tool of Kafka that prints what is in a segment.')),
       needs=('kafka',), why='It looks into the data folder, so it must run on the same machine as the broker.')}
<p>One by one the broker managed something like a thousand events per second, and in batches several hundred thousand. The exact numbers change from run to run, the factor of some hundreds does not. The broker was the same, the events were the same. In the slow case nearly the whole time was spent on waiting for answers. The list of files shows three segments. The name of the second is the offset of its first event, and the third is the one that is being written. Its index has a size of 10 MB because Kafka reserves this space in advance and cuts it down later. The last line is one batch from the first file: thousands of events that were sent, stored and copied as one block.</p>
<p>This is the second half of the trick. The batch is packed by the producer, and the broker writes the same bytes into its file and later sends the same bytes to followers and consumers. It does not take the letters out of the bag. On Linux the operating system can even send a piece of a file straight to the network without copying it through the program, which is called zero copy. And readers that are close to the end usually get their events from the memory of the operating system, so the disk is not read at all. Encryption on the wire changes this. With TLS the broker has to touch the bytes, and zero copy no longer works.</p>
<h3>Turning the knobs</h3>
<p>Two settings of the producer decide when the van leaves. <code>linger.ms</code> is the longest wait, 5 ms by default since Kafka 4.0. <code>batch.size</code> is the size at which it leaves anyway. A larger wait gives larger batches, fewer requests and better compression, because similar events are compressed together. It costs a few milliseconds for each event. With 200 events per second, a wait of 5 ms collects one event on average, so nothing is gained. With 20,000 per second it collects a hundred.</p>
<h3>A log that keeps the last word</h3>
<p>Deleting by age fits things that happened: a click, a payment. It does not fit things that are. Take the prices of a shop. Each change is an event with the product as its key. A new service wants to know all current prices. The price of salt was changed two years ago, so with seven days of retention it is missing. Keeping everything for ever would work, and the service would read two years of tea prices to find the last one.</p>
<p>So there is another way to clean, called compaction. The broker may remove an event when there is a later one with the same key. What remains is at least the last value for each key. To delete a key, you write an event with this key and no value. This is a tombstone, the same idea as in the chapter on storage engines.</p>
<p>The player walks through the two rounds of the cleaner. Watch the offsets in the clean log at the bottom.</p>
{viz('sdmcompact')}
<p>In the first round the cleaner only took notes: the last offset of each key. In the second round it copied each event that was the last of its key and left out the rest. The offsets have holes now, and that does no harm. A reader that asks for offset 2 simply gets the next one that exists. The tombstone of salt stays at first, so that a reader which knows an old price of salt learns that it is gone. After a day, the default of <code>delete.retention.ms</code>, it may be removed as well. A reader that was away for longer may never hear of the deletion.</p>
<p>And now on the real broker. The settings make the cleaner very eager, so that we do not have to wait for hours.</p>
{real('compact', COMPACT, at(COMPACT, ('"cleanup.policy": "compact"', 'Clean by key and not by age. The other two settings only make the demo quick.'), ('("salt", None)', 'No value: salt was removed.'), ('c.assign(', 'Read a partition directly from an offset, without a group.'), ('write("milk", "30")', 'The newest file is never cleaned, so we need a new one.'), ('table[key] = value', 'Later values overwrite earlier ones, and we have the table.')),
       needs=('kafka',), why='It needs a Kafka broker.')}
<p>Before the cleaning there are seven events at the offsets 0 to 6. Afterwards 4, 5 and 6 are left, the last words about tea, rice and salt, and the new event 7 about milk. A reader that goes through these four lines builds the same table as one that reads all eight. This is what makes a compacted topic so useful. It is a table in the form of a log. Kafka uses the trick for itself: the saved places of all consumer groups are events in a compacted topic named <code>__consumer_offsets</code>, with the group and the partition as the key.</p>
<h3>What compaction does not promise</h3>
<p>It runs in the background and only on older files. So a reader can still see several values for one key and must let the last one win. If you want to be certain that a value is unique, a compacted topic is the wrong tool. And it needs keys. Events without a key cannot be compacted. For changes of which every single one counts, such as payments, never use it, because it would throw away the history that you need.</p>
<h3>Fast by itself is a myth</h3>
<p>Teams sometimes move to Kafka for speed and see a thousand events per second, as in the slow half of our program. They wait for each event. The speed is a property of how you use it: many events per request, keys that spread, and readers that handle batches. If your program must wait for each single event before it can go on, a table in Postgres would do as well.</p>
<p>In one line: a partition is a folder of files that only grow at the end, everything travels in batches, and cleaning goes by age for events and by key for states.</p>
''', kw=['segment', 'index', 'batch', 'linger.ms', 'batch.size', 'page cache', 'zero copy', 'sendfile', 'compression', 'log compaction', 'tombstone', 'cleanup.policy', 'consumer offsets topic'])

K.lesson('choose', 'Kafka, RabbitMQ or SQS', f'''
<h3>A post office, a radio station and a library</h3>
<p>Three houses stand on the market square, and all three pass on messages. In the post office somebody sorts each letter by its address, puts it into a box, and when the owner has taken it out, the box is empty. The parcel station next door is run by a company from another town. It has no clerks and no rules for sorting. You put things in, somebody fetches them, and you pay per parcel. The library keeps every newspaper of the last weeks on a shelf. Anyone may come and read, today's or last Tuesday's, and the shelf is as full afterwards as before.</p>
<p>The post office is RabbitMQ, the parcel station is Amazon SQS, the library is Kafka. None of the three is better. A library is a bad place for a parcel, and a post box is a bad place for a newspaper. As always the picture is a little too clean, because each house has begun to copy the others, and we will see how far.</p>
<h3>One question decides most cases</h3>
<p>Ask what the message is. Resize this photo is a job. One worker must do it, it may fail, it may need another try in five minutes, and when it is done, it is of no interest any more. Order 12 was placed is a fact. Several teams want it, some of them do not exist yet, and somebody will want to read last month again.</p>
<p>For a job, the state belongs to the single message, and a queue is built for it. A slow or broken job does not hold up the others. For a fact, the state belongs to the reader, and a log is built for it. The people behind RabbitMQ put it well on their own page of comparison: in Kafka a message is a position in a shared log, in RabbitMQ a message is an independent item of work.</p>
{versus('Three houses for messages', ['', 'RabbitMQ', 'Amazon SQS', 'Kafka'], [
    ['After it was handled', 'Removed', 'Removed', 'Stays until the retention ends'],
    ['Who remembers what is done', 'The broker, for each message', 'The service, for each message', 'One number for each group and partition'],
    ['Several independent readers', 'One queue for each, filled by an exchange', 'One queue for each, filled by a topic service', 'One group for each, nothing is copied'],
    ['Order', 'Per queue, lost with several workers', 'FIFO queues per message group', 'Per partition'],
    ['Reading old messages again', 'Not with queues, with its streams', 'No', 'Yes, that is the point'],
    ['More workers than partitions', 'No limit', 'No limit', 'Idle, except in share groups'],
    ['Who runs it', 'You', 'Amazon', 'You, or a provider']],
    'Jobs into a queue, facts into a log. If you have both, you may well need both.')}
<p>Read the table from top to bottom, and you will find that every row follows from the first one. If a message is removed after the work, somebody must keep a state for each message, a second reader needs a copy of its own, and nothing can be read again. If it stays, the opposite follows in every row. So you do not have to learn seven differences. You only have to learn one.</p>
<p>RabbitMQ shines where messages must find their way by rules. A producer sends to an exchange, and the broker decides with bindings which queues get a copy, for example all orders from India above 10,000 rupees. In Kafka the producer chooses the partition, and each reader gets the whole topic and throws away what it does not want. SQS shines where nobody wants to run a server.</p>
<h3>The borders are moving</h3>
<p>RabbitMQ has streams, which are append only logs with offsets and reading again. Kafka has share groups, which work like a queue: several consumers share one partition, each event is confirmed on its own, a taken event is locked for 30 seconds by default, and deliveries are counted, so that a poison message can be stopped. Share groups are ready for production since Kafka 4.2. So the question is less which product can do it at all. Ask what it was built for, what your team can operate, and what you already have.</p>
<h3>A newspaper on a single partition</h3>
{story('Everything since 1851 in one log', '6 September 2017, The New York Times', '<p>The newspaper had many systems that produced articles, pictures and tags, and many programs that needed them, such as the website, the search and the recommendations. Each source had its own programming interface with its own rules, and to rebuild a search index somebody had to fetch every old article one by one. The team then put everything that was ever published, from 1851 on, into a Kafka topic with a single partition, which they call the Monolog. It has one partition because an article refers to pictures and tags, and these must always come first. In 2017 all of it was less than 100 GB. A program that needs the content reads the log from the beginning and builds its own store. When they change the search, they do not alter the index. They build a new one from the start of the log and switch over.</p>', 'https://www.confluent.io/en-gb/blog/publishing-apache-kafka-new-york-times/')}
<p>This is the clearest use of a log that I know. The log is the truth, and every database behind it is only a view that can be thrown away and built again. Notice also how small the numbers are. They did not take Kafka for speed. They took it for the order and for the reading again. The retention of this topic is for ever, which Kafka allows.</p>
<h3>And a bad day</h3>
{story('4.2 million producers in an hour', '28 August 2025, PagerDuty', '<p>PagerDuty wakes engineers when something breaks. That day its own Kafka cluster broke. A new feature wrote a small event about each use of the programming interface. By mistake the code made a new Kafka producer for every request, in place of one that is used again and again. The brokers keep a note in memory about each producer they have seen. At the peak there were about 4.2 million new producers in an hour, 84 times the normal number. The memory of the brokers ran full, they spent their time on cleaning it up and then failed one after another. For 38 minutes about 95 percent of the incoming events were refused. The feature had been switched on for a growing share of the traffic, which is why it had looked harmless at first.</p>', 'https://www.pagerduty.com/eng/august-28-kafka-outages-what-happened-and-how-were-improving/')}
<p>Two lessons are in it. A producer is an expensive object. It has buffers, connections and an identity. Make one per process and share it. And because so many teams depend on one cluster, a mistake of one team can stop them all. So give each team limits, which Kafka calls quotas, and watch the memory of the brokers and not only the disks.</p>
<h3>What it costs to run</h3>
<p>A serious cluster has at least three brokers and three controllers, it needs updates, monitoring, disks with room for a bad week, and somebody who understands this chapter. For a shop with a hundred orders per hour and three readers this is far too much. A table named events in Postgres, with a growing number as its key, is a log as well. The readers ask for rows with a number above their own and keep their place in another table. You give up very high rates, and you win one system less.</p>
{note('A trap in the table version: two transactions can get the numbers 57 and 58 and commit in the other order. A reader that has seen 58 will then miss 57. Read only rows that are older than the oldest running transaction, or use change data capture, which the next chapter builds.', 'warn')}
{ladder(
    '<p>A log is a book in which everything that happens is written down in order. Everybody reads it with a bookmark of his own.</p>',
    '<p>A topic is cut into partitions, and the key of an event chooses one. Order is kept within a partition. A consumer group shares the partitions, and after a crash it goes on from the last saved place.</p>',
    '<p>Choose the partition count from the peak and the time per event, use three replicas with a minimum of two and acks=all, watch the lag per partition, and make handlers that survive repetition.</p>',
    '<p>Treat the log as the source of truth and databases as views of it. Plan retention against the longest outage of a reader, plan the re-keying of topics before you need it, and isolate tenants with quotas, because a shared log is a shared failure.</p>')}
{setup('Apache Kafka on your own machine', [
    ('Java', 'Kafka 4 needs Java 17 or newer for its servers. <code>java -version</code> shows what you have. macOS: <code>brew install openjdk@21</code>. Debian, Ubuntu or WSL: <code>sudo apt install openjdk-21-jre-headless</code>.'),
    ('Kafka', 'Download <code>kafka_2.13-4.4.0.tgz</code> from <code>archive.apache.org/dist/kafka/4.4.0/</code>, compare its checksum with the .sha512 file beside it, then <code>tar xzf kafka_2.13-4.4.0.tgz</code> and move the folder to <code>~/kafka</code>.'),
    ('Start it', 'In the folder: <code>bin/kafka-storage.sh format --standalone -t $(bin/kafka-storage.sh random-uuid) -c config/server.properties</code>, then <code>bin/kafka-server-start.sh config/server.properties</code>. It listens on port 9092.'),
    ('Windows', 'Use Ubuntu in WSL and follow the Linux lines. The programs that start several servers need it.'),
    ('Python client', 'In a virtual environment: <code>pip install confluent-kafka</code>.'),
    ('Look inside', '<code>bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe</code> shows leaders and replicas, <code>bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group invoices</code> shows the lag.')])}
{lab('A day at the hotel desk', 'Make a topic visits with six partitions. Write one program that adds ten events per second with the room number as the key, and one consumer that waits 0.3 seconds for each event. Start one consumer and watch the lag grow with kafka-consumer-groups.sh. Predict how many consumers you need, start them and compare. Kill one with kill -9 and write down how long its partitions stand still and which events come twice. Then start a second group that reads everything from the beginning and check that the first one does not notice. At last add two partitions and find a room whose events are now in two places.')}
{grow('Put one kind of event into a table with a growing number and let two programs read it, each with its own place.', 'Run a topic with three replicas on three local servers, stop one after another and note what producers and consumers see.', 'Rebuild a search index of a test system from a log, beside the running one, and switch over without a stop.')}
<h3>One system does not have to do everything</h3>
<p>The common mistake at the end is to choose one tool for the whole company, as a matter of taste. Then the photo jobs go through Kafka, and somebody writes a clever program for retries of single events. Or the facts go through a queue, and somebody writes a script to export history. Many healthy systems have a log for facts and a queue, or a plain table, for jobs, and a small consumer that reads facts and turns some of them into jobs.</p>
<p>So ask each message whether it says do this or this happened, and you will rarely be wrong.</p>
''', kw=['RabbitMQ', 'SQS', 'exchange', 'share group', 'streams', 'New York Times', 'Monolog', 'PagerDuty', 'quota', 'event table', 'job versus fact'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Log</b>: records are only added at the end and keep their offset. Reading moves the place of the reader and nothing else.',
    '<b>Partitions</b>: hash(key) mod count. Order holds within a partition. Changing the count moves most keys.',
    '<b>Groups</b>: the same name divides the partitions, another name gets everything again. After a crash the work goes on from the saved place, so some events come twice.',
    '<b>Replicas</b>: committed means on every in sync copy and on at least min.insync.replicas of them. Three copies, minimum two, acks=all.',
    '<b>Inside</b>: segments, sparse indexes and large batches. Clean by age for events and by key for states.',
    '<b>Choice</b>: jobs into a queue, facts into a log.'],
    'Next: how to get a fact from a database into a log and into another database without losing it and without counting it twice.')}
{files('Two tasks: deal out partitions to a group, and find out what a crash repeats.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'A consumer has read an event from a Kafka topic and saved its place. What happens to the event?', ['It is deleted', 'It stays until the retention ends', 'It is hidden for 30 seconds', 'It moves to another partition'], 1, 'The book at the hotel desk.', 'Reading moves only the place of the group. Events are deleted by age or size. Deleting after the work is what a queue does, and hiding for 30 seconds is the visibility timeout of SQS.')
K.quiz('e', 'Two events must be handled in the order in which they happened. What must be true?', ['They have the same key', 'They are written within one second', 'They are in the same topic', 'They are read by the same group'], 0, 'Where does Kafka keep the order.', 'The same key leads to the same partition, and only there the order is kept. The same topic is not enough, because it has many partitions, and different workers of one group may read them.')
K.quiz('e', 'A topic has 6 partitions and a group has 9 members. How many members have nothing to do?', ['0', '3', '6', '9'], 1, 'One reader for each partition.', '9 − 6 = 3. The tempting answer 0 would be right for a normal queue, where workers share single messages.')
K.quiz('e', 'What is the lag of a consumer group?', ['The time a message needs on the network', 'The end of the partition minus the saved place', 'The number of members', 'The age of the topic'], 1, 'How far the ribbon is behind the last page.', 'It counts the events that are written and not yet confirmed as handled. The network time is part of the latency, not of the lag.')
K.quiz('m', 'A worker handles events 100 to 119, saved its place at 110 and crashes. Where does the next worker start?', ['100', '110', '119', '120'], 1, 'It sees only the ribbon.', 'The saved place is 110, so 110 to 119 are handled a second time. 120 would be right if the place had been saved after the last event.')
K.quiz('m', 'A topic has 3 replicas and min.insync.replicas=2. Two brokers are down. What does the last one do with a write that uses acks=all?', ['It accepts it, because it is the leader', 'It refuses it', 'It accepts it and copies it later', 'It deletes old events'], 1, 'A promise that cannot be kept.', 'Only one replica is in sync, and two are asked for. Accepting and copying later is what happens with acks=1, and it can lose the event.')
K.quiz('m', 'Why does Kafka reach hundreds of thousands of events per second on one partition?', ['It keeps everything in memory only', 'Events travel and are stored in large batches at the end of a file', 'It uses a B-tree for each topic', 'It does not store events'], 1, 'The post van.', 'One request carries thousands of events, and the disk writes one long line. Everything is stored in files, and there is no tree that would have to be changed for each event.')
K.quiz('m', 'Which topic is a good candidate for compaction?', ['Payments of customers', 'The current address of each customer', 'Clicks on the home page', 'Temperature values without a key'], 1, 'Only the last word counts.', 'For an address the last value is enough, and the customer is the key. Payments must all be kept. Clicks and values without a key cannot be compacted in a useful way.')
K.quiz('h', 'A topic with keys is changed from 6 to 8 partitions while everything is running. What is the danger?', ['Old events are deleted', 'New events of a key can be handled before older ones of the same key', 'The consumers lose their saved places', 'The brokers must be restarted'], 1, 'Think of the letter C in the player.', 'The key now leads to another partition, where another worker may be quicker. Old events stay where they are, and the saved places of the old partitions stay valid, too.')
K.quiz('h', 'With acks=all a producer gets a time out. What does it know?', ['The event was not saved', 'The event was saved', 'Nothing certain, the event may or may not be in the log', 'The leader is dead'], 2, 'Remember the bad phone line.', 'The answer may have been lost after the saving, or the request before it. That is why it must send again, and why repeated events must be recognised.')
K.quiz('h', 'A group is thrown out again and again, although all workers are healthy. A batch of 500 events takes 7 minutes. What helps?', ['A larger topic', 'Fewer events per request, so that the worker asks again within 5 minutes', 'More partitions', 'A shorter session timeout'], 1, 'There is a second clock.', 'max.poll.interval.ms is 5 minutes by default. A worker that does not ask for new events in that time loses its partitions. A shorter session timeout would only throw out more workers.')
K.quiz('x', 'Three replicas, min.insync.replicas=2, acks=all. How many brokers may be down while writes go on, and how many disks may be lost at the worst moment without losing a confirmed event?', ['1 and 1', '2 and 1', '1 and 2', '2 and 2'], 0, 'Copies minus minimum, and minimum minus one.', '3 − 2 = 1 broker may be away for writing. A confirmed event is on at least 2 machines, so 1 of them may be lost. The answer 1 and 2 is tempting because often three copies exist, but the promise covers only two.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A topic gets 8 MB per second, keeps events for 3 days and has 3 copies. How many TB does it need? (1 TB = 1,000,000 MB, round to one digit after the point)', '6.2', 'Seconds in three days first.', ['3 days are 259,200 seconds.', '8 × 259,200 = 2,073,600 MB, about 2.07 TB.', 'Three copies: 6,220,800 MB.', eq('about 6.2 TB')], check=6.2, tol=0.05)
K.calc('e', 'The end of a partition is at offset 48,200 and the saved place of a group is 45,900. What is the lag?', '2300', 'A simple difference.', ['End: 48,200.', 'Saved: 45,900.', eq('48,200 − 45,900 = 2,300')], check=2300)
K.calc('m', '6,000 events per second arrive, and a worker needs 4 ms for one. How many partitions are needed at least so that the workers can keep up?', '24', 'How much can one worker do.', ['One worker: 1,000 ÷ 4 = 250 events per second.', '6,000 ÷ 250 = 24.', 'Each partition has one worker.', eq('24 partitions')], check=24)
K.calc('m', 'A partition has a lag of 180,000. Its worker handles 700 events per second and 400 arrive. After how many minutes has it caught up?', '10', 'Only the spare speed counts.', ['Spare: 700 − 400 = 300 per second.', '180,000 ÷ 300 = 600 seconds.', eq('10 minutes')], check=10)
K.calc('m', 'A worker saves its place after every 50 events. It crashes at a random moment. How many events are handled twice on average? Take the middle between the best and the worst case, 0 and 49.', '24.5', 'Both ends are equally likely.', ['Best case: it crashed right after saving, 0 events.', 'Worst case: right before saving, 49 finished events.', eq('(0 + 49) ÷ 2 = 24.5')], check=24.5)
K.calc('h', 'One request takes 0.8 ms there and back, and a producer waits for each. Then it sends batches of 500 events, and a batch takes 2 ms. By which factor does the speed rise?', '200', 'Events per second in both cases.', ['One by one: 1,000 ÷ 0.8 = 1,250 per second.', 'In batches: 500 ÷ 0.002 = 250,000 per second.', '250,000 ÷ 1,250.', eq('200 times')], check=200)
K.calc('h', 'A compacted topic holds 2,000,000 keys. Each key is changed 5 times a day, each event has 200 bytes. Cleaning runs when half of the log is old values. How many MB does the topic need at most, right before cleaning? (1 MB = 1,000,000 bytes)', '800', 'Half of it is the clean part.', ['Clean part: 2,000,000 × 200 bytes = 400 MB.', 'When half of the log is old, the old part is as large as the clean one.', eq('400 + 400 = 800 MB'), 'The number of changes per day only decides how often this happens.'], check=800)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('assign', 'm', 'Deal out the partitions, and move as few as possible',
         '<p>Write <code>rebalance(old, members, partitions)</code>. <code>old</code> is a dictionary from member to its list of partitions, <code>members</code> is the list of members that are alive now, and <code>partitions</code> is the number of partitions, numbered from 0. Return a new dictionary from member to a sorted list. Every partition has exactly one member. The counts differ by at most 1, and members that come earlier in <code>members</code> get the larger counts. A member keeps its lowest old partitions, up to its new count. The free partitions are dealt out in increasing order to the members in the order of the list, each being filled up before the next.</p>',
         '''
def rebalance(old, members, partitions):
    # your code here
    return {m: [] for m in members}
''', [('rebalance({}, ["a"], 4)', {'a': [0, 1, 2, 3]}), ('rebalance({"a": [0, 1, 2, 3]}, ["a", "b"], 4)', {'a': [0, 1], 'b': [2, 3]}),
      ('rebalance({"a": [0, 1], "b": [2, 3]}, ["b"], 4)', {'b': [0, 1, 2, 3]}), ('rebalance({"a": [0, 1], "b": [2, 3]}, ["a", "b", "c"], 4)', {'a': [0, 1], 'b': [2], 'c': [3]}),
      ('rebalance({"a": [0], "b": [1]}, ["a", "b", "c"], 2)', {'a': [0], 'b': [1], 'c': []}), ('rebalance({"a": [0, 3], "b": [1, 4], "c": [2, 5]}, ["a", "c"], 6)', {'a': [0, 1, 3], 'c': [2, 4, 5]})],
         '''
def rebalance(old, members, partitions):
    base, extra = divmod(partitions, len(members))
    count = {m: base + (i < extra) for i, m in enumerate(members)}
    new = {m: sorted(old.get(m, []))[:count[m]] for m in members}
    taken = {p for ps in new.values() for p in ps}
    free = [p for p in range(partitions) if p not in taken]
    for m in members:
        while len(new[m]) < count[m]:
            new[m].append(free.pop(0))
        new[m].sort()
    return new
''', 'First work out how many each member should have. Then let everybody keep what fits, and only after that deal out the rest.', '<p>The last test shows why this is worth the trouble. Member b has died, and a and c keep everything they had. Only the two partitions of b move. A simple deal by turns would be shorter to write, and it would move partitions between healthy members, which then have to stop, save their places and begin somewhere else. The usual mistake is to forget the last member with zero partitions, which must still appear in the result.</p>')
K.assign('repeat', 'm', 'What a crash repeats',
         '<p>A worker reads events 0, 1, 2 and so on, one after another. Write <code>handled(total, every, crashes)</code>. The worker saves its place after each <code>every</code> events that it has handled since it started or since the last saving. <code>crashes</code> is a list of numbers. The first run of the worker crashes after it has handled that many events and before it could save them, the second run after the second number, and so on. After the list no run crashes. Every run starts at the saved place. Return a list with the number of times that each event was handled. If a crash number is larger than what is left, the run simply finishes.</p>',
         '''
def handled(total, every, crashes):
    # your code here
    return [0] * total
''', [('handled(5, 2, [])', [1, 1, 1, 1, 1]), ('handled(5, 2, [3])', [1, 1, 2, 1, 1]), ('handled(6, 3, [2, 2])', [3, 3, 1, 1, 1, 1]),
      ('handled(6, 1, [2])', [1, 2, 1, 1, 1, 1]), ('handled(4, 10, [4, 4])', [3, 3, 3, 3]), ('handled(3, 2, [9])', [1, 1, 1])],
         '''
def handled(total, every, crashes):
    times = [0] * total
    saved = 0
    for crash in [*crashes, None]:
        place, since = saved, 0
        done = 0
        while place < total:
            times[place] += 1
            place += 1
            done += 1
            since += 1
            if done == crash:
                break
            if since == every:
                saved, since = place, 0
        else:
            return times
    return times
''', 'The crash comes after the work and before the saving. So test for the crash first.', '<p>In the fourth test the place is saved after every single event, and still event 1 is handled twice. The worker did the work, and the crash came before the saving. Saving more often makes the repetition smaller, and it never makes it zero. In the fifth test the whole list is handled three times, because the worker never gets far enough to save. This happens in real systems when a batch is larger than what a worker can finish between two restarts.</p>')

K.must('Offset', 'The number of a record in its partition. It never changes. The place of a reader is the next offset it wants.')
K.must('Partition', 'hash(key) mod number of partitions. Order only within a partition, one worker of a group per partition.')
K.must('After a crash', 'The next worker starts at the saved place. Work first, then save, and make repetition harmless.')
K.must('Safe settings', '3 replicas, min.insync.replicas=2, acks=all. One broker may be away, one disk may be lost.')
K.must('Lag', 'End minus saved place, for each partition. Time to catch up = lag ÷ (handled − arriving) per second.')
K.must('Job or fact', 'Do this goes into a queue. This happened goes into a log.')

T = K.topic(
    slug='sd-logs-streams', topic='sd-logs-streams', step=(1, 'Facts that travel', 'sd-m1', 'Logs that many programs read, and how a fact gets from one system to another without being lost and without being counted twice.', 'Advanced'),
    title='Logs, Kafka and brokers', short='Logs and Kafka', badge='5.1', minutes=140,
    lead='A log keeps what happened, in order, for everybody who wants to read it. You build a small one, then run a real Kafka: partitions and keys, consumer groups and a worker that crashes, three brokers that die one after another, files, batches and compaction, and a fair comparison with RabbitMQ and SQS.',
    desc='log, Kafka, topic, partition, offset, consumer group, rebalance, lag, replica, ISR, acks, min.insync.replicas, high watermark, KRaft, controller, segment, batch, zero copy, compaction, tombstone, retention, RabbitMQ, SQS, share group',
    summary='Append only logs on a real Apache Kafka 4.4: partitions, groups, in sync replicas, KRaft, compaction, and when a queue is the better choice.',
    keywords=['Kafka', 'log', 'partition', 'offset', 'consumer group', 'ISR', 'compaction', 'KRaft', 'RabbitMQ', 'SQS'],
    recap='<p>A log remembers what happened, a reader remembers where it is. Keep the order per key, keep two safe copies, and expect to see an event twice.</p>',
    added='2026-12-25')
