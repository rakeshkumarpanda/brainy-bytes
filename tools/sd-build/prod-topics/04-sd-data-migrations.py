# Production 7.4: changing data while the system runs. Checked against the Postgres 16 manual (ALTER TABLE: ACCESS EXCLUSIVE
# unless noted, fixed and volatile defaults, type changes, NOT VALID and VALIDATE CONSTRAINT, SET NOT NULL with a proving
# CHECK, DROP COLUMN only hides the column. CREATE INDEX CONCURRENTLY: two scans, waits for transactions, leaves an invalid
# index. Explicit locking: table of lock modes. Logical replication restrictions: no schema changes, no sequences), Jacqueline
# Xu, "Online migrations at scale" (Stripe, 2 February 2017), gh-ost "triggerless design" (github.com/github/gh-ost), the
# GitHub availability report for November 2021 (27 November, 20:40 UTC, 2 hours and 50 minutes), Sandeep Pokkunuri, "Ensuring
# rollback safety during deployments" (AWS). All lock and time figures come from the recorded runs. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-data-migrations')
K = Kit()


def at(src, *pairs):
    """Notes for a listing: {line number: note}, found by a piece of the line."""
    lines, out = src.strip('\n').split('\n'), {}
    for piece, text in pairs:
        n = [i + 1 for i, l in enumerate(lines) if piece in l]
        assert n, piece
        out[n[0]] = text
    return out


K.code('phases', r'''
# Four versions of a program share one table. Which of them may run side by side, and how far back can we go?
#            name of the version        reads        writes
VERSIONS = {"v1 knows only name     ": ("name", ("name",)),
            "v2 writes both         ": ("name", ("name", "full")),
            "v3 reads the new one   ": ("full", ("name", "full")),
            "v4 forgets the old one ": ("full", ("full",))}
names = list(VERSIONS)


def missing(writer, reader):
    """a row is written by one version and read by another: is the value there?"""
    row = {column: "Asha" for column in VERSIONS[writer][1]}
    return VERSIONS[reader][0] not in row


print("may both run at the same time?")
for a, b in [(0, 1), (1, 2), (2, 3), (0, 2), (0, 3), (1, 3)]:
    bad = missing(names[a], names[b]) or missing(names[b], names[a])
    print(f"  {names[a][:2]} with {names[b][:2]}: {'no, a value would be missing' if bad else 'yes'}")

print("the version on the left has written rows. Who can still read them?")
for w in names:
    print(f"  {w}", " ".join(r[:2] + (" no " if missing(w, r) else " yes") for r in names))
''', long=True)

K.code('dual', r'''
# Two customers change the same price. The program writes to the old store and then to the new one.
from itertools import permutations

steps = ["A old", "A new", "B old", "B new"]


def play(order):
    store = {"old": None, "new": None}
    for step in order:
        who, where = step.split()
        store[where] = who
    return store


orders = [o for o in permutations(steps) if o.index("A old") < o.index("A new") and o.index("B old") < o.index("B new")]
apart = 0
for order in orders:
    end = play(order)
    same = end["old"] == end["new"]
    apart += not same
    print(", ".join(order), "->", f"old {end['old']}, new {end['new']}", "" if same else "  DIFFERENT")
print(f"{apart} of {len(orders)} orders end apart, and nobody got an error")

crash = play(["A old"])                                        # the program dies between its two writes
print("crash after the first write:", crash)

log = [step.split()[0] for step in ("A old", "B old")]         # the old store writes its diary in its own order
copy = None
for who in log:
    copy = who
print("copied from the diary: old", log[-1] + ", new", copy)
''')

K.code('drill', r'''
# Two copies of a table with 4,096 rows. Which rows differ? We compare sums of whole ranges first.
import hashlib

old = {n: f"person {n}" for n in range(4096)}
new = dict(old)
new[1500] = "person 15OO"                                   # letters in place of zeros
new[1501] = ""
del new[4000]
asked = 0


def total(table, low, high):
    """one short sum for many rows. In a database this is one question"""
    text = "|".join(f"{n}={table.get(n)}" for n in range(low, high))
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def differ(low, high):
    global asked
    asked += 1
    if total(old, low, high) == total(new, low, high):
        return []
    if high - low == 1:
        return [low]
    middle = (low + high) // 2
    return differ(low, middle) + differ(middle, high)


print("count of rows:", len(old), "and", len(new))
print("all in one sum:", total(old, 0, 4096), "and", total(new, 0, 4096))
rows = differ(0, 4096)
print("different rows:", rows)
print("sums compared :", asked, "instead of", len(old), "rows sent over the network")
for n in rows:
    print(f"  {n}: {old.get(n)!r} and {new.get(n)!r}")
''', long=True)

LOCKS = r'''
# A change that takes a millisecond, a slow report, and everybody who comes after them.
import os
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
main = psycopg.connect(DSN, autocommit=True)
main.execute("CREATE TABLE account (id int PRIMARY KEY, rupees int)")
main.execute("INSERT INTO account SELECT n, 100 FROM generate_series(1, 1000) n")


def report(seconds):                                   # somebody reads the table in a long transaction
    with psycopg.connect(DSN) as db:
        db.execute("SELECT sum(rupees) FROM account")
        time.sleep(seconds)                            # and still holds its harmless lock


def customers(stop, waits):                            # one short question every 20 ms, each on its own connection
    def ask():
        with psycopg.connect(DSN, autocommit=True) as db:
            t = time.time()
            db.execute("SELECT rupees FROM account WHERE id = 7")
            waits.append(time.time() - t)
    crowd = []
    while not stop.is_set():
        crowd.append(threading.Thread(target=ask))
        crowd[-1].start()
        time.sleep(0.02)
    for c in crowd:
        c.join()


def change(column, patience):
    """returns the number of tries. patience is the longest time in ms that we stand in the queue"""
    main.execute(f"SET lock_timeout = {patience}")
    for tries in range(1, 100):
        try:
            main.execute(f"ALTER TABLE account ADD COLUMN {column} text")
            return tries
        except psycopg.errors.LockNotAvailable:
            time.sleep(0.3)                            # step out of the queue and let the others pass


def scene(title, column, busy, patience, look=False):
    stop, waits = threading.Event(), []
    people = [threading.Thread(target=customers, args=(stop, waits))]
    if busy:
        people.append(threading.Thread(target=report, args=(busy,)))
    for p in people:
        p.start()
    time.sleep(0.4)
    if look:
        threading.Timer(0.8, queue).start()
    t = time.time()
    tries = change(column, patience)
    took = time.time() - t
    time.sleep(0.2)
    stop.set()
    for p in people:
        p.join()
    slow = sum(w > 0.1 for w in waits)
    print(f"{title}: change took {took:4.1f} s in {tries} tries, longest customer {max(waits) * 1000:5,.0f} ms, waited over 0.1 s: {slow}")


def queue():
    with psycopg.connect(DSN) as db:
        rows = db.execute("""SELECT mode, granted, count(*) FROM pg_locks
                             WHERE relation = 'account'::regclass GROUP BY 1, 2 ORDER BY 2 DESC, 1""").fetchall()
    for mode, granted, n in rows:
        print(f"      {mode:20s} {'holds it' if granted else 'waits   '} {'1' if n == 1 else 'many'}")


scene("quiet table           ", "a", 0, 0)
scene("behind a report of 2 s", "b", 2, 0, look=True)
scene("patience of 50 ms     ", "c", 2, 50)
'''

DDL = r'''
# Thirteen changes on a table with a million rows, while one customer keeps writing. How long is the customer locked out?
import os
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE city (id int PRIMARY KEY)")
db.execute("INSERT INTO city SELECT generate_series(1, 100)")
db.execute("CREATE TABLE person (id int PRIMARY KEY, name varchar(40), city int, visits int)")
db.execute("INSERT INTO person SELECT n, 'person ' || n, n % 100 + 1, 0 FROM generate_series(1, 1000000) n")
db.execute("VACUUM ANALYZE person")


STRENGTH = ["AccessExclusive", "Exclusive", "ShareRowExclusive", "Share", "ShareUpdateExclusive", "RowExclusive"]


def customer(stop, waits):
    with psycopg.connect(DSN, autocommit=True) as mine:
        while not stop.is_set():
            t = time.time()
            mine.execute("UPDATE person SET name = 'Asha' WHERE id = 7")
            waits.append(time.time() - t)
            time.sleep(0.002)


def one(sql):
    return db.execute(sql).fetchone()[0]


def lock(sql):
    """run it once in a transaction that is taken back, and look which lock it holds on the table"""
    db.execute("BEGIN")
    db.execute(sql)
    held = {r[0] for r in db.execute("""SELECT mode FROM pg_locks WHERE pid = pg_backend_pid()
                                        AND relation = 'person'::regclass""")}
    db.execute("ROLLBACK")
    return next(m for m in STRENGTH if m + "Lock" in held)


print("change                                  lock                  new file  customer waited")
for name, sql in [
    ("add a column with a fixed default    ", "ALTER TABLE person ADD COLUMN level int DEFAULT 1"),
    ("add a column with a random default   ", "ALTER TABLE person ADD COLUMN code uuid DEFAULT gen_random_uuid()"),
    ("allow longer names, 40 to 80         ", "ALTER TABLE person ALTER COLUMN name TYPE varchar(80)"),
    ("int becomes bigint                   ", "ALTER TABLE person ALTER COLUMN visits TYPE bigint"),
    ("NOT NULL                             ", "ALTER TABLE person ALTER COLUMN visits SET NOT NULL"),
    ("CHECK city IS NOT NULL, NOT VALID    ", "ALTER TABLE person ADD CONSTRAINT c1 CHECK (city IS NOT NULL) NOT VALID"),
    ("   then VALIDATE CONSTRAINT          ", "ALTER TABLE person VALIDATE CONSTRAINT c1"),
    ("   then NOT NULL, already proved     ", "ALTER TABLE person ALTER COLUMN city SET NOT NULL"),
    ("foreign key, checked at once         ", "ALTER TABLE person ADD CONSTRAINT f1 FOREIGN KEY (city) REFERENCES city"),
    ("foreign key, NOT VALID               ", "ALTER TABLE person ADD CONSTRAINT f2 FOREIGN KEY (city) REFERENCES city NOT VALID"),
    ("   then VALIDATE CONSTRAINT          ", "ALTER TABLE person VALIDATE CONSTRAINT f2"),
    ("CREATE INDEX                         ", "CREATE INDEX i1 ON person (name)"),
    ("CREATE INDEX CONCURRENTLY            ", "CREATE INDEX CONCURRENTLY i2 ON person (name)"),
]:
    mode = lock(sql) if "CONCURRENTLY" not in sql else "ShareUpdateExclusive"
    stop, waits = threading.Event(), []
    t = threading.Thread(target=customer, args=(stop, waits))
    t.start()
    time.sleep(0.1)
    before = one("SELECT pg_relation_filenode('person')")
    db.execute(sql)
    after = one("SELECT pg_relation_filenode('person')")
    time.sleep(0.05)
    stop.set()
    t.join()
    print(f"{name}   {mode:20s}  {'yes' if before != after else 'no ':3s}     {max(waits) * 1000:8,.0f} ms")
'''

