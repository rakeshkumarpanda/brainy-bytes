# Data in motion 5.4: batch and stream. Checked against "MapReduce: Simplified Data Processing on Large Clusters" (Dean and
# Ghemawat, OSDI 2004), "The Dataflow Model" (Akidau et al., VLDB 2015), the Apache Flink documentation (stateful stream
# processing, timely stream processing, checkpointing) and the Flink blog on end to end exactly once (28 February 2018), the
# Apache Spark SQL tuning guide (broadcast threshold, skew join), the Apache Iceberg table specification, and "Real-Time
# Exactly-Once Ad Event Processing with Apache Flink, Kafka, and Pinot" (Uber, 23 September 2021). The programs named "real"
# ran as processes on one machine, the last one with Apache Kafka 4.4.0 and PostgreSQL 16. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-batch-stream')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


MR = r'''
# A small MapReduce with real processes and real files. Two workers die in the middle.
import collections
import json
import multiprocessing as mp
import multiprocessing.connection as wires
import os
import random
import shutil
import tempfile
import time
import zlib

REDUCERS, LEASE = 3, 1.0                                       # seconds until a silent worker counts as dead
home = os.environ.get("MR_HOME") or tempfile.mkdtemp(prefix="mr-")
os.environ["MR_HOME"] = home                                   # the worker processes must use the same folder


def map_task(nr):
    """Read one piece of the text and sort its words into one file per reducer."""
    buckets = collections.defaultdict(collections.Counter)
    for word in open(f"{home}/in-{nr}").read().split():
        buckets[zlib.crc32(word.encode()) % REDUCERS][word] += 1         # a combiner: add up at once
    for r in range(REDUCERS):
        save(f"mid-{nr}-{r}", sorted(buckets[r].items()))


def reduce_task(r, maps):
    """Fetch the own part of every map result, bring equal words together and add them up."""
    total = collections.Counter()
    for nr in range(maps):
        for word, n in json.load(open(f"{home}/mid-{nr}-{r}")):
            total[word] += n
    save(f"out-{r}", sorted(total.items()))


def save(name, data):
    part = f"{home}/{name}.{os.getpid()}"
    json.dump(data, open(part, "w"))
    os.replace(part, f"{home}/{name}")                         # the finished file appears in one moment


def worker(wire, dies_at):
    for done in range(99):
        wire.send("give me work")
        kind, nr, maps = wire.recv()
        if done == dies_at:
            os._exit(1)                                        # took a task and says nothing any more
        map_task(nr) if kind == "map" else reduce_task(nr, maps)
        wire.send((kind, nr))


def coordinator(maps, deaths):
    lines = {}                                                 # our end of the wire -> name of the worker
    for name in range(4):
        ours, theirs = mp.Pipe()
        mp.Process(target=worker, args=(theirs, deaths.get(name)), daemon=True).start()
        lines[ours] = name
    again, waiting = 0, []
    for kind, count in (("map", maps), ("reduce", REDUCERS)):  # no reducer starts before the last map is done
        state = {nr: 0.0 for nr in range(count)}               # 0 = free, a time = given out, None = done
        while any(s is not None for s in state.values()):
            for wire in wires.wait(lines, timeout=0.05):
                try:
                    message = wire.recv()
                except EOFError:
                    lines.pop(wire)                            # this worker is gone, its task runs into the time limit
                    continue
                if message == "give me work":
                    waiting.append(wire)
                elif message[0] == kind:
                    state[message[1]] = None                   # a second answer for the same task does no harm
            free = [nr for nr, s in state.items() if s is not None and time.time() - s > LEASE]
            while free and waiting:
                nr = free.pop(0)
                again += state[nr] > 0
                state[nr] = time.time()
                waiting.pop(0).send((kind, nr, maps))
    return again


if __name__ == "__main__":
    rng, everything = random.Random(7), collections.Counter()
    for nr in range(8):
        words = rng.choices(["tea", "rice", "salt", "milk", "dal", "ghee", "egg"], [40, 25, 12, 10, 7, 4, 2], k=20000)
        everything.update(words)
        open(f"{home}/in-{nr}", "w").write(" ".join(words))
    again = coordinator(8, deaths={1: 1, 2: 2})                # worker 1 dies at its 2nd task, worker 2 at its 3rd
    result = {}
    for r in range(REDUCERS):
        part = json.load(open(f"{home}/out-{r}"))
        print(f"out-{r}:", part)
        result.update(part)
    print("tasks given out a second time:", again)
    print("words:", sum(result.values()), " same as counting in one program:", result == dict(everything))
    shutil.rmtree(home)
'''

K.code('joins', r'''
import random
import zlib

rng = random.Random(3)
MACHINES = 4
shops = {f"s{n}": f"city {n % 5}" for n in range(100)}                        # a small table, 100 rows
sales = [(f"s{rng.randrange(100)}", 10) for _ in range(20_000)]               # a large one
skewed = [("s7", 10) if rng.random() < 0.5 else row for row in sales]         # half of all sales in one shop


def home_of(key):
    return zlib.crc32(key.encode()) % MACHINES


def shuffle_join(rows):
    """Send both tables over the network, so that equal keys meet on one machine."""
    load = [0] * MACHINES
    moved = 0
    for i, (shop, _) in enumerate(rows):
        target = home_of(shop)
        moved += target != i % MACHINES                     # row i lies on machine i % 4 at the start
        load[target] += 1
    return moved, load


def broadcast_join(rows):
    """Leave the large table where it is and copy the small one to every machine."""
    load = [len(rows) // MACHINES] * MACHINES
    return len(shops) * MACHINES, load


def salted_join(rows, hot, pieces):
    """Cut the hot key into pieces: s7#0, s7#1 and so on. The other table is copied for each piece."""
    load = [0] * MACHINES
    for i, (shop, _) in enumerate(rows):
        key = f"{shop}#{i % pieces}" if shop == hot else shop
        load[home_of(key)] += 1
    return load


for name, rows in (("even", sales), ("skewed", skewed)):
    moved, load = shuffle_join(rows)
    print(f"{name:7s} shuffle:   {moved:6d} rows moved, load {load}, slowest {max(load)}")
    moved, load = broadcast_join(rows)
    print(f"{name:7s} broadcast: {moved:6d} rows moved, load {load}, slowest {max(load)}")
load = salted_join(skewed, "s7", 8)
print(f"skewed  salted:                       load {load}, slowest {max(load)}")
''', long=True)

LAKE = r'''
# A table made of files. A commit swaps one small pointer, and readers never see half of a change.
import json
import os
import shutil
import tempfile
import threading

home = tempfile.mkdtemp(prefix="lake-")


class Conflict(Exception):
    pass


def write(name, data):
    json.dump(data, open(f"{home}/{name}", "w"))
    return name


def newest():
    """The highest version that exists. Real tables ask a catalog for this."""
    n = 0
    while os.path.exists(f"{home}/v{n + 1}.json"):
        n += 1
    return n


def snapshot(version=None):
    n = newest() if version is None else version
    return n, (json.load(open(f"{home}/v{n}.json")) if n else [])


def commit(based_on, files):
    """Make version based_on + 1, if nobody else has made it."""
    draft = write(f"draft-{threading.get_ident()}", files)
    try:
        os.link(f"{home}/{draft}", f"{home}/v{based_on + 1}.json")     # fails if the name is taken
    except FileExistsError:
        raise Conflict from None


def add(name, rows, wait=None):
    """Add rows. Another writer may be quicker, then look again and try again."""
    data = {"file": write(name, rows), "rows": len(rows), "min": min(rows), "max": max(rows)}
    tries = 0
    while True:
        tries += 1
        version, files = snapshot()
        if wait and tries == 1:
            wait.wait()                                                # both have seen the same version
        try:
            commit(version, files + [data])
            return tries
        except Conflict:
            pass                                                       # the data file can stay, only the list is new


def read(version=None, at_least=None):
    _, files = snapshot(version)
    chosen = [f for f in files if at_least is None or f["max"] >= at_least]
    rows = [r for f in chosen for r in json.load(open(f"{home}/{f['file']}")) if at_least is None or r >= at_least]
    return sorted(rows), f"{len(chosen)} of {len(files)} files opened"


add("a.data", [3, 8, 12])
add("b.data", [20, 25, 31])
write("c.data", [99, 98])                                              # a writer that died before its commit
print("version", newest(), *read())

gate, tries = threading.Barrier(2), []
two = [threading.Thread(target=lambda n=n: tries.append(add(f"{n}.data", [n], gate))) for n in (40, 50)]
for t in two:
    t.start()
for t in two:
    t.join()
print("two writers at once, tries:", sorted(tries), " version", newest())
print("now:       ", *read())
print("version 2: ", *read(version=2))
print("above 30:  ", *read(at_least=30))
version, files = snapshot()
write("big.data", read()[0])
commit(version, [{"file": "big.data", "rows": 8, "min": 3, "max": 50}])  # many small files become one
print("compacted: ", *read(), " version", newest())
shutil.rmtree(home)
'''

