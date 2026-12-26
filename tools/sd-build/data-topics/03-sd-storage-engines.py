# Data and storage 3.3: what a database does on the disk. Logs and Bitcask, LSM trees, B-trees, the write ahead log,
# amplification, rows and columns. Programs run on a real Postgres 16 and on real files. Checked against the Bitcask
# paper of Basho (27 April 2010: append only file, keydir in memory, one seek for each read, tombstones, merge, hint
# files), O'Neil and others, "The Log-Structured Merge-Tree", Acta Informatica 1996, the RocksDB wiki (memtable, level
# 0 overlaps, multiplier 10, the tuning example with size amplification 1.14 and write amplification 1+2+10+10+10 = 33,
# write stalls, universal compaction, Bloom filter 10 bits per key and about 1 percent), the Apache Cassandra docs
# (tombstones, gc_grace_seconds 864000), Discord's post of 6 March 2023, the PostgreSQL 16 documentation sources
# (create_index.sgml: fillfactor 90 when extending at the right, config.sgml: checkpoint_timeout 5 min,
# full_page_writes, synchronous_commit and wal_writer_delay, wal.sgml), RFC 9562 of May 2024 (UUIDv7 starts with a 48
# bit time, version 4 has poor index locality), the PostgreSQL wiki page "Fsync Errors", Facebook engineering, "MyRocks",
# 31 August 2016 (50 percent less storage than compressed InnoDB), Stonebraker and others, "C-Store", VLDB 2005, and the
# README of the Apache Parquet format (row groups, column chunks, pages). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, pg, story, field, cfg, setup, lab, tmpl

chapter('sd-storage-engines')
K = Kit()

K.code('bitcask', r'''
# A key and value store in 40 lines: a log that only grows and a table of places in memory.
class Store:
    def __init__(self, log=b""):
        self.log = bytearray(log)              # stands for the file on the disk
        self.place = {}                        # key -> where its newest record begins
        at = 0
        while at < len(self.log):              # after a restart: read the whole log once
            key, value, after = self.read_record(at)
            self.remember(key, value, at)
            at = after

    def read_record(self, at):
        end = self.log.index(b"\n", at)
        key, value = self.log[at:end].decode().split("=", 1)
        return key, value, end + 1

    def remember(self, key, value, at):
        if value == "":                        # an empty value is our tombstone
            self.place.pop(key, None)
        else:
            self.place[key] = at

    def set(self, key, value):
        at = len(self.log)
        self.log += f"{key}={value}\n".encode()   # always at the end, never in the middle
        self.remember(key, value, at)

    def delete(self, key):
        self.set(key, "")

    def get(self, key):
        at = self.place.get(key)
        return None if at is None else self.read_record(at)[1]

    def merge(self):
        fresh = Store()
        for key in self.place:
            fresh.set(key, self.get(key))
        return fresh

s = Store()
s.set("asha", "Pune")
s.set("bilal", "Delhi")
s.set("asha", "Mumbai")
s.delete("bilal")
s.set("chen", "Goa")
print(s.log.decode())
print("places:", s.place)
print("asha:", s.get("asha"), " bilal:", s.get("bilal"))

again = Store(bytes(s.log))                    # the program was stopped and starts again
print("after a restart:", again.place == s.place)
small = s.merge()
print("merged from", len(s.log), "to", len(small.log), "bytes:", small.log.decode().split())
''')

K.code('lsm', r'''
# A small LSM tree: a memtable, sorted files, reading from new to old, and a merge.
from bisect import bisect_left

LIMIT = 4                                      # entries in the memtable
GONE = None                                    # the tombstone

class Tree:
    def __init__(self):
        self.memtable = {}
        self.files = []                        # newest first, each a sorted list of (key, value)
        self.written = 0                       # entries written to disk, for the write amplification

    def put(self, key, value):
        self.memtable[key] = value
        if len(self.memtable) == LIMIT:
            self.files.insert(0, sorted(self.memtable.items()))
            self.written += LIMIT
            self.memtable = {}

    def get(self, key):
        if key in self.memtable:
            return self.memtable[key], 0
        for looked, file in enumerate(self.files, 1):
            i = bisect_left(file, (key,))      # halving, because the file is sorted
            if i < len(file) and file[i][0] == key:
                return file[i][1], looked
        return None, len(self.files)

    def compact(self):
        newest = {}
        for file in reversed(self.files):      # oldest first, so newer values overwrite
            newest.update(file)
        alive = sorted((k, v) for k, v in newest.items() if v is not GONE)
        self.files = [alive]
        self.written += len(alive)

t = Tree()
for n, key in enumerate([5, 9, 2, 7,  5, 1, 8, 2,  9, 3, 5, 6], 1):
    t.put(key, f"v{n}")
for key in (7, 4, 6):
    t.put(key, GONE if key != 4 else "v13")
t.put(8, "v14")

for file in t.files:
    print(file)
for key in (8, 1, 7, 100):
    value, looked = t.get(key)
    print(f"get {key}: {value}, {looked} files opened")
t.compact()
print("after compaction:", t.files[0])
print("get 1:", t.get(1), " entries written for 16 puts:", t.written)
''', long=True)

K.code('walcrash', r'''
# Two transfers between accounts, and a power failure at every possible moment.
def run(crash_after, use_log):
    memory = {"a": 5, "b": 3}
    disk = dict(memory)                        # the pages in their places
    log, answered = [], []                     # log on disk, and what the customer was told

    def steps():
        for tx, change in ((1, {"a": 4, "b": 4}), (2, {"a": 1, "b": 7})):
            for page, value in change.items():
                log.append((tx, page, value)); yield
                memory[page] = value; yield
            if not use_log:                    # without a log the pages must go out before we answer
                for page in change:
                    disk[page] = memory[page]; yield
            log.append((tx, "COMMIT", None)); yield
            answered.append(tx); yield
        for page in memory:                    # with a log the pages may go out much later
            disk[page] = memory[page]; yield

    for n, _ in enumerate(steps(), 1):
        if n == crash_after:
            break                              # the power fails, memory is lost
    if use_log:
        done = {tx for tx, what, _ in log if what == "COMMIT"}
        for tx, page, value in log:            # recovery: repeat what was committed
            if tx in done:
                disk[page] = value
    want = {0: (5, 3), 1: (4, 4), 2: (1, 7)}
    now = (disk["a"], disk["b"])
    whole = now in want.values()               # no transfer is half done
    kept = now in [want[t] for t in want if t >= max(answered, default=0)]
    return whole and kept, now

for use_log in (False, True):
    results = [run(n, use_log) for n in range(1, 17)]
    bad = [(n, now) for n, (ok, now) in enumerate(results, 1) if not ok]
    print("with log:" if use_log else "no log:  ", len(bad), "of", len(results), "moments are bad", bad)
''', long=True)

K.code('trees', r'''
# How many levels does a tree of pages need, and what do the two kinds of engine write?
PAGE = 8192

def levels(rows, entry, full=0.7):
    per_page = int(PAGE * full / entry)        # entries that fit into one page
    pages, depth = rows, 0
    while pages > 1:
        pages = -(-pages // per_page)          # round up
        depth += 1
    return per_page, depth

for rows in (1_000_000, 1_000_000_000):
    for entry in (20, 100):
        fan, depth = levels(rows, entry)
        print(f"{rows:13,} rows, {entry:3d} bytes per entry: {fan:3d} per page, {depth} levels")

print()
row = 100                                      # a small row of 100 bytes is changed
btree = 2 * PAGE + 2 * row                     # worst case: the page in full in the log, and once in its place
print(f"B-tree, one lonely change in a page: {btree / row:.0f} bytes written for each byte")
print(f"B-tree, 40 changes in the same page: {(2 * PAGE + 40 * row) / (40 * row):.0f} bytes")
lsm = [1, 1, 2, 10, 10, 10]                    # log, first file, small merge, then three levels of tenfold size
print(f"LSM tree with levels up to 512 GB:   {sum(lsm)} bytes")
''')

RANDOM_KEYS = r'''
# The same 280,000 rows with keys that grow, and with random keys. We compare the size of the index and the log.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("CREATE EXTENSION pgstattuple")                       # reports how full the pages of an index are
db.execute("CREATE TABLE growing (id bigint PRIMARY KEY, note text)")
db.execute("CREATE TABLE random  (id bigint PRIMARY KEY, note text)")
FILL = {
    "growing": "INSERT INTO growing SELECT n, 'x' FROM generate_series({a}, {b}) n",
    # multiplying by a large odd number scatters the keys over the whole range and repeats none of them
    "random": "INSERT INTO random SELECT (n * 2654435761) % 4294967296, 'x' FROM generate_series({a}, {b}) n",
}
for table, sql in FILL.items():
    log = 0
    db.execute("CHECKPOINT")
    for part in range(14):                                       # fourteen portions of 20,000 rows
        before = db.execute("SELECT pg_current_wal_insert_lsn()").fetchone()[0]
        db.execute(sql.format(a=part * 20000 + 1, b=part * 20000 + 20000))
        log += db.execute("SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), %s)", (before,)).fetchone()[0]
        db.execute("CHECKPOINT")
    pages, density = db.execute("SELECT leaf_pages, avg_leaf_density FROM pgstatindex(%s)", (table + "_pkey",)).fetchone()
    print(f"{table:8s} keys: index has {pages:5,} leaf pages, {density:.0f}% full, log written {float(log) / 1e6:5.0f} MB")
'''