BACKFILL = r'''
# Filling a new column in 500,000 rows, first in one go and then in portions, while customers keep writing.
import os
import random
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
ROWS = 500_000


def one(sql, args=()):
    return db.execute(sql, args).fetchone()[0]


def fresh():
    db.execute("DROP TABLE IF EXISTS person")
    db.execute("CREATE TABLE person (id int PRIMARY KEY, name text, visits int DEFAULT 0, full_name text)")
    db.execute("INSERT INTO person (id, name) SELECT n, 'person ' || n FROM generate_series(1, %s) n", (ROWS,))
    db.execute("VACUUM ANALYZE person")


def in_one_go():
    db.execute("UPDATE person SET full_name = name WHERE full_name IS NULL")


def in_portions(size=2000):
    last = 0                                                    # the bookmark. A real job saves it in a table
    while True:
        rows = db.execute("""
            WITH part AS (SELECT id FROM person WHERE id > %s ORDER BY id LIMIT %s),
                 done AS (UPDATE person p SET full_name = p.name FROM part
                          WHERE p.id = part.id AND p.full_name IS NULL)
            SELECT max(id) FROM part""", (last, size)).fetchone()[0]
        if rows is None:
            return
        last = rows
        time.sleep(0.005)                                       # breathe: the others want the disk too


def customers(stop, waits):
    random.seed(4)
    with psycopg.connect(DSN, autocommit=True) as mine:
        while not stop.is_set():
            t = time.time()
            mine.execute("UPDATE person SET visits = visits + 1 WHERE id = %s", (random.randint(1, ROWS),))
            waits.append(time.time() - t)
            time.sleep(0.002)


for title, job in (("in one go  ", in_one_go), ("in portions", in_portions)):
    fresh()
    stop, waits = threading.Event(), []
    crowd = [threading.Thread(target=customers, args=(stop, waits)) for _ in range(4)]
    for c in crowd:
        c.start()
    t = time.time()
    job()
    took = time.time() - t
    stop.set()
    for c in crowd:
        c.join()
    left = one("SELECT count(*) FROM person WHERE full_name IS NULL")
    print(f"{title}: {took:4.1f} s, longest customer {max(waits) * 1000:6,.0f} ms, rows without a value {left}")

print("a copy that passes through the program")
fresh()
value = one("SELECT name FROM person WHERE id = 7")               # 1. the job reads the old value
db.execute("UPDATE person SET name = 'Asha', full_name = 'Asha' WHERE id = 7")      # 2. a customer changes both
db.execute("UPDATE person SET full_name = %s WHERE id = 7", (value,))               # 3. the job writes what it read
print("   no condition    :", db.execute("SELECT name, full_name FROM person WHERE id = 7").fetchone())
db.execute("UPDATE person SET name = 'Asha', full_name = 'Asha' WHERE id = 7")
db.execute("UPDATE person SET full_name = %s WHERE id = 7 AND full_name IS NULL", (value,))
print("   only if empty   :", db.execute("SELECT name, full_name FROM person WHERE id = 7").fetchone())
'''

MOVING = r'''
# Moving a table to another Postgres server while the shop goes on selling. Logical replication carries the changes.
import os, shutil, subprocess, tempfile, threading, time
import psycopg

BIN = os.environ.get("SD_PG_BIN", "/usr/lib/postgresql/16/bin")
PORTS = os.environ.get("SD_PG_PORTS", "5522 5523").split()[:2]
AS = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []
home = tempfile.mkdtemp(prefix="pg-move-", dir="/tmp")
os.chmod(home, 0o777)


def tool(name, where, *args):
    subprocess.run([*AS, f"{BIN}/{name}", "-D", f"{home}/{where}", *args], cwd="/tmp", check=True, stdout=subprocess.DEVNULL)


def link(port):
    return f"host=127.0.0.1 port={port} user=postgres"


def one(db, sql):
    return db.execute(sql).fetchone()[0]


SUM = "SELECT count(*) || ' rows, ' || left(md5(string_agg(id || ':' || rupees, ',' ORDER BY id)), 8) FROM sale"
target, open_door, sold, longest, over = PORTS[0], threading.Event(), [0], [0.0], threading.Event()


def shop():                                                      # sells all the time, at the server that counts now
    while not over.is_set():
        t = time.time()
        open_door.wait()                                         # the door is shut only during the switch
        with psycopg.connect(link(target), autocommit=True) as db:
            db.execute("INSERT INTO sale (rupees) VALUES (50)")
            if sold[0] % 5 == 0:
                db.execute("UPDATE sale SET rupees = rupees + 1 WHERE id = 7")
        sold[0] += 1
        longest[0] = max(longest[0], time.time() - t)


try:
    for where, port in zip(("old", "new"), PORTS):
        tool("initdb", where, "-U", "postgres", "-A", "trust")
        tool("pg_ctl", where, "-w", "-l", f"{home}/{where}.log", "-o", f"-p {port} -k /tmp -c wal_level=logical", "start")
    old, new = (psycopg.connect(link(p), autocommit=True) for p in PORTS)
    for db in (old, new):
        db.execute("CREATE TABLE sale (id bigserial PRIMARY KEY, rupees int)")
    old.execute("INSERT INTO sale (rupees) SELECT 40 FROM generate_series(1, 200000)")
    open_door.set()
    seller = threading.Thread(target=shop)
    seller.start()

    old.execute("CREATE PUBLICATION move FOR TABLE sale")
    new.execute(f"CREATE SUBSCRIPTION move CONNECTION '{link(PORTS[0])}' PUBLICATION move")      # copy, then follow
    while one(new, "SELECT srsubstate FROM pg_subscription_rel") != "r":
        time.sleep(0.05)
    print("first copy finished, the shop is selling:", sold[0] > 0)
    time.sleep(1)

    open_door.clear()                                            # 1. shut the door
    time.sleep(0.05)                                             #    the last sale ends
    end = one(old, "SELECT pg_current_wal_lsn()")
    while not one(old, f"SELECT confirmed_flush_lsn >= '{end}' FROM pg_replication_slots"):      # 2. the rest arrives
        time.sleep(0.01)
    print("old server:", one(old, SUM))                          # 3. compare
    print("new server:", one(new, SUM))
    print("next number on the new server:", one(new, "SELECT last_value FROM sale_id_seq"))
    try:
        new.execute("INSERT INTO sale (rupees) VALUES (50)")
    except psycopg.Error as e:
        print("a sale on the new server:", str(e).splitlines()[0])
    gap = one(new, "SELECT max(id) + 1000 FROM sale")
    new.execute("SELECT setval('sale_id_seq', %s)", (gap,))      # 4. the counter, with some room
    new.execute("DROP SUBSCRIPTION move")
    target = PORTS[1]                                            # 5. the switch
    open_door.set()
    time.sleep(0.3)
    over.set()
    seller.join()
    print("the new server sells:", one(new, f"SELECT count(*) > 0 FROM sale WHERE id > {gap}"))
    print(f"every sale is somewhere: {one(new, 'SELECT count(*) FROM sale') == 200000 + sold[0]}, longest wait {longest[0]:.1f} s")
finally:
    over.set()
    open_door.set()
    for where in ("old", "new"):
        tool("pg_ctl", where, "-m", "immediate", "stop")
    shutil.rmtree(home)
'''