K.code('windows', r'''
SALES = [("10:01", "10:01", 5), ("10:03", "10:04", 7), ("10:04", "10:12", 9),      # the third came late
         ("10:06", "10:07", 3), ("10:11", "10:13", 4), ("10:13", "10:13", 6)]      # (happened, arrived, rupees)


def minutes(clock):
    h, m = clock.split(":")
    return int(h) * 60 + int(m)


def clock(m):
    return f"{m // 60}:{m % 60:02d}"


def tumbling(t, size):
    start = t - t % size
    return [start]


def sliding(t, size, slide):
    start = t - t % slide
    return sorted(s for s in range(start, t - size, -slide))


def count(which, windows):
    total = {}
    for happened, arrived, rupees in SALES:
        t = minutes(happened if which == "happened" else arrived)
        for start in windows(t):
            total[start] = total.get(start, 0) + rupees
    return "  ".join(f"{clock(s)} {v}" for s, v in sorted(total.items()))


def sessions(gap):
    """A session ends when nothing happens for longer than the gap."""
    found = []
    for t, rupees in sorted((minutes(h), r) for h, _, r in SALES):
        if found and t - found[-1][1] <= gap:
            found[-1][1], found[-1][2] = t, found[-1][2] + rupees
        else:
            found.append([t, t, rupees])
    return "  ".join(f"{clock(a)} to {clock(b)} {r}" for a, b, r in found)


print("5 minutes, by arrival:   ", count("arrived", lambda t: tumbling(t, 5)))
print("5 minutes, by event time:", count("happened", lambda t: tumbling(t, 5)))
print("10 minutes, every 5:     ", count("happened", lambda t: sliding(t, 10, 5)))
print("sessions, gap 2 minutes: ", sessions(2))
''')

K.code('watermark', r'''
EVENTS = [("A", 1, 5), ("B", 2, 1), ("A", 4, 2), ("A", 7, 3), ("B", 6, 4), ("A", 12, 1),
          ("B", 3, 8), ("B", 11, 2), ("A", 9, 6), ("B", 16, 1), ("A", 17, 1)]     # (source, minute, rupees)
SIZE = 5


def run(slack, allowed):
    """slack: how far a source may be out of order. allowed: how long a closed window can still be corrected."""
    seen, open_windows, closed, dropped, out = {"A": 0, "B": 0}, {}, set(), 0, []
    mark = 0
    for source, minute, rupees in EVENTS:
        start = minute - minute % SIZE
        if start + SIZE + allowed <= mark:
            dropped += rupees                              # nobody waits for this window any more
        else:
            open_windows[start] = open_windows.get(start, 0) + rupees
            if start in closed:
                out.append(f"{start}: corrected to {open_windows[start]}")
        seen[source] = max(seen[source], minute)
        mark = max(mark, min(seen.values()) - slack)       # the slowest source decides
        for s in sorted(open_windows):
            if s + SIZE <= mark and s not in closed:
                closed.add(s)
                out.append(f"{s}: {open_windows[s]}")
    return out, dropped


for slack, allowed in ((0, 0), (4, 0), (0, 5)):
    out, dropped = run(slack, allowed)
    print(f"slack {slack}, allowed lateness {allowed}:", ", ".join(out), "| dropped", dropped)
''')

STREAM = r'''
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
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('mapreduce', 'MapReduce: many hands, one count', f'''
<h3>Counting the votes of a country</h3>
<p>On the evening of an election nobody carries all ballot papers into one hall. The papers stay where they are, in thousands of schools. In each school a few helpers sort them into piles, one pile for each party, and count. Then only the small sheets with the results travel. In the capital sits one team for each party. The team for the blue party collects the blue numbers from all schools and adds them up. It never looks at any other colour. At midnight there is a result, although no single person has seen more than a few hundred papers.</p>
<p>The schools are the workers of the first phase, the map. The piles are partitions, and the sheets on the road are the shuffle. The teams in the capital are the second phase, the reduce. One thing is different with computers. If a school burns down, its papers are lost. In our system the input is stored several times, so another worker can count the same pile again.</p>
<h3>Why one machine is not enough</h3>
<p>Take a file of 1 terabyte with the page views of a month. One disk that reads 200 megabytes per second needs 1,000,000 ÷ 200 = 5,000 seconds just to read it, about 83 minutes. With 100 machines that each read a hundredth, it takes 50 seconds. The reading is easy to divide. The trouble starts with the questions. How often was each page opened. The views of page 88 are spread over all 100 machines, and none of them knows the total.</p>
<p>So we need two moves. First each machine works alone on its own piece. Then the partial results must be sent so that everything about one page meets on one machine. In 2004 Jeffrey Dean and Sanjay Ghemawat of Google showed that very many problems fit into this shape, and that a programmer needs to write only two small functions. The map function turns a piece of input into pairs of key and value. The reduce function gets one key with all its values and makes a result. Everything between, the sending, the sorting and the dying machines, is the task of the system.</p>
<h3>From words to buckets</h3>
<p>How does a map worker know where to send a pair. It uses the trick from the chapter on partitioning: reducer = hash(key) mod R, where R is the number of reducers. Since every worker uses the same rule, all pairs of the word tea end at the same reducer, without anybody having talked about it. Each map task writes R buckets onto its own disk. When all map tasks are done, reducer 0 fetches bucket 0 from every machine, reducer 1 fetches bucket 1, and so on. A reducer sorts what it has got, so that equal keys stand side by side, and works through them.</p>
<p>In the player each line of text is a map task. Follow the word tea through the first example, and count how many machines have touched it at the end. Then look at what is lost in the second example when a worker dies.</p>
{viz('sdmmr')}
<p>The word tea was found by two map tasks, and all its copies met at reducer 0. That is why reducer 0 could say 3 without asking anybody. In the second example the worker of task 2 died after its work. Its buckets were on its own disk and gone with it, so the whole task was done again elsewhere. In the third example there was only one word. The second reducer had nothing to do, and a hundred more would not have helped. Keep this picture for the next lesson.</p>
<h3>Death is a normal case</h3>
<p>With one machine that fails once in three years you do not think about it. With 1,000 such machines about one fails every day, and a job over many hours will meet it. MapReduce has a very simple answer. A coordinator gives out the tasks and remembers who has which. If a worker is silent for too long, its task is given to somebody else. This is safe for one reason only: a map or a reduce task is a pure function of its input. It changes nothing outside, so doing it twice gives the same result as doing it once.</p>
<p>One detail makes it complete. A worker may be slow and not dead, and then two of them finish the same task. Each writes into a file with a temporary name and renames it at the end. A rename happens in one moment, so readers see either no file or a complete one, and it does not matter whose it was.</p>
<h3>Real processes, and two of them die</h3>
<p>The program builds all of this on your machine: eight pieces of text, four worker processes, three reducers and a coordinator with a limit of one second. Two workers end without a word right after they have taken a task. At the end the result is compared with a simple count in one program.</p>
{real('mapreduce', MR, at(MR, ('zlib.crc32(word.encode()) % REDUCERS', 'Every worker computes the same reducer for the same word.'), ('def reduce_task', 'It gets the same bucket from every map task.'), ('os.replace(part', 'The temporary file becomes the real one in a single step.'), ('os._exit(1)', 'The worker has taken a task and dies.'), ('for kind, count in', 'The second phase begins only when the first is complete.'), ('except EOFError', 'The line is dead. We could act at once, and we wait for the limit, as with a machine that is only silent.'), ('time.time() - s > LEASE', 'Free are new tasks and those that were given out too long ago.'), ('deaths={1: 1', 'Which worker dies after how many finished tasks.')),
       needs=(), why='It starts several processes and writes files.')}
