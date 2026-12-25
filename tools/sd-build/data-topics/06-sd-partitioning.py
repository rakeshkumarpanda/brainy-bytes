# Data and storage 3.6: partitioning. Ranges against hashes, consistent hashing in full, moving data while it is in use, hot
# keys, secondary indexes, and the work of living with shards. Programs run on a real Redis Cluster of three servers and on
# real Postgres databases. Checked against Karger and others, "Consistent Hashing and Random Trees", STOC 1997 (a function that
# changes minimally as the range of the function changes, copies of each bucket in the order of log C), DeCandia and others,
# "Dynamo", SOSP 2007 (ring, virtual nodes, the load of a failed node is evenly dispersed), the Apache Cassandra documentation
# (page Dynamo: every token adds up to 2 x (RF - 1) neighbours, more tokens raise the probability of an outage. cassandra.yaml:
# num_tokens 16), the Redis Cluster specification (16384 slots, CRC16, hash tags, MOVED and ASK, about 1000 nodes suggested), the
# Amazon DynamoDB developer guide (3,000 read units and 1,000 write units per partition, a read unit is 4 KB, a write unit 1 KB,
# write sharding with a suffix from 1 to 200, global secondary indexes are updated asynchronously and can throttle the table),
# the CockroachDB documentation (ranges in key order that split at a size, two level meta index, hash sharded indexes), Discord,
# "How Discord Stores Trillions of Messages", 6 March 2023, and Notion, "Herding elephants: lessons learned from sharding Postgres
# at Notion", 6 October 2021, and "The Great Re-shard", 17 July 2023. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from pykit import chapter, run, files, grow
from coreaikit import recap
from sdkit import see, real, pg, story, field, cfg, setup, lab, tmpl

chapter('sd-partitioning')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('spread', r'''
import hashlib

def h(text):                                   # the same text gives the same number on every machine
    return int(hashlib.md5(text.encode()).hexdigest(), 16)

def show(title, counts):
    print(f"{title:34s}", " ".join(f"{c:5d}" for c in counts))

# 9,000 orders of one busy hour, 9 to 10 o'clock on 24 December, and four machines
orders = [f"2026-12-24 09:{m:02d}:{s:02d} #{n}" for m in range(60) for s in range(60) for n in range(5 if s % 2 else 0)]
days = ["2026-12-22", "2026-12-23", "2026-12-24"]              # machine 0 below the first border, and so on

by_range, by_hash = [0] * 4, [0] * 4
for key in orders:
    by_range[sum(key >= d for d in days)] += 1
    by_hash[h(key) % 4] += 1
print(f"{len(orders):,} orders of one hour")
show("ranges of the date", by_range)
show("hash of the whole key", by_hash)

# a report for one minute: which machines must be asked?
minute = [k for k in orders if k.startswith("2026-12-24 09:30")]
print("one minute has", len(minute), "orders")
print("  ranges: machines", sorted({sum(k >= d for d in days) for k in minute}))
print("  hash:   machines", sorted({h(k) % 4 for k in minute}))

# both at once: the hash of the shop chooses the machine, inside it the rows are sorted by time
shops = {f"shop-{i % 40}": h(f"shop-{i % 40}") % 4 for i in range(40)}
load = [0] * 4
for i, key in enumerate(orders):
    load[shops[f"shop-{i % 40}"]] += 1
show("hash of the shop, then the time", load)
print("one minute of shop-7: machines", [shops["shop-7"]])
''', long=True)

K.code('index', r'''
# 100,000 cars on 10 machines, divided by the number of the car. The question: all red cars of the year 2020.
import random

random.seed(3)
MACHINES = 10
COLOURS = ["red", "blue", "white", "black", "green"]
cars = [(n, random.choice(COLOURS), random.randint(2001, 2025)) for n in range(100_000)]

local = [{} for _ in range(MACHINES)]          # each machine indexes only its own cars
for_all = [{} for _ in range(MACHINES)]        # one index for all, divided by its own key
home = lambda term: sum(map(ord, str(term))) % MACHINES
for n, colour, year in cars:
    local[n % MACHINES].setdefault((colour, year), []).append(n)
    for_all[home((colour, year))].setdefault((colour, year), []).append(n)

want = ("red", 2020)
a = [n for m in local for n in m.get(want, [])]
b = for_all[home(want)].get(want, [])
print("same answer:", sorted(a) == sorted(b), len(a), "cars")
print("asked with a local index:", MACHINES, "machines, with a global one: 1 for the list, then",
      len({n % MACHINES for n in b}), "for the cars")

print("chance that at least one machine is slow, if each is slow in 1 of 100 cases")
for asked in (1, 10, 100):
    print(f"  {asked:3d} machines: {1 - 0.99 ** asked:.0%}")

n, colour, year = cars[4711]                   # one car is painted, from its colour to another one
new = "blue" if colour != "blue" else "red"
machines_local = {n % MACHINES}
machines_global = {n % MACHINES, home((colour, year)), home((new, year))}
print("painting one car writes on", len(machines_local), "machine with a local index and on", len(machines_global), "with a global one")
''', long=True)

RING = r'''
import hashlib
from bisect import bisect_right
from collections import Counter

SIZE = 2 ** 32

def h(text):
    return int(hashlib.md5(text.encode()).hexdigest(), 16) % SIZE

class Ring:
    def __init__(self, nodes, points):
        self.ring = sorted((h(f"{n}/{i}"), n) for n in nodes for i in range(points))
        self.places = [p for p, _ in self.ring]

    def owners(self, key, copies=1):
        """Walk clockwise from the key and take the first different machines."""
        i, found = bisect_right(self.places, h(key)), []
        while len(found) < copies:
            node = self.ring[i % len(self.ring)][1]
            if node not in found:
                found.append(node)
            i += 1
        return found

keys = [f"user:{i}" for i in range(20_000)]
old, new = ["n1", "n2", "n3", "n4", "n5"], ["n1", "n2", "n3", "n4", "n5", "n6"]
moved = sum(h(k) % 5 != h(k) % 6 for k in keys)
print(f"hash modulo:      {moved / len(keys):6.1%} of the keys move")
for points in (1, 16, 256):
    a, b = Ring(old, points), Ring(new, points)
    before = {k: a.owners(k)[0] for k in keys}
    after = {k: b.owners(k)[0] for k in keys}
    gone = [k for k in keys if before[k] != after[k]]
    load = Counter(before.values())
    print(f"{points:3d} points each:  {len(gone) / len(keys):6.1%} move, all of them to n6: {all(after[k] == 'n6' for k in gone)},",
          f"fullest / average = {max(load.values()) / (len(keys) / 5):.2f},", f"given by {len({before[k] for k in gone})} machines")

ring = Ring(old, 256)
print("three copies of user:7 are on", ring.owners("user:7", 3))
without = Ring([n for n in old if n != "n2"], 256)
heirs = Counter(without.owners(k)[0] for k in keys if ring.owners(k)[0] == "n2")
print("n2 fails, its keys go to", dict(sorted(heirs.items())))
'''

SALT = r'''
import hashlib
from collections import Counter

def machine(key, machines=8):
    return int(hashlib.md5(key.encode()).hexdigest(), 16) % machines

# writes in one second: 7,000 for ordinary channels, one each, and 3,000 for one channel with a famous match
ordinary = [f"channel-{i}" for i in range(7000)]
LIMIT = 2000                                   # what one machine can take in a second

for pieces in (1, 4, 16, 64):
    load = Counter(machine(c) for c in ordinary)
    for n in range(3000):
        load[machine(f"final#{n % pieces}")] += 1
    touched = len({machine(f"final#{p}") for p in range(pieces)})
    top = max(load.values())
    print(f"{pieces:3d} pieces: fullest machine {top:5d} writes {'too much' if top > LIMIT else 'fine    '}",
          f"reading the channel asks {pieces} keys on {touched} machines")
'''