CRASH = r'''
# A real crash. We kill one server process of Postgres in the middle of the work and look at what is left.
# Run this only on a database that you can throw away. It needs the superuser and Linux or macOS.
import os
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE orders (id integer)")
db.execute("CREATE UNLOGGED TABLE clicks (id integer)")          # unlogged: changes are not written to the WAL
db.execute("CHECKPOINT")                                          # all pages are on disk now, both tables are empty

db.execute("INSERT INTO orders SELECT generate_series(1, 5000)")  # committed, but only the WAL knows it for certain
db.execute("INSERT INTO clicks SELECT generate_series(1, 5000)")
unfinished = psycopg.connect(DSN)
unfinished.execute("INSERT INTO orders SELECT generate_series(5001, 9000)")      # no COMMIT
print("before the crash: 5,000 orders and 5,000 clicks committed, 4,000 orders not committed")

victim = unfinished.info.backend_pid
try:
    db.execute(f"COPY (SELECT 1) TO PROGRAM 'kill -9 {victim}'")  # the hardest way to stop a process
    time.sleep(1)
    db.execute("SELECT 1")
except psycopg.Error as e:
    print("our connection broke:", type(e).__name__)

for attempt in range(100):                                        # the server restarts and reads its log
    try:
        db = psycopg.connect(DSN, autocommit=True)
        break
    except psycopg.OperationalError:
        time.sleep(0.1)
print("after recovery:  ", f"{db.execute('SELECT count(*) FROM orders').fetchone()[0]:,} orders,",
      f"{db.execute('SELECT count(*) FROM clicks').fetchone()[0]:,} clicks")
'''

SAFE = r'''
# What does a safe write cost? 200 small records: one fsync for each of them, then one fsync for groups of 20.
import os
import tempfile
import time

path = os.path.join(tempfile.mkdtemp(), "log")
record = b"transaction 4711 committed".ljust(100)


def write_log(records, group):
    with open(path, "wb", buffering=0) as f:
        start = time.perf_counter()
        for i in range(1, records + 1):
            f.write(record)
            if i % group == 0:
                os.fsync(f.fileno())                 # wait until the disk says that it has the data
        return time.perf_counter() - start


def write_only(records):
    with open(path, "wb", buffering=0) as f:
        start = time.perf_counter()
        for _ in range(records):
            f.write(record)                          # the operating system has it, the disk perhaps not
        return time.perf_counter() - start


write_log(50, 1)                                     # warm up
one, grouped, unsafe = write_log(200, 1), write_log(200, 20), write_only(200)
print(f"one fsync for each record:   {one / 200 * 1e6:8,.1f} microseconds for each record")
print(f"one fsync for 20 records:    {grouped / 200 * 1e6:8,.1f} microseconds for each record")
print(f"no fsync, not safe:          {unsafe / 200 * 1e6:8,.1f} microseconds for each record")
'''

LAYOUTS = r'''
# 200,000 orders in two files: row after row, and column after column. One report needs only two of the columns.
import os
import random
import struct
import tempfile
import zlib

random.seed(7)
N = 200_000
COUNTRIES = [b"IN", b"DE", b"US", b"BR", b"JP"]
orders = []
for i in range(N):
    orders.append((1_000_000 + i,                               # order number, 8 bytes
                   20_000 + i // 2_000,                         # day, 4 bytes, the orders arrive in order of time
                   random.choices(COUNTRIES, [60, 15, 15, 7, 3])[0],      # 2 bytes
                   random.randint(100, 5_000),                  # amount, 4 bytes
                   random.getrandbits(256).to_bytes(32, "big")))          # a comment, 32 bytes of noise

folder = tempfile.mkdtemp()
row_path = os.path.join(folder, "rows")
with open(row_path, "wb") as f:
    for o in orders:
        f.write(struct.pack("<qi2si32s", *o))
names, formats = ["number", "day", "country", "amount", "comment"], ["<q", "<i", "2s", "<i", "32s"]
for j, (name, fmt) in enumerate(zip(names, formats)):
    with open(os.path.join(folder, name), "wb") as f:
        f.write(b"".join(struct.pack(fmt, o[j]) for o in orders))

size = {name: os.path.getsize(os.path.join(folder, name)) for name in names}
print(f"row file {os.path.getsize(row_path):,} bytes, column files {sum(size.values()):,} bytes")

data = open(row_path, "rb").read()                              # question: total amount for India
from_rows = sum(amount for _, _, country, amount, _ in struct.iter_unpack("<qi2si32s", data) if country == b"IN")
country = open(os.path.join(folder, "country"), "rb").read()
amount = struct.unpack(f"<{N}i", open(os.path.join(folder, "amount"), "rb").read())
from_columns = sum(a for i, a in enumerate(amount) if country[2 * i:2 * i + 2] == b"IN")
print("same answer:", from_rows == from_columns)
print(f"bytes read: rows {len(data):,}, columns {size['country'] + size['amount']:,}")

print("compressed with zlib")
print(f"  row file   {len(zlib.compress(data)) / len(data):6.1%} of its size")
for name in names:
    raw = open(os.path.join(folder, name), "rb").read()
    print(f"  {name:9s}  {len(zlib.compress(raw)) / len(raw):6.1%} of its size")
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('log', 'The simplest engine: write at the end', f'''
<h3>The shopkeeper who never erases</h3>
<p>A shopkeeper writes everything into one thick notebook. When the price of rice changes, he does not search for the old line and rub it out. He turns to the first free line and writes: rice, 62. Tomorrow he may write: rice, 65. Writing takes him two seconds, however thick the notebook is, because the pen is always at the end. Finding the price of rice is another matter. He would have to leaf backwards until he meets the word rice for the first time. So he has a small card next to the till, and on it stands: rice, page 212.</p>
<p>The notebook is a log, a file to which we only add at the end. The card is an index. Rubbing out a line would be an update in place. The lines about rice that are no longer true are garbage, old versions that still take up paper. One thing is different on a computer. The shopkeeper throws the full notebook away at the end of the year. A database has to keep the prices that are still valid, so it copies them into a fresh notebook first.</p>
<p>The part of a database that decides how rows are laid out in files is called the storage engine. This chapter opens it. You will meet two great families, both built from very few ideas, and the notebook is the first of these ideas.</p>
<h3>Why not simply change the file where the value stands</h3>
<p>Let us try the obvious way. We keep a file with the lines asha=Pune and bilal=Delhi. Asha moves to Mumbai. Mumbai has two letters more than Pune, so the new line does not fit into the old place. Everything after it has to move by two bytes. In a file of 10 GB, a change of two letters at the beginning rewrites 10 GB.</p>
<p>We could leave some free space behind every value. Then a second trouble appears. The power may fail while we overwrite Pune, and afterwards the file says MumbPune or something worse. The old value is gone and the new one is not there. At the end of the file, nothing of this can happen. No old byte is touched. If the power fails in the middle of a new line, the new line is damaged, and all the lines before it are as good as ever.</p>
<p>There is also a gain in speed. A disk with a turning plate has to move its arm to each new place, and that takes milliseconds. Writing on at the same place needs no movement. A solid state disk has no arm, but it also prefers large pieces that arrive in order, since it can only erase in big blocks. The chapter on numbers gave you the figures. For both kinds, one long stream is the friendliest thing that you can send.</p>
<h3>Finding things again</h3>
<p>Now for the card at the till. We keep a table in memory with one entry for each key. The entry does not hold the value. It holds the place in the file where the newest record of this key begins. To read asha we look into the table, jump to that place and read one record. That is one visit to the disk, whatever the size of the file.</p>
<p>When a key is written again, the new record goes to the end and the entry in the table is moved to the new place. The old record stays in the file, and nobody points to it any more. When a key is deleted, we cannot rub it out either. We add a record that says that the key is gone. Such a record has the fitting name tombstone.</p>
<p>In the animation, the file is at the top and the table is below. Follow the key a. It is written twice, so there are two records of it, and you can see the entry in the table jump from the first one to the last. Then watch what a deletion does to the file. It becomes longer.</p>
{viz('sdbitcask')}
<p>At the end the file was merged. Seen from the table this is easy. Every record that the table points to is alive, and everything else can go. The living records were copied into a new file, the table was given the new places, and the old file was deleted. This work is called merging or compaction. It can run in the background while reading and writing go on, because the old file is never changed.</p>
<h3>Forty lines that work</h3>
<p>The next program is a complete store of this kind. The file is a piece of memory, so that the program can run in your browser, but it is used exactly like a file: we add at the end and we read from a place. It proves two claims. A restart can rebuild the table from the log alone, and a merge loses nothing that is alive.</p>
{run('bitcask')}
<p>The first block of the output is the file itself. You see both lines of Asha, and the line bilal= with nothing after it, which is our tombstone. The line places shows the table: asha begins at byte 22, not at byte 0, so the newer record is the one that counts. Bilal has no entry at all, and so get returns None without looking into the file. Then the program starts again with nothing but the log. It reads the log from the beginning, remembers each key, and arrives at exactly the same table. The merge shrinks 50 bytes to 21, and only the living lines are left.</p>
<p>Try to change the city of Asha twenty times. The log grows with each change and the merged file does not. This is the pattern to remember: the log grows with the number of writes, and the merged file grows with the number of living keys.</p>
<h3>This design is a real product</h3>
<p>What you have just read is the design of Bitcask, which the company Basho described in a short paper in April 2010 and used in its database Riak. The paper names the table in memory the keydir. A real Bitcask has some additions. When the active file has reached a certain size, it is closed and a new one is begun, so that merging works on closed files. Each record carries a checksum, a small number calculated from its bytes, so that a half written record is recognised after a crash. And during a merge it writes hint files, which contain only the keys and the places. With them a restart does not have to read all the values.</p>
{steps("The life of a record", [
    '<b>Append.</b> Write key and value at the end of the active file.',
    '<b>Remember.</b> Note file, place and length in the keydir.',
    '<b>Rotate.</b> When the file is large enough, close it and begin a new one.',
    '<b>Merge.</b> Copy the living records of closed files into a new file, then delete the closed ones.'])}