BOOK = '''
-- One change of the table person, as five small files. Each of them can be run alone, and each has a way back.
-- 1 expand.      way back: ALTER TABLE person DROP COLUMN full_name
SET lock_timeout = '50ms';
ALTER TABLE person ADD COLUMN full_name text;
-- 2 the program writes both columns.      way back: the release before
-- 3 backfill in portions of 2,000 rows.   way back: nothing to do, the column is not read yet
-- 4 a promise about all rows, first unchecked, then checked without shutting the door
ALTER TABLE person ADD CONSTRAINT full_name_there CHECK (full_name IS NOT NULL) NOT VALID;
ALTER TABLE person VALIDATE CONSTRAINT full_name_there;
-- 5 the program reads full_name, and later writes only this one.   way back: one release at a time
-- 6 contract, two weeks later.            way back: NONE. Two people sign here
ALTER TABLE person DROP COLUMN name;
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('back', 'Code can be taken back, data cannot', f'''
<h3>Moving house with a shop inside</h3>
<p>A bakery has to move across the street, and it may not close for a single day. The baker does not carry everything over in one night. He first builds a second oven on the other side. For two weeks both ovens are hot. Every new recipe is written into both books, and in the evenings an apprentice copies the old recipes, page by page. Then the customers are served over there, while the old oven still stands. Only when nobody has asked for the old shop for a month does he sell the oven. From this moment on he cannot go back.</p>
<p>The old oven is the present shape or the present home of your data, and the new oven is the one that you want. The apprentice is a job that copies old rows. The sale of the oven is a command that deletes something. The comparison is a little too friendly in one respect. A recipe book lies still while it is copied, and a table is changed by thousands of customers in the very same minute.</p>
<h3>Why the last chapter is not enough</h3>
<p>There we learned to show a change to few people and to take it back quickly. This rests on the fact that a program has no memory. Put the old version back, and it is as if the new one had never been there. Data is all memory. If a new version has thrown away a column, the old version comes back and finds a hole. And there is no canary of 5 percent for one table, because all the copies of your program share it.</p>
<p>So we need another kind of care. We cut the change into steps, and after each step the way back must be open. You know the pattern from the chapter on encoding: <b>expand and contract</b>. First you add the new beside the old, then both live together, and at the end the old one is taken away. There we saw why it works. In this chapter we do it on tables with millions of rows, under traffic, and we look at what goes wrong on real servers.</p>
<h3>Six steps, and where the door closes</h3>
<p>Take again the column name, which shall become full_name. The six steps are: add the new column, let the program write both, copy the old rows, let the program read the new one, let it write only the new one, and drop the old one. The animation takes them one after another, and after each step a new customer arrives. Then a fault is discovered, and you want the very first program back. Try step 4 first, then step 5.</p>
{viz('sdzphase')}
<p>After step 4 the programs already read the new column, but they still wrote both. The old program came back and found every name. After step 5 one name was missing. This was not the fault of the fault. It was Gita, who had come after the program had stopped to write the old column. With each further customer the damage of going back grows. After step 6 there is nothing left to go back to.</p>
<p>So the door does not close when you delete the old column. It closes one step earlier, on the day on which you stop to keep it complete. Most teams mark the wrong step in red. Between step 4 and step 5 lies the quiet time in which you look for faults, and it should be long. Two weeks are common, because then a month end or a weekly job has probably come by.</p>
<h3>Which versions may meet</h3>
<p>Each step that concerns the program is a release, and during a release old and new work side by side. So any two neighbours in this chain must understand each other. The program goes through all pairs. A version is nothing but the column that it reads and the columns that it writes.</p>
{run('phases')}
<p>Read the upper part as a rule for the order. Version 1 may stand beside version 2, 2 beside 3, and 3 beside 4. All other pairs lose values. If you skip version 2 because it looks like a waste of time, version 1 and version 3 meet during the update, and customers whose names were written by the old program are invisible to the new one. The lower part is the way back. What version 4 has written, only 3 and 4 can read. So from version 4 you may go back by one step and not by two. Take the entry <code>"full"</code> out of the second version, and the first line changes nothing, but 2 with 3 turns to no.</p>
<h3>What a careful plan looks like</h3>
{steps('Before you begin, by hand', [
    'Write down each step as its own release or its own command. If two things happen in one step, cut it again.',
    'Beside each step write the command that takes it back. If you cannot find one, mark the step in red.',
    'Count the rows. 80 million rows at 2,000 rows a portion are 40,000 portions. At 5 portions a second this takes 8,000 seconds, a little more than two hours.',
    'Say how you will know that a step is finished: no row without a value, no server with the old version, no question for the old column for two weeks.',
    'Write the date of the last step into the calendar now. Otherwise the old column will still be there in three years.'])}
<p>The price is easy to name. What could be one command turns into five or six steps over some weeks, and in the meantime there are two truths. For a table with 500 rows in a tool that ten people use, that would be silly. Close the tool for a minute and do it in one go. The pattern pays off when many programs share the data, when closing is not possible, or when the data could not be made again.</p>
{field('migrations', [
    ['Step 5 follows step 4 on the same day', 'Then the quiet time is missing. Release them in different weeks'],
    ['Nobody knows whether anyone still reads the old column', 'Rename it for ten minutes in a trial environment, or log each question that names it. Look at reports and exports too'],
    ['An old column is still written after a year', 'An unfinished migration costs a little each day. Finish it or take it back'],
    ['A migration runs automatically at the start of the program', 'With 20 copies 20 of them want to do it. Run it as a step of its own, before the release']])}
<h3>We have a backup, is that not a way back?</h3>
<p>A backup is a parachute and not a reverse gear. If you go back to the backup of last night, you lose everything that customers have done since then, and with a large table the return takes hours. It is good that it exists, and you should know how long it takes. But a plan in which the backup is the first way back is a plan with one step too few.</p>
<p>Keep the old place complete until you are sure, and treat the day on which you stop as the real point of no return.</p>
''', kw=['expand and contract', 'parallel change', 'point of no return', 'reversible', 'migration plan', 'version skew', 'rename column'])

K.lesson('queue', 'The change that took a millisecond and stopped the shop', f'''
<h3>The man with the piano</h3>
<p>A museum has a wide door. Visitors go in and out in both directions, many at a time. A visitor stands in the door, talking on the phone, and nobody minds, because there is room beside him. Then comes a man with a piano. He needs the whole door for ten seconds. He cannot pass while the visitor stands there, so he waits politely at the front of the line. And now nobody else gets in, for they all stand behind the piano. Neither the man on the phone nor the piano is slow in itself. Together they close the museum for as long as the phone call lasts.</p>
<p>The door is a table in the database. The visitors are normal questions and writes. The man on the phone is a long report or a forgotten transaction. The piano is your <code>ALTER TABLE</code>. The comparison is weak only here: in the museum someone would sooner or later ask the man to step aside. A database waits for hours without a word.</p>
<h3>Locks on a whole table</h3>
<p>You know locks on single rows from the chapter on databases. There are also locks on whole tables, and every command takes one, even a plain <code>SELECT</code>. Postgres has eight kinds. We need to know only which of them get along. A reader takes the weakest kind, called ACCESS SHARE. It says: do not pull the table away from under me. Someone who writes rows takes ROW EXCLUSIVE, and readers and writers get along well with each other. Most forms of <code>ALTER TABLE</code> take the strongest, ACCESS EXCLUSIVE, and it gets along with nobody, not even with readers. That is reasonable. A table may not change its shape while somebody is reading from it.</p>
<p>Two rules make trouble out of it. A lock is kept until the end of the transaction and not only until the end of the command. So a report that began twenty minutes ago and has not finished its transaction still stands in the door, even if it is only thinking. And whoever comes later queues behind those who are already waiting, if he does not get along with them. Without this rule, a stream of readers would keep the piano waiting for ever. With it, the piano stops the stream.</p>
<p>In the animation a customer comes every five seconds and wants to read one row. Watch when the first one has to wait, and for whom.</p>
{viz('sdzqueue')}
<p>The first customer walked past the report without noticing it. Then our change joined the queue, and from there on each reader waited, although the report would have let him pass. When the report was over after 40 seconds, the change was done in no time, and five customers got their answers at once. In a real shop there would be thousands. Their connections would all be taken, the pool of the program would be empty, and even pages that never touch this table would stand still. In the second example the change had patience for only one second. It stepped aside, tried again, and nobody noticed anything.</p>
<h3>The same on a real Postgres</h3>
<p>The program sends a reader every 20 milliseconds, each with its own connection. Then it adds a column, three times: on a quiet table, behind a report of two seconds, and behind the same report with a patience of 50 milliseconds. During the second one it looks into <code>pg_locks</code>, the list of all locks that the server keeps.</p>
{real('locks', LOCKS, at(LOCKS, ('and still holds its harmless lock', 'The question was answered long ago. The transaction is still open.'), ('time.sleep(0.02)', 'Fifty readers per second, a small shop.'), ('SET lock_timeout', 'Zero means to wait for ever, and this is what Postgres does by itself.'), ('LockNotAvailable', 'We did not get the lock in time. Nothing has happened to the table.'), ('step out of the queue', 'Those who had to wait behind us can go on now.'), ('FROM pg_locks', 'Look into this list when everything stands still.')), needs=('pg',), why='It opens many connections at the same time.')}
<p>On the quiet table the change was finished at once, and no customer waited for longer than a moment. Behind the report it took 1.6 seconds, and so did the longest customer, and more than 70 customers waited longer than a tenth of a second. The list in the middle shows the reason. One reader holds the table, one change waits, and many readers wait behind it, with the same harmless kind of lock as the one that is inside. In the third scene the change needed six tries and about as long as before. But the longest customer waited only about 50 milliseconds, which is exactly our patience. If you make the report last ten minutes, the third scene has more tries and the same small waits, while the second one would close the shop for ten minutes.</p>
<h3>Rules that follow from it</h3>
<p>Set <code>lock_timeout</code> in every migration, to some tens or hundreds of milliseconds, and repeat with a pause and a little chance in it. Do only one change of the shape in a transaction, because all locks stay until the end. Never pack a long piece of work, such as copying rows, into the same transaction as an <code>ALTER TABLE</code>. Before you begin, look for transactions that have been open for long, and find out who forgot them. The server can end such sleepers itself, with <code>idle_in_transaction_session_timeout</code>, which we met in the chapter on the anatomy of a service.</p>
{cfg('who-is-in-the-door.sql', """
SELECT pid, state, now() - xact_start AS open_for, left(query, 60) AS last_question
FROM pg_stat_activity
WHERE xact_start < now() - interval '1 minute'
ORDER BY xact_start;

SELECT pid, pg_blocking_pids(pid) AS waits_for, left(query, 60) AS wants
FROM pg_stat_activity
WHERE cardinality(pg_blocking_pids(pid)) > 0;
""", {1: 'All transactions that have been open for longer than a minute. Each may be the man on the phone.', 6: 'Who waits for whom. Follow the numbers to the first one that waits for nobody.'}, lang='sql')}
<p>Note one more thing that surprises people. The vacuum that cleans up old rows also stands in the door from time to time. The usual one steps aside for you. The one that runs because the transaction numbers are running out does not. So even at night, with no report at all, the short patience is worth having.</p>
{field('locks on tables', [
    ['All pages hang, and the processor of the database is idle', 'Somebody is waiting for a lock. Run the second question above and end the first one in the chain'],
    ['A migration works in the trial environment and stops production', 'There were no long transactions there. Start a report of ten minutes in the trial and try again'],
    ['The migration never gets its lock', 'There is always a reader. Take the reports to a copy of the database, or stop them for five minutes'],
    ['The same table gets three changes in a row', 'Three short transactions with pauses, and not one with three commands behind a long check']])}