SLOTS = r'''
# A real Redis Cluster of three servers. We look at the slots, at the redirections, and move one slot while it is in use.
import binascii
import os
import shutil
import subprocess
import tempfile
import time

import redis

PORTS = [int(os.environ.get("SD_HTTP_PORT", "8601")) + i for i in range(3)]


def slot(key):
    """Only the part in curly brackets counts, if there is one."""
    a = key.find("{")
    b = key.find("}", a + 1)
    if a >= 0 and b > a + 1:
        key = key[a + 1:b]
    return binascii.crc_hqx(key.encode(), 0) % 16384


folder = tempfile.mkdtemp()
servers = []
try:
    for port in PORTS:
        os.mkdir(f"{folder}/{port}")
        servers.append(subprocess.Popen(["redis-server", "--port", str(port), "--bind", "127.0.0.1", "--cluster-enabled", "yes",
                                         "--dir", f"{folder}/{port}", "--save", ""], stdout=subprocess.DEVNULL))
    nodes = [redis.Redis(port=p, decode_responses=True) for p in PORTS]
    for n in nodes:
        while True:
            try:
                n.ping()
                break
            except redis.ConnectionError:
                time.sleep(0.05)
    for i, n in enumerate(nodes):
        n.execute_command("CLUSTER ADDSLOTSRANGE", i * 5462, min(i * 5462 + 5461, 16383))
        n.execute_command("CLUSTER SET-CONFIG-EPOCH", i + 1)
        nodes[0].execute_command("CLUSTER MEET", "127.0.0.1", PORTS[i])
    while any("cluster_state:ok" not in str(n.execute_command("CLUSTER INFO")).replace("'", "").replace(": ", ":") for n in nodes):
        time.sleep(0.1)
    ids = [n.execute_command("CLUSTER MYID") for n in nodes]

    def ask(node, *command):
        """Send a command as it is, without the help of a cluster client, and show what comes back."""
        try:
            return nodes[node].execute_command(*command)
        except redis.ResponseError as e:
            text = str(e)
            for i, p in enumerate(PORTS):
                text = text.replace(f"127.0.0.1:{p}", f"server {i}")
            return f"{type(e).__name__}: {text}"

    print("slot of basket:42 by hand", slot("basket:42"), "and by Redis", nodes[0].execute_command("CLUSTER KEYSLOT", "basket:42"))
    home = slot("basket:42") // 5462
    print("asking server", (home + 1) % 3, "->", ask((home + 1) % 3, "SET", "basket:42", "milk"))
    print("asking server", home, "->", ask(home, "SET", "basket:42", "milk"))
    print("two keys at once:   ", ask(slot("user:42:name") // 5462, "MSET", "user:42:name", "Asha", "user:42:city", "Pune"))
    same = slot("{user:42}")
    print("with a common part: ", ask(same // 5462, "MSET", "{user:42}:name", "Asha", "{user:42}:city", "Pune"), "in slot", same)

    old, new = same // 5462, (same // 5462 + 1) % 3
    print(f"moving slot {same} from server {old} to server {new}")
    nodes[new].execute_command("CLUSTER SETSLOT", same, "IMPORTING", ids[old])
    nodes[old].execute_command("CLUSTER SETSLOT", same, "MIGRATING", ids[new])
    nodes[old].execute_command("MIGRATE", "127.0.0.1", PORTS[new], "{user:42}:name", 0, 1000)
    print("   city, not moved yet:", ask(old, "GET", "{user:42}:city"))
    print("   name, already gone: ", ask(old, "GET", "{user:42}:name"))
    nodes[old].execute_command("MIGRATE", "127.0.0.1", PORTS[new], "{user:42}:city", 0, 1000)
    for i in (new, old):
        nodes[i].execute_command("CLUSTER SETSLOT", same, "NODE", ids[new])
    print("   after the move:     ", ask(old, "GET", "{user:42}:name"))
    print("   the new home says:  ", ask(new, "GET", "{user:42}:name"))
finally:
    for s in servers:
        s.kill()
        s.wait()
    shutil.rmtree(folder, ignore_errors=True)
'''

RESHARD = r'''
# Twelve small shards on two databases become twelve small shards on three, while somebody keeps writing.
import os
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
SMALL = 12                                                      # logical shards. This number never changes.
admin = psycopg.connect(DSN, autocommit=True)
base = admin.info.dbname
names = [f"{base}_{x}" for x in "abc"]


def connect(name):
    return psycopg.connect(DSN.replace(f"dbname={base}", f"dbname={name}"), autocommit=True)


def create(db, s):
    db.execute(f"CREATE SCHEMA s{s}")
    db.execute(f"CREATE TABLE s{s}.page (workspace int, id int, version int, PRIMARY KEY (workspace, id))")


try:
    for name in names:
        admin.execute(f"CREATE DATABASE {name}")
    db = {name[-1]: connect(name) for name in names}
    where = {s: "ab"[s % 2] for s in range(SMALL)}              # the map: small shard -> database
    for s, d in where.items():
        create(db[d], s)
    lock = {s: threading.Lock() for s in range(SMALL)}
    truth, stop, slow = {}, threading.Event(), []

    def writer():
        me, n = {name[-1]: connect(name) for name in names}, 0
        while not stop.is_set():
            n += 1
            workspace, page = n % 60, n % 7
            s = workspace % SMALL                               # in real life the hash of the workspace id
            began = time.perf_counter()
            with lock[s]:                                       # stands for the short stop of one small shard
                me[where[s]].execute(f"INSERT INTO s{s}.page VALUES (%s, %s, %s) ON CONFLICT (workspace, id) "
                                     "DO UPDATE SET version = excluded.version", (workspace, page, n))
                truth[workspace, page] = n
            slow.append(time.perf_counter() - began)

    def move(s, to):
        old, new = db[where[s]], db[to]
        create(new, s)
        seen = 0
        for last_round in (False, False, True):                 # copy, copy what changed since then, then the last bit
            if last_round:
                lock[s].acquire()
            rows = old.execute(f"SELECT * FROM s{s}.page WHERE version > %s", (seen,)).fetchall()
            for row in rows:
                new.execute(f"INSERT INTO s{s}.page VALUES (%s, %s, %s) ON CONFLICT (workspace, id) "
                            "DO UPDATE SET version = excluded.version WHERE page.version < excluded.version", row)
            seen = max([seen, *(r[2] for r in rows)])
        where[s] = to                                           # one entry in the map changes
        lock[s].release()
        old.execute(f"DROP SCHEMA s{s} CASCADE")

    t = threading.Thread(target=writer)
    t.start()
    time.sleep(0.5)
    print("before:", {d: [s for s in where if where[s] == d] for d in "abc"})
    for s in (8, 9, 10, 11):
        move(s, "c")
    print("after: ", {d: [s for s in where if where[s] == d] for d in "abc"})
    time.sleep(0.3)
    stop.set()
    t.join()

    found = {}
    for s, d in where.items():
        found.update({(w, i): v for w, i, v in db[d].execute(f"SELECT * FROM s{s}.page")})
    print("pages written:", len(truth), " all there with the newest version:", found == truth)
    print("small shards moved: 4 of 12, longest wait of a writer below half a second:", max(slow) < 0.5)
    for c in db.values():
        c.close()
finally:
    for name in names:
        admin.execute(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)")
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('divide', 'Dividing the data: by range or by hash', f'''
<h3>One library becomes four</h3>
<p>A town library has outgrown its building. There is no larger house, so the books are divided over four houses. The first librarian proposes the alphabet: authors from A to F in the first house, G to M in the second, and so on. It is easy to understand, and all books by one author, and all the authors near him, stand together. But in the first week everybody wants the new novel by Zadie, and the fourth house is overrun while the first is empty. The second librarian proposes to throw a die for each author and to write the result into a list. Now the rush is spread. But whoever wants to look at all authors with K must visit four houses.</p>
<p>The houses are machines, and the part of the data that lives in one place is called a partition. Many systems say shard, and the two words mean the same in this chapter. The alphabet is partitioning by range. The die is partitioning by hash, with one improvement. A hash function turns the name into a number that looks random, but the same name always gives the same number, so no list is needed. The author is the partition key, the piece of data that decides where a row lives. In one point the libraries are luckier than we are. Books do not come in at 5,000 per second.</p>
<h3>Why copies were not enough</h3>
<p>In the last chapter we kept the same data on several machines. That helped with failures and with reading. But every copy has to carry out every write, and every copy has to hold everything. Take a machine that manages 20,000 writes per second and stores 4 TB comfortably. A service with 70,000 writes per second and 12 TB does not fit, whatever the number of copies.</p>
<p>So we divide. Four machines, each with a quarter of the rows, take 17,500 writes per second each and store 3 TB each. Partitioning divides the work, and replication protects it. Real systems do both. Each partition has a leader and followers of its own, and each machine is a leader for some partitions and a follower for others.</p>
<h3>Ranges and what they are good at</h3>
<p>In a division by range, each partition holds all keys from one border to the next, sorted. The borders are chosen by the data, not by the alphabet, because more names begin with S than with X. When a partition becomes too large, it is cut in the middle, much as a page of a B-tree is split. Nobody has to know the right borders in advance.</p>
<p>The great strength is reading neighbours. All orders of a day, all users with a name from Ka to Ke, all measurements of a sensor in one hour: these lie next to each other on one machine. The weakness comes with keys that grow. A time, a counter or a UUID of version 7 always puts the newest row at the right end. In the chapter on storage engines this was good advice, because one machine likes to write at one place. Now the advice is turned around. If all new rows belong to the last range, one machine takes all the writes and the others watch.</p>
<p>The animation inserts rows into three machines. First the keys grow. Look at which range lights up each time.</p>
{viz('sdrange')}
<p>The ranges were cut six times, and each new half went to the machine with the fewest rows. In the end every machine holds a part, 8, 4 and 4 rows. But all 11 writes after the first cut went to the range at the right end. The hot place wandered from machine to machine, and at each moment only one was working. With mixed keys, in the second preset, 4 of the 11 went there.</p>
<h3>Hashes and what they give up</h3>
<p>With a hash, neighbours are torn apart on purpose. Two orders of the same second land on different machines, and the writes are spread by themselves. The price is that a question about a range has to go to all machines, because there is no longer any place where neighbours stand together.</p>
<p>Fortunately one can have a part of both. Use two pieces in the key. The first one is hashed and chooses the machine. Within the machine, the rows are sorted by the second piece. For messages in a chat, the first piece is the conversation and the second the time. All messages of one conversation lie together in the right order, and the conversations are spread. You have met this pair as partition key and clustering key in the chapter on data models.</p>
{run('spread')}
<p>All 9,000 orders of one hour of 24 December went to the last machine when the borders are days. With the hash of the whole key, each machine got about a quarter. Then somebody asks for one minute with its 150 orders. With ranges one machine is asked, with the hash all four. The last two lines use the shop as the first piece and the time as the second. The report for one shop goes to one machine again. But look at the load, 1,575 to 3,600. There are only 40 shops, and 40 throws of a die are not spread evenly over four sides. The more different values the first piece has, the fairer it gets.</p>
<h3>Choosing the partition key</h3>
<p>This choice is the most important decision of the whole chapter, and it is very expensive to change later. Ask three questions. Does the key appear in almost every query? If not, most queries must ask everybody. Are there many different values, and is none of them gigantic? A country is a bad key, because India would be one partition that no machine can hold. And do things that change together have the same key? Then a transaction stays on one machine.</p>
{table(['Data', 'Good partition key', 'Tempting and bad'], [
    ['Chat messages', 'The conversation', 'The day. All writes of today on one machine'],
    ['Orders of a shop system', 'The customer, or the shop if shops are small', 'The status. Only a handful of values'],
    ['Documents of companies', 'The company or workspace', 'The document type'],
    ['Measurements', 'The sensor, together with the day', 'The time alone']])}