<h3>The two walls it runs into</h3>
<p>The first wall is memory. Every key needs an entry in the keydir, and the keydir must fit into memory. Let us calculate with 100 bytes for one entry, key included. Then 100 million keys take 10 GB. If the values are photographs of 200 KB each, this is a wonderful bargain, because 10 GB of memory open the door to 20 TB of data. If the values are counters of 8 bytes, you need more memory for the table than disk for the data.</p>
<p>The second wall is order. The keys in a hash table have no order, and in the file they stand in the order of writing. A question such as all orders between March and April can only be answered by looking at every key. For the shopkeeper it would be the question of which goods begin with the letter R. His card has no answer to it except reading the whole card.</p>
<p>When such a store gets into trouble, you see it in three places: the memory rises with the number of keys, the disk fills up because the merging does not keep pace, and a restart takes minutes. All three can be put on a chart long before they hurt.</p>
<h3>Deleting does not make room</h3>
<p>Many people expect that deleting a million rows makes a full disk emptier. In a store that only adds, the opposite happens at first. A million tombstones are written, and the disk becomes fuller. The room comes back when the files are merged, and merging itself needs free space for the new file while the old one still exists. A disk that is 95 percent full may therefore be impossible to rescue by deleting. That is why operators of such systems like to keep a good part of the disk free.</p>
<p>Take one idea from this lesson into all the others. Adding at the end is the fastest and the safest way to write, and every engine that you will meet uses it somewhere. The differences are in how they find things again.</p>
''', kw=['storage engine', 'log', 'append only', 'Bitcask', 'keydir', 'tombstone', 'merge', 'compaction', 'hint file', 'checksum'])

K.lesson('lsm', 'LSM trees: sorted files that are merged', f'''
<h3>Marking exams with a small table</h3>
<p>A teacher receives exam papers all day long, in no order, and must be able to find any of them. The cupboard is large, and putting each paper into its right place would mean moving the others aside each time. So she works with a small table. On the table she keeps the papers in alphabetical order, which is easy as long as there are only thirty. When the table is full she takes the whole pile, ties it together, writes a number on it and puts it into the cupboard. Then she starts with an empty table. If somebody asks for the paper of Meera, she looks at the table first, then into the newest pile, then into the one before. Each pile is sorted, so one look into the middle tells her in which half to go on. In the evening she takes several piles and combines them into a large one, which is quick, because all of them are sorted already.</p>
<p>The table is called the memtable. A pile is a sorted file, called an SSTable, short for sorted string table. Taking the pile to the cupboard is a flush. The work of the evening is compaction. A student who hands in a corrected paper appears in two piles, and the newer pile counts. The comparison fails in one point. Papers on a table survive a power cut. The memtable is in memory, and so it needs a protection that we will add in a moment.</p>
<h3>Two wishes that contradict each other</h3>
<p>From the last lesson we want to keep the speed of writing at the end. What we want in addition is order, so that ranges can be read and not every key must have an entry in memory. But order and adding at the end do not go together. If the keys arrive as 42, 7, 65, then a file in the order of writing is not sorted, and a sorted file cannot take the 7 without moving the 42.</p>
<p>The way out is to sort before writing. A few thousand entries can be kept in order in memory at almost no cost. Once they are sorted, the whole portion goes to the disk in one stream, from the smallest key to the largest. We have written at the end of a new file, and the file is sorted. Both wishes are fulfilled, and the price is that we now have many files.</p>
<h3>Why a sorted file needs only a small index</h3>
<p>Suppose a file holds 10 million sorted keys. We do not need an entry for each of them. It is enough to remember the first key of every block of, say, 4 KB. If the block that begins with 4,000 is followed by one that begins with 4,120, then key 4,077 can only be in the first of the two. We read this one block and look inside. This is called a sparse index, an index with gaps. With 100 bytes for each entry, a block holds 40 of them, so the index has 40 times fewer entries than the keydir of the last lesson.</p>
<h3>Follow ten writes</h3>
<p>The animation writes ten keys and shows where they are. Under each key stands a v with the number of the write, so v9 is newer than v2. Pay attention to three moments: when the memtable is full, when key 7 is searched, and when the files are merged at the end.</p>
{viz('sdlsm')}
<p>Key 7 existed twice, once as v2 and once as v4. The search went from new to old and stopped at the first hit, so the old value could not be seen, although it was still on the disk. Now choose the second preset and look for key 50, which was never written. The search has to open every single file before it may say no. This is the weak side of the design. A key that does not exist is the most expensive one to look for.</p>
<h3>Three helpers that make it practical</h3>
<p>The memtable would be lost in a crash. So each write is also added to a log on the disk before it is confirmed. This log is never read in normal life. After a crash it is read once to rebuild the memtable, and after each flush the matching piece of the log can be thrown away.</p>
<p>The search for keys that do not exist is helped by a Bloom filter. It is a small row of bits that is stored with each file. You can ask it whether a key is in the file, and it answers either surely not or perhaps. When it says surely not, the file does not have to be opened. With ten bits for each key it wrongly says perhaps in about 1 of 100 cases, and it never overlooks a key that is there. How such a promise is possible with so few bits is explained in full in the chapter on sketches, later in this course. For now it is enough that nine files that do not contain the key cost almost nothing. For ranges it does not help, because you can only ask it for one exact key.</p>
<p>The third helper is compaction. It takes several sorted files and walks through them at the same time, always taking the smallest key that comes next. This is the merge of merge sort. Where a key appears more than once, only the newest version is written into the new file. The result is one sorted file in place of many, and old versions and tombstones disappear.</p>
<h3>The tree in code</h3>
<p>Here are the memtable, the flush, the reading and the merge in one small program. It writes sixteen entries, among them two tombstones for the keys 7 and 6.</p>
{run('lsm')}
<p>The first four lines are the files, newest on top. Every one is sorted. Key 2 appears twice, and so do 7, 6, 8 and 9, while 5 even has three versions. Then the four searches. Key 8 is in the newest file, so one file was opened. Key 1 lies in the third file. Key 7 is interesting. The program returned None after a single file, because the newest file contains its tombstone, and the search stops there. Without the tombstone it would have gone on to the oldest file and brought back the deleted value v4. Key 100 cost all four files and found nothing.</p>
<p>After the compaction there is one file with seven entries. The last line counts what was written: 16 entries in the four flushes and 7 more in the merge, so 23 entries for 16 changes. Each byte was written more than once. Keep this in mind, because we will give it a name two lessons further on. If you set LIMIT to 8, you get two files, faster searches and a smaller merge, and in return more work would be lost without the log.</p>
<h3>Levels</h3>
<p>If all files were merged into one each time, a store of 500 GB would rewrite 500 GB again and again. So the files are arranged in levels. Fresh files arrive in level 0, where their ranges of keys overlap. When there are enough of them, they are merged into level 1. From level 1 on, the files of a level do not overlap, so for each key there is at most one file in each level to look at. Every level is about ten times larger than the one above. When a level is too large, one of its files is merged with the files of the next level that cover the same range, and nothing else is touched. RocksDB, a widely used engine of this kind that came out of Facebook, works like this by default.</p>
<p>There is a second style. Here files of similar size are collected, and when there are several of them, they are merged into one of the next size. This is called tiered compaction, or universal compaction in RocksDB. It writes less, because a byte is not merged again with ten times its amount. In exchange, more old versions lie around, and a read has more files to look into. During a large merge the space may double for a while.</p>
{table(['', 'Leveled', 'Tiered'], [
    ['Files to look into', 'Few, one for each level below level 0', 'More'],
    ['Writes for each byte', 'Many, up to about ten for each level', 'Fewer'],
    ['Space for old versions', 'Little', 'Much, and a peak during large merges'],
    ['Suits', 'Much reading, tight disks', 'Heavy writing, data that is written once']])}
<p>In words: begin with the default of your system, which is usually leveled for general use. Change to tiered when the disks are busy with compaction and the reads are still comfortable.</p>
<h3>When compaction falls behind</h3>
<p>Compaction is a debt. Each write is accepted quickly, and the sorting that was skipped has to be done later. If writes arrive faster than the merging can follow, the number of files in level 0 rises, and with each file every read becomes slower. Engines protect themselves. RocksDB slows writing down when there are too many files in level 0, and at a second limit it stops writing until the merging has caught up. For the application it looks as if a fast database suddenly hangs for seconds. Discord, whose move from Cassandra to ScyllaDB you met in the last chapter, reported in 2023 that its cluster was prone to falling behind on compactions, and that this made reads more expensive. The engineers even took nodes out of traffic one at a time, so that they could catch up.</p>
{field('living with an LSM tree', [
    ['Reads become slower from hour to hour', 'Look at the number of files in level 0 and at the waiting compactions'],
    ['Writes hang for seconds now and then', 'The engine is slowing you down on purpose. Give compaction more threads and disk, or write less'],
    ['A range query over deleted rows is very slow', 'It walks over thousands of tombstones. Delete whole time ranges or files, and not row by row'],
    ['The disk is full although little is stored', 'Old versions are waiting for a merge, and the merge needs free space']])}