<h3>Fast is not the same as harmless</h3>
<p>If you ask an engineer about adding a column, he says that it takes a millisecond. He is right, and the shop stood still all the same. For a table under traffic you must ask two questions about each command: how long does it work, and how long may it wait. The first has to do with the size of the table. The second has to do with the people who are in the door at the moment, and you do not know them.</p>
<p>So step up to the door with the piano, ask once, and if it is not free, go around the block and come again.</p>
''', kw=['ACCESS EXCLUSIVE', 'lock queue', 'lock_timeout', 'pg_locks', 'pg_blocking_pids', 'long transaction', 'ALTER TABLE', 'idle in transaction'])

K.lesson('ddl', 'Which changes are cheap: thirteen commands on a million rows', f'''
<h3>Repainting a sign and rebuilding a shelf</h3>
<p>A library wants to change something. If it renames the room, someone paints a new sign, and it does not matter whether there are a hundred or a million books inside. If it wants every book to stand in a taller box, each book must be taken out and put into a new box. That takes a week, and in this week nobody finds anything. And there is a third kind. It wants to be sure that no book lacks a number. Nothing has to be moved, but someone has to walk along all the shelves and look.</p>
<p>Changes to a table fall into the same three groups. The first only changes the description of the table, which Postgres keeps in its own catalog. The second writes the whole table anew into another file. The third only reads all rows to check something. In all three the question is what the visitors may do in the meantime. The comparison falls short in one way. A librarian sees at once whether a job is large. An SQL command does not show it.</p>
<h3>We measure instead of guessing</h3>
<p>The program makes a table with a million rows and carries out thirteen commands on it. All the time one customer changes a row, every few milliseconds. For each command we print three things: the strongest lock it holds on the table, whether the table was written into a new file, and the longest time for which the customer was locked out.</p>
{real('ddl', DDL, at(DDL, ('def customer(stop', 'One person who writes the same row again and again and measures how long it takes.'), ('def lock(sql)', 'We run the command once in a transaction, look into pg_locks, and take it back.'), ('gen_random_uuid()', 'Each row needs a value of its own, so there is no way around writing.'), ('NOT VALID"),', 'Check only what comes from now on, and leave the old rows for later.'), ('SET NOT NULL"),', 'Reads the whole table with the door shut.'), ('pg_relation_filenode', 'The name of the file on disk. If it changes, the table was written anew.'), ('CREATE INDEX CONCURRENTLY  ', 'The only one that cannot run inside a transaction.')), needs=('pg',), why='It builds a table with a million rows and keeps a second connection busy.')}
<p>Look at the last column first, and only then at the names. A column with a fixed default costs one millisecond, since Postgres notes the value once in its catalog and shows it for all old rows. A column in which every row gets a random code of its own locks the customer out for about 1.7 seconds, because a new file has to be written. The same goes for <code>int</code> to <code>bigint</code>, as the boxes get larger. On the other hand, a longer limit for a text is free, for nothing about the stored rows changes.</p>
<p>Our million rows are a small table that fits into memory. These times grow with the number of rows. With 500 million rows on a real disk, 1.7 seconds become a quarter of an hour or much more, and the table needs up to twice its space in the meantime. The rows with one millisecond stay at one millisecond. So the second column of numbers in your head should not be the time. It is the question whether the time grows with the table.</p>
<h3>The trick with NOT VALID</h3>
<p>Now the lines in the middle. <code>NOT NULL</code> alone reads all rows while the door is shut, which took some 60 milliseconds here and would be half a minute on a large table. There is a gentle way in three steps. First you add a rule that is marked as <code>NOT VALID</code>. From now on it holds for each new or changed row, and nobody has looked at the old ones. This takes a millisecond. Then you say <code>VALIDATE CONSTRAINT</code>. Postgres reads all rows, but with a weaker lock beside which people can go on reading and writing. It takes just as long, and nobody minds. Third, you say <code>SET NOT NULL</code>. The manual promises that the walk along the shelves is skipped if a valid rule already proves that nothing is empty. In our run it took one millisecond.</p>
<p>The same works for a <b>foreign key</b>, the rule that each person must live in a city that exists. Checked at once, it held up the customer for about a tenth of a second, and it locks both tables. In two steps nobody noticed.</p>
<h3>An index without standing in the way</h3>
<p>A plain <code>CREATE INDEX</code> lets readers pass and stops all writers until it is finished, here for about 0.4 seconds, on a large table for many minutes. With <code>CONCURRENTLY</code> the customer noticed nothing. How is that possible? Postgres first writes the empty index into its catalog. Then it reads the table once and builds. In the meantime new rows are entered by those who write them. Then it reads the table a second time and adds what it missed. In between it waits until all transactions have ended that still know the table without the index.</p>
<p>This has three prices. It takes about twice as long or more. It cannot run inside a transaction, so many migration tools need a special switch for it. And if it fails halfway, for example since two rows have the same value in a unique index, an invalid index is left behind. Nobody uses it for reading, but each write goes on maintaining it. Look for it, drop it, and start again.</p>
{table(['What you want', 'The direct way', 'The gentle way'], [
    ['A new column with a value for each row', 'Volatile default, writes the table anew', 'Add it empty, let the program fill it, copy the old rows in portions'],
    ['int to bigint', 'Writes the table anew', 'A second column, write both, copy, switch, drop'],
    ['Never empty', 'SET NOT NULL, reads all with the door shut', 'CHECK NOT VALID, VALIDATE, then SET NOT NULL'],
    ['Foreign key', 'Reads all and stops writers to both tables', 'NOT VALID, then VALIDATE'],
    ['Index', 'Stops all writers', 'CONCURRENTLY, then look whether it is valid'],
    ['Unique rule', 'Builds an index with the door shut', 'Unique index CONCURRENTLY, then ADD CONSTRAINT USING INDEX'],
    ['Remove a column', 'Quick, it is only hidden', 'The same, after nobody has asked for it any more']])}
<p>In words: if the command only repaints the sign, do it, with the short patience of the last lesson. If it has to look at all rows, separate the promise from the check. If it has to rewrite all rows, do not use it on a large table. Build a second column and carry the values over yourself.</p>
<h3>Other databases, other tables</h3>
<p>Each database has its own list, and it changes with the version. Do not learn ours by heart, but learn to make such a list. Run the command on a copy with as many rows as in production while a second connection keeps working. For MySQL there are tools that build a second table beside the first and swap the two at the end. One of them is called gh-ost, and GitHub uses it. It copies the rows in portions and reads the changes of the meantime from the log of the database, so that it does not burden the customers with extra work. We will use the same idea twice in the next lessons.</p>
{story('The last step of a routine job', '27 November 2021, GitHub', '<p>GitHub was changing the shape of a large MySQL table, as it often does. Such a job may take weeks, and its last step is to rename the finished table into place. In this step a good part of the copies that serve readers ran into a deadlock inside the database program and had to recover from a crash. The remaining copies got the load of all and fell over too. Copies that came back were crushed again at once. The team chose the safety of the data over speed, took the traffic away from the broken copies and let them finish the renaming in peace. The trouble began at 20:40 UTC and lasted 2 hours and 50 minutes. Writes were never damaged. Afterwards GitHub stopped such changes until there was a protection, and it wanted to be able to try them on one part of its data first.</p>', 'https://github.blog/news-insights/company-news/github-availability-report-november-2021/')}
<p>The story shows that even a gentle tool has one moment in which it takes the door for itself. And it shows a second danger that our list does not contain: a change also has to be carried out on every copy of the database. What takes a second on the main server takes a second again on each reading copy, and there the readers wait for it.</p>
{field('changes to large tables', [
    ['The tool says that the migration is finished, and questions are still slow', 'Look for an invalid index. Look also whether the statistics are fresh, and run ANALYZE'],
    ['The disk fills up in the middle', 'A new file needs space beside the old one. Count it before, table and all indexes'],
    ['The reading copies fall behind', 'The change is being repeated there. Slow down the copying, and never do two large ones at the same time'],
    ['Somebody wants to test with 1,000 rows', 'Every command is quick with 1,000 rows. Only the real number of rows tells the truth']])}