<p>Each of the three output files holds different words. Tea is only in the file of reducer 0, rice only in the one of reducer 2. Two tasks were given out a second time, one for each dead worker. The sum is 160,000 words, which is 8 × 20,000, and the last line says that the result equals the count in one program. If you let more workers die, the program gets slower, and the numbers stay the same, as long as one worker lives.</p>
<p>The line with the combiner is worth a second look. A map task does not send the word tea eight thousand times. It adds up its own copies first and sends tea with one number. This works for sums, counts and largest values, since it does not matter in which groups you add. For an average it does not work directly. Send the sum and the count, and divide at the end.</p>
<h3>Numbers from the first paper</h3>
{story('A sort of one terabyte, with murder in the middle', '2004, Google', '<p>The paper describes a sort of 10 billion records of 100 bytes each, about 1 terabyte. On a cluster of about 1,800 machines it took 891 seconds. Then the authors switched off a small feature, the backup tasks. Near the end of a job the system starts the last open tasks a second time on other machines and takes whichever copy finishes first. Without this the same sort took 1,283 seconds, 44 percent longer, because a few slow machines held up everybody. In a third run they killed 200 of 1,746 worker processes on purpose, several minutes into the job. It took 933 seconds, only 5 percent more than the normal run.</p>', 'https://research.google/pubs/pub62/')}
<p>Slow machines cost more than dead ones. A dead one is noticed after a while and replaced. A slow one works on, and everybody waits. This is the long tail that we know from the first chapters, and the cure is the same: ask a second one and take the first answer.</p>
<h3>What came after</h3>
<p>Few people write plain MapReduce today. Its weakness is that every phase writes all results to disk and the next one reads them again. A question with ten steps does this ten times. Newer engines such as Apache Spark take the whole chain of steps as one plan, keep results in memory where they can, and write to disk only for the shuffle. If a part is lost, they work it out again from the plan. You write SQL or a few lines about tables. But below, there is still a map, a shuffle and a reduce, and when a query is slow, the reason almost always lies in the shuffle.</p>
<p>And before you start a cluster, look at the size. A single modern machine reads several gigabytes per second from fast disks. A question over 50 gigabytes takes it seconds to minutes, without any network. Many clusters were built for data that would have fitted on one laptop. The belief that much data always needs many machines was more true in 2004 than today.</p>
<p>Work on the pieces where they lie, send only what must meet, and make every task so clean that anybody may do it again.</p>
''', kw=['MapReduce', 'map', 'reduce', 'shuffle', 'combiner', 'coordinator', 'worker', 'backup task', 'straggler', 'atomic rename', 'Spark', 'batch processing', 'deterministic task'])

K.lesson('joins', 'Joins, shuffles and the key that is too heavy', f'''
<h3>Two lists for one party</h3>
<p>Three sisters prepare a great party in three houses. One list says who comes, 900 names, 300 in each house. A second list says who eats what, also 900 lines, mixed over the three houses in another order. To write the place cards, each name must meet its meal. They agree: names from A to H go to Asha, I to P to Bina, Q to Z to Charu. For an hour messengers run between the houses. Then each sister has all names and all meals of her letters and writes cards alone.</p>
<p>The next year the second list is short. It only says what each of the five villages eats. Nobody sends names around this time. They copy the short list twice, each house gets one, and everybody begins at once. The houses are machines, the lists are tables, and to bring rows with the same key together is a join. The first way is called a shuffle join, the second a broadcast join. The sisters differ from machines in one respect. They would soon complain if one of them had 700 of the 900 names. Machines say nothing. The job is just slow.</p>
<h3>The price list of moving data</h3>
<p>Inside one machine a join costs memory and time. Between machines it costs the network, which is much slower than memory. Say we have 1 terabyte of sales on 100 machines and 20 megabytes of shops. In a shuffle nearly every row must move, since only one in a hundred lies by chance on the right machine. So about 990 gigabytes travel. In a broadcast the shops go to each of the 100 machines, and that is 100 × 20 megabytes = 2 gigabytes. The result is the same, and the difference in traffic is a factor of about 500.</p>
<p>The broadcast works as long as the small table fits into the memory of every machine. Two large tables need the shuffle. After it, each machine has two heaps with the same keys and joins them alone. For very large heaps it sorts both by the key and walks through them side by side with two fingers, which is called a sort-merge join. For smaller ones it puts one heap into a hash table and looks up each row of the other.</p>
<h3>See the rows travel</h3>
<p>In the player each letter is a sale in that shop. Twelve sales lie on three machines, and there are three shops. Compare the number of rows that travelled in the first two examples. In the third example one shop sells far more than the others. Look at the fullest machine.</p>
{viz('sdmjoin')}
<p>With the shuffle 14 rows travelled, 11 sales and the 3 shops. With the broadcast it was 9, three copies of the small table. With twelve sales this is a small gain, with twelve billion it would still be 9. Then came shop A with seven of nine sales. All seven had to go to one machine, because equal keys must meet. That machine had 7 sales, the others 1 each. The job takes as long as the fullest machine, so two of the three machines were paid for waiting. This is called skew. In the last example the heavy key was cut into three pieces that take turns, and each machine had 3.</p>
<h3>Twenty thousand rows</h3>
<p>The program counts the same thing with more rows. 20,000 sales in 100 shops lie on 4 machines. In the second data set half of all sales belong to the shop s7. It prints how many rows had to move and how many each machine got. No row is really sent. We only count, because the counts decide the time.</p>
{run('joins')}
<p>In the even case the shuffle moves 15,025 rows, about three quarters, since one in four was already at home. The broadcast moves 400, that is 100 shops for each of 4 machines. Both spread the work evenly, around 5,000 each. In the skewed case the shuffle moves nearly the same number of rows, 15,030, but one machine gets 12,499 and the others about 2,500. The job takes about two and a half times as long, and more machines would not change that, because the shop s7 cannot be divided by a hash. The broadcast does not care about skew, since sales do not move at all. And with the hot key cut into 8 pieces, the slowest machine has 5,069 rows.</p>
<h3>How to cut a key that must stay whole</h3>
<p>The trick is called salting. For the heavy key you add a number to it: s7#0, s7#1, up to s7#7. These are different keys and go to different machines. The row of the shop s7 in the other table must then be copied once for each number, so that every piece finds its partner. If you want a sum per shop in the end, each piece gives a partial sum, and a second small step adds the eight of them. You pay with a few copies and one more step.</p>
<p>Modern engines do much of this by themselves. Spark chooses a broadcast when it believes a table to be smaller than 10 megabytes, a limit that you can change. It also looks at the real sizes after a shuffle. A partition that is more than 5 times as large as the median and larger than 256 megabytes is split. But the engine works with estimates. If the statistics of a table are old, it takes a table of 40 gigabytes for a small one, tries to copy it to every machine, and all of them run out of memory.</p>
<h3>Keys that are heavy by accident</h3>
<p>The heaviest key in many companies is no large customer. It is the empty value. If a third of all page views come from people who are not logged in, their customer number is empty, or it is 0 or the word unknown. A join by customer number sends all of them to one machine, only to find that there is no partner. So filter such rows out before the join, and add them again afterwards if you need them.</p>
{table(['What you have', 'Method', 'What moves'], [
    ['One table fits into memory', 'broadcast join', 'copies of the small table'],
    ['Two large tables', 'shuffle, then sort-merge or hash', 'nearly all rows of both'],
    ['Two large tables, stored by the same key', 'join without a shuffle', 'nothing'],
    ['One heavy key', 'cut the key into pieces, or a broadcast', 'some copies'],
    ['Heavy key is empty', 'filter it out first', 'less']])}