<h3>Is it a tree at all</h3>
<p>The name confuses many people. LSM stands for log structured merge, from a paper by Patrick O'Neil and others in 1996, and its two parts were indeed trees. In today's systems you will look for a tree in vain. It is a memtable and a set of sorted files. Another wrong belief is more costly: that an LSM store is simply faster than others. It accepts writes faster, and it moves the work into the background. You still have to pay for it, only at another time.</p>
<p>The heart of it fits into a sentence. Collect and sort in memory, write sorted files in one stream, search from new to old, and merge in the background what has piled up.</p>
''', kw=['LSM tree', 'memtable', 'SSTable', 'flush', 'compaction', 'Bloom filter', 'sparse index', 'tombstone', 'leveled', 'tiered', 'RocksDB', 'write stall'])

K.lesson('btree', 'B-trees: pages that split', f'''
<h3>The address book with loose leaves</h3>
<p>Think of an address book made of loose leaves in a ring binder. On each leaf there is room for thirty names, and the leaves are in alphabetical order. In front is a sheet that says which leaf begins with which name. When a new name arrives, you open the right leaf and write it in. Nothing else moves. Once in a while the leaf is full. Then you take an empty one, copy the second half of the names onto it, hang it in behind, and add one line to the sheet in front. The rest of the book does not notice.</p>
<p>The leaf is a page, a block of fixed size that is read and written as a whole. Postgres uses pages of 8 KB, InnoDB, the usual engine of MySQL, 16 KB. The sheet in front is an inner page, and its lines are signposts. Copying half of the names onto a new leaf is a split. In your ring binder, the new leaf hangs directly behind the old one. On the disk it may be anywhere, at the end of the file for example, and the pages find each other by number.</p>
<h3>What was wrong with one long sorted list</h3>
<p>You already know from the chapter on database basics how an index finds a row: from the root down to a leaf in three or four steps. We left out one question there. How does such a tree stay sorted while rows arrive all the time?</p>
<p>A single sorted file could not do it. With 10 million entries of 20 bytes it is 200 MB long. A new entry in the middle moves 100 MB on average. A thousand entries per second would move 100 GB per second. The B-tree cuts the list into pages and leaves free room in each. Now an insert moves things inside one page of 8 KB, and the other pages are not concerned.</p>
<p>The idea is old and has lasted. Rudolf Bayer and Edward McCreight published it in 1972, and the indexes of nearly every relational database are still made this way. The variant in use is usually called a B+tree. In it, all entries stand in the leaves, and the inner pages contain only signposts. The leaves are also chained to their neighbours, so a range is read by finding its beginning and walking along the chain.</p>
<h3>Grow one yourself</h3>
<p>In the animation a page holds only three numbers, so that you see many splits. In a real one it would be hundreds. Watch the fourth number. It does not fit any more, the page splits, and a root appears above the two halves. Then let it play on and see how rarely the upper page changes.</p>
{viz('sdbtree')}
<p>Did you notice where the tree grows? A tree in the garden grows at the tips of its branches. This one grows at the root. When the root is full, it splits as well, and a new root is placed above it. So every leaf has the same distance from the root at all times, and no part of the tree can become much deeper than another. That is what the word balanced means.</p>
<p>The last sentence under the animation tells you how full the leaves are. A page that has just been split is only half full. Then it fills up again until the next split. Over a long time, pages under random inserts are therefore around two thirds full. The free room is not waste. It is what makes the next insert cheap.</p>
<h3>Growing keys and random keys</h3>
<p>Now choose the preset with growing numbers and compare. All new numbers go to the right edge. The pages on the left were left half full and never touched again. Real databases notice this case. Postgres fills the leaves to 90 percent when the index is extended at the right, because it expects that nobody will come back.</p>
<p>This has a consequence for something that many teams decide without thinking, the kind of the primary key. One team takes a counter, 1, 2, 3. Another takes a random UUID, a number of 128 bits that any program can invent for itself. With the counter all inserts hit the last page, which is in memory. With random keys each insert hits any page of the index. Let us measure what this means on a real server. The program stores the same 280,000 rows with growing and with random keys.</p>
{pg('random_keys', RANDOM_KEYS, {7: 'A small addition that comes with Postgres and looks into the pages of an index.', 13: 'Scattered keys without repetition. A real UUID would be twice as long and would make the difference larger.', 19: 'The position in the write ahead log. The difference between two positions is the amount written.', 17: 'We play a server that runs for a long time and makes a checkpoint now and then.', 23: 'How many leaf pages there are and how full they are.'}, why='It writes 560,000 rows and looks into the index pages.')}
<p>With growing keys the index needs 765 leaf pages, and they are 90 percent full, exactly the number from the documentation. With random keys it needs 1,097 pages that are 63 percent full, so the same entries take 43 percent more room. The last number is the one that surprises most people. The log is twice as large, 79 MB against 39 MB. After each checkpoint, the first change of a page puts the whole page into the log, and random keys touch nearly every page again. Why the log does that is the subject of the next lesson.</p>
<p>In this small test everything fits into memory. When the index is larger than memory, it becomes much worse, because each random insert may have to fetch its page from the disk first. If you want ids that every program can create by itself and that still grow, use UUID version 7. It is described in RFC 9562 from May 2024 and begins with 48 bits of time in milliseconds, so new keys land close together at the right edge. The same document says plainly that version 4, the random one, has poor locality in an index.</p>
<h3>Counting the levels</h3>
<p>The number of entries in a page is called the fan out, since the paths spread like a fan. How far does it carry us? Take a page of 8,192 bytes that is 70 percent full, and entries of 20 bytes. That gives 286 entries. One level reaches 286 rows, two levels 81,796, three levels 23 million and four levels 6.7 billion.</p>
<p>So a table with a billion rows needs four pages from the root to the leaf. The upper levels are small and used all the time, so they stay in memory. In practice, one or two of the four pages come from the disk. Now make the entries larger, for example by an index on long web addresses with 100 bytes each. The fan out falls to 57, and the same billion rows need six levels. Short keys make flat trees. That is the reason behind the advice to keep primary keys small, all the more since many indexes store the primary key in each of their entries, as InnoDB does.</p>
<h3>When a split goes wrong</h3>
<p>A split changes three pages: the old one, the new one and the page above. If the power fails after the first of them has been written, half of the names are gone from the old leaf, and no signpost shows where they are. The tree is broken. An engine that changes pages in place needs a way to make several changes count as one. It is the same worry as with the bank transfer, one floor lower. The cure is the log from the first lesson, and we turn to it next.</p>
{field('B-trees in daily work', [
    ['The index is much larger than its data', 'Many half empty pages after random inserts or deletions. REINDEX CONCURRENTLY builds it afresh while the table is in use'],
    ['Inserts become slow when the table outgrows the memory', 'Check whether the keys are random. Take keys that grow with time'],
    ['Inserts wait for each other at one page', 'All growing keys hit the last page. This appears only at very high rates'],
    ['One index more was added for every report', 'Each insert has to visit every index. Remove those that are never used']])}