<h3>A short command is not a small command</h3>
<p>The two commands for a new column differ only in their default, <code>1</code> against <code>gen_random_uuid()</code>. In a review they look equally harmless. One costs a millisecond for ever. The other grows with your success, and one day it is an outage. So a review of a migration needs a person who asks of each line: is it a sign, a walk or a new shelf.</p>
<p>Paint signs at any time, take the walks with the door open, and never rebuild the whole shelf while people are reading.</p>
''', kw=['DDL', 'table rewrite', 'NOT VALID', 'VALIDATE CONSTRAINT', 'CREATE INDEX CONCURRENTLY', 'volatile default', 'online schema change', 'gh-ost', 'foreign key'])

K.lesson('backfill', 'Filling a million old rows', f'''
<h3>Resurfacing a long road</h3>
<p>A road of 40 kilometres needs a new surface. If the builders close all of it for a month, the work is quickest, and the villages along it are cut off. So they close one kilometre, finish it, open it, and go on to the next one. They need longer, because they have to put up the signs forty times. But no driver ever loses more than some minutes. And if the snow comes, 23 kilometres are finished and stay finished.</p>
<p>Copying values into a new column for all old rows is called a <b>backfill</b>. The kilometres are portions of rows. The signs are the beginning and the end of a transaction. The builders do better than we do in one point. They can see that a car is on the road. Our job may meet a customer in the very row that it is working on.</p>
<h3>What is wrong with one large command</h3>
<p>The obvious way is one line: <code>UPDATE person SET full_name = name</code>. It is short and correct. It changes each row and locks it, and all these locks last until the end of the whole transaction. A customer whose row was changed in the first second waits until the last row is done. That is the first damage.</p>
<p>The second one is less visible. In Postgres an update writes a new copy of the row and leaves the old one behind, as you know from the chapter on databases at scale. As long as the transaction runs, no old copy may be cleaned up. So the table grows to almost twice its size, and it does not shrink by itself. Third, every new row goes into the log, and all reading copies have to work through it. A single huge change arrives there in one piece, and they fall behind. And fourth, if somebody has to stop the command after 40 minutes, all the work is lost.</p>
<p>In the animation the job fills 24 rows, one per second. A customer comes in second 3 and wants to change row 2, which was finished long ago.</p>
{viz('sdzfill')}
<p>In one go he waited 21 seconds for a row that had been ready since second 2. With portions of four he waited one second. The job had the same work in both cases. The third example shows the row 20, which had not been touched yet. There he was served at once. Watch how the red part never grows larger than one portion.</p>
<h3>Half a million rows under traffic</h3>
<p>Now with a real Postgres. Four customers change random rows of a table with 500,000 rows, while the new column is filled, first in one go, then in portions of 2,000 rows with a pause of 5 milliseconds between them. The last part shows a trap, to which we come afterwards.</p>
{real('backfill', BACKFILL, at(BACKFILL, ('last = 0', 'Where we are. If the job dies, it goes on from here.'), ('WHERE id > %s ORDER BY id LIMIT', 'The next portion after the bookmark. This never becomes slower, unlike OFFSET.'), ('AND p.full_name IS NULL)', 'Whoever already has a value keeps it. So the job may also run twice.'), ('# breathe', 'The brake. A real job looks at the delay of the reading copies here.'), ('# 1. the job reads', 'The value travels through the program. From now on it can become old.'), ('AND full_name IS NULL", (value', 'The condition is checked at the moment of writing.')), needs=('pg',), why='Four connections write while the job runs.')}
<p>In one go the job was finished in about 1.3 seconds, and one customer waited for nearly all of this time. In portions it took about three times as long, and nobody waited for more than a few milliseconds. No row was left without a value in either case. On a table a thousand times as large the first way would lock people out for twenty minutes or more, and the second one would work for an hour and still lock nobody out for more than some milliseconds.</p>
<p>The part with the three steps is short and important. The job read the old name from the table into the program. A customer changed his name to Asha, in both columns, as the new program does. Then the job wrote what it had read, and the new column said person 7 again. Name and full_name now contradict each other, and there was no error. With the condition that the column must still be empty, the late write did nothing. It is the same fault as the old plan in the DNS of the last but one chapter: a thing was read, time went by, and then it was used as if it were still true.</p>
<h3>Rules for a good job</h3>
<p><b>Write both first, then copy.</b> If you copy first, every row that is added in the meantime is missing. When the program already writes both columns, the number of empty rows can only become smaller.</p>
<p><b>Walk along the key.</b> Ask for the next 2,000 rows after the last number. With <code>OFFSET</code> the database would count through all the rows that you have passed, and the job would become slower with each portion.</p>
<p><b>Keep a bookmark.</b> Save the last number in a small table, in the same transaction as the portion. Then the job may die at any time.</p>
<p><b>Make it harmless to repeat.</b> Fill only what is empty, and let the database do the calculation in the same command that writes.</p>
<p><b>Give it a brake.</b> After each portion the job looks at the delay of the reading copies and at the latency of the customers, and it pauses when one of them rises. A fixed pause is a beginning. A brake that reacts is better, because the night is quiet and the noon is not.</p>
{steps('How large should a portion be? By hand', [
    'You want no customer to wait for more than 50 ms.',
    'Try it: 2,000 rows take 14 ms in a quiet minute.',
    'So one row costs about 14 ÷ 2,000 = 0.007 ms.',
    '50 ms would be about 7,000 rows. At noon everything is slower, so we take a third of it: about 2,000.',
    'With 80 million rows that makes 40,000 portions. With 14 ms of work and 100 ms of pause each: 40,000 × 0.114 s = 4,560 s, about 76 minutes.'])}
<p>You see that the pause decides how long the whole takes. That is good, as it is the number that you can turn while the job is running. Have it read the pause from a setting, and not from the code.</p>
{field('backfills', [
    ['The job slows down from hour to hour', 'It searches with OFFSET, or it looks for empty rows without an index. Walk along the primary key'],
    ['The table is twice as large as before', 'Dead copies of rows. Let the vacuum follow behind, with smaller portions and longer pauses'],
    ['99.9 percent are filled and the rest does not vanish', 'Look at one such row. Some program still writes only the old column'],
    ['Triggers send a mail for each changed row', 'Look for triggers and for listeners at the log before you start. 80 million mails are hard to take back']])}