<p>Go through the table from the top and stop at the first line that fits. The third line deserves attention when you design tables. If sales and payments are both stored in partitions by customer, the rows that belong together already lie together, and the most expensive step disappears from every query for good.</p>
<h3>Reading the clock of a slow job</h3>
<p>When a job is slow, open its page in the engine and look at the times of the single tasks in one stage. If all 200 tasks take four minutes, you need more machines or less data. If 199 take ten seconds and one takes four hours, you have skew, and more machines are wasted money. It is the most common wrong reflex in this field to double the cluster in such a case. The bill doubles, and the last task takes exactly as long as before.</p>
<p>So ask first what has to travel, then who gets the most. The network decides how much a join costs, and the heaviest key decides how long it takes.</p>
''', kw=['join', 'shuffle join', 'broadcast join', 'sort-merge join', 'hash join', 'skew', 'salting', 'hot key', 'partition', 'Spark', 'adaptive query execution', 'null key', 'co-partitioned'])

K.lesson('lake', 'Tables made of files: the lakehouse', f'''
<h3>The recipe binder in the hotel kitchen</h3>
<p>A hotel has a binder with 300 recipe sheets. The chef wants to change twelve of them. If he takes out one sheet after another, a cook who comes in the middle finds six new and six old recipes, and the sauce does not match the meat. So the chef does it in another way. He leaves all old sheets where they are and adds twelve new ones. Then he writes a new table of contents that names 300 sheets, twelve of them new. At last he takes the old contents page off the hook on the wall and hangs the new one there. A cook who had already taken the old page with him cooks after the old recipes, all of them. A cook who comes later sees only the new ones. Nobody ever sees a mixture.</p>
<p>The sheets are data files, the contents page is a snapshot, and the hook is a small pointer that names the current snapshot. This is the whole idea behind the open table formats of today. The picture leaves out one problem. If two chefs hang up new pages in the same minute, the changes of the first one must not be lost.</p>
<h3>A folder is not a table</h3>
<p>The results of big jobs are files. They lie in an object store, which is cheap, nearly endless and does not know tables. Usually the files are in a format that stores columns together, such as Parquet, so that a query that needs 3 of 80 columns reads only these three. Such a store full of files is called a data lake. For years a table was simply a folder: everything in it belongs to the table.</p>
<p>This has sharp edges. A job writes 200 files and dies after 120. A reader who looks into the folder sees 120 files and counts happily. A second job replaces the files of yesterday, and for some minutes there are both or none. An object store cannot rename a folder in one step either, so the trick of the last lesson is not available for many files at once. And to delete one customer from a file, you must write the whole file again, while others are reading it.</p>
<h3>The list decides, not the folder</h3>
<p>The way out is to separate two things. Data files are written once and never changed. Which of them belong to the table is said by a list, and the list is also a file that is never changed. A new version of the table is a new list. What changes is one tiny thing, the pointer to the current list. It can be swapped in one step, for example by a row in a database that is called the catalog.</p>
<p>If a job dies after 120 files, no list names them. They are litter, and a cleaning program collects them later. For the reader nothing has happened. If two jobs want to swap at the same time, the swap says: change from version 4 to my version 5. Only one can succeed. The other one looks at the new version, puts its own files into a list based on it, and tries again. This is the expected version that we met in event sourcing.</p>
<h3>Eighty lines that behave like a table</h3>
<p>The program builds such a table with small JSON files. A new version is made with <code>os.link</code>, which fails if the name is already taken, so it is our swap. Watch a writer that dies, two writers at the same moment, a look into the past, and a query that opens only some of the files.</p>
{real('lake', LAKE, at(LAKE, ('os.link(f', 'One step that either works or fails. Two writers cannot both make version 4.'), ('data = {"file"', 'For each data file the list keeps the smallest and the largest value.'), ('raise Conflict', 'Somebody else was quicker.'), ('the data file can stay', 'Only the small list must be written again, not the data.'), ('chosen = [f for f', 'Files that cannot contain a match are not even opened.'), ('a writer that died', 'The file is there, and no list names it.'), ('gate, tries', 'Both writers read version 2 before either commits.'), ('read(version=2)', 'Old lists still exist, so the past can be read.'), ('many small files become one', 'Compaction is only another commit.')),
       needs=(), why='It writes files into a folder of its own.')}