<p>In words: take the thing that a user stands inside when he works, his conversation, his company, his account. Such keys appear in every request, there are many of them, and what belongs together stays together.</p>
<h3>Most systems do not need this yet</h3>
<p>There is a belief that serious systems are sharded from the first day. Look at what it costs. Joins between shards, transactions over several shards, unique names, a report over everything, all of it becomes harder, as the later lessons show. A single good machine today has many cores and holds terabytes. The chapter after this one shows how far a single Postgres can go. Choose a sensible key early, put it into your tables, and postpone the division itself until the numbers demand it.</p>
<p>Remember the two shapes. Ranges keep neighbours together and may overheat at one end. Hashes spread the load and tear neighbours apart. A key of two pieces takes the best of both, if the first piece has many values.</p>
''', kw=['partitioning', 'sharding', 'shard', 'partition key', 'range partitioning', 'hash partitioning', 'clustering key', 'hot range', 'split', 'sort key'])

K.lesson('ring', 'Consistent hashing, from the beginning', f'''
<h3>Postmen around a lake</h3>
<p>Around a lake runs one road, and along it live a few hundred families. Four postmen have their huts on this road. The rule is simple. Every family goes clockwise along the road until it reaches a hut, and that postman brings its letters. One day a fifth postman comes and builds his hut somewhere on the road. Which families change their postman? Only those who live between the hut before him and his own. They used to walk past this spot and now they stop there. For everybody else on the other side of the lake nothing changes. When a postman retires, his families walk on to the next hut, and again nobody else is concerned.</p>
<p>The road is the range of all hash values, bent into a circle, so that after the largest number comes the smallest. The huts are machines, and their places are found by hashing their names. The families are keys. The picture is honest except for one thing. Real postmen would choose their places wisely. A hash throws them anywhere, and two huts may stand next to each other. We will have to do something about that.</p>
<h3>What goes wrong without the ring</h3>
<p>The simplest rule for choosing a machine is the remainder: hash the key, divide by the number of machines N, take what is left over. With 5 machines, a key with hash 47 goes to machine 2, since 47 = 9 × 5 + 2. Now add a sixth machine. 47 = 7 × 6 + 5, so it must go to machine 5. A key stays only if both remainders are the same. In every 30 consecutive numbers this is true for 5, namely 0 to 4. So 25 of 30 keys move, which is 83 percent.</p>
<p>For a cache this means that most lookups miss for a while. For a database it is far worse, because the rows must really be carried over the network. With 10 TB, 8.3 TB travel in order to add one machine. And until they have arrived, nobody can say where a row is.</p>
<p>The least that must move is easy to calculate. The new machine should hold one sixth of the data in the end, and it starts empty. So one sixth must move, 17 percent, and not less. A rule that moves only this minimum was described by David Karger and his colleagues at MIT in 1997, for caches on the young web. They called it consistent hashing: a function that changes as little as possible when the number of places changes.</p>
<h3>Build it step by step</h3>
<p>The formula with the remainder has N inside, so a new N changes everything. We need a rule without N. Therefore the machines get places of their own, independent of how many there are. Take all numbers from 0 to the largest hash value and bend them into a circle. Hash the name of each machine to get its place. Hash each key to get the place of the key. Then the rule of the lake: walk clockwise to the first machine.</p>
<p>The animation does this with twelve keys on a circle from 0 to 359. In the first part, each key finds its machine. Then machine 5 joins at 180. Try to say in advance which keys will move.</p>
{viz('sdshardring')}
<p>Only emil and fatou travelled, the two keys between 120 and 180. Both went to the new machine, and nobody moved between two old machines. Now play the second preset. Each key has three copies: the first machine clockwise is the owner, and the next two different machines hold the copies. When machine 2 fails, the walk simply reaches the next one, and it already has the data. This is an elegant property of the ring. The place where the search goes on after a failure is exactly the place where the copies are. The Dynamo paper calls this list of machines for a key its preference list.</p>
<h3>Search quickly</h3>
<p>A computer does not walk. It keeps the places of the machines in a sorted list and finds the next larger one by halving, as in a telephone book. If there is no larger one, it takes the first of the list, and that is the step over the top of the circle. With 1,000 places this needs about 10 comparisons.</p>
<h3>The unfair circle and its cure</h3>
<p>Five huts thrown at random onto a circle do not stand at equal distances. One arc may be four times as long as another. And there is a second problem. When a machine fails, its whole load goes to the one next machine, which now has double work and may fail too.</p>
<p>The cure for both is to give each machine many places. The machine n1 stands on the circle as n1/0, n1/1, n1/2 and so on. These are called virtual nodes. A machine now owns many short arcs in place of one long one. Some are too long and some too short, and in the sum this evens out, just as the average of 100 throws of a die is closer to 3.5 than that of 3 throws. As a rule of thumb, with v places the share of a machine typically differs from the average by 1 divided by the square root of v. With 1 place that is about 100 percent, with 16 places 25 percent, with 256 about 6 percent.</p>
{fx('Consistent hashing', 'moved share when one of N machines is added ≈ 1 ÷ N, &nbsp; unevenness ≈ 1 ÷ √v', 'N is the number of machines after the change, v the number of places of each machine on the ring.', key=True)}
<p>The program puts 20,000 keys on five machines, adds a sixth and counts. In the end it removes n2 and looks at who inherits its keys.</p>
{real('ring', RING, at(RING, ('return int(hashlib.md5', 'The hash must be the same on every machine and after every restart. The built in hash() of Python is not.'), ('self.ring = sorted', 'Each machine appears as often as it has points.'), ('bisect_right', 'The halving. The remainder two lines further down jumps over the top of the circle.'), ('if node not in found', 'Copies must be on different machines, so further places of the same one are skipped.')), needs=(), why='It places 20,000 keys eight times.')}
<p>The remainder moved 83.4 percent, just as we calculated by hand. All three rings moved between 16 and 22 percent, and in all of them every moved key went to n6. The difference is in the last two columns. With one place each, the fullest machine has 1.79 times the average, and all moved keys came from a single machine, which had to send everything alone. With 256 places the fullest has 1.03 times the average, and all five old machines gave a part. The last line shows the failure of n2. Its keys went to all four others, about 800 to 1,300 to each.</p>
<h3>Why not a million places</h3>
<p>More places mean a longer list that every machine must know. In a database there is another, less obvious price. The copies of a key lie on the next machines of the ring. With many places, each machine is a neighbour of almost all others. Suppose any two machines fail at the same moment. With few neighbours, they probably share no data. With many places, there is almost certainly some small arc that had two of its three copies on exactly these two, and a quorum for it is lost. The Cassandra documentation says it directly: the more tokens you have, the higher the probability of an outage. This is one reason why Cassandra went from 256 places for each machine to a default of 16, and chooses them carefully instead of by chance.</p>
{deep('What the ring does not do', '<p>The ring spreads keys, not work. If one key is asked for a thousand times as often as others, its machine suffers, and no number of virtual nodes changes this. A later lesson of this chapter treats it. The ring also does not know that one machine is larger. For this, a machine of double size simply gets double the number of places. And the ring does not move any data by itself. It only says where things should be. Copying them there while the system is running is a task of its own, and it is our next lesson.</p>')}
<h3>Where you meet it, and where not</h3>
<p>Cassandra and Dynamo use the ring for storing data. Many cache clients use it for choosing a server. Load balancers use relatives of it, as you saw in the chapter on load balancing. But many databases do not, and the word is used too freely. The Redis Cluster has no ring. It has a fixed number of slots and a table. For a database this is often the better way, as you will see in a moment.</p>
<p>What the ring teaches is more general than the ring itself. Keep the number of machines out of the formula. Then a change stays a local event.</p>
''', kw=['consistent hashing', 'hash ring', 'virtual nodes', 'vnodes', 'token', 'modulo hashing', 'preference list', 'Karger', 'Dynamo', 'Cassandra', 'num_tokens'])

K.lesson('rebalance', 'Moving data while the shop is open', f'''
<h3>Labelled boxes instead of loose books</h3>
<p>The libraries of our town have learned from their first move. They no longer carry single books. All books are in 12 numbered boxes, and the box of a book is printed on its card and never changes. On the wall hangs a list: boxes 1, 3 and 5 are in the north house, 2, 4 and 6 in the south house. When a new house opens, a few complete boxes are carried there and the list is corrected. No card has to be rewritten, and nobody has to calculate anything again.</p>
<p>The boxes are called logical shards, virtual shards or slots. The list on the wall is the routing table or shard map. The number of boxes is fixed for ever, and the number of houses is free. The one weak point of the picture: when boxes are carried, the library closes for a day. We cannot do that.</p>
<h3>Three ways to cut</h3>
<p>The first way is the one with the boxes, a fixed number of partitions, many more than machines. It is simple and predictable. The difficulty is choosing the number. If it is too small, you cannot use more machines than boxes, and the boxes become huge. If it is too large, each one costs some administration, and for very small data that is wasteful.</p>
<p>The second way is to split when needed. A partition that grows beyond a limit is cut in two, and small neighbours are joined again. Databases with ranges do this. CockroachDB, for example, keeps all keys in one sorted order, cuts it into ranges, and splits a range as soon as it has reached the set size. The number of partitions then follows the amount of data. A new and empty table, however, starts with a single partition on a single machine, and it needs time to spread.</p>
<p>The third way is the ring, in which the number of partitions follows the number of machines.</p>
<h3>A real cluster with 16,384 slots</h3>
<p>Redis Cluster uses the first way. There are always 16,384 slots. The slot of a key is a check number called CRC16, divided by 16,384, and the remainder is taken. N does appear here, but this N never changes, and so it does no harm. The program starts three Redis servers, gives each a third of the slots, and talks to them without the help of a clever client, so that we see the raw answers.</p>
{real('slots', SLOTS, at(SLOTS, ('binascii.crc_hqx', 'Python has the same check number in its library. The result matches Redis.'), ('"--cluster-enabled"', 'Each server now knows that it is one of several.'), ('ADDSLOTSRANGE', 'Slots 0 to 5461 go to the first server, and so on.'), ('"IMPORTING"', 'The new home gets ready to accept keys of this slot.'), ('"MIGRATING"', 'The old home goes on answering for the keys that it still has.'), ('"NODE"', 'The list on the wall is corrected.')), needs=('http',), title='slots.py, three Redis servers', why='It starts three Redis servers and moves a slot between them.')}
<p>First, our own calculation and Redis agree that basket:42 lies in slot 7003. Then the program asks the wrong server on purpose. The server does not pass the request on. It answers with an error that contains the solution: MOVED, slot 7003 is on server 1. A good client keeps the whole table in memory, asks the right server at once, and corrects its table when it gets such an answer. So the detour happens once and not on every request.</p>
<p>The next two lines show an important limit. Two keys in different slots cannot be written by one command, because they may be on different machines, and Redis refuses with a CROSSSLOT error. If a part of the key stands in curly brackets, only this part is hashed. The name and the city of user 42 share the text in brackets, so they share slot 15880 and the command works. This is the partition key again, in another costume.</p>
<p>Then the slot moves while it is in use. In the middle of the move, one key is still in the old place and one is already gone. The old server answers for the first and says ASK for the second. ASK means go there for this one question, but do not change your table yet, since the move is not finished. After the move it says MOVED, and this answer is for ever. The careful difference between these two words is what makes it possible to move data without closing.</p>
<h3>The recipe for every move</h3>
<p>Whatever the system is called, a live move has the same four steps. Copy what is there while the old place goes on working. Bring over what has changed in the meantime, and repeat this until only little is missing. Stop writing for a short moment, for this one partition only, and copy the last bit. Change the table and go on. The short stop is short because the long work was done before it.</p>
<p>We do this with real Postgres databases. Twelve small shards live on two databases, a writer writes without a break, and four shards move to a third database.</p>
{pg('reshard', RESHARD, at(RESHARD, ('SMALL = 12', 'The boxes. A row is assigned to a box for ever, and only the box changes its house.'), ('where = {s:', 'The list on the wall.'), ('with lock[s]', 'In a real system the router holds back writes for this one shard, or the database takes a lock.'), ('for last_round in', 'Three rounds. The first two run while the writer goes on.'), ('WHERE version > %s', 'Only what is newer than the last round. A real tool reads the changes from the log.'), ('WHERE page.version < excluded.version', 'Never write something old over something new.')), why='It creates three databases and moves four small shards between them while a second thread writes.')}
<p>Before the move, the third database was empty. Afterwards each of the three has four small shards, and only four of twelve had to travel, exactly the third that a third machine should get. At the end the program compares every page with a list that the writer kept for himself. All pages are there with their newest version, and no writer had to wait for as long as half a second. If you remove the condition on the version in the insert, or the last round, the comparison sooner or later says False. Try it.</p>
<h3>Notion, twice</h3>
{story('480 boxes', 'October 2021 and July 2023, Notion', '<p>For years Notion kept everything in one Postgres. Then VACUUM, the cleaning of old row versions, began to stall, and the engineers feared the moment when the transaction numbers would run out and Postgres would stop accepting writes. They divided the data by workspace, since every block belongs to exactly one workspace. They made 480 logical shards and put 15 of them on each of 32 databases. The number 480 was chosen because it can be divided in so many ways: 32 machines can become 40 and then 48 in small steps, while a power of two such as 512 would only allow doubling. The switch itself took five minutes of planned maintenance. Two years later some databases reached more than 90 percent load. Notion went from 32 to 96 machines, with 5 logical shards on each in place of 15. No row had to be assigned anew. The boxes were only carried to more houses, and no user noticed it. One of the lessons that the team wrote down is short: shard earlier.</p>', 'https://www.notion.com/blog/sharding-postgres-at-notion')}
<h3>Who knows the way</h3>
<p>Somebody must know the table. There are three places for it. The client can know it, as with Redis. That is the shortest way, and every client in every language must be able to do it. A router in front can know it, a separate program that receives every request. That is simple for the clients and costs one more station. Or any server accepts any request and passes it on to the right one, as in Cassandra. In all three cases, the true table is kept in one trusted place, and the others hold copies that may be out of date. That is harmless as long as the server that is asked checks whether it is still responsible. A wrong table costs a detour. An unchecked wrong table costs data.</p>
{field('moving partitions', [
    ['The move itself overloads the machines', 'Limit its speed. A move that takes a day longer is better than a shop that stands still'],
    ['The system moves things to and fro', 'Automatic balancing reacts to short peaks. Let a person confirm large moves, or demand a clear difference'],
    ['A slow machine is declared dead, and its data is copied', 'The copying loads the others, and they become slow too. Wait longer before you begin'],
    ['Nobody can say where a row is', 'Give support a small tool that prints shard and machine for a key']])}