<p>The third line shows that growing keys have a price of their own. On one machine it is rarely felt. In a system that spreads its data over many machines by ranges of the key, all new rows would go to the same machine. The chapter on partitioning comes back to this, and there the advice is turned around.</p>
<h3>B does not mean binary</h3>
<p>Many people read the B as binary and picture a tree in which each node has two children. With two children, a billion rows would need thirty levels, and thirty visits to the disk. The whole point of the B-tree is that it has hundreds of children, because a disk always delivers a whole page anyway.</p>
<p>What stays with you: a B-tree changes pages in their place, splits a full page into two and grows at the root. Short keys that grow with time keep it flat, full and quick.</p>
''', kw=['B-tree', 'B+tree', 'page', 'split', 'fan out', 'root', 'leaf', 'fillfactor', 'UUID', 'UUIDv7', 'random keys', 'primary key', 'InnoDB'])

K.lesson('wal', 'The write ahead log and the crash', f'''
<h3>The pharmacist's notepad</h3>
<p>A pharmacist has a wall of a hundred small drawers. In front of her lies a notepad. When she moves pills from one drawer to another, she first writes on the pad: drawer 12, 30 pieces left. Drawer 40, 50 pieces now. Then she puts a tick below. Only then does she open the drawers, perhaps an hour later, together with other work. One day she faints between two drawers. Her colleague takes the notepad and reads it from the top. Whatever has a tick, he carries out again, and it does no harm if it was done already, because the pad says how many pieces should be in the drawer and not how many to take out. The last lines have no tick. He ignores them.</p>
<p>The notepad is the write ahead log, WAL for short. The drawers are the pages on the disk. The tick is the COMMIT. Reading the pad after the accident is recovery. The colleague has one luxury that a database lacks. He could look into the drawers and count. A database that starts after a crash cannot see from a page alone whether it is right.</p>
<h3>Two bad choices without a log</h3>
<p>A transaction has changed five pages in memory. When may the database say yes? The first choice is to say yes at once and to write the pages later. Then a crash destroys confirmed work. The second choice is to write all five pages first. That is honest and slow. The five pages lie in five places, 40 KB have to be written for perhaps 200 changed bytes, and it does not even help completely. If the power fails after the third page, the disk holds half a transaction.</p>
<p>The log takes the best of both. The five changes are written as five short lines at the end of one file, and then the line COMMIT. That is one small stream, forced to the disk once. If the power fails before COMMIT has arrived, the transaction never happened. If it fails after that, everything can be repeated from the lines. So a single line decides, and a single line either is there or is not. Now the database may say yes, and the pages can be written whenever it suits.</p>
<h3>Crash it yourself</h3>
<p>Two transfers between the accounts a and b run in the animation, and the two accounts together always hold 8. Choose the event after which the power fails. Play event 4 first with the log, then without it. At this moment page a has been written and page b has not.</p>
{viz('sdwal')}
<p>With the log, recovery repeated both lines of the first transfer. One of the two pages was right already, and it was simply written once more. An operation that may be repeated without harm is called idempotent, a word that you will meet again in the chapters on retries and queues. Without the log, the disk held a = 4 and b = 3. One unit of money was gone, and nothing on the disk could tell anybody that it was missing.</p>
<p>Now set the crash to event 6. The second transfer has written both of its lines, but there is no COMMIT. In the picture these lines were not even forced to the disk and disappear with the crash. Sometimes they do reach the disk, because another transaction forced the log. Then recovery sees them, finds no COMMIT, and leaves them out.</p>
<h3>Every possible moment</h3>
<p>Trying two or three moments is not a proof. A small program can try all of them. It runs the two transfers, stops after step 1, after step 2 and so on, forgets the memory, recovers, and checks two things: no transfer is half done, and whatever was confirmed is there.</p>
{run('walcrash')}
<p>Without the log, 2 of the 16 moments are bad. After step 5 the disk says 4 and 3, after step 13 it says 1 and 4. Both are the gap between two page writes. Two of sixteen sounds small, but in a system with thousands of transactions per second there is always one inside the gap. With the log, no moment is bad. If you change the recovery so that it repeats every line and not only those with a COMMIT, bad moments appear again, since then half a transfer is carried out.</p>
<h3>A real server, killed on purpose</h3>
<p>Now the same with Postgres. The program writes 5,000 orders and commits, and then begins 4,000 more without committing. A second table is marked UNLOGGED, which tells Postgres not to write its changes into the WAL. Then the program kills a process of the server with the signal 9, the one that cannot be refused. Postgres treats this as a crash, throws its memory away, starts again and reads the log.</p>
{pg('crash', CRASH, {11: 'Faster to write, and without any protection.', 14: 'Runs in its own transaction and is committed at once.', 17: 'This transaction stays open when the crash comes.', 22: 'A superuser may start a program on the server. Here it kills one of the processes.', 28: 'We knock until the server has finished its recovery.'}, why='It kills a server process, so it belongs on a throwaway database.')}
<p>After the recovery there are 5,000 orders. All that was committed is there, and nothing of the 4,000 others. The table clicks was just as committed, and it is empty. Postgres empties unlogged tables after a crash, because without the log it cannot know whether their pages are whole. You see here in two numbers what the log is worth.</p>
<h3>Checkpoints and whole pages</h3>
<p>If the log grew for ever, recovery would take for ever. So from time to time the database writes all changed pages to their places and notes the position in the log. This is a checkpoint. Recovery starts from the last one, and older parts of the log can be reused. In Postgres a checkpoint comes at the latest every five minutes with the default settings.</p>
<p>One danger is left. A page has 8 KB, and many disks guarantee only smaller pieces. A power failure can leave the first half of a page new and the second half old. A short line in the log cannot repair such a torn page. So Postgres writes the complete page into the log when it is changed for the first time after a checkpoint. The setting is called full_page_writes, and it is the reason why the random keys of the last lesson doubled the log. MySQL solves the same problem by writing each page twice, first into a special area and then to its place.</p>
<h3>What does yes cost</h3>
<p>Writing to a file does not mean that the data is on the disk. The operating system keeps it in memory for a while. The command that waits until the disk has confirmed is called fsync. The next program measures it.</p>
{real('safe_writes', SAFE, {11: 'Python does not hold anything back, each write goes to the operating system.', 16: 'Wait for the disk.', 29: 'One wait for twenty records.'}, why='It waits for a real disk, which a browser cannot do.')}
<p>On this machine, a safe record costs about 100 microseconds alone, less than a tenth of that when twenty of them share one fsync, and about one microsecond or less without any safety. The disk here is a fast one in a data centre, and your numbers will be different. A turning disk needs several milliseconds. What stays the same is the shape: the waiting is expensive and the bytes are nearly free.</p>
<p>So databases let transactions share the wait. While one fsync is running, the lines of other transactions gather, and the next fsync takes all of them along. This is group commit, and it explains why a database with a hundred busy connections can confirm many more transactions per second than one with a single connection.</p>
{cfg('postgresql.conf: how safe is a yes', """fsync = on                      # never switch this off for data you need
full_page_writes = on           # protects against torn pages
synchronous_commit = on         # off: answer before the disk has the log
checkpoint_timeout = 5min       # longer: less log, slower recovery""", {
    1: 'With off, a crash can damage the whole database beyond repair.',
    3: 'With off, a crash can lose the last moments of confirmed work, up to three times wal_writer_delay, which is 200 ms by default. The database itself stays whole.',
    4: 'The time between two checkpoints is a trade between writing and restarting.'}, 'ini')}
<h3>Even fsync has lied</h3>
<p>For a long time everybody believed that after a failed fsync you simply try again. In 2018 the makers of Postgres learned that this was wrong on Linux. When the disk reported an error, the kernel could mark the affected pages as clean all the same. The second fsync then reported success, although the data had never been written. Postgres changed its behaviour, and now it stops with a panic when fsync fails and recovers from the log. Such reports remind us that durability is a chain, and that each link has to be tested. It is also the reason why a single machine is never enough for data that matters, however good its log is.</p>
<h3>The log is not a backup</h3>
<p>Since the log can restore a database after a crash, people sometimes take it for a backup. It is on the same disk or at least in the same machine, and it is overwritten after a while. If somebody runs DELETE FROM orders and commits, the log will faithfully repeat the deletion. A backup is a copy of an earlier state in another place. The two do work together. If you keep an old copy and all of the log since then, you can bring the database to any second in between, which is called point in time recovery.</p>
<p>Write the intention first, force it to the disk once, and change the pages later. This order is all there is to it, and it turns a crash from a catastrophe into a short pause.</p>
''', kw=['write ahead log', 'WAL', 'recovery', 'checkpoint', 'fsync', 'group commit', 'full page writes', 'torn page', 'durability', 'idempotent', 'synchronous_commit', 'point in time recovery'])

K.lesson('amplification', 'What each engine really costs', f'''
<h3>The parcel service and the bill</h3>
<p>You send a letter of 20 grams. The parcel service puts it into an envelope of 100 grams, drives it to a hall, sorts it there, drives it to a second hall, sorts it again and brings it to the door. For your 20 grams, a few kilos were lifted in total. The number lifted divided by the number sent tells you how much work hides behind one letter. A service that collects all letters of a street and drives them together has a better number, and your letter arrives later.</p>
<p>A storage engine has three such numbers, and they are called amplification. Write amplification is the number of bytes written to the disk for each byte that you stored. Read amplification is the number of places or pages that are read for one question. Space amplification is the size on the disk divided by the size of the living data. The picture ends where the letters end. A parcel is delivered once, while stored data goes on causing work for as long as it exists.</p>
<h3>Why one number is not enough</h3>
<p>Suppose a salesperson tells you that his engine writes 200,000 rows per second. The number may be true and useless. How long did the test run. An LSM tree takes in rows at full speed at first and pays later, when the compaction begins. How many old versions were there. How large was the data compared with the memory. To compare two engines you have to look at all three amplifications, and over a long time.</p>
<p>A rule of thumb from research and practice says that you can make two of the three small, and the third one has to pay. Our notebook from the first lesson shows it. If you never merge, the write amplification is 1, the best that is possible. In exchange the file grows for ever. If you merge after every write, the space is perfect, and you rewrite everything all the time.</p>
<h3>By hand: a B-tree</h3>
<p>One row of 100 bytes is changed, and it is alone in its page. The page of 8,192 bytes goes into the log in full, because it is the first change after a checkpoint. The line itself goes into the log as well. Later the page is written to its place. That makes 2 × 8,192 plus about 200 bytes, together 16,584 bytes for 100 bytes of news. The write amplification is about 166.</p>
<p>This is the worst case. If forty rows of the same page change before the next checkpoint, the two page writes are shared by forty changes, and the number falls to about 5. So the write amplification of a B-tree depends mostly on how many changes meet in the same page. Random changes in a huge table seldom meet. Changes at the right edge, or in a small table, nearly always do.</p>
<h3>By hand: an LSM tree</h3>
<p>The makers of RocksDB calculate an example in their tuning guide. The store holds 500 GB, level 1 has 512 MB, and each following level is ten times larger. Every byte is written into a file of level 0 once. When it moves to level 1, it is merged with about the same amount that is already there, so 2 bytes are written for each new one. When it moves to level 2, about ten bytes of that level have to be rewritten along with it. The same happens for level 3 and for level 4. Together this is 1 + 2 + 10 + 10 + 10 = 33. If we add the line in the log, it is 34.</p>
<p>The space looks good here. The last level holds nearly everything, and the levels above it are small. In the same example the whole store takes only 1.14 times the size of its data. A B-tree with pages that are 63 percent full, like our index with random keys, takes 1 ÷ 0.63 = 1.6 times the size.</p>
<p>The program calculates the levels from the last lesson and these numbers.</p>
{run('trees')}
<p>The upper part shows the four trees. A million short entries need 3 levels, a billion need 4, and with entries of 100 bytes it is 6. The lower part shows 166, 5 and 34. Now you can see why people argue about the subject. For lonely changes, the LSM tree writes five times less than the B-tree. For changes that meet in the same page, the B-tree writes seven times less than the LSM tree. Both camps can show you an honest measurement. Set the number of changes to 5 in the program, and the two are about equal.</p>
<h3>And reading</h3>
<p>For one key, a B-tree reads one page on each level, four for a billion rows, and the upper ones are in memory. An LSM tree has to consider every file of level 0 and one file for each further level. Bloom filters remove most of them, so that in the end one file is opened, or two. The difference is small for keys that exist and also for keys that do not.</p>
<p>For ranges the filters do not help. If you read all orders of March, the B-tree walks along its leaves. The LSM tree opens every file whose range touches March and merges them while reading. It must also skip all tombstones on the way. This is why long ranges over data that changes a lot are the weak side of LSM trees.</p>
{versus('B-tree or LSM tree', ['', 'B-tree', 'LSM tree'], [
    ['A write', 'Changes a page in its place, later', 'Goes into memory and the log, sorted files later'],
    ['Many random writes', 'Expensive when the index is larger than memory', 'Cheap at first, compaction pays later'],
    ['Reading one key', 'A fixed number of pages, very even times', 'Several files, helped by Bloom filters'],
    ['Reading ranges', 'Strong', 'Weaker, all files take part'],
    ['Space', 'Half empty pages', 'Old versions, but full and well compressed files'],
    ['What disturbs it', 'Page splits, checkpoints', 'Compaction that falls behind'],
    ['Found in', 'Postgres, MySQL with InnoDB, SQL Server, SQLite', 'RocksDB, Cassandra, ScyllaDB, HBase']],
    'Take the B-tree as the normal case. Take the LSM tree when you have measured that writing is the bottleneck, or when the data must take as little disk as possible.')}