<p>After two additions the table is at version 2 with six rows. The file c.data with 99 and 98 lies in the folder and does not appear, because its writer never committed. Then two writers begin at once from version 2. One needs 1 try, the other 2, and the table ends at version 4 with both new rows. Version 2 can still be read and has its six old rows. For rows above 30 only 3 of 4 files were opened, since the list knew that the largest value in the first file is 12. At the end the four small files became one large one as version 5, with the same rows.</p>
<h3>Iceberg, Delta and the word lakehouse</h3>
<p>Apache Iceberg is an open specification for exactly this, and Delta Lake and Apache Hudi are relatives. In Iceberg a metadata file describes the table and its snapshots. Each snapshot points to a list of manifests, and these name the data files with their smallest and largest values. The catalog holds the pointer, and a commit is an atomic swap of it. Writers work optimistically and try again after a conflict. Readers keep the snapshot with which they have started. The specification says that no rename and no writing into the middle of a file is needed, so it works on simple object stores.</p>
<p>The word lakehouse means that these cheap files now behave like the tables of a data warehouse, with transactions, changes of columns and a history, and that several engines can use the same table. Your nightly Spark job, a stream job and a small query on a laptop all read the same list.</p>
<h3>Deleting without rewriting</h3>
<p>One question remains. If files never change, how do you delete one row. There are two ways. Copy on write makes a new version of the whole file without this row. Writing is dear and reading stays quick. Merge on read writes a small note, row 17 of file 5 is gone, and each reader takes it into account. Writing is quick, and reading gets slower with each note, until a compaction cleans up. Choose the first for tables that change rarely and are read often, and the second for tables that get many small changes.</p>
<h3>Litter, small files and a history that costs</h3>
<p>Such tables need housework, and forgetting it is the common way to fail. A stream job that commits every ten seconds makes 8,640 commits a day, each with a few tiny files. After a month a simple query has to open more than a quarter of a million files and spends its time on that. So merge small files regularly into pieces of some hundred megabytes, and commit no more often than readers need it.</p>
<p>Old snapshots keep old files alive. If you rewrite a table of 10 terabytes every night and keep 30 days of history, you pay for up to 300 terabytes. Let snapshots expire after some days. This also matters for the law. A person who was deleted from the newest version still stands in the older ones, until they are gone, too.</p>
<p>Some people take these tables for a replacement of their database. They are not. A commit takes from a part of a second to seconds, and two writers on the same table disturb each other. For the orders of a shop with a hundred small changes per second stay with Postgres. For the analysis of all orders of ten years, the files are cheaper by far.</p>
<p>Never change a file, change the list. That one habit gives you safe commits, a past you can visit, and readers who are never surprised.</p>
''', kw=['lakehouse', 'data lake', 'Apache Iceberg', 'Delta Lake', 'Parquet', 'snapshot', 'manifest', 'catalog', 'optimistic concurrency', 'time travel', 'compaction', 'merge on read', 'copy on write', 'object store', 'columnar'])

K.lesson('time', 'Streams, windows and two kinds of time', f'''
<h3>Postcards from a journey</h3>
<p>An aunt travels through India for three weeks and writes a postcard every day. At home the family pins them to a wall calendar. The card from Tuesday arrives on Friday, the one from Wednesday already on Thursday, and three cards from the mountains come together, ten days late. Grandfather pins each card on the day on which the postman brought it. At the end the calendar says that the aunt did nothing for a week and then saw three towns in one day. Grandmother takes the cards down and pins each one on the date that the aunt has written on it. Now the calendar shows the journey.</p>
<p>The date on the card is the event time, the moment at which something happened. The day of the postman is the processing time, the moment at which our system handles it. The calendar tells you about the aunt if you use the first and about the post office if you use the second. In software the difference is mostly some milliseconds, and now and then it is hours, and because of now and then we need this lesson.</p>
<h3>From a run at night to a run without end</h3>
<p>The jobs so far had a beginning and an end. All data is there, the job runs, the result is there. This is batch processing. It is simple and thorough, and its results are old. A report that runs at two in the morning about yesterday tells you about a broken payment page up to 26 hours after it broke.</p>
<p>The first idea is to run more often, every hour or every five minutes. That works for a long way. But at the borders of each run something is always cut in half. A customer who puts things into the basket at 9:58 and pays at 10:03 belongs to two runs. The other idea is a program that never ends. It takes each event when it comes, changes a small state and gives out results all the time. This is stream processing. A batch is then nothing but a stream that has an end.</p>
<h3>Cutting the endless into boxes</h3>
<p>You cannot add up something that never ends. You can add up five minutes of it. Such a piece is called a window, and there are three common kinds. Tumbling windows lie side by side without a gap, 10:00 to 10:05, 10:05 to 10:10. Each event is in exactly one. Sliding windows overlap, for example the last ten minutes, renewed every five. Each event is then in two of them. Session windows have no fixed length. They hold the activity of one person and end when nothing has happened for a while, like one visit to a shop.</p>
<p>To find the tumbling window of an event is simple arithmetic: start = t − (t mod size). An event of minute 7 with windows of 5 minutes gives 7 − 2 = 5. What matters is which t you use. In the player each event is written with two numbers, happened and arrived. The line between two points shows the way through the network. Play the first two examples with the same events, once by arrival and once by event time, and look at the first two boxes.</p>
{viz('sdmwindow')}
<p>By arrival the late event from minute 4 fell into the box from 5 to 9, so the first box was one short and the second one too full. By event time all boxes were right. In the example with the tunnel four events arrived together in minute 10, and by arrival they made a peak that never happened. A person who watches such a chart calls the team at night because of a storm of orders, and it was only a train that had come out of a tunnel. There is a second reason for event time. If you repeat the job tomorrow with the same events, arrival times are different and event times are not. Only with event time do you get the same answer twice.</p>
<h3>Three kinds of windows on one list</h3>
<p>The program takes six sales, each with its two times and an amount, and sums them up in four ways. The third sale happened at 10:04 and arrived at 10:12. Before you run it, work out by hand in which five minutes its 9 rupees will be, for both kinds of time.</p>
{run('windows')}
<p>By arrival the box 10:00 has 12 rupees and the box 10:10 has 19. By event time it is 21 and 10. The difference is 9 in both, the late sale. In the third line the windows are ten minutes long and begin every five. Now every sale counts twice, so the numbers add up to 68, which is 2 × 34. The sum of overlapping windows is never the sum of the day, and adding them up is a popular mistake in reports. In the last line a gap of more than 2 minutes ends a session. The four sales from 10:01 to 10:06 are one visit with 24 rupees, and the two from 10:11 to 10:13 another one with 10.</p>
<h3>Where the time on the card comes from</h3>
<p>Event time is only as good as the clock that wrote it. Phones have wrong clocks, sometimes by years. A common method is to send two times: when it happened and when the phone sent it, both by the phone's own clock. The server notes its own time at arrival. If the phone says it was sent at 9:00 and the server received it at 9:20, the clock of the phone is about 20 minutes behind, and the event can be corrected by the same amount. Refuse times that lie in the future. One event with the year 2090 can do great damage, as the next lesson shows.</p>
<h3>What a window costs</h3>
<p>Each open window keeps a state for each key. With 2 million customers, one number of 100 bytes and windows of an hour that is 200 megabytes, which is easy. A sliding window over 24 hours that is renewed every minute puts each event into 1,440 windows. Engines save the work by adding up small pieces of a minute and combining them, but you should know what you are asking for. If you need the exact number of different visitors, you must even remember all their ids, and then an estimate such as HyperLogLog, which needs a few kilobytes, is often the better idea.</p>
<p>Processing time is not always wrong. If you want to know how loaded your own servers are, the time at which they handled a request is the right one. For everything that says something about people, machines or money outside, it is not. The mistake is common because processing time is what you get when you do not think about it, and in every test the two are the same.</p>
<p>Pin the card on the date that is written on it. What remains is the question of how long you wait for cards that are still on their way.</p>
''', kw=['event time', 'processing time', 'window', 'tumbling', 'sliding', 'session window', 'stream processing', 'batch processing', 'late event', 'clock skew', 'HyperLogLog'])

K.lesson('watermark', 'Watermarks: when is it complete', f'''
<h3>The bus that waits for the school class</h3>
<p>A school class goes to the zoo with the bus of ten o'clock. The teacher stands at the door and asks herself when to give the sign. If the bus leaves at ten sharp, two children who are stuck in traffic stay behind. If it waits until everybody is there, one child who is ill at home keeps thirty others waiting all day. She has two pieces of knowledge. The children come in two groups, with the tram and on foot, and in each group they come more or less in order. And in earlier years nobody was more than five minutes behind his group. So at some moment she says: I do not expect anyone else. She may be wrong, and she needs a plan for the child who comes running.</p>
<p>Her sentence is a watermark. In a stream it is a mark that says: I believe that no event with a time before t is still to come. When it passes the end of a window, the window is closed and the result goes out. The bus driver is the window. The comparison differs in one point. The teacher has a list of names and can count. A stream has no such list, so its watermark is always a guess.</p>
<h3>How the guess is made</h3>
<p>A simple rule looks at the newest event time seen so far and subtracts a slack. If the newest event is from 12:10 and we believe that nothing is more than two minutes out of order, the watermark is 12:08. It only moves forward.</p>
<p>With several sources there is a trap. Suppose a topic has two partitions. In one we are at 12:10, in the other at 12:03, because its server was slow. If we took the newest of all, we would close 12:05 and lose everything that the slow partition still has. So each source has its own mark, and the mark of the whole is the smallest of them. The slowest decides, as in a convoy.</p>
{fx('The watermark', '<p>watermark = min over all sources (newest event time of the source) − slack</p><p>close a window when its end ≤ watermark</p>', 'Too quick, and events are lost. Too slow, and results come late.', key=True)}
<p>In the player the sources A and B send events with their minute. Two bars show how far each has come, and the red line is the watermark. Play the first example without slack and note which events are too late. Then the second with four minutes. In the third, source B says nothing any more after minute 2.</p>
{viz('sdmwater')}
<p>Without slack the first window was closed when both sources had passed minute 5, and then B3 came. It was thrown away, and so was A9 a little later. With a slack of 4 both arrived in time, and nothing was lost. But the first window was closed three events later than before, and at the end two windows were still open. That is the exchange: patience for completeness. In the third example A had reached minute 21, and the watermark stood at 2, because B had not said anything. No window was ever closed. From outside the job looked healthy. It read everything and gave out nothing.</p>
<h3>The same events in code</h3>
<p>The program uses the same eleven events, now with amounts, and tries three settings: no slack, a slack of 4 minutes, and no slack but with an allowed lateness of 5 minutes. The last one is the plan for the child who comes running. A window gives its result early and may be corrected for some time.</p>
{run('watermark')}
<p>With no slack the windows give 8, 7 and 3 rupees, and 14 rupees were dropped, 8 of B3 and 6 of A9. With a slack of 4 the first two windows have the right sums, 16 and 13, and the third has not been closed when the events end. In the last line the first window says 8 at first and is then corrected to 16, the second 7 and then 13, and nothing is lost. All three sets of rules saw the same events. They differ only in when they speak and whether they take something back.</p>
<h3>Speak early, speak again</h3>
<p>The paper on the Dataflow Model from 2015, by Tyler Akidau and colleagues at Google, put this into a clear form. They say that a watermark alone is not enough, because it is sometimes too fast and sometimes too slow. So you should answer separately: what is computed, in which windows, when results are given out, and how a later result relates to an earlier one. A chart for the team on duty can show a first number every ten seconds, a better one at the watermark, and corrections for an hour. For the bill of a customer you wait and speak once.</p>
<p>If you give corrections, the reader must know what they mean. There are two honest forms. Either the new number replaces the old one, then the target needs a key such as window and shop, and the write is an update. Or you send the difference. If the reader adds up the numbers and you meant them to be replaced, 8 and 16 become 24.</p>
<h3>When the watermark stands still</h3>
<p>The silent source is the most frequent trouble in practice. A partition with a rare key gets no events at night, and the results of all others wait for it. Engines can mark a source as idle after some time without events and leave it out of the smallest value. The price is that events may be late when it wakes up. The opposite accident comes from a clock that is wrong. One event with the date of tomorrow pushes the mark of its source forward, all windows are closed, and every honest event after it is too late. So cut off times that lie more than some minutes in the future before they reach the watermark.</p>
<h3>How much slack is right</h3>
<p>Measure it. For each event note arrival minus event time and look at the distribution. Suppose 99 percent arrive within 20 seconds, 99.9 percent within 3 minutes, and the rest takes hours, for example phones that were switched off. A slack of 3 minutes loses one in a thousand. To catch the rest with slack, you would have to wait for hours each time. Take the 3 minutes, allow corrections for a day, and write what comes even later into a side table that somebody looks at. Count what you drop. A stream job that throws events away without a counter is a job that lies to you.</p>
<p>Some people hope for a setting with which the results are immediate, complete and never corrected. There is none, and this has nothing to do with the engine. As long as an event can be on its way, somebody must wait or be ready to change his mind. You may have two of the three.</p>
<p>So decide with the people who use the number whether they prefer it early or right, and tell them which one they are looking at.</p>
''', kw=['watermark', 'lateness', 'allowed lateness', 'slack', 'out of order', 'idle source', 'Dataflow Model', 'trigger', 'retraction', 'Flink', 'side output', 'completeness'])

K.lesson('checkpoints', 'Checkpoints, and choosing between batch and stream', f'''
<h3>A photo of a moving river</h3>
<p>A geographer wants to know how much water is in a river system at one moment. There are three measuring stations, and he cannot be at all of them at once, nor can he stop the water. So he throws a red float into the spring. When it passes a station, the helper there writes down the level at that moment and lets the float swim on. Every number belongs to the water in front of the float and none to the water behind it. The three numbers were written at different hours, and together they are one consistent picture.</p>
<p>The river is a stream of events, the stations are the operators of a job, for example filter, count, write, and the float is a barrier. When all have written down their state, there is a checkpoint. After a crash everybody goes back to the numbers of the same float, and the water after it flows once more. In one thing our river is better than the real one. The spring is a log, so the water after the float can be sent again.</p>
<h3>Three weeks of memory</h3>
<p>A stream job has a state. It holds the sums of the open windows, the last event of each customer, sometimes gigabytes on each machine. It has built this over weeks, and it lies in memory or on a local disk. If the machine dies and the state is gone, one would have to read three weeks of events again. At ten times the normal speed this would take two days.</p>
<p>So the state must be saved now and then. But a state alone is worthless. We must also know which events are already in it. If the state is from 12:00 and the reading goes on from 12:05, five minutes are missing. If it goes on from 11:55, five minutes are counted twice. State and place in the log must belong to the same moment. This sentence is the heart of the lesson.</p>
<h3>Barriers instead of a stop</h3>
<p>With one operator this is easy. It saves both in one step. With twenty operators on ten machines one could stop everything, save, and go on, and the river would stand still for seconds every minute. Barriers avoid the stop. The source puts a special mark into the stream after event 6 and notes: place 6. The mark flows along with the events and never overtakes one. When an operator meets it, everything from before the mark is in its state and nothing from after it. It saves a copy and passes the mark on.</p>
<p>If an operator has two inputs, the marks do not arrive at the same time. It then waits for the second and in the meantime does not work on what comes behind the first. This is the alignment. If you leave it out, some events from after the mark slip into the saved state, and after a crash they are counted twice. Apache Flink offers this as the cheaper choice at least once. In the player one operator adds numbers, and a purple line marks the barriers. It crashes after number 5. Compare what comes out at the bottom.</p>
{viz('sdmcheck')}
<p>With nothing but the place saved, the new machine began with the sum 0 and ended at 6 in place of 21. With state and place from the same checkpoint it went back to the sum 8 at place 3, read numbers 4 and 5 again and ended at 21. Inside the job everything is as if there had been no crash. But look at the output. The results 10 and 15 came out twice, because the sink had already written them. In the third example the results wait until the checkpoint is complete, and only then become visible. After the crash the waiting ones were thrown away, and everything came out once.</p>
<h3>The last meter</h3>
<p>The last example is a two phase commit between the job and its target. Before the checkpoint the sink writes everything into an open transaction. When the barrier arrives, it prepares the commit. When the coordinator reports that all operators have saved their state, it commits. Flink does this with Kafka transactions, among others. The price is known from the delivery chapter: a reader who wants only committed results sees them after the next checkpoint, so with a checkpoint every minute they are up to a minute late. The cheaper way is a target that can replace. If each result has a key such as minute and shop and the write is an update, a repetition writes the same number again.</p>
<h3>A job that is killed twice</h3>
<p>The last program of this chapter brings everything together. 3,000 sales lie in a Kafka topic with two partitions, up to seven seconds out of order. The job sums them up per minute of event time, with a watermark over both partitions. After every 200 events it saves its state and its places in Postgres. It is killed twice and started again. A first version writes the results at once and the checkpoint later. The second writes results, state and places in one transaction. Beside them stands a batch count over everything, as the judge.</p>
{real('stream', STREAM, at(STREAM, ('s = row[0] if row', 'Begin with the last checkpoint, or with nothing.'), ('s["place"].get(str(p), 0)', 'The place comes from the checkpoint and not from Kafka.'), ('ON CONFLICT (minute) DO UPDATE', 'It adds to an existing row. A repetition would count twice.'), ('if not safe:', 'The careless version commits the results on their own.'), ('the partitions take turns', 'So that the run is the same each time.'), ('min(s["seen"].values()) - SLACK', 'The slowest partition, minus 8 seconds.'), ('if done % 200 == 0', 'Our barrier: after every 200 events.'), ('become valid together', 'One commit for all three. This is the whole secret.'), ('for die_after in (990, 790, 0)', 'Two crashes, then a run to the end.')),
       needs=('pg', 'kafka'), why='It needs a Kafka broker and a database.')}