<h3>More machines, more speed, but later</h3>
<p>Many expect relief at the moment when a new machine is added. First comes the opposite. The full machines must also read and send the data that they are giving away. Whoever begins at 95 percent load will reach 100 by the move itself. So start early, when there is a third to spare.</p>
<p>Put the rows into many boxes that never change, and carry boxes. The table decides where they are, and a move is a copy, a short stop and one changed line.</p>
''', kw=['rebalancing', 'logical shards', 'hash slots', 'Redis Cluster', 'CRC16', 'hash tag', 'MOVED', 'ASK', 'resharding', 'routing table', 'shard map', 'Notion', 'online migration'])

K.lesson('hot', 'Hot keys: when one is too popular', f'''
<h3>Four ticket windows and one star</h3>
<p>At a festival there are four ticket windows. Visitors are divided by the first letter of the singer they want to hear, and on most days this works. Then a star comes. Everybody stands at the window with the letter of this star, and the other three clerks read the newspaper. Opening a fifth window does not help, because the queue for the star still stands at one of them.</p>
<p>The windows are machines, the letter is the partition key, and the star is a hot key, a single key that gets far more requests than others. In the picture, one clerk could walk over and help. A machine cannot do this, because the data of this key lies only on that one machine and its copies.</p>
<h3>Why the average hides it</h3>
<p>Take four machines that can each do 1,000 requests per second. There are 1,200 ordinary requests and 1,200 for one famous key. Together that is 2,400, and the average is 600 per machine. The chart shows 60 percent and looks healthy. But the machine with the famous key gets 300 + 1,200 = 1,500 and refuses a third of its requests.</p>
{viz('sdhotkey')}
<p>The limit is drawn as a dashed line. In the first run one bar shot over it while the other three stayed far below. In the presets the famous key is cut into two or four pieces, and the bars become even. The last step shows the price. Whoever reads the famous key has to collect all pieces.</p>
<h3>This is a hard limit in real products</h3>
<p>Amazon states it openly for DynamoDB. A partition delivers at most 3,000 read units and 1,000 write units per second. A read unit is a read of up to 4 KB, a write unit a write of up to 1 KB. This holds however much capacity you have bought for the table. An item of 20 KB costs 5 units for each read, so no more than 600 reads per second of this one item are possible. DynamoDB does split a partition that has much to do, but a single item cannot be split.</p>
<h3>Four cures for reading</h3>
<p>A hot key that is mostly read is the friendlier case, because copies help. The first cure is a cache in front, as in the chapter on caching. One Redis server answers far more simple reads than a database. If even that is not enough, each app server keeps the few hottest values in its own memory for a second or two. With 100 app servers and a life of one second, the shared store sees at most 100 reads per second for this key, no matter how many millions of people are watching.</p>
<p>The second cure is to let requests share an answer. If 500 requests for the same key are waiting at the same time, only one is sent, and all 500 get its result. This is called request coalescing. The third is to read from the followers as well, if a slightly old value is acceptable. And the fourth is to send all requests for the same key to the same app server, so that sharing works best.</p>
{story('A message to everyone', '6 March 2023, Discord', '<p>Discord divides messages by channel and by a window of time. A small group writes a few messages. A server with hundreds of thousands of members is different. When somebody mentions everyone in an announcement, all of them open the same channel at the same moment, and the same small piece of data is read again and again. The machines with this partition became slow, and because the reads needed a quorum, other requests that touched the same machines became slow as well. Among the cures was a service between the API and the database. If many users ask for the same row at once, it asks the database only once and gives the answer to all. To make this work well, requests for the same channel are sent to the same instance of the service, with a rule based on consistent hashing.</p>', 'https://discord.com/blog/how-discord-stores-trillions-of-messages')}
<h3>The cure for writing: add salt</h3>
<p>Copies do not help with writing, because each copy has to take every write. So the key itself must be divided. A random number from 0 to 15 is attached to it, final#0 to final#15. For the database these are 16 different keys, and they land on different machines. The number is called salt. Reading becomes more laborious: all 16 keys are asked and the results are combined.</p>
<p>In place of a random number one can calculate the suffix from something that is known later, such as the number of the order. Then a single order can still be found with one request, because its suffix can be calculated again. Amazon recommends both forms in its guide, with an example of 200 suffixes for a day.</p>
{real('salt', SALT, at(SALT, ('LIMIT = 2000', 'An assumed limit of one machine for this example.'), ('final#', 'The salt. Piece number n modulo pieces.'), ('touched =', 'On how many machines the pieces have landed.')), needs=(), why='It places 10,000 writes four times.')}
<p>Without salt one machine got 3,869 writes, although the average is 1,250. With 4 pieces the fullest falls to 1,672. Now look at the next line. With 16 pieces it is 1,671, almost no better. The 16 pieces landed on only 7 of 8 machines, so some machines got several of them. Chance does not spread small numbers evenly, the same thing that you saw with the 40 shops. With 64 pieces it is 1,398, close to the average. In return, each reading of this channel now asks for 64 keys. So the number of pieces is a compromise, and only the few famous keys should have pieces at all.</p>
<h3>Which keys are hot</h3>
<p>This raises the question of how you know. Counting all keys exactly needs a counter for each, and there may be billions. The last chapter of this section shows a way with a tiny table, the count-min sketch. Often a sample is enough: look at one of a hundred requests and count those. A key that makes up a tenth of the load will stand out at once. Some hot keys are known in advance, such as the final, the account of a star or the product in the television spot. And then there are those that nobody meant: the empty user id 0, the text null, the one customer who is a test. They are found surprisingly often.</p>
{table(['Situation', 'Cure', 'Price'], [
    ['Many reads, slightly old is fine', 'Memory of the app servers for a second', 'Old by up to a second'],
    ['Many reads at the same moment', 'Coalescing', 'One more service or a lock'],
    ['Many writes that can be added up', 'Salt, or collect in memory and write sums', 'Reading collects the pieces, a crash loses a moment'],
    ['One large customer', 'A shard of his own', 'Special case in the routing table']])}