<h3>Finished does not mean correct</h3>
<p>When the job ends, people like to go on to the next step. But an empty row is only one kind of fault. The other kind is a row whose two columns disagree, and the job does not see it. So after the filling comes a count: how many rows have <code>full_name IS DISTINCT FROM name</code>? The answer must be zero, and it must still be zero a day later, because if it grows again, a writer has been forgotten. Only this second count is the proof.</p>
<p>Short stretches, a bookmark, a brake, and a count at the end. The road stays open, and nobody writes a letter to the mayor.</p>
''', kw=['backfill', 'batch size', 'keyset pagination', 'checkpoint', 'throttle', 'replica lag', 'dead rows', 'lost update', 'idempotent'])

K.lesson('two', 'Two homes at the same time: write twice, or copy the diary', f'''
<h3>Two notebooks for one waiter</h3>
<p>A restaurant changes from paper to a tablet. For a month the waiter shall write every order into both, so that nobody notices the change. On a quiet evening this works. On a full evening he writes an order on paper, is called to another table, and forgets the tablet. Or two waiters serve the same table: one writes water, then the other changes it to wine, and on the tablet the two entries arrive the other way round. In the morning, paper and tablet say different things, and both look perfectly tidy.</p>
<p>There is a second way. The waiter writes only on paper, as always. A boy sits beside the box with the paper slips and types them in, one after another, in exactly the order in which they lie there. The tablet lags behind by a minute. But it is never crooked.</p>
<p>So far we have moved a value into another column of the same table, where one transaction can hold both together. Now the data moves to another place: another server, another kind of database, or the own database of a new service. The two waiters are two copies of our program, paper and tablet are the old and the new store, and the boy is the <b>change data capture</b>, CDC, from the chapter on delivery. The comparison ends at the pace. The boy can fall behind for an evening. A copying program that falls behind for a day fills the disk of the old store.</p>
<h3>Dual writes, and why they drift apart</h3>
<p>If the program itself writes to both stores, we call it a <b>dual write</b>. It is easy to build, and for a short time it may be right. Two things can happen to it. The program dies between the two writes, and the second is never made. Or two customers change the same thing, and the stores see the two changes in different orders. Play the second case in the animation.</p>
{viz('sdztwo')}
<p>A wrote 10 into the old store and was held up. B wrote 20 into both. Then the late write of A arrived at the new store and covered the newer value. The old store says 20 and the new one says 10. Every single write was successful. The third example has the same race with the diary: the old store put both changes in an order, the copier followed it, and both said 20.</p>
<p>How often does it happen? The program goes through all orders in which the four writes of two customers can take place.</p>
{run('dual')}
<p>Two of the six possible orders end apart. Of course the six are not equally likely. If the two writes of a program lie two milliseconds apart, two customers must change the same thing within these two milliseconds. For a single product this is rare. With 500 changes a second, over a month, it will happen again and again, and more often for exactly the things that many people change. After the crash the new store does not know the change at all. The last line is the diary: whatever comes out of it has the order of the old store.</p>
<h3>Can a dual write be repaired?</h3>
<p>You can make it better. Decide that one store is right, the old one, and let the write to the new one happen after it. If the second write fails, note the number of the row in a list and repair it later. Give each row a version number that the old store increases, and let the new store refuse everything that is older than what it has. This is the fencing number from the chapter on consensus. With it the late write of A would bounce off. Then a job compares both stores all the time and corrects.</p>
<p>By then you have built a good part of what the log of the database gives you for nothing. A dual write makes sense when the new store has quite a different shape and the program has to calculate a lot, or when you cannot get at the log. For everything else, copy the diary.</p>
<h3>Moving to another server while the shop is open</h3>
<p>Postgres can do the work of the boy by itself. It is called <b>logical replication</b>. The old server offers a table as a <b>publication</b>. The new server takes out a <b>subscription</b>. Then it first copies all rows as they were at one moment, and after that it follows every change that came later, without a gap and without doing anything twice. The seam between the copy and the diary is the hardest part to build by hand, and here it is ready made.</p>
<p>The program starts two real servers and a shop that sells without a pause. It moves a table with 200,000 rows and more. At the end there is a short moment in which the door is shut. Read the numbers in the notes, as they are the order of a switch.</p>
{real('moving', MOVING, at(MOVING, ('SUM = ', 'A fingerprint over all rows, in the order of the key.'), ('open_door.wait()', 'Customers do not get an error during the switch. They wait a moment.'), ('CREATE PUBLICATION', 'The old server is ready to tell others about this table.'), ('CREATE SUBSCRIPTION', 'The new server copies the rows and then follows the changes.'), ('!= "r"', 'r stands for ready: the copy is finished and has caught up with the diary.'), ('# 1. shut the door', 'From here on nobody may write to the old server.'), ('# 2. the rest arrives', 'We compare places in the log and do not trust a pause of some seconds.'), ('# 3. compare', 'Equal number and equal fingerprint. If not, we open the door again at the old server.'), ('# 4. the counter', 'The counter that gives out new numbers was never copied.'), ('# 5. the switch', 'One value in a setting. All customers go to the new server from now on.')), needs=('pgs',), why='It starts two Postgres servers with logical replication.')}
<p>The shop had been selling during the whole copy. When the door was shut, both servers had the same number of rows and the same fingerprint. Then comes the line that has spoiled many moving nights. The counter for new numbers on the new server stood at 1, since logical replication in Postgres 16 copies rows and not counters. The first sale over there would have got a number that had long been given away, and Postgres refused it with an error about a duplicate key. We set the counter to the highest number plus some room, switched, and the new server sold. No sale was lost, and the longest wait of a customer was about 0.4 seconds. In version 19, released in November 2026, there is a command that fetches the counters, but you still have to call it.</p>
<p>The manual names a second gap. Changes to the shape of the table are not copied. If a colleague adds a column to the old server during the move, the copying stops as soon as the first row with this column arrives. So the shape is frozen while you move. Without a primary key, changes and deletes cannot be copied either, because the new server would not know which row is meant.</p>
{versus('Two ways to feed the new home', ['', 'The program writes twice', 'Copy the diary (CDC)'], [
    ['Who decides the order', 'Nobody', 'The old store'],
    ['If the program dies in between', 'One store lacks the change', 'Nothing, the diary has it'],
    ['New store is behind by', 'Almost nothing', 'Usually less than a second, more in a crowd'],
    ['Work in the program', 'Every place that writes', 'None'],
    ['Change of the shape on the way', 'Easy, it is your code', 'Possible, in a program between the two'],
    ['Danger', 'Quiet drifting apart', 'A diary that grows when the reader stands still']], 'If the old store has a readable log, take it. If you must write twice, let one store be right, give each row a version number, and compare all the time.')}
{field('two homes', [
    ['The two stores differ by some rows after a week', 'Look for writers that go past your program: a night job, an admin tool, a colleague with a console'],
    ['The disk of the old server fills up', 'The reader of the diary stands still. Set a limit for the kept log, and an alarm at half of it'],
    ['The new store has rows that were deleted in the old one', 'The copy job read them before, and the delete came first. Follow the diary from before the copy, and apply deletes to rows that may not exist yet'],
    ['A new service shall own the data in the end', 'Decide on which day it becomes the owner, and let nobody else write from this day on']])}
<h3>Both succeeded does not mean both are equal</h3>
<p>The most common belief about dual writes is that they are safe as long as both answers say success. The answers tell you that each store has done what it was asked at that moment. They say nothing about what happened in between, and nothing about the other customer. Equality is not a property of two writes. It is a property of an order, and somebody has to be in charge of the order.</p>
<p>Let one place decide, let the other follow its diary, and shut the door for a moment when you change over.</p>
''', kw=['dual write', 'CDC', 'logical replication', 'publication', 'subscription', 'race condition', 'sequence', 'cutover', 'replication slot', 'version number'])

K.lesson('proof', 'Compare, switch, and be able to return', f'''
<h3>The new scales in the pharmacy</h3>
<p>A pharmacy gets new scales. For two weeks the pharmacist weighs everything twice. She uses the result of the old scales and writes down when the new ones say something else. On the third day there is a difference, always with very small amounts, and it turns out that the new scales round. They are adjusted. After ten days without a difference she uses the new ones, and for some time she still puts every hundredth portion on the old ones as well. Only then are they taken away.</p>
<p>The scales are the two homes of your data, and weighing twice is the comparison. What patients get in the meantime always comes from the scales that are trusted. The comparison limps in one way. A pharmacist can weigh the same portion again. In a database the row may have changed between the two looks, and then a difference is no fault at all, but only a delay.</p>
<h3>Two kinds of proof</h3>
<p>The first kind compares <b>what is stored</b>. Counting the rows is a beginning. It finds missing ones and misses wrong ones. Better is a fingerprint over the contents, as in the moving program. But one fingerprint over a table with a hundred million rows only says yes or no. If it says no, you still do not know where to look.</p>
<p>So we cut. Compute a sum for each range of rows and compare the sums. Where they are equal, there is nothing to do. Where they differ, cut the range in half and compare again. After some rounds you hold the crooked row in your hand. You have seen the idea in the chapter on replication, where copies of a database find out what separates them. Type in a row and count the comparisons.</p>
{viz('sdzdrill')}
<p>For one crooked row out of 16 we needed 9 sums. With four rows that lay far apart it was 23, more than there are rows. The method is brilliant if the copies are almost equal, and it is useless if they are very different. The next program does it with 4,096 rows, of which three are damaged in different ways.</p>
{run('drill')}
<p>The number of rows differs by one, so counting would have found the missing row and nothing else. The search found all three: one in which letters stand in place of zeros, one that is empty, and one that is missing. It took 47 sums instead of 4,096 rows over the network. In a real database each sum is a question that runs along the primary key, and the ranges are cut into pieces of some thousand rows at first and not in half. If you add a hundred scattered faults, <code>asked</code> rises to more than a thousand. Then it is better to look for the common cause than for each row.</p>
<h3>Compare the answers too</h3>
<p>The second kind compares <b>what comes out</b>. For each question of a customer the program asks the old and the new home. It gives him the old answer and writes a line if the new one differs. This is the shadow reading that you know from the chapter on microservices, and it finds faults that no sum of the table can see: a different sorting of names, a forgotten time zone, a question that is slow on the new side. The company Stripe did it this way when it moved hundreds of millions of subscriptions into a new table.</p>
{story('Hundreds of millions of subscriptions', '2 February 2017, Stripe', '<p>Stripe described how it took the subscriptions of its customers out of one table and gave them a home of their own, without a break. First the program wrote to both, and the share of the double writes was raised slowly. The old rows were found in a snapshot outside of the live database, since the search would have burdened it, and then copied by many workers. For reading, both ways were asked and compared with a library called Scientist, and differences raised an alarm while the customers noticed nothing. Then the order of the writing was turned round, so that the new table came first and the old one was only kept up to date. At last the old field was made to raise an error when anybody touched it, which found the forgotten places in the code, and it was removed.</p>', 'https://stripe.com/blog/online-migrations')}
<p>Note the order in the last part. Between reading from the new table and forgetting the old one there was a step in which the new one was the leader and the old one followed. This is the step that keeps the way back open.</p>
<h3>The switch itself</h3>
<p>When both proofs have been quiet for some days, comes the switch. It is short, it is written down as a list, and it has been practised. You know the five points from the program: shut the door, let the rest arrive, compare, set the counters, switch. Two more belong to it. Before you open the door again, turn the diary round: from now on the old server follows the new one. Then you can still go back after an hour, together with everything that was sold in this hour. And before the evening, agree on when you will give up. If the door has been shut for two minutes and the sums do not match, we open it again at the old home and go to sleep. Without such an agreement, tired people try one more thing for three hours.</p>
{steps('How long will the door be shut? By hand', [
    'The delay of the new server is 0.4 seconds in the evening. After the door is shut, this rest arrives.',
    'The comparison of the last day only, since the older rows were compared yesterday: 3 seconds.',
    'Counters, permissions and the reversal of the diary: 2 seconds, by a script.',
    'All copies of the program have to learn the new address: up to 5 seconds, if they look every 5 seconds.',
    'Together 0.4 + 3 + 2 + 5 = 10.4 seconds. Customers wait, provided that no time limit on the way is shorter than that.'])}