<h3>A case where space decided</h3>
{story('Facebook changes the engine under MySQL', 'published 31 August 2016', '<p>Facebook stored its social data in MySQL with the engine InnoDB, a B-tree. The servers had flash disks, and it was the space that ran out first, not the computing power. The engineers found the waste in the pages. Leaf pages are partly empty. A compressed page has a fixed size as well: a page of 16 KB that shrinks to 5 KB still occupies 8 KB. And every changed page is written twice, to survive torn pages. They built MyRocks, which puts RocksDB, an LSM tree, below MySQL. After the first region had been moved, it used 50 percent less storage for the same data than compressed InnoDB. Look at the reason once more. It was neither the speed of writing nor a fashion. They had measured which resource was the scarce one, and they chose the engine that saves it. The programs above it went on speaking SQL as before.</p>', 'https://engineering.fb.com/2016/08/31/core-infra/myrocks-a-space-and-write-optimized-mysql-database/')}
<h3>What this means for your design</h3>
<p>In most projects you do not choose the engine. You choose a database, and the engine comes with it. What you do choose is the load that you put on it, and for this the three numbers are a good guide. Every additional index is one more tree that each insert must change. Keys that grow keep changes together. Changes in batches meet in the same pages. Rows that are deleted by dropping a whole partition cause neither tombstones nor half empty pages.</p>
<p>There is also a bill that comes years later. A flash disk can be overwritten only a limited number of times. A data sheet states it as the number of bytes that may be written over its life. If your program writes 1 TB per day and the write amplification is 30, the disk sees 30 TB per day. The number decides whether the disk lasts for ten years or for one.</p>
{field('reading the three numbers in a running system', [
    ['Write amplification', 'Bytes written by the disk, from the operating system, divided by bytes of new data from the application'],
    ['Read amplification', 'Pages for each query, from EXPLAIN with BUFFERS, or files opened for each read from the statistics of an LSM store'],
    ['Space amplification', 'Size of the files divided by the size of the living rows'],
    ['The trend', 'All three over weeks. A number that rises slowly is a debt that nobody is paying']])}
<h3>Fast for writing is not free writing</h3>
<p>The most common mistake about this subject is a sentence that sounds like knowledge: LSM is for writes, B-trees are for reads. You have calculated that a B-tree can write less when the changes are close together, and that an LSM tree with Bloom filters reads single keys very well. Use the sentence as a first guess, and then calculate with your own row size, your own pattern of keys and your own amount of memory.</p>
<p>Everything here comes down to asking for the whole bill. Writing, reading and space each have a factor, no engine makes all three small, and the right one saves what is scarce for you.</p>
''', kw=['write amplification', 'read amplification', 'space amplification', 'B-tree or LSM', 'MyRocks', 'RocksDB', 'InnoDB', 'flash wear', 'checkpoint'])

K.lesson('columns', 'Rows or columns', f'''
<h3>The class photo and the height chart</h3>
<p>A school keeps a sheet for each pupil with name, birthday, address, height and marks. When the parents of Leela come for a talk, the teacher takes one sheet. Then the school wants to order new chairs and needs the average height. Somebody has to take out all 600 sheets and read one number from each. If the school doctor had kept a second list with nothing but heights, one below the other, it would be a single page.</p>
<p>The sheets are a row layout: everything about one thing is together. The list of heights is a column layout: all values of one kind are together. The talk with the parents is a transaction, and the chairs are a report. The doctor's list has a weakness that carries over fully. When a new pupil arrives, one sheet is enough in the first way. In the second, a line must be added to the list of names, the list of birthdays, the list of addresses and all the others.</p>
<h3>A report on a wide table</h3>
<p>A table of orders has 100 columns, and each row takes 1 KB. There are 200 million rows, so 200 GB. The manager asks for the total amount of each month. That needs two columns, together 12 bytes for each row, or 2.4 GB. But the rows are stored one after another, and a disk reads whole pages. To reach the next amount, the database has to read everything that lies in between. It reads 200 GB to use 2.4 GB. At 2 GB per second this takes 100 seconds, and with only the two columns it would be a little more than one second.</p>
<p>An index does not help much here, because the report does not look for a few rows. It wants all of them. This is the kind of question for which another layout is worth it.</p>
<h3>The same six orders, twice</h3>
<p>In the animation six orders are stored in four blocks, first by rows and then by columns. The colours show the column a value belongs to. Ask for the total in both layouts, and then ask for one whole order in both.</p>
{viz('sdrowcol')}
<p>For the total, the row layout read four blocks and used 6 of 24 values. The column layout read one block and used all six. For the single order it was the other way round. The rows had it in two blocks here, because the second order begins in the middle of a block. In the column layout, all four blocks had to be read, and for a change they would all have to be written again. No layout wins both. The question decides.</p>
<h3>Why the columns get so small</h3>
<p>Reading less is half of the gain. The other half comes from compression. In a column, values of the same kind lie next to each other, and they often resemble each other. If the orders arrive in the order of time, the column of days contains the same day thousands of times in a row. You do not have to store it thousands of times. It is enough to store the day and how often it is repeated. This is called run length encoding. A column with five countries can be stored as small numbers and a list with the five names, which is called dictionary encoding. In a row layout the day stands between an order number and a comment, and the repetition is hidden.</p>
<p>The next program writes 200,000 orders into real files in both layouts. It adds up the amounts for India from each and then lets a usual compression program run over every file.</p>
{real('two_layouts', LAYOUTS, {17: 'A comment of noise. It stands for text that cannot be compressed.', 23: 'One order as 50 bytes, all five values side by side.', 25: 'One file for each column.', 33: 'The whole file must be read to get two of the five values.', 36: 'Two small files are enough. The position in the file connects them: entry 17 of both belongs to order 17.', 41: 'The same general compression for both, to be fair.'}, why='It writes ten megabytes of files.')}
<p>Both layouts take exactly 10,000,000 bytes at first, and both give the same answer. The rows needed all of the 10 million bytes for it, the columns 1.2 million. Then the compression. The row file shrinks only to 77 percent. In the columns, the day shrinks to 0.1 percent, because only 100 different days are in it, in long runs. The countries shrink to 16.2 percent and the order numbers to 18.9. The amounts are random and shrink to half, and the noise does not shrink at all. If you take the comment away, you see the difference even better.</p>
<p>This teaches a practical rule. How a column store sorts its data matters a great deal. Sorted by day, the days nearly vanish. Sorted by a random number, the runs would be destroyed.</p>
<h3>What fast column stores do besides</h3>
<p>They skip. For each block of a column the smallest and the largest value are noted. If a block of days goes from 3 March to 5 March and you ask for June, the block is not even read. They also calculate on whole pieces of a column at a time, thousands of values in one go. A processor is much faster at adding up a dense row of numbers than at finding one number in each of a thousand rows.</p>
<p>In practice nobody stores a column of a billion values in one piece. The rows are divided into groups, of perhaps 100,000 or a million rows. Inside a group the data lies column by column. The open file format Parquet, which most data platforms can read, is made exactly like this. A file has row groups, a row group has one chunk for each column, and a chunk is divided into pages. So the columns of one group stay near each other, and a whole group can be skipped.</p>
<h3>Where new rows go</h3>
<p>One inserted order would touch a hundred columns, each of them compressed. That is far too expensive for a single row. So column stores do what you already know from the LSM tree. They collect rows, sort them, write them as one new part, and merge the parts later. The makers of ClickHouse, a widely used column store, advise inserting at least 1,000 rows at a time, and better 10,000 to 100,000. Whoever sends each row by itself gets thousands of tiny parts and a server that does nothing but merge.</p>
<p>Changing single rows is just as unloved. A column store is the right place for facts that have happened and stay as they are: orders that were paid, clicks, measurements. The current state of an order, which changes five times in an hour, belongs into a row store.</p>
{table(['', 'Row store', 'Column store'], [
    ['Work', 'Many small transactions', 'Few large reports'],
    ['One question touches', 'A few rows, all columns', 'Many rows, a few columns'],
    ['Writing', 'Single rows, changes are normal', 'Large batches, changes are rare'],
    ['Compression', 'Moderate', 'Strong, above all when sorted'],
    ['Usual name', 'OLTP, online transaction processing', 'OLAP, online analytical processing'],
    ['Examples', 'Postgres, MySQL', 'ClickHouse, BigQuery, Snowflake, Redshift, files in Parquet']])}