<p>In words: for reading, bring copies closer. For writing, cut the key into pieces or combine many small writes into one. For a giant among normal customers, make an exception and give him his own machine.</p>
<h3>A better hash does not help</h3>
<p>When one machine is overloaded, people suspect the hash function first. A good hash spreads different keys. It must, however, send equal keys to the same place, otherwise nobody would find anything again. So the best hash in the world leaves a hot key in one piece. The remedy lies in the design of the key, in copies, or in asking less often.</p>
<p>Look at the fullest machine and never at the average. If it is one key that fills it, more machines are money for nothing.</p>
''', kw=['hot key', 'hot partition', 'skew', 'salting', 'write sharding', 'request coalescing', 'DynamoDB limits', 'local cache', 'celebrity problem', 'Discord'])

K.lesson('secondary', 'Searching by something else: secondary indexes', f'''
<h3>The cars and their colour</h3>
<p>A car dealer has ten yards. Each car stands in the yard that belongs to its number, so car 4711 is found at once. Then a customer asks for all red cars from 2020. Nobody knows in which yards they are. Either the dealer calls all ten yards, and each one looks into its own small list of colours. Or there is one common list for each colour, kept in one of the yards, and one call is enough. But whenever a car is painted, the yard must now also call the place where the list of the old colour is kept and the place of the new one.</p>
<p>The number is the partition key. The colour is another property by which one wants to search, and a list for it is a secondary index. A list in each yard for its own cars is a local index. One common list, divided by colour, is a global index. The dealer would notice if a call failed. In a system it can happen that the car is painted and the list never hears of it, and that is the point where the difficulty lies.</p>
<h3>Local: write once, ask everybody</h3>
<p>With a local index, a row and its index entry are always on the same machine. They change together in one transaction, just as on a single database. Writing stays simple and reliable. Reading by colour, however, goes to all partitions. This is called scatter and gather: send the question everywhere, collect the answers, and put them together.</p>
<p>Ten questions in place of one sounds like ten times the work, and it is. The other effect is less visible. The reader must wait for the slowest answer. You know this from the chapter on numbers. If each machine is slow in 1 of 100 cases, one machine is slow in 1 percent of the requests. With ten machines, the chance that at least one of them is slow is 1 − 0.99<sup>10</sup>, about 10 percent. With 100 machines it is 63 percent. The rare case has become the normal one.</p>
{viz('sdsecidx')}
<p>In the first run all three machines had to look, although machine 2 had no red car at all. It could not know that beforehand. Play the global index now, and one machine is enough. Then paint car 5 in both ways. With the local index it is one machine. With the global index it is three: one for the car, one for the list of blue cars and one for the list of red cars.</p>
<h3>Global: ask one, write in several places</h3>
<p>A global index is a table of its own, with its own partition key. A question about one colour goes to one machine. The entry usually contains only the number of the car, so one still has to fetch the cars themselves, unless the index carries the needed columns along.</p>
<p>The trouble is in writing. A change now touches several machines, and one of them may fail in the middle. There are two answers to that. Either all machines change together in a distributed transaction, which is slower and has its own chapter later on. Databases such as CockroachDB and Spanner do it so. Or the row is written first and the index follows a moment later. DynamoDB does this. Its guide says that changes reach the global index within a fraction of a second under normal conditions, that it may take longer after failures, and that programs must expect old results. In the animation there was a moment in which car 5 was in no list at all. A reader at that moment believes that the car does not exist.</p>
<p>There is another trap in the same guide. If the index cannot take the writes fast enough, the writes to the table itself are slowed down. An index by status, with only three different values, is a hot key by construction, and it can hold back the whole table.</p>
<h3>Measure both</h3>
{run('index')}
<p>Both ways found the same 784 cars. The local index asked ten machines. The global one asked a single machine for the list, but then the cars themselves were spread over all ten. If you need more than the number, put the needed columns into the index. The middle lines are the chances that you have just calculated. The last line counts the machines for one painted car, 1 against 3.</p>
<h3>Choosing</h3>
{table(['', 'Local index', 'Global index'], [
    ['Writing', 'One machine, one transaction', 'Several machines, later or slower'],
    ['Reading by this property', 'All partitions', 'One partition'],
    ['Up to date', 'At once', 'Often a moment behind'],
    ['Good for', 'Queries that also contain the partition key', 'Frequent queries with few results, without the partition key'],
    ['Bad for', 'Frequent queries over everything', 'Properties with few values']])}