<p>The last remark leads to a decision. If your programs give up after 3 seconds, customers get errors, and you have to raise the limit for this evening or tell them beforehand. Honest words help: from 22:00 on, saving may take up to a minute.</p>
<h3>Putting it all together</h3>
<p>Here is the change of the first lesson once more, as it would really stand in the files. Each piece has its lock, its patience and its way back.</p>
{cfg('full_name.sql', BOOK, at(BOOK, ('-- 1 expand', 'The way back is written before the way there.'), ("lock_timeout", 'Short patience. The tool repeats the command if it does not get the lock.'), ('-- 2 the program', 'A release of its own, with a canary, as in the last chapter.'), ('NOT VALID;', 'From here on no new row can be without a value.'), ('VALIDATE CONSTRAINT', 'Reads everything with the door open, and proves that the filling is complete.'), ('-- 6 contract', 'The only red line in the file.')), lang='sql')}
<p>Migrations stand in numbered files beside the code, and a tool notes in a table which of them have run. Never change a file that has already run anywhere. Write a new one. Practise with a copy that has as many rows as production, and note the time of each step. And let the machine look over every new file. There are free checkers that turn red when somebody creates an index without <code>CONCURRENTLY</code> or forgets the patience. Such a check costs an afternoon, and it never gets tired.</p>
{ladder(
    '<p>When you move into another house, keep the old one until everything has arrived and works. Write down what lies in each box, and compare before you give back the key.</p>',
    '<p>Add the new column, write both, copy old rows in portions, read the new one, then drop the old one. Set lock_timeout for every ALTER TABLE, and build indexes with CONCURRENTLY.</p>',
    '<p>Separate promise and check with NOT VALID. Walk along the key with a bookmark and a brake that reacts to the delay of the copies. Move between servers with the log and not with dual writes, and compare with sums per range.</p>',
    '<p>The way back closes when the old place stops being complete. Keep it alive by turning the replication round at the switch. Know the seam between copy and diary, the counters and the shape that are not replicated, and measure each command on the real number of rows.</p>')}
{setup('Tools for this chapter', [
    ('Postgres 16 or newer', 'Windows: the installer from postgresql.org. macOS: <code>brew install postgresql@16</code>. Linux: the package <code>postgresql</code>. The programs read the address from <code>SD_PG_DSN</code>.'),
    ('Python', '<code>pip install "psycopg[binary]"</code>. The program that moves a table starts two servers of its own. Set <code>SD_PG_BIN</code> to the folder with <code>initdb</code>.'),
    ('Migration files', 'Flyway, Liquibase, Alembic and the tools of your framework all keep numbered files and a table of what has run.')])}
{lab('int to bigint without a break', 'Your table person has an id of the type int, and it will soon be full. Make a million rows and four customers that write all the time, with the program for the backfill as a pattern. Change the column visits to bigint without any customer waiting for longer than 50 ms: a new column, a trigger that writes both, a backfill in portions, a CHECK in two steps, and an exchange of the names in one short transaction with lock_timeout. Note the longest wait in each step. Then start a report that keeps a transaction open for a minute, and repeat the exchange. At the end take everything back up to the step before the exchange, while the customers go on writing.')}
{grow('Read the last ten migrations of your team and mark each line as a sign, a walk or a new shelf.', 'Add a check to your pipeline that refuses ALTER TABLE without lock_timeout and CREATE INDEX without CONCURRENTLY.', 'Move a small real table to another server with logical replication, turn the direction round, and come back.')}
<h3>The migration is not over when it works</h3>
<p>After the switch everybody is relieved, and the old table stays. It is backed up every night, somebody finds it in two years and believes in it, and a forgotten report still reads from it. The last step brings no applause, and still it is the one that ends the work. Put its date into the calendar on the first day, together with the name of the person who will do it.</p>
<p>Prove it twice, switch in one short breath, keep the old home in step for a while, and then really give back the key.</p>
''', kw=['verification', 'checksum', 'shadow read', 'cutover', 'reverse replication', 'Stripe', 'Scientist', 'Merkle tree', 'migration files', 'rollback plan'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Six steps</b>: add, write both, copy, read the new one, write only the new one, drop.',
    '<b>The door closes</b> on the day on which the old place is no longer complete, and not only when it is deleted.',
    '<b>The queue</b>: a waiting ALTER TABLE stops all who come after it. Always set lock_timeout, and try again.',
    '<b>Sign, walk or new shelf</b>: ask of each command whether it only changes the catalog, reads all rows or writes them anew.',
    '<b>Gentle ways</b>: NOT VALID and then VALIDATE, CREATE INDEX CONCURRENTLY, a second column in place of a new type.',
    '<b>Backfill</b>: write both first, small portions along the key, a bookmark, a brake, only empty rows, and a count at the end.',
    '<b>Two stores</b>: dual writes drift apart without an error. Copying the log keeps one order.',
    '<b>Switch</b>: shut the door, let the rest arrive, compare, set the counters, switch, and let the old home follow.'],
    'Next: what if a whole region is lost.')}
{files('Two tasks: plan the portions of a backfill, and find rows that differ.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does expand and contract mean?', ['Make the table larger and then smaller', 'Add the new beside the old, use both for a while, then remove the old', 'Copy the database to a larger server', 'Compress old rows'], 1, 'Think of the two ovens.', 'Each step leaves something that works for old and new programs. The size of the table or the server has nothing to do with it, and compression is another subject.')
K.quiz('e', 'Why should a backfill work in small portions?', ['It is quicker', 'Locks last until the commit, so small portions set rows free soon', 'SQL allows only small updates', 'To save disk space for ever'], 1, 'How long did the customer wait for his finished row?', 'A small transaction holds few locks for a short time. As a whole it takes longer, as the program shows. SQL has no such limit, and the final size of the table is about the same.')
K.quiz('e', 'What is a dual write?', ['A write that is repeated after an error', 'The program writes the same change to two stores', 'Two rows in one transaction', 'A write to disk and to the log'], 1, 'Two notebooks for one waiter.', 'Two stores without a common transaction get the change one after the other. Repeating is a retry. Two rows in one transaction are safe, and so is the log, because one database takes care of it.')
K.quiz('e', 'Which lock do most forms of ALTER TABLE take in Postgres?', ['None', 'One that only stops writers', 'ACCESS EXCLUSIVE, which stops readers as well', 'A lock on one row'], 2, 'It gets along with nobody.', 'It is the default unless the manual says otherwise. A lock that only stops writers is what a plain CREATE INDEX takes. Row locks belong to UPDATE and DELETE.')
K.quiz('m', 'An ALTER TABLE needs one millisecond of work. Why did customers wait for 1.6 seconds?', ['The disk was slow', 'It waited for an open transaction, and the customers waited behind it', 'A million rows were rewritten', 'The customers used the wrong index'], 1, 'The man with the piano.', 'A report held a harmless lock. The change queued behind it, and all later readers queued behind the change. No row was rewritten, and disk and index had nothing to do with it.')
K.quiz('m', 'Which command writes the whole table anew?', ['ADD COLUMN level int DEFAULT 1', 'ADD COLUMN code uuid DEFAULT gen_random_uuid()', 'DROP COLUMN', 'ADD CONSTRAINT ... NOT VALID'], 1, 'In which case does each row need a value of its own?', 'A random default gives each row another value, so all rows must be written. A fixed one is noted once in the catalog. A dropped column is only hidden, and NOT VALID does not even read the rows.')
K.quiz('m', 'When must the program begin to write both columns?', ['After the backfill', 'Before the backfill', 'When the old column is dropped', 'It does not matter'], 1, 'What happens to rows that are added during the copying?', 'If both are written first, no new row can be without a value, and the rest only becomes smaller. After the backfill all rows of the meantime would be missing.')
K.quiz('m', 'What does VALIDATE CONSTRAINT bring, compared with a rule that is checked at once?', ['It checks fewer rows', 'It checks all rows while others can go on reading and writing', 'It needs no reading', 'It repairs wrong rows'], 1, 'The walk along the shelves with the door open.', 'The same rows are read with a weaker lock. It neither saves the reading nor repairs anything. If it finds a wrong row, it fails, and you correct the row and try again.')
K.quiz('h', 'After which step can the oldest program no longer come back without a loss?', ['Copying the old rows', 'Reading the new column while both are written', 'Writing only the new column', 'Only after the old column is dropped'], 2, 'When does the old column stop being complete?', 'From then on new rows have no value in the old column. As long as both are written, everything is there, no matter which one is read. Dropping makes the loss total, but it began a step earlier.')
K.quiz('h', 'A backfill reads names into the program, calculates, and writes them back. Some customers see an old name again. What is the best repair?', ['A larger portion', 'Write only if the target is still empty or unchanged, in the same command', 'A longer pause', 'Run the job at night'], 1, 'A thing was read, time went by, and it was used.', 'The condition is checked at the moment of writing, so an old value bounces off. Other sizes, pauses or hours make the meeting rarer and do not prevent it.')
K.quiz('h', 'You have moved a table to a new Postgres 16 server by logical replication. All rows are equal. The first insert after the switch fails with a duplicate key. Why?', ['The copy was not finished', 'The counter for new numbers was not copied', 'The index is damaged', 'Two customers bought at the same moment'], 1, 'What did the program set in its fourth point?', 'Rows are copied, counters are not, so the new server begins at 1 again. The equal rows show that the copy was complete. The index is doing its job, and a race would not hit the first insert.')
K.quiz('x', 'Two stores are fed by dual writes. Each write is repeated until it succeeds. Can the stores still differ for ever?', ['No, because each write arrives at some time', 'Yes, because two changes of the same row can arrive in different orders', 'Only if a store loses data', 'Only if the clocks differ'], 1, 'Go through the six orders once more.', 'Repeating cures the crash and not the race. Two of the six orders end apart although every write succeeded. It needs one place that decides the order, or version numbers with which the store refuses older values. Lost data and clocks are not needed for it.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'A table has 60 million rows. The job copies 5,000 rows per portion. How many portions are there?', '12000', 'Divide.', ['60 million is 60,000 thousands.', '5,000 is 5 thousands.', eq('12,000 portions')], check=12000)
K.calc('e', 'Each of 12,000 portions takes 30 ms and is followed by a pause of 70 ms. How many minutes does the job take?', '20', 'Work and pause together.', ['30 + 70 = 100 ms = 0.1 s.', '12,000 × 0.1 = 1,200 s.', eq('1,200 ÷ 60 = 20 minutes')], check=20)
K.calc('m', 'A report holds a table for 45 seconds. Your ALTER TABLE arrives 15 seconds after its start and waits without a limit. 80 readers per second come. How many are waiting when the report ends?', '2400', 'From when on does anyone have to wait?', ['The change waits from second 15 to second 45, that is 30 seconds.', 'All readers of this time wait behind it.', eq('30 × 80 = 2,400')], check=2400)
K.calc('m', 'A rewrite of a table with 1 million rows takes 1.5 seconds. How many minutes would 400 million rows take at the same pace?', '10', 'It grows with the number of rows.', ['400 million are 400 times as many rows.', '400 × 1.5 = 600 seconds.', eq('600 ÷ 60 = 10 minutes')], check=10)
K.calc('m', 'A customer may wait for at most 40 ms. Updating one row takes 0.01 ms in quiet times, and at noon everything is twice as slow. How many rows may a portion have?', '2000', 'Count with the slow time.', ['At noon one row takes 0.01 × 2 = 0.02 ms.', 'The portion must be over within 40 ms.', eq('40 ÷ 0.02 = 2,000 rows')], check=2000)
K.calc('h', 'Two copies of a table with 1,024 rows differ in exactly one row. You compare the sum of the whole and cut the range in half each time, always comparing both halves. How many sums do you compare?', '21', 'How often can 1,024 be halved?', ['1,024 = 2<sup>10</sup>, so there are 10 rounds after the first sum.', 'Each round compares 2 halves.', eq('1 + 10 × 2 = 21')], check=21)
K.calc('h', 'The new server follows the old one with 300 changes per second of spare power beyond the daily load. The first copy took 2 hours, in which 540 changes per second piled up in the log. While it catches up, new changes go on arriving and are handled as well. How many hours does the catching up take? (one decimal)', '3.6', 'The pile divided by the spare power.', ['Pile: 7,200 × 540 = 3,888,000 changes.', 'Spare power: 300 per second.', eq('3,888,000 ÷ 300 = 12,960 s = 3.6 hours')], check=3.6, tol=0.05)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('portion', 'm', 'One portion of a backfill',
         '<p>Write <code>portion(rows, last, size)</code>. rows is a list of dictionaries with <code>id</code>, <code>name</code> and <code>full</code>, sorted by id. full is None if the new column is empty. Take the next size rows whose id is larger than last, in this order, whether they are filled or not. In these rows fill <code>full</code> with <code>name</code>, but only where it is None. Return a tuple (number of rows that you filled, id of the last row that you looked at). If there are no more rows, return (0, None).</p>',
         '''