<p>To choose, ask what one question touches. If it is one customer with everything about him, take rows. If it is one number about all customers, take columns. If both questions are important, you usually keep both: the row store as the source of truth and a column store that is fed from it, a few minutes behind. The chapters on moving data and on analytics show how the feeding works.</p>
<h3>When you do not need it yet</h3>
<p>With ten million rows, Postgres adds up a column in a second or two, and a rollup table, as in the last chapter, answers in milliseconds. A second system means a second operation, a delay, and numbers that differ between two reports. You notice that the time has come when the reports slow down the shop itself, although they run on a copy of the database and the usual questions have indexes and rollups. In 2005, Michael Stonebraker and his colleagues described C-Store, a research system that set the pattern for many of today's column stores. They called the usual row stores write optimised and theirs read optimised, and that is still a good way to remember it.</p>
<h3>Two things that share the word column</h3>
<p>The wide column store from the last chapter, such as Cassandra, is not a column store in this sense. There, the rows of a partition lie together, and it is made for many small reads and writes. Adding up one field over the whole table is just what it cannot do well. The similar names have led more than one team to the wrong product.</p>
{ladder(
    '<p>You can always write at the end of a notebook very quickly. Then you need a clever way to find things again, and from time to time you copy what is still true into a clean notebook.</p>',
    '<p>LSM trees sort in memory, write sorted files and merge them later. B-trees keep sorted pages and split a full one. Both write a log first, so that a crash loses nothing that was confirmed. Column stores keep the values of one kind together for reports.</p>',
    '<p>Compare engines by write, read and space amplification. Watch splits and checkpoints in a B-tree, and level 0 files and waiting compactions in an LSM tree. Use keys that grow, share fsyncs, and load column stores in large batches.</p>',
    '<p>Leveled compaction costs about the size ratio for each level in writes, tiered costs about one for each level and pays in reads and space. Tuning the memory between filters, memtable and cache moves a system along this curve, and no point on it is best for all loads.</p>')}
{grow('Explain with a notebook why a store can write quickly and still get slow later.', 'Measure the leaf density of your largest indexes and find one that suffers from random keys.', 'Take a system with a high write load, estimate all three amplifications, and argue for or against changing its engine.')}
{setup('Postgres for this chapter', [
    ('Windows', 'Install Ubuntu in WSL with <code>wsl --install</code>, then follow the Linux line inside it.'),
    ('macOS', '<code>brew install postgresql@16</code>, then <code>brew services start postgresql@16</code>.'),
    ('Linux', '<code>sudo apt install postgresql postgresql-contrib</code> on Debian or Ubuntu. The second package has pgstattuple.'),
    ('Python client', '<code>python3 -m venv sd</code>, activate it, then <code>pip install "psycopg[binary]"</code>. The programs read <code>SD_PG_DSN</code>.'),
    ('The crash program', 'Use a database that you can throw away. It needs a superuser and stops all connections for a moment.')])}
{lab('Build a store that survives you', 'Extend the small Bitcask of the first lesson so that it writes into a real file, with a checksum from zlib.crc32 in front of every record and an fsync after each write. Start it in one terminal with a loop that writes the numbers 1, 2, 3 and prints each number after it has been confirmed. Kill it with kill -9 at a random moment, twenty times. After every start, check that the last printed number is there and that a half written record at the end is recognised and cut off. Then remove the fsync and explain why this test still passes, and which kind of accident would show the difference.')}
''', kw=['column store', 'row store', 'OLAP', 'OLTP', 'compression', 'run length encoding', 'dictionary encoding', 'Parquet', 'row group', 'ClickHouse', 'C-Store', 'vectorised'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Log</b>: add at the end, remember the place, merge from time to time. Fast and safe, and the keys must fit into memory.',
    '<b>LSM tree</b>: sort in memory, write sorted files, read from new to old, merge in the background. Compaction is a debt that must be paid.',
    '<b>B-tree</b>: pages that are changed in place. A full page splits and the tree grows at the root. Random keys leave pages half empty.',
    '<b>Write ahead log</b>: first the intention, then the pages. COMMIT is one line, and recovery repeats what has it.',
    '<b>Amplification</b>: bytes written, places read and space used for each byte of data. No engine makes all three small.',
    '<b>Columns</b>: values of one kind together, for reports over many rows. Load them in large batches.'],
    'Next: Encoding and schema evolution, how data becomes bytes, and how old and new programs can still understand each other.')}
{files('Two tasks: merge sorted files with tombstones, and recover a database from its log.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why is adding at the end of a file safer than overwriting in the middle?', ['The file stays smaller', 'A crash can only damage the new record, all old ones are untouched', 'The end of a file is stored twice', 'No fsync is needed'], 1, 'What happens to the old value while you write.', 'The old bytes are never touched, so at worst the last record is broken and is cut off. The file in fact grows faster this way, and an fsync is still needed before you may say that the data is safe.')
K.quiz('e', 'What is a tombstone?', ['A broken file', 'A record that says that a key was deleted', 'The oldest file', 'A page without entries'], 1, 'In a file that only grows you cannot rub anything out.', 'The deletion is itself a new record, and it hides the older values during a search. An empty page is something else and belongs to the B-tree.')
K.quiz('e', 'What happens when a page of a B-tree is full and one more entry belongs into it?', ['The entry is refused', 'The page is split in two and the page above gets a new signpost', 'All pages behind it are moved', 'The page is made larger'], 1, 'The ring binder with loose leaves.', 'Half of the entries go into a new page, and only the page above has to know. Moving everything behind it is what a single sorted file would need, and it is the reason why the B-tree was invented. Pages have a fixed size.')
K.quiz('m', 'An LSM tree looks for a key that does not exist. What saves most of the work?', ['The write ahead log', 'A Bloom filter for each file', 'A larger memtable', 'The tombstones'], 1, 'Who can say surely not without opening the file.', 'Without filters every file would have to be asked. The filter answers from memory, and is wrong in about one of a hundred cases with ten bits for each key. The log is never read in normal work.')
K.quiz('m', 'After a crash, the log contains three changes of a transaction and no COMMIT. What does recovery do?', ['It repeats them', 'It leaves them out', 'It asks the user', 'It repeats the first one'], 1, 'The tick on the notepad.', 'Nobody was told that this transaction had succeeded, so it counts as never begun. Repeating it would carry out something that may be half finished.')
K.quiz('m', 'Why does Postgres write a whole page into the log at the first change after a checkpoint?', ['To make the log easier to read', 'Because a power failure can leave a page half new and half old', 'Because small writes are not possible', 'To save space'], 1, 'A torn page.', 'A short line can only repair a page that is whole. With the full copy in the log, recovery starts from a good page. It costs space, a lot of it with random keys, as the measurement showed.')
K.quiz('m', 'A table gets random UUIDs of version 4 as its primary key and outgrows the memory. What do you expect?', ['Nothing changes', 'Inserts become slow, since each one needs a different page of the index', 'Reads of a single row become impossible', 'The table shrinks'], 1, 'Which page does the next key belong to.', 'Random keys touch the whole index, so pages must be fetched from the disk for inserts. Reading one row still takes a few pages. A time based key such as UUID version 7 keeps the inserts together.')
K.quiz('m', 'A report adds up one of 80 columns over all rows. Which layout reads least?', ['Rows, with an index on the primary key', 'Columns', 'Both the same', 'Rows, sorted by date'], 1, 'What lies next to the needed value on the disk.', 'In a column layout the needed values are neighbours. With rows, the other 79 columns come along with each page. An index on the key does not help, because the report wants all rows.')
K.quiz('h', 'Writes to an LSM store stop for some seconds every few minutes, although the disk has free space. What is the most likely reason?', ['The Bloom filters are too small', 'Too many files in level 0, so the engine stops writing until compaction has caught up', 'The memtable is lost', 'A page split'], 1, 'The debt has to be paid.', 'The engine protects the reads by holding the writes back. Give compaction more room or write less. Page splits belong to B-trees, and they take far less than a second.')
K.quiz('h', 'A disk is 95 percent full, and the team deletes a third of the rows in an LSM store. What happens first?', ['A third of the disk is free at once', 'The disk becomes slightly fuller', 'The store refuses deletions', 'The files are cut'], 1, 'What does a deletion write.', 'Every deletion is a tombstone, a new record. The space returns only after a merge, and the merge itself needs free space. This is why such a store must not be allowed to become so full.')
K.quiz('h', 'Forty changes in the same page reach the disk together. How does this change the comparison between a B-tree and an LSM tree?', ['Not at all', 'The B-tree writes much less for each change and can beat the LSM tree', 'The LSM tree becomes useless', 'Both need no log any more'], 1, 'The two page writes are shared.', 'The amplification falls from about 166 to about 5, against 34 in our example of an LSM tree. The common sentence that LSM trees are always better at writing leaves this out.')
K.quiz('x', 'A team sets synchronous_commit to off to become faster. What can happen after a power failure?', ['The database is damaged and does not start', 'The last moments of confirmed transactions may be missing, but the database is whole', 'Nothing, the setting is only for tests', 'Half of a transaction may be visible'], 1, 'The order of the log is kept, only the waiting is dropped.', 'The answer was given before the log was on the disk, so the newest confirmed work can be lost, up to about 600 milliseconds with the default settings. Because the log is still written before the pages, nothing is half done. Damage is the danger of fsync = off.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A store like Bitcask needs 80 bytes in memory for each key. How many gigabytes do 50 million keys take? Use 1 GB = 1,000,000,000 bytes.', '4', 'Keys times bytes.', ['50,000,000 × 80 = 4,000,000,000 bytes.', '÷ 1,000,000,000.', eq('4 GB')], check=4)
K.calc('e', 'An application writes 2 MB per second. The disk writes 30 MB per second for it. What is the write amplification?', '15', 'Bytes on the disk divided by bytes of the application.', ['Disk: 30 MB per second.', 'Application: 2 MB per second.', eq('30 ÷ 2 = 15')], check=15)
K.calc('m', 'A leaf page of a B-tree holds up to 200 entries and is 60 percent full on average. How many leaf pages do 6 million entries need?', '50000', 'Entries in one page first.', ['200 × 0.6 = 120 entries in a page.', '6,000,000 ÷ 120.', eq('50,000 pages')], check=50000)
K.calc('m', 'A table has 500 million rows of 400 bytes. A report needs 8 bytes of each. How many times less does a column layout read, before compression?', '50', 'Bytes for each row in both layouts.', ['Rows: 400 bytes for each row.', 'Columns: 8 bytes for each row.', eq('400 ÷ 8 = 50 times less')], check=50)
K.calc('m', 'One fsync takes 5 ms, and a server does one after the other. How many transactions per second can it confirm if each fsync carries 40 of them?', '8000', 'How many fsyncs fit into a second.', ['1,000 ÷ 5 = 200 fsyncs per second.', '200 × 40.', eq('8,000 transactions per second')], check=8000)
K.calc('h', 'An LSM tree writes 1 for the log, 1 for level 0, 2 for level 1 and 10 for each further level. It has levels 0 to 5. What is the write amplification?', '44', 'Count the levels that cost ten.', ['Log, level 0 and level 1: 1 + 1 + 2 = 4.', 'Levels 2, 3, 4 and 5: 4 × 10 = 40.', eq('4 + 40 = 44')], check=44)
K.calc('h', 'A flash disk may be written with 3,650 TB over its life. The application writes 200 GB per day, and the write amplification is 20. After how many days is the limit reached? Round to whole days.', '913', 'What does the disk see in one day.', ['200 GB × 20 = 4,000 GB = 4 TB per day.', '3,650 ÷ 4 = 912.5.', eq('about 913 days, two and a half years')], check=913)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('mergefiles', 'm', 'Merge sorted files',
         '<p>Write <code>merge_files(files, last)</code>. files is a list of sorted lists of <code>(key, value)</code>, newest file first. A value of <code>None</code> is a tombstone. Return one sorted list in which each key appears once, with its newest value. If <code>last</code> is True, no older files exist below these, so tombstones are dropped. If it is False, tombstones must stay in the result.</p>',
         '''