<p>The batch count says 147,808 rupees in 10 minutes. The careless job ends at 176,782. Two minutes are wrong, minute 2 by 14,561 and minute 4 by 14,413. Each time the job had closed a minute and written its sum, and it was killed before the next checkpoint. After the restart it went back, closed the same minute again and added the sum a second time. The safe job was killed at the same places and gives the exact number for every minute. The only difference is one commit that was left out.</p>
<p>Notice also that the comparison with a batch run is what found the mistake. Many teams do the same in production. Once a night a batch job counts the raw events again and compares.</p>
<h3>Ad events at Uber</h3>
{story('Every click is money', '23 September 2021, Uber', '<p>Uber described how it counts views and clicks of advertisements in Uber Eats. Advertisers pay for them, so an event may neither be lost nor counted twice. A Flink job reads the events from Kafka, sums them up in tumbling windows of one minute and takes a checkpoint every two minutes. It writes through Kafka transactions, and the following jobs read only what was committed. Each record also gets a unique id, which the systems behind use as an idempotency key, so that even a repeated load into the warehouse changes nothing. Data that must be corrected later replaces the older record in the store for queries.</p>', 'https://eng.uber.com/real-time-exactly-once-ad-event-processing')}
<p>You can now name every part of it: windows by event time, checkpoints, committed reading, and an id that crosses the border where the transactions end. It is the chapter on delivery and this one in a single system.</p>
<h3>Batch or stream</h3>
<p>A stream job is never finished. Somebody must watch its watermark, its lag and the size of its checkpoints, at night as well. A new version must take over the state of the old one, for which engines offer savepoints, checkpoints that you make on purpose and keep. A batch job that failed is started again in the morning. So the question is not what is more modern. Ask what somebody will do with the number five seconds after the event, and whether anybody would act differently if it came an hour later.</p>
{versus('Four ways to get a number', ['', 'Nightly batch', 'Small batches every few minutes', 'Stream job', 'Stream with a nightly recount'], [
    ['Age of the result', 'up to a day', 'minutes', 'seconds', 'seconds, exact by morning'],
    ['Late events', 'mostly there by then', 'cut at the borders', 'watermark and corrections', 'the recount catches them'],
    ['After a mistake in the code', 'run it again', 'run it again', 'read the log again with new state', 'run it again'],
    ['Work for the team', 'little', 'little', 'much', 'most']],
    'Bills and reports: batch. A dashboard: small batches. Fraud, alarms and prices of the moment: a stream.')}