<p>Say it in words. If the query contains the partition key anyway, such as all open orders of customer 7, take a local index. One machine is asked, and everything is consistent. If the query has to work without it, such as the user with this mail address, and it happens often, take a global index. If it is rare, ask everybody and accept the slow answer.</p>
<p>There is a third way for real searching with many conditions, words and sorting. Send the data to a search engine and accept that it lags a little behind. The chapter on search is about this.</p>
<h3>Unique is a global question</h3>
<p>One use of an index is easily forgotten. A mail address may be used only once. On a single database, a unique index guarantees this. On a table that is divided by user id, each partition can only see its own users. Two people with the same address may register on two partitions at the same time, and both are told that the address is free. A local index cannot prevent it. You need a table that is divided by the mail address, in which each address has exactly one home. The registration first takes the address there and then creates the user. If the second step fails, the address must be released again.</p>
{field('secondary indexes on shards', [
    ['A list is empty right after saving', 'The global index is behind. Show the saved thing from the answer of the write'],
    ['A query gets slower with each new machine', 'It asks all partitions. Add the partition key to the query, or build a global index'],
    ['Writes are throttled although the table has room', 'Look at the index. Its key has too few values'],
    ['The index contains rows that no longer exist', 'A change was lost on the way. Compare table and index regularly, and make rebuilding easy']])}
<h3>An index is not free just because it is small</h3>
<p>The habit from single databases is to add an index for each new screen. On a divided database, each global index is a second table that must be written, paid for and watched, and each local one tempts you to ask all machines. So write down the questions of the application first, and then decide which of them deserve to be fast.</p>
<p>The rule from the animation says it all. Either the writer goes to several places, or the reader does. You choose who does the walking.</p>
''', kw=['secondary index', 'local index', 'global index', 'scatter gather', 'GSI', 'tail latency', 'unique constraint', 'projection', 'document partitioned', 'term partitioned'])

K.lesson('living', 'Living with shards: what becomes harder', f'''
<h3>A family in four flats</h3>
<p>A large family lived in one house. Now it lives in four flats across the town. Each flat is pleasant and has room. But dinner together needs a week of planning, the only drill is always in the wrong flat, and when somebody asks how many chairs the family owns, four people must count. Nothing here is broken. It is simply the price of living in four places.</p>
<p>Dinner together is a query over several shards. The drill is a table that everybody needs. The chairs are a report over all data. The picture stops at one point: the family can meet and settle a quarrel by talking. Shards need rules for that, and you will see which.</p>
<h3>Joins that cross the border</h3>
<p>On one database, orders and products are joined in one query. When orders are divided by customer, a product may be on another shard. There are three ways out. The first is to give things that are used together the same partition key. Orders, order lines and addresses all carry the customer number, and the join stays at home. This is called colocation, and it is the reason why the choice of the key matters so much.</p>
<p>The second is for small tables that change rarely, such as countries, currencies or price lists. Copy them to every shard. These are often called reference tables. The third is to join in the program: fetch the orders, collect the product numbers, and fetch the products with one more question to each shard. It works, and it gives you the work of a database.</p>
<h3>Money from one shard to another</h3>
<p>Asha sends Bilal 100 rupees. Both accounts used to be in one database, and one transaction covered both changes. Now they are on two machines. If the first commits and the second crashes, 100 rupees have disappeared. There are protocols that make several machines commit together. They cost extra messages, and they can block when a machine fails at the wrong moment. Another way is to make two separate steps with a safe record of what is still to be done. Both have full chapters later in this course. For the design now, the conclusion is simple. Choose the partition key so that the frequent transactions stay on one shard, and treat the rest as special cases.</p>
<h3>Numbers, sorting and reports</h3>
<p>An automatic counter in each shard gives the number 1 four times. Use ids that need no common counter. Random ones or UUIDs work, and so do ids that contain the number of the shard, which also tell you where to look.</p>
<p>Sorting is another trap. The first 20 of a list, over ten shards, means asking each shard for its first 20 and choosing the best 20 out of 200. For page 50 each shard must deliver its first 1,000, so that 10,000 rows travel in order to show 20. Paging with a mark, such as everything older than this time, avoids it. Each shard then delivers 20 rows, whatever the page.</p>
<p>For reports over everything, do not ask the shards during the day. Copy the data into a store that is made for analysis, with columns, as in the chapter on storage engines.</p>
{steps('Page 3 of the newest posts over four shards, 10 posts for each page', [
    '<b>The naive way.</b> Page 3 means posts 21 to 30. All 30 newest could be on one shard, so each shard must send its 30 newest.',
    '<b>Count the rows.</b> 4 × 30 = 120 rows travel. 10 are shown.',
    '<b>With a mark.</b> The last post of page 2 was from 12:07:31. Ask each shard for its 10 newest that are older than this.',
    '<b>Count again.</b> 4 × 10 = 40 rows, and on page 300 it is still 40.',
    '<b>The small print.</b> Two posts may have the same time. So the mark is the pair of time and id.'])}
<h3>Changing the schema many times</h3>
<p>ALTER TABLE is now a rollout. It runs on 32 databases, and on the seventeenth it fails because a long query holds a lock. For some time half of the shards have the new column and half do not. The programs must be able to live with both, and you know how: expand and contract from the chapter on encoding. The same goes for backups. Four backups taken at slightly different moments do not form one consistent picture of the whole.</p>
<h3>When a shard is ill</h3>
<p>There is a good side as well. If one of 32 databases fails, a thirty-second of the users are affected, and the others notice nothing. This is a small blast radius, and it is worth keeping. It is easily destroyed. If the start page asks all shards, one ill shard slows the start page for everybody. If all app servers share one pool of connections, the connections that wait for the ill shard soon use up the pool. So give each shard its own limits and short timeouts, and show a page with a gap rather than no page.</p>
{field('a sharded system', [
    ['One shard is much fuller than the others', 'Look for the one large customer. Move him to a shard of his own'],
    ['A request without a partition key asks everybody', 'Log such queries by name and count them. Each one needs a reason'],
    ['A script was run on only 31 of 32 databases', 'Keep the version of the schema in each database and compare them automatically'],
    ['Connections: 32 databases times 200 app servers', 'Pools with a pooler in between, which the next chapter shows']])}