def merge_files(files, last):
    # your code here
    return []
''', [('merge_files([[(1, "new"), (3, "c")], [(1, "old"), (2, "b")]], True)', [(1, 'new'), (2, 'b'), (3, 'c')]), ('merge_files([[(2, None)], [(1, "a"), (2, "b")]], True)', [(1, 'a')]), ('merge_files([[(2, None)], [(1, "a"), (2, "b")]], False)', [(1, 'a'), (2, None)]), ('merge_files([[(5, "z")], [(5, None)], [(5, "y")]], True)', [(5, 'z')]), ('merge_files([], True)', [])],
         '''
def merge_files(files, last):
    newest = {}
    for file in reversed(files):
        for key, value in file:
            newest[key] = value
    return sorted((k, v) for k, v in newest.items() if not (last and v is None))
''', 'Begin with the oldest file and let newer ones overwrite.', '<p>The third test is the important one. If a tombstone is dropped too early while an even older file still contains the key, the deleted value comes back from the dead. In Cassandra, where copies on other machines may have missed the deletion, tombstones are kept for ten days by default for the same reason. A real engine would walk through all files at once and not load them into a dictionary, since they can be larger than the memory.</p>')
K.assign('recoverlog', 'm', 'Recovery from the log',
         '<p>Write <code>recover(disk, log)</code>. disk is a dictionary from page to value, as it was found after the crash. log is a list of entries: <code>("set", tx, page, value)</code> or <code>("commit", tx)</code>. The last entry may be damaged, and then it is <code>None</code>: everything from the first <code>None</code> on is ignored. Return a new dictionary in which all changes of committed transactions are carried out, in the order of the log. Do not change the given dictionary.</p>',
         '''
def recover(disk, log):
    # your code here
    return disk
''', [('recover({"a": 5, "b": 3}, [("set", 1, "a", 4), ("set", 1, "b", 4), ("commit", 1)])', {'a': 4, 'b': 4}), ('recover({"a": 4, "b": 3}, [("set", 1, "a", 4), ("set", 1, "b", 4), ("commit", 1), ("set", 2, "a", 1)])', {'a': 4, 'b': 4}), ('recover({"a": 5}, [("set", 1, "a", 4), None])', {'a': 5}), ('recover({"a": 0}, [("set", 1, "a", 7), ("set", 2, "a", 9), ("commit", 2), ("commit", 1)])', {'a': 9}), ('recover({"a": 5}, [("set", 1, "a", 4), None, ("commit", 1)])', {'a': 5})],
         '''
def recover(disk, log):
    if None in log:
        log = log[:log.index(None)]
    done = {entry[1] for entry in log if entry[0] == "commit"}
    pages = dict(disk)
    for entry in log:
        if entry[0] == "set" and entry[1] in done:
            pages[entry[2]] = entry[3]
    return pages
''', 'Two walks through the log: first who committed, then the changes.', '<p>In the second test page a was already on the disk, and the change is simply repeated. This is allowed because the log stores the new value and not the difference. If it said take one away, a second recovery would take away one more. The fifth test shows why nothing after a damaged entry may be trusted: the damage means that the writing stopped there.</p>')

K.must('Append only log', 'Add at the end, keep the place of the newest record in memory, merge to win space back. Deletion is a tombstone.')
K.must('LSM tree', 'Memtable, log, sorted files, Bloom filters, compaction. Writes are cheap now and paid for later.')
K.must('B-tree', 'Fixed pages, hundreds of entries in each, split when full. Four levels reach billions of rows. Prefer keys that grow with time.')
K.must('Write ahead log', 'Log first, one fsync at COMMIT, pages later. Recovery repeats committed changes from the last checkpoint.')
K.must('Amplification', 'Ask how much is written, read and stored for each byte of data. Rows for transactions, columns for reports.')

T = K.topic(
    slug='sd-storage-engines', topic='sd-storage-engines', step=(1, 'How data is kept', 'sd-d1', 'Databases from the first table on: keys, joins, indexes and transactions, the different shapes of data, how engines store it and how it is written as bytes.', 'Beginner'),
    title='Logs, LSM trees and B-trees', short='Storage engines', badge='3.3', minutes=140,
    lead='What a database really does on the disk: logs that only grow, sorted files that are merged, pages that split, a log that survives the crash, and columns for reports. You build each engine in a few lines, and you kill a real Postgres to see what is left.',
    desc='storage engine, append only log, Bitcask, LSM tree, memtable, SSTable, compaction, Bloom filter, tombstone, B-tree, B+tree, page split, fan out, UUIDv7, write ahead log, WAL, fsync, checkpoint, group commit, write amplification, read amplification, space amplification, column store, Parquet, OLAP, OLTP',
    summary='The two great families of storage engines built from scratch, a real server crashed on purpose, and the three numbers that tell you what an engine costs.',
    keywords=['LSM tree', 'B-tree', 'WAL', 'compaction', 'Bitcask', 'amplification', 'column store'],
    recap='<p>Write at the end, keep things sorted, log before you change, and ask for the whole bill: writing, reading and space.</p>',
    added='2026-12-25')