<p>To choose, begin at the left and move to the right only when somebody can say what the older number costs. Fraud must be stopped in seconds, so there a stream pays for itself. A weekly report on sales does not get better by being fresh. If you need both, try to write the logic once and use it twice. Two programs with the same rules drift apart within months, and then two numbers contradict each other in every meeting. Engines such as Flink and Spark can run the same query on a finished table and on a stream.</p>
{field('batch and stream jobs', [
    ['One task runs for hours, all others are done', 'Skew. Find the heavy key, often an empty value, and cut or filter it'],
    ['The stream reads and gives out nothing', 'The watermark stands still. Look for a silent partition'],
    ['Suddenly every event is too late', 'One event with a time in the future. Cut such times off at the entrance'],
    ['Checkpoints take longer and longer', 'The state grows without a limit. Give each kind of state a time to live'],
    ['Queries on the table get slower each week', 'Thousands of small files. Merge them, and commit less often'],
    ['Numbers of stream and batch differ', 'Compare per window. The first window that differs tells you where to look']])}
{ladder(
    '<p>If a task is too large, many people sort their own piece, and then everything of one colour goes to one person who adds it up.</p>',
    '<p>Map, shuffle, reduce. A join brings equal keys together, by moving both tables or by copying the small one. A window is a box of time, and an event goes into the box of the moment in which it happened.</p>',
    '<p>Broadcast small tables, look for skew before adding machines, store tables as lists of files that never change, set the slack from measured lateness, and save state and place together.</p>',
    '<p>Choose storage keys so that large joins need no shuffle. Decide per number between early and right, keep one logic for stream and batch, plan savepoints for every release, and prove a stream with a recount.</p>')}
{setup('What you need for this chapter', [
    ('Python', 'The first programs need nothing else. The last one needs <code>pip install "psycopg[binary]" confluent-kafka</code>.'),
    ('Kafka and PostgreSQL', 'As in the last chapters.'),
    ('Apache Spark, to try it', '<code>pip install pyspark</code>. It needs Java. The page of a running job is at <code>localhost:4040</code> and shows stages, tasks and shuffles.'),
    ('Apache Flink, to try it', 'Unpack a release from flink.apache.org and run <code>bin/start-cluster.sh</code>. The page is at <code>localhost:8081</code>. On Windows use Ubuntu in WSL.')])}
{lab('Two ways to the same number', 'Write a program that produces sales with a shop, an amount and an event time, and holds back one in fifty for up to three minutes. Write the raw events into a Kafka topic. Build a stream job with windows of one minute, a watermark and checkpoints, and let it write into a table with minute and shop as the key. Build a batch job that counts the same topic from the beginning. Compare both row by row. Then kill the stream job ten times at random, change the slack from 0 to 200 seconds in five steps, and draw two lines: how many rupees were dropped, and how many seconds after its end a window was published. Choose a slack and defend it in three sentences.')}
{grow('Take a nightly report and write down what people do with it, and how old it may be.', 'Find the slowest job you have access to, and look at the times of its tasks. Decide whether it is size or skew.', 'Run a stream job and a recount beside each other for a month, and explain every window in which they differ.')}
<p>When a photo of a moving thing is needed, let the mark flow with the water. State and place of the same moment, a result that is committed with them, and a quiet recount at night: more is not needed to trust a number that never stops changing.</p>
''', kw=['checkpoint', 'barrier', 'alignment', 'savepoint', 'state', 'exactly once', 'two phase commit sink', 'Flink', 'Uber', 'batch versus stream', 'recount', 'recovery', 'at least once'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>MapReduce</b>: map on the pieces, shuffle by hash of the key, reduce. Tasks without side effects can be repeated anywhere.',
    '<b>Joins</b>: copy the small table or move both. The heaviest key decides how long it takes.',
    '<b>Lakehouse</b>: data files never change, a list says which ones count, and a commit swaps the pointer to the list.',
    '<b>Windows</b>: boxes of time. Use the time at which something happened, not the one at which it arrived.',
    '<b>Watermark</b>: slowest source minus slack. Early or complete, and corrections for the rest.',
    '<b>Checkpoint</b>: state and place of the same moment, and results that become visible with them.'],
    'You have finished Data in motion. You can now follow a fact from the moment it is written to the last number that is made from it.')}
{files('Two tasks: join with two fingers, and close windows with a watermark.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does the shuffle do in MapReduce?', ['It mixes the input at random', 'It brings all pairs with the same key to the same reducer', 'It deletes doubles', 'It copies the input three times'], 1, 'One team for each party.', 'The word sounds like mixing cards, and it is the opposite, it puts things in order by key.')
K.quiz('e', 'A table has 200 rows, another 5 billion. Which join is the best start?', ['Shuffle both', 'Copy the small one to every machine', 'Sort both on one machine', 'Cut the keys into pieces'], 1, 'The short list of the villages.', 'The large table then does not have to move at all. A shuffle would be right, and it would move billions of rows for nothing.')
K.quiz('e', 'An event happened at 9:58 and is handled at 10:07. Which hour does it belong to if you count by event time?', ['The one from 9 to 10', 'The one from 10 to 11', 'Both', 'Neither, it is too late'], 0, 'The date on the postcard.', '9:58 is its event time. 10:07 is the processing time and speaks about the network. Whether it is too late depends on the watermark, and a good job waits or corrects.')
K.quiz('e', 'What must a checkpoint contain?', ['Only the state', 'Only the place in the log', 'State and place of the same moment', 'All events since the start'], 2, 'The red float.', 'State without place loses or doubles events, place without state loses the sum. All events are in the log already.')
K.quiz('m', 'Why can a dead map worker be replaced without any repair?', ['Its results are in the memory of the coordinator', 'The task is a pure function of its input and can be done again', 'Map workers never die in the middle', 'The reducer guesses the missing part'], 1, 'Counting the same pile again.', 'The input is still stored, and doing the task again gives the same result. The buckets of the dead worker are lost, and the coordinator does not have them.')
K.quiz('m', 'In a stage, 199 tasks take 10 seconds and one takes 3 hours. What helps?', ['Twice as many machines', 'Finding the heavy key and cutting it, or filtering it out', 'A larger network', 'Starting the job again'], 1, 'Two of three machines were waiting.', 'All rows of one key go to one task. More machines wait with the others. Starting again would only help if the machine itself were slow.')
K.quiz('m', 'A job writes 200 files into an Iceberg table and dies after 120, before the commit. What does a reader see?', ['120 new files', 'The table as it was before', 'An error', 'An empty table'], 1, 'The list decides, not the folder.', 'No list names the 120 files. In a plain folder the reader would have seen them, and this is the weakness that the list removes.')
K.quiz('m', 'Partition A is at 12:30, partition B at 12:10, the slack is 2 minutes. What is the watermark?', ['12:28', '12:08', '12:10', '12:20'], 1, 'The slowest in the convoy.', 'The smallest value is 12:10, minus 2 minutes. 12:28 comes from taking the newest, and it would lose what B still has.')
K.quiz('h', 'A stream job reads thousands of events per second, has no errors and has written no result for two hours. What is the first thing to look at?', ['The disk', 'A source or partition without events, which holds the watermark', 'The number of reducers', 'The size of the windows'], 1, 'Source B said nothing.', 'The watermark is the smallest over all sources. A silent one stops all windows. Large windows would also be late, but only once and not for no reason.')
K.quiz('h', 'State and places are saved every minute, and results go into a table with the statement add this amount. The job crashes. What happens?', ['Nothing, the checkpoint protects everything', 'Results between the last checkpoint and the crash are added twice', 'These results are lost', 'The table is locked'], 1, 'The careless job.', 'The job goes back and produces them again. Either write with a key and replace, or commit results and checkpoint together.')
K.quiz('h', 'Why does an operator with two inputs hold back events behind the first barrier?', ['To save memory', 'So that the saved state contains no event from after the barrier', 'Because barriers are slow', 'To keep the order of the keys'], 1, 'The alignment.', 'Such events would be in the state and would also be read again after a crash, so they would count twice. Holding back costs memory and does not save any.')
K.quiz('x', 'Windows of 10 minutes that start every 2 minutes. Someone adds up all windows of a day to get the total. By which factor is the result too large?', ['1.2', '2', '5', '10'], 2, 'In how many windows is one event.', '10 ÷ 2 = 5. Each event is in five windows. The factor 2 is tempting because of the slide of 2 minutes.')

# ------------------------------------------------------------------------------------------------ calc
K.calc('e', 'A file has 3 TB, and 60 machines read 250 MB per second each. How many seconds does the reading take? (1 TB = 1,000,000 MB)', '200', 'All machines read at once.', ['Together: 60 × 250 = 15,000 MB per second.', '3,000,000 ÷ 15,000.', eq('200 seconds')], check=200)
K.calc('e', 'Windows of 15 minutes begin at 0. In which window is an event of minute 52? Give the start.', '45', 't − (t mod size)', ['52 mod 15 = 7.', '52 − 7.', eq('45')], check=45)
K.calc('m', 'A table of shops has 30 MB and is copied to 80 machines. How many MB travel?', '2400', 'One copy for each.', ['The large table does not move.', '30 × 80.', eq('2,400 MB')], check=2400)
K.calc('m', '40 machines join 8 million rows. One key has 1.5 million of them, the rest is even. How many rows has the fullest machine after a shuffle?', '1662500', 'The heavy key and a normal share of the rest.', ['Rest: 8,000,000 − 1,500,000 = 6,500,000.', 'Share: 6,500,000 ÷ 40 = 162,500.', eq('1,500,000 + 162,500 = 1,662,500')], check=1662500)
K.calc('m', 'The sources are at minute 48, 41 and 52, and the slack is 3. What is the watermark?', '38', 'The slowest first.', ['Smallest: 41.', '41 − 3.', eq('38')], check=38)
K.calc('h', 'A job takes a checkpoint every 60 seconds and handles 8,000 events per second. It crashes 45 seconds after a checkpoint. 4,000 events per second arrive, also during the 15 seconds until it runs again. After how many seconds of running has it caught up?', '60', 'What waits, and how much speed is spare.', ['To be read again: 45 × 4,000 = 180,000 events.', 'Arrived during the stop: 15 × 4,000 = 60,000.', 'Spare speed: 8,000 − 4,000 = 4,000 per second.', eq('240,000 ÷ 4,000 = 60 seconds')], check=60)
K.calc('h', 'A stream commits to a table every 20 seconds and writes 6 files each time. How many files are there after 30 days without merging?', '777600', 'Commits per day first.', ['86,400 ÷ 20 = 4,320 commits per day.', '4,320 × 6 = 25,920 files per day.', eq('25,920 × 30 = 777,600')], check=777600)

# ------------------------------------------------------------------------------------------------ tasks
K.assign('merge', 'm', 'A join with two fingers',
         '<p>Both lists are sorted by key. Write <code>merge_join(left, right)</code>. Each list holds pairs <code>(key, value)</code>, and a key may occur several times in both. Return a list of <code>(key, left value, right value)</code> for every pair with the same key, in the order of the keys, then of the left list, then of the right list. Walk through both lists from front to back and do not build a dictionary, since in real life neither list fits into memory. You may keep the rows of one key.</p>',
         '''