<h3>Before you do it</h3>
<p>Ask in this order. Can the queries be made better, with an index that is missing? Can the machine be larger? Can reading go to replicas or a cache? Can old data move to another place, and can one very active table get a database of its own? Each of these steps is reversible, and each of them is a week of work and not a year. If the answer is still no, then divide. Choose the key with care, create far more logical shards than machines, and practise the move before you need it.</p>
<p>And do it before the house is on fire. Notion wrote afterwards that it should have sharded earlier, because the overloaded database left no room for a gentle method. This does not contradict the advice to wait. It means that you should watch the growth and know the day on which the limit will be reached. If the data doubles each year and the machine is 40 percent full, you have a little more than a year, and the project takes half of it.</p>
{ladder(
    '<p>If all toys do not fit into one box, use several boxes and a rule for which toy goes where. A good rule lets you find each toy at once, and it does not change when you buy another box.</p>',
    '<p>Ranges keep neighbours together and have a hot end. Hashes spread the load. Fixed slots or a ring keep moves small. One famous key still lives on one machine and needs salt or copies.</p>',
    '<p>Choose the key by the queries and the transactions, colocate related tables, create many logical shards, route with a table that servers check, watch the fullest shard, and give each shard its own timeouts and pools.</p>',
    '<p>Partitioning trades the global order of a single log for many independent ones. Each guarantee that spans partitions, such as uniqueness, atomic commits, consistent snapshots or global secondary indexes, needs coordination again. The art is to place the borders where few invariants cross them.</p>')}
{grow('Take the tables of a small shop and write down a partition key for each of them, with one query that becomes slow because of it.', 'Extend the resharding program by a reader that checks after each move that no page has an older version than before.', 'Write a one page plan for a system you know: which key, how many logical shards, what crosses the borders, and at which load you would begin.')}
<h3>Sharding is not a setting</h3>
<p>Products that divide the data by themselves are good, and the next chapter looks at some of them. The belief that they make the subject disappear is wrong all the same. They move the boxes for you. They cannot know that your orders and your customers should be together, or that one of your keys is a football final. The key remains your decision, and nearly all troubles in this chapter began with the key.</p>
{setup('Tools for this chapter', [
    ('Python', 'The ring, the salt and the index need only the standard library.'),
    ('Redis', '<code>brew install redis</code> on macOS, <code>sudo apt install redis-server</code> on Debian, Ubuntu or Ubuntu in WSL on Windows. Version 7 or newer, because the program uses CLUSTER ADDSLOTSRANGE.'),
    ('Postgres', 'Version 16 as in the last chapter. The user must be allowed to create databases.'),
    ('The drivers', '<code>pip install redis "psycopg[binary]"</code> in a virtual environment.')])}
{lab('Reshard with a witness', 'Run reshard.py on your own Postgres. Then change it in three steps. First, start four writers in place of one and give each its own range of pages, and check that the comparison at the end is still True. Second, break it on purpose: leave out the last round, run the program ten times and count how often the comparison fails. Third, add a fourth database and move shards until each database has three. Before you start, calculate how many shards must travel at least. Write down the number, the measured longest wait and one sentence about why the stop can be so short.')}
''', kw=['cross shard join', 'colocation', 'reference table', 'cross shard transaction', 'cursor pagination', 'blast radius', 'schema change', 'when to shard', 'fan out query'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Ranges and hashes</b>: ranges keep neighbours together and overheat with growing keys. Hashes spread the load and tear neighbours apart. A key of two pieces combines them.',
    '<b>The ring</b>: keep the number of machines out of the formula. About 1 in N keys moves, and many places for each machine make the shares equal.',
    '<b>Rebalancing</b>: many fixed boxes and a table. Copy, catch up, stop one box for a moment, change the table.',
    '<b>Hot keys</b>: one key lives on one machine. Copies and coalescing for reading, salt for writing.',
    '<b>Secondary indexes</b>: local means write once and ask everybody. Global means ask one and write in several places.',
    '<b>Living with shards</b>: keep joins and transactions inside one shard, page with marks, and give each shard its own limits.'],
    'Next: Databases at scale, how far one Postgres can go and what the large distributed databases do differently.')}
{files('Two tasks: a hash ring with weights, and a plan that moves as few boxes as possible.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does partitioning solve that replication does not?', ['The loss of a machine', 'More writes and more data than one machine can take', 'Readers far away', 'Accidental deletion'], 1, 'Every copy must carry out every write.', 'Dividing the data gives each machine only a part of the writes. The loss of a machine and distant readers are cured by copies, and accidental deletion only by a backup.')
K.quiz('e', 'A table is divided by ranges of the creation time. Where do the new rows go?', ['Evenly to all machines', 'To the machine with the last range', 'To the emptiest machine', 'To the first machine'], 1, 'The newest time is the largest.', 'Every new row has the largest key, so it belongs to the range at the right end. The emptiest machine would be sensible, but then nobody would find the row again by its key.')
K.quiz('e', 'With consistent hashing, a tenth machine joins nine others. About what share of the keys moves?', ['90 percent', '50 percent', '10 percent', 'None'], 2, 'What must the new machine hold in the end.', 'One tenth, the fair share of the new machine. With the remainder of a division it would be about 90 percent. None is impossible, because the new machine would stay empty.')
K.quiz('m', 'Why does each machine get many places on the ring?', ['To find keys faster', 'To make the shares more equal and to spread the load of a failed machine over all others', 'To store more copies', 'To move no keys at all'], 1, 'One long arc or many short ones.', 'Many short arcs even out, and each has another neighbour. Finding keys becomes slightly slower, since the list is longer. The number of copies is a separate setting.')
K.quiz('m', 'In Redis Cluster the slot is CRC16 of the key modulo 16,384. Why does the modulo do no harm here?', ['CRC16 is a special hash', 'The number 16,384 never changes, only the table from slots to servers', 'Redis moves the keys very fast', 'It does harm, but only a little'], 1, 'What was wrong with hash modulo N.', 'The trouble with N was that it changed with each new machine. The number of slots is fixed, so a key stays in its slot for ever, and only whole slots change their server.')
K.quiz('m', 'A server answers MOVED, another time ASK. What should the client do differently?', ['Nothing', 'After MOVED it updates its table, after ASK it asks the other server only this once', 'After ASK it updates its table, after MOVED it does not', 'Both mean that the key was deleted'], 1, 'One is final, the other happens in the middle of a move.', 'During the move, keys that have not travelled yet are still in the old place. A client that changed its table too early would miss them.')
K.quiz('m', 'One item is read 50,000 times per second, and one second of delay is acceptable. What helps most?', ['More partitions', 'A better hash function', 'Keep it in the memory of each app server for one second', 'A global secondary index'], 2, 'How many reads reach the store then.', 'With 100 app servers at most 100 reads per second reach the store. More partitions and a better hash leave the item in one piece on one machine.')
K.quiz('m', 'Users are divided by user id. How can a mail address be kept unique?', ['A unique local index on each partition', 'A table divided by the mail address, where each address has one home', 'Asking all partitions before the insert', 'It cannot be done'], 1, 'Two people register at the same moment on two partitions.', 'Only one place can decide who was first. Asking everybody first is tempting, but between the question and the insert the other person can slip in.')
K.quiz('h', 'A hot key is salted with 16 values on 8 machines. Afterwards one machine still has much more than the others. Why?', ['Salt does not work for writes', '16 pieces fall by chance, so some machines get several and one may get none', 'The hash is broken', 'The number of pieces must be a prime number'], 1, 'Throw 16 balls into 8 boxes.', 'Small numbers are not spread evenly by chance. More pieces help, or one assigns the pieces to machines on purpose.')
K.quiz('h', 'A query asks 50 partitions, and each is slow in 1 percent of the cases. How often is the whole query slow, about?', ['1 percent', '5 percent', '39 percent', '50 percent'], 2, 'Calculate the chance that all 50 are quick.', '0.99<sup>50</sup> is about 0.61, so about 39 percent have at least one slow partition. 50 percent comes from adding 1 percent fifty times, which counts cases with two slow partitions twice.')
K.quiz('h', 'Why did Notion choose 480 logical shards and not 512?', ['512 is too many', '480 can be divided evenly by many numbers of machines, so growth can go in small steps', 'Postgres allows only 500 schemas', 'It was the number of customers'], 1, '32, 40, 48, 60, 80, 96.', 'With 512 every even distribution is a power of two, so each step doubles the machines. 480 allowed the later step from 32 to 96.')
K.quiz('x', 'You divide orders by customer. A new requirement: a page with the 20 newest orders of the whole shop, opened 500 times per second. What is the best plan?', ['Ask all shards for each opening', 'Divide by time in place of customer', 'Keep a small separate list of the newest orders, filled from the stream of changes, and cache it', 'Put everything on one machine again'], 2, 'How many different answers are there.', 'All visitors see the same list, so it is worth building once. Asking all shards 500 times per second is a hot fan out. Dividing by time would destroy the good key for all other pages and create a hot end.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A service has 90,000 writes per second. One machine manages 20,000 and should be used to at most 60 percent. How many partitions with one leader each are needed?', '8', 'What may one machine do.', ['20,000 × 0.6 = 12,000 per machine.', '90,000 ÷ 12,000 = 7.5.', eq('round up to 8')], check=8)
K.calc('e', '12 TB lie evenly on 5 machines with consistent hashing. A sixth joins. How many TB travel?', '2', 'The fair share of the new machine.', ['The sixth machine should hold one sixth.', '12 ÷ 6.', eq('2 TB')], check=2)
K.calc('m', 'With hash modulo N you go from 4 to 6 machines. Among the numbers 0 to 11, how many keep the same remainder? What percent of the keys move? Answer in percent, rounded to whole numbers.', '67', 'Compare n mod 4 with n mod 6.', ['The remainders agree for 0, 1, 2 and 3.', '4 of 12 stay, 8 of 12 move.', eq('8 ÷ 12 ≈ 67 percent')], check=67)
K.calc('m', 'Each machine has 400 places on the ring. By how many percent does its share typically differ from the average?', '5', 'One divided by a square root.', ['√400 = 20.', '1 ÷ 20 = 0.05.', eq('5 percent')], check=5)
K.calc('m', 'An item of 9 KB is read with strong consistency from DynamoDB. A read unit covers 4 KB, and a partition gives 3,000 units per second. How many such reads per second are possible for this item?', '1000', 'Round the size up to whole units.', ['9 ÷ 4 = 2.25, so 3 units for each read.', '3,000 ÷ 3.', eq('1,000 reads per second')], check=1000)
K.calc('m', '480 logical shards lie on 40 machines. The team goes to 48 machines and moves as few shards as possible. How many shards travel?', '80', 'How many should the new machines hold.', ['480 ÷ 48 = 10 shards on each machine afterwards.', '8 new machines need 8 × 10.', eq('80 shards')], check=80)
K.calc('h', 'A page shows 25 rows from 16 shards, sorted by time. How many rows travel for page 40 if each shard sends everything up to this page? ', '16000', 'What is the last row of page 40.', ['Page 40 ends with row 40 × 25 = 1,000.', 'Each shard sends its first 1,000.', eq('16 × 1,000 = 16,000 rows')], check=16000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('ringweights', 'm', 'A hash ring with weights',
         '<p>The function <code>place(text)</code> is given and returns a number from 0 to 999. Write <code>build(weights)</code>. It gets a dictionary from machine to number of places and returns the sorted list of pairs <code>(place(f"{machine}-{i}"), machine)</code> for i from 0. Then write <code>owners(ring, key, copies)</code>, which returns the list of the first <code>copies</code> different machines, clockwise from <code>place(key)</code>. A machine exactly at the place of the key counts. If there are fewer machines than copies, return all of them.</p>',
         '''