def portion(rows, last, size):
    # your code here
    return 0, None
''', [("portion([{'id': 1, 'name': 'a', 'full': None}, {'id': 4, 'name': 'b', 'full': None}, {'id': 9, 'name': 'c', 'full': None}], 0, 2)", (2, 4)), ("portion([{'id': 1, 'name': 'a', 'full': 'A new'}, {'id': 4, 'name': 'b', 'full': None}], 0, 2)", (1, 4)), ("portion([{'id': 1, 'name': 'a', 'full': 'x'}, {'id': 4, 'name': 'b', 'full': 'y'}, {'id': 9, 'name': 'c', 'full': None}], 0, 2)", (0, 4)), ("portion([{'id': 1, 'name': 'a', 'full': None}], 1, 2)", (0, None)), ("(lambda t: (portion(t, 0, 5), t[0]['full']))([{'id': 3, 'name': 'old', 'full': 'Asha'}])", ((0, 3), 'Asha'))],
         '''
def portion(rows, last, size):
    part = [row for row in rows if row["id"] > last][:size]
    if not part:
        return 0, None
    filled = 0
    for row in part:
        if row["full"] is None:
            row["full"] = row["name"]
            filled += 1
    return filled, part[-1]["id"]
''', 'Choose the part first, then look at each row of it.', '<p>The third test is the trap. Both rows of the portion are already filled, so the number is 0, but the job is not finished. Whoever stops at zero filled rows never reaches row 9. The end is reached only when there are no rows after the bookmark. The last test checks that a value written by a customer is not covered. Note that the ids have gaps, so you must not compute the next range as last plus size.</p>')
K.assign('ranges', 'h', 'Find the rows that differ',
         '<p>Write <code>differing(old, new, low, high)</code>. old and new are dictionaries from id to value. Look at the ids from low up to but not including high. Return a tuple: the sorted list of ids at which the two differ (a missing row counts as None), and the number of range comparisons that you made. Compare the whole range first. If it is equal, you are done. If it differs and holds one id, you have found one. Otherwise cut at <code>(low + high) // 2</code> and do the same with both halves. You may compare ranges directly instead of using sums.</p>',
         '''
def differing(old, new, low, high):
    # your code here
    return [], 0
''', [("differing({1: 'a'}, {1: 'a'}, 0, 8)", ([], 1)), ("differing({1: 'a'}, {1: 'b'}, 0, 8)", ([1], 7)), ("differing({}, {5: 'x', 6: 'y'}, 0, 8)", ([5, 6], 9)), ("differing({3: 'a'}, {}, 3, 4)", ([3], 1)), ("differing({n: n for n in range(1024)}, {n: n for n in range(1024) if n != 700}, 0, 1024)", ([700], 21))],
         '''
def differing(old, new, low, high):
    if all(old.get(n) == new.get(n) for n in range(low, high)):
        return [], 1
    if high - low == 1:
        return [low], 1
    middle = (low + high) // 2
    left, a = differing(old, new, low, middle)
    right, b = differing(old, new, middle, high)
    return left + right, a + b + 1
''', 'Write it as a function that calls itself for both halves and adds up the numbers.', '<p>Equal ranges cost one comparison, whatever their size. That is the whole gain. One damaged row among 1,024 costs 21, which is one for the whole and two for each of ten rounds. The third test shows that neighbours share most of the way. Between two real servers each comparison is a question that returns only a sum, so the rows themselves stay where they are.</p>')

K.must('Order', 'Add, write both, copy, read new, write only new, drop. The way back closes at write only new.')
K.must('Queue', 'A waiting ALTER TABLE blocks all later readers. SET lock_timeout, then try again.')
K.must('Kinds of change', 'Catalog only, read all rows, write all rows. Separate promise and check with NOT VALID and VALIDATE.')
K.must('Backfill', 'Small portions along the key, bookmark, brake, only empty rows, count the differences at the end.')
K.must('Two stores', 'Dual writes: 2 of 6 orders end apart. Follow the log of the old store and switch with the door shut.')

T = K.topic(
    slug='sd-data-migrations', topic='sd-data-migrations', step=(1, 'See it and change it safely', 'sd-p1', 'How you see what a running system does, how much failure you allow, and how you change code, settings and data without hurting anyone.', 'Advanced'),
    title='Changing data while the system runs', short='Data migrations', badge='7.4', minutes=160,
    lead='A program can be taken back, data cannot. How to change the shape or the home of your data while customers keep writing. Six steps with an open way back, the queue in front of an ALTER TABLE on a real Postgres, thirteen commands measured on a million rows, a backfill that nobody notices, dual writes against the log, and a move to another server with a pause of less than half a second.',
    desc='zero downtime migration, expand and contract, ALTER TABLE, ACCESS EXCLUSIVE, lock queue, lock_timeout, NOT VALID, VALIDATE CONSTRAINT, CREATE INDEX CONCURRENTLY, table rewrite, backfill, keyset, dual write, CDC, logical replication, sequence, checksum, shadow read, cutover, gh-ost, Stripe online migrations',
    summary='Expand and contract with a way back, lock queues and cheap or costly changes measured on real Postgres, batched backfills, dual writes against CDC, and a proven switch to another server.',
    keywords=['data migration', 'expand and contract', 'ALTER TABLE lock', 'backfill', 'dual write', 'logical replication', 'zero downtime', 'cutover'],
    recap='<p>Keep the old place complete until you are sure, never wait in the door of a table, copy in small portions, and let one store decide the order.</p>',
    added='2026-12-25')