def merge_join(left, right):
    # your code here
    return []
''', [('merge_join([(1, "a"), (2, "b")], [(1, "x"), (3, "z")])', [(1, 'a', 'x')]), ('merge_join([(1, "a"), (1, "b")], [(1, "x"), (1, "y")])', [(1, 'a', 'x'), (1, 'a', 'y'), (1, 'b', 'x'), (1, 'b', 'y')]),
      ('merge_join([(2, "a")], [(1, "x"), (2, "y"), (2, "z"), (5, "q")])', [(2, 'a', 'y'), (2, 'a', 'z')]), ('merge_join([], [(1, "x")])', []), ('merge_join([(1, "a"), (3, "c"), (3, "d")], [(2, "x"), (3, "y")])', [(3, 'c', 'y'), (3, 'd', 'y')])],
         '''
def merge_join(left, right):
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        a, b = left[i][0], right[j][0]
        if a < b:
            i += 1
        elif a > b:
            j += 1
        else:
            group = []
            while j < len(right) and right[j][0] == a:
                group.append(right[j][1])
                j += 1
            while i < len(left) and left[i][0] == a:
                result += [(a, left[i][1], value) for value in group]
                i += 1
    return result
''', 'Move the finger with the smaller key. If both keys are equal, collect the whole group of one side.', '<p>Each finger moves only forward, so the join costs one walk through each list. The group of one key must be kept, because every row of the other side needs all of it. This is why a heavy key hurts here as well: its group has to fit into memory. The usual mistake is to move both fingers after a match, and then the second test returns two rows in place of four.</p>')
K.assign('windows', 'm', 'Close windows with a watermark',
         '<p>Write <code>stream(events, size, slack)</code>. <code>events</code> is a list of <code>(source, minute, amount)</code> in the order of arrival. All sources that appear in the list are known from the beginning. As long as one of them has sent nothing, there is no watermark. Otherwise it is the smallest of the newest minutes of all sources, minus <code>slack</code>, and it never goes back. For each event, first check whether its window is closed. If it is, add its amount to the dropped sum. If not, add it to the window. Then move the watermark and close every window whose end is less than or equal to it, the earliest first. Return a pair: the list of <code>(start, sum)</code> of the closed windows in the order in which they were closed, and the dropped sum. Windows without events are not reported, and a late event for a window whose end has been passed is dropped even if that window was empty.</p>',
         '''
def stream(events, size, slack):
    # your code here
    return [], 0
''', [('stream([("A", 1, 5), ("A", 6, 1)], 5, 0)', ([(0, 5)], 0)), ('stream([("A", 1, 5), ("A", 6, 1), ("A", 2, 7)], 5, 0)', ([(0, 5)], 7)), ('stream([("A", 1, 5), ("A", 6, 1), ("A", 2, 7), ("A", 8, 1)], 5, 3)', ([(0, 12)], 0)),
      ('stream([("A", 1, 1), ("A", 20, 1), ("B", 3, 1)], 5, 0)', ([], 0)), ('stream([("A", 1, 1), ("B", 2, 2), ("A", 12, 3), ("B", 11, 4), ("B", 7, 9)], 5, 0)', ([(0, 3)], 9)), ('stream([], 5, 0)', ([], 0))],
         '''
def stream(events, size, slack):
    newest = {source: None for source, _, _ in events}
    sums, closed, dropped, mark = {}, [], 0, None
    for source, minute, amount in events:
        start = minute - minute % size
        if mark is not None and start + size <= mark:
            dropped += amount
        else:
            sums[start] = sums.get(start, 0) + amount
        newest[source] = minute if newest[source] is None else max(newest[source], minute)
        if None in newest.values():
            continue
        now = min(newest.values()) - slack
        mark = now if mark is None else max(mark, now)
        for start in sorted(sums):
            if start + size <= mark:
                closed.append((start, sums.pop(start)))
    return closed, dropped
''', 'Keep the newest minute of each source, the open sums and one number for the watermark. A window is closed when its end is not above the watermark.', '<p>The third test is the second one with a slack of 3. The late event finds its window open, and the result comes one event later. In the fourth test source A is far ahead, and nothing is closed, since B has only reached minute 3. In the fifth the event of minute 7 is dropped although its window from 5 never had an event. The watermark had passed 10, so the window counted as finished and empty. A common mistake is to remember only windows that were closed with a result. Then this event would open the window again.</p>')

K.must('Shuffle', 'reducer = hash(key) mod R. It brings equal keys together, and it is the expensive part of a job.')
K.must('Joins', 'Small table: broadcast. Two large ones: shuffle. One heavy key: cut it into pieces or filter it out.')
K.must('Lakehouse commit', 'Files never change. A new list names the files, and the pointer to it is swapped in one step.')
K.must('Event time', 'start = t − (t mod size), with the time at which it happened. Same events, same answer.')
K.must('Watermark', 'Smallest of the newest times of all sources, minus slack. A silent source stops it.')
K.must('Checkpoint', 'State + place of the same moment. Results replace by key, or are committed with it.')

T = K.topic(
    slug='sd-batch-stream', topic='sd-batch-stream', step=(2, 'Long work and large work', 'sd-m2', 'Work with many steps that must end well, and questions over billions of records.', 'Advanced'),
    title='Batch and stream processing', short='Batch and stream', badge='5.4', minutes=140,
    lead='A question over a terabyte, or one that is asked again every second. You build a MapReduce whose workers die, count what a join sends over the network, make a table out of files that never change, sort events by the time at which they happened, decide when a window is complete, and kill a stream job twice without losing a rupee.',
    desc='MapReduce, map, shuffle, reduce, combiner, straggler, broadcast join, sort-merge join, skew, salting, lakehouse, Iceberg, snapshot, event time, processing time, tumbling, sliding, session window, watermark, lateness, checkpoint, barrier, Flink, Spark',
    summary='MapReduce with dying workers, joins and skew, lakehouse tables, event time, windows, watermarks and checkpoints, up to a stream job that survives two crashes.',
    keywords=['MapReduce', 'shuffle', 'join', 'skew', 'lakehouse', 'Iceberg', 'stream processing', 'window', 'watermark', 'checkpoint', 'Flink', 'Spark'],
    recap='<p>Send only what must meet, sort by the time at which it happened, and save state and place together.</p>',
    added='2026-12-25')