import zlib


def place(text):
    return zlib.crc32(text.encode()) % 1000


def build(weights):
    # your code here
    return []


def owners(ring, key, copies):
    # your code here
    return []
''', [('len(build({"a": 3, "b": 5}))', 8), ('build({"a": 2, "b": 1}) == sorted(build({"a": 2, "b": 1}))', True),
      ('owners([(100, "a"), (400, "b"), (900, "c")], "x", 1) == [("a" if place("x") <= 100 or place("x") > 900 else "b" if place("x") <= 400 else "c")]', True),
      ('sorted(owners(build({"a": 4, "b": 4, "c": 4}), "user", 3))', ['a', 'b', 'c']),
      ('sorted(owners(build({"a": 4, "b": 4}), "user", 3))', ['a', 'b']),
      ('owners([(place("k"), "here"), (999, "last")], "k", 1)', ['here'])],
         '''
import zlib


def place(text):
    return zlib.crc32(text.encode()) % 1000


def build(weights):
    return sorted((place(f"{m}-{i}"), m) for m, n in weights.items() for i in range(n))


def owners(ring, key, copies):
    from bisect import bisect_left
    start = bisect_left([p for p, _ in ring], place(key))
    found = []
    for step in range(len(ring)):
        machine = ring[(start + step) % len(ring)][1]
        if machine not in found:
            found.append(machine)
        if len(found) == copies:
            break
    return found
''', 'bisect_left finds the first place that is not smaller than the key. The remainder jumps over the top.', '<p>The loop runs at most once around the ring. Without this limit, the fifth test would run for ever, because a third machine does not exist. In a real system this happens when machines fail and fewer are left than copies are wanted. Then it is better to have two copies and an alarm than a program that hangs.</p>')
K.assign('moveplan', 'h', 'Move as few boxes as possible',
         '<p>A table says which boxes each machine has, for example <code>{"a": [0, 1, 2, 3], "b": [4, 5]}</code>. Write <code>plan(table, machines)</code>, where <code>machines</code> is the list of machines after the change. It returns a list of moves <code>(box, from, to)</code>, so that afterwards the numbers of boxes differ by at most one and as few boxes as possible move. Machines that are not in <code>machines</code> must give away everything. Rule for the order: the target sizes are the average rounded down, and the remaining boxes go one each to the machines that have the most boxes now (at a tie the one that comes first in <code>machines</code>). A machine gives away its boxes from the end of its list. Go through the old machines in the order of the table, and fill the receivers in the order of <code>machines</code>.</p>',
         '''
def plan(table, machines):
    # your code here
    return []
''', [('plan({"a": [0, 1, 2], "b": [3, 4, 5]}, ["a", "b", "c"])', [(2, 'a', 'c'), (5, 'b', 'c')]),
      ('plan({"a": [0, 1], "b": [2, 3]}, ["a", "b"])', []),
      ('plan({"a": [0, 1], "b": [2, 3], "c": [4, 5]}, ["a", "b"])', [(5, 'c', 'a'), (4, 'c', 'b')]),
      ('plan({"a": [0, 1, 2, 3, 4], "b": []}, ["a", "b"])', [(4, 'a', 'b'), (3, 'a', 'b')]),
      ('len(plan({m: list(range(i * 15, i * 15 + 15)) for i, m in enumerate("abcdefgh")}, list("abcdefghijkl")))', 40)],
         '''
def plan(table, machines):
    have = {m: len(table.get(m, [])) for m in machines}
    total = sum(len(boxes) for boxes in table.values())
    base, extra = divmod(total, len(machines))
    lucky = sorted(machines, key=lambda m: -have[m])[:extra]
    target = {m: base + (m in lucky) for m in machines}
    spare = []
    for m, boxes in table.items():
        keep = target.get(m, 0)
        for box in reversed(boxes[keep:]):
            spare.append((box, m))
    moves = []
    for m in machines:
        while have[m] < target[m]:
            box, source = spare.pop(0)
            moves.append((box, source, m))
            have[m] += 1
    return moves
''', 'First decide how many boxes each machine should have at the end. Then it is clear who gives and who takes.', '<p>The extra boxes go to machines that already have many, because then those boxes do not have to travel. If they went to the new machines, the plan would be fair as well and would move more than needed. The last test has 120 boxes. Twelve machines get ten each, and the four new ones receive 40 in all, a third of the boxes.</p>')

K.must('Partition key', 'It decides everything: it should be in almost every query, have many values, and keep together what changes together.')
K.must('Range or hash', 'Ranges read neighbours well and overheat with growing keys. Hashes spread writes and tear neighbours apart.')
K.must('Consistent hashing', 'Machines and keys on a circle, walk clockwise, many places for each machine. About 1 in N keys moves.')
K.must('Many fixed boxes', 'Assign rows to logical shards for ever and move whole shards. Copy, catch up, short stop, change the table.')
K.must('Hot keys', 'Watch the fullest machine. Copies and coalescing for reads, salt for writes.')
K.must('Secondary indexes', 'Either the writer visits several machines or the reader does. A unique value needs one home.')

T = K.topic(
    slug='sd-partitioning', topic='sd-partitioning', step=(2, 'Data on many machines', 'sd-d2', 'Copies of the same data and what happens when they disagree, data divided over many machines, how real databases grow, and counting with very little memory.', 'Intermediate'),
    title='Partitioning and sharding', short='Partitioning', badge='3.6', minutes=135,
    lead='What to do when one machine cannot hold the data or cannot write it fast enough. You build a consistent hash ring from nothing, move a slot in a real Redis Cluster and small shards between real Postgres databases while somebody keeps writing, cool down a hot key, and learn what becomes harder afterwards.',
    desc='partitioning, sharding, partition key, range partitioning, hash partitioning, consistent hashing, virtual nodes, rebalancing, Redis Cluster, hash slots, MOVED, ASK, resharding, hot key, salting, request coalescing, local index, global index, scatter gather, colocation',
    summary='Ranges, hashes and the consistent hash ring, live moves on Redis Cluster and Postgres, hot keys and secondary indexes.',
    keywords=['partitioning', 'sharding', 'consistent hashing', 'virtual nodes', 'rebalancing', 'hot key', 'secondary index'],
    recap='<p>Choose the key by your queries, put rows into many boxes that never change, and look at the fullest machine and not at the average.</p>',
    added='2026-12-25')
