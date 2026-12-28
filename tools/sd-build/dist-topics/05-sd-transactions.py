# Distributed systems theory 4.5: transactions under concurrency and across machines. Checked against the PostgreSQL 16
# documentation (transaction isolation, table of phenomena, the class and value example, error 40001, PREPARE TRANSACTION,
# pg_prepared_xacts, max_prepared_transactions), Berenson, Bernstein, Gray, Melton, O'Neil, O'Neil, "A Critique of ANSI SQL
# Isolation Levels", SIGMOD 1995, Ports and Grittner, "Serializable Snapshot Isolation in PostgreSQL", VLDB 2012 (two adjacent
# read-write antidependencies, the last one commits first, SIREAD locks, false positives, less than 7 percent, doctors example),
# the Jepsen report on PostgreSQL 12.3 (12 June 2020), Peng and Dabek, "Large-scale
# Incremental Processing Using Distributed Transactions and Notifications", OSDI 2010 (Percolator), the TiKV text about it, and
# Corbett and others, "Spanner", OSDI 2012. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from pykit import chapter, run, files, grow
from coreaikit import recap
from sdkit import see, real, pg, story, field, setup, lab

chapter('sd-transactions')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('percolator', r'''
# Transactions over a plain key value store. No coordinator remembers anything, the cells remember it all.
class Store:
    """Each key has three columns: data (by start time), lock, and write (commit time -> start time)."""
    def __init__(self):
        self.data, self.lock, self.write, self.clock = {}, {}, {}, 0

    def now(self):                             # the oracle: every number once, always larger
        self.clock += 1
        return self.clock

    def get(self, key, at):
        if key in self.lock and self.lock[key][0] <= at:
            self.clean(key)                    # somebody left a lock behind, find out what became of it
        times = [c for c in self.write.get(key, {}) if c <= at]
        return self.data[key, self.write[key][max(times)]] if times else None

    def clean(self, key):
        start, primary = self.lock[key]
        done = [c for c, s in self.write.get(primary, {}).items() if s == start]
        if done:                               # the primary was committed: roll forward
            self.write.setdefault(key, {})[done[0]] = start
            print(f"   (a reader finishes {key} for a dead client)")
        else:                                  # not committed: take everything back
            print(f"   (a reader takes back the lock on {key})")
            if self.lock.get(primary, (0,))[0] == start:
                del self.lock[primary]
        self.lock.pop(key, None)

class Client:
    def __init__(self, store):
        self.s, self.start, self.new = store, store.now(), {}

    def commit(self, dies=None):
        keys = list(self.new)
        for k in keys:                         # phase 1: lock and write, but nobody sees it
            newer = any(c > self.start for c in self.s.write.get(k, {}))
            if newer or k in self.s.lock:
                for u in keys:
                    if self.s.lock.get(u, (0,))[0] == self.start:
                        del self.s.lock[u]
                return "conflict, try again"
            self.s.lock[k] = (self.start, keys[0])
            self.s.data[k, self.start] = self.new[k]
        if dies == "before":
            return "client dies before the commit point"
        at = self.s.now()
        for i, k in enumerate(keys):           # phase 2: the first key decides everything
            self.s.write.setdefault(k, {})[at] = self.start
            del self.s.lock[k]
            if i == 0 and dies == "after":
                return "client dies right after the commit point"
        return f"committed at {at}"

s = Store()
def transfer(amount, dies=None):
    t = Client(s)
    a, b = s.get("asha", t.start), s.get("bilal", t.start)
    t.new = {"asha": a - amount, "bilal": b + amount}
    return t.commit(dies)
def look():
    at = s.now()
    return f"asha {s.get('asha', at)}, bilal {s.get('bilal', at)}"

first = Client(s); first.new = {"asha": 100, "bilal": 100}
print("open accounts:", first.commit(), "|", look())
print("transfer 30:  ", transfer(30), "|", look())
print("transfer 20:  ", transfer(20, "before")); print("  ", look())
print("transfer 10:  ", transfer(10, "after")); print("  ", look())
x, y = Client(s), Client(s)
x.new, y.new = {"asha": 1}, {"asha": 2}
print("two at once:  ", x.commit(), "and", y.commit())
''', long=True)

K.code('spanner', r'''
# Two shards, stamps from honest clocks, and a reader who wants one moment everywhere.
E_MS = 4                                       # each clock may be wrong by this much

class Shard:
    def __init__(self, name, value):
        self.name, self.versions, self.prepared, self.last = name, [(0, value)], None, 0

    def prepare(self, now, value):
        """Promise, and name a stamp that is later than everything this shard has given out."""
        self.last = max(self.last, now) + 1
        self.prepared = (self.last, value)
        return self.last

    def commit(self, stamp):
        self.versions.append((stamp, self.prepared[1]))
        self.prepared, self.last = None, max(self.last, stamp)

    def read(self, at):
        if self.prepared and self.prepared[0] <= at:
            return None                        # something may still get a stamp before this moment
        return [v for stamp, v in self.versions if stamp <= at][-1]

delhi, london = Shard("delhi", 100), Shard("london", 100)
true = 1000                                    # nobody knows this number exactly
p1, p2 = delhi.prepare(true + 2, 70), london.prepare(true - 3, 130)
print("proposed stamps: delhi", p1, " london", p2)
latest = true + 3 + E_MS                       # the coordinator's clock is 3 ms ahead, plus the error
stamp = max(p1, p2, latest)
print("commit stamp:", stamp)
print("a reader asks for the moment 1005 now:", delhi.read(1005), london.read(1005), "(both must wait)")
while true + 3 - E_MS <= stamp:                # commit wait
    true += 1
print("answer to the client at true time", true, "after waiting", true - 1000, "ms")
delhi.commit(stamp), london.commit(stamp)
for at in (999, 1006, 1007, 1020):
    a, b = delhi.read(at), london.read(at)
    print(f"read at {at}: delhi {a:3d}  london {b:3d}  sum {a + b}")
''', long=True)

LEVELS = r'''
# Five accidents, played at all levels on a real Postgres. Which ones are possible, and what stops the others?
import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres user=postgres host=127.0.0.1")
LEVELS = ["READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"]


def number(c, sql):
    return c.execute(sql).fetchone()[0]


def dirty_read(a, b):
    a.execute("UPDATE account SET money = 0 WHERE name = 'asha'")
    seen = number(b, "SELECT money FROM account WHERE name = 'asha'")
    a.rollback()
    return seen == 0


def second_look(a, b):
    first = number(b, "SELECT money FROM account WHERE name = 'asha'")
    a.execute("UPDATE account SET money = 50 WHERE name = 'asha'")
    a.commit()
    return number(b, "SELECT money FROM account WHERE name = 'asha'") != first


def phantom(a, b):
    first = number(b, "SELECT count(*) FROM account")
    a.execute("INSERT INTO account VALUES ('chen', 10)")
    a.commit()
    return number(b, "SELECT count(*) FROM account") != first


def lost_update(a, b):
    x = number(a, "SELECT money FROM account WHERE name = 'asha'")
    y = number(b, "SELECT money FROM account WHERE name = 'asha'")
    a.execute("UPDATE account SET money = %s WHERE name = 'asha'", (x + 10,))
    a.commit()
    b.execute("UPDATE account SET money = %s WHERE name = 'asha'", (y + 10,))
    b.commit()
    return number(a, "SELECT money FROM account WHERE name = 'asha'") != 120


def write_skew(a, b):
    """Rule: both accounts together never below 0. Each one checks the sum and then takes 150 from its own account."""
    total = "SELECT sum(money) FROM account"
    fine_a, fine_b = number(a, total) >= 150, number(b, total) >= 150
    if fine_a:
        a.execute("UPDATE account SET money = money - 150 WHERE name = 'asha'")
    if fine_b:
        b.execute("UPDATE account SET money = money - 150 WHERE name = 'bilal'")
    a.commit()
    b.commit()
    return number(a, total) < 0


setup = psycopg.connect(DSN, autocommit=True)
accidents = [dirty_read, second_look, phantom, lost_update, write_skew]
print(f"{'':17s}" + "".join(f"{f.__name__:>13s}" for f in accidents))
for level in LEVELS:
    row = []
    for accident in accidents:
        setup.execute("DROP TABLE IF EXISTS account")
        setup.execute("CREATE TABLE account (name text PRIMARY KEY, money int)")
        setup.execute("INSERT INTO account VALUES ('asha', 100), ('bilal', 100)")
        a, b = (psycopg.connect(DSN) for _ in "ab")
        for c in (a, b):
            c.execute("SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL " + level)
            c.commit()
        try:
            row.append("happens" if accident(a, b) else "no")
        except psycopg.errors.SerializationFailure:
            row.append("refused")
        a.close(), b.close()
    print(f"{level:17s}" + "".join(f"{r:>13s}" for r in row))
'''

DOCTORS = r'''
# At least one doctor must be on call. Two doctors go home at the same moment.
import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres user=postgres host=127.0.0.1")
db = psycopg.connect(DSN, autocommit=True)


def night(level):
    db.execute("DROP TABLE IF EXISTS doctor")
    db.execute("CREATE TABLE doctor (name text PRIMARY KEY, on_call boolean)")
    db.execute("INSERT INTO doctor VALUES ('Asha', true), ('Bilal', true)")
    asha, bilal = psycopg.connect(DSN), psycopg.connect(DSN)
    print(level)

    def begin(c):
        c.execute("BEGIN ISOLATION LEVEL " + level)

    def go_home(c, name):
        """The last lines of the program. Returns False if the database refuses."""
        try:
            c.execute("UPDATE doctor SET on_call = false WHERE name = %s", (name,))
            c.execute("COMMIT")
            print(f"   {name} goes home, COMMIT ok")
            return True
        except psycopg.errors.SerializationFailure as e:
            c.execute("ROLLBACK")
            print(f"   {name}: ERROR {e.sqlstate}: {e.diag.message_primary}")
            return False

    def how_many(c, name):
        n = c.execute("SELECT count(*) FROM doctor WHERE on_call").fetchone()[0]
        print(f"   {name} counts {n} doctors on call")
        return n

    for c in (asha, bilal):
        c.autocommit = True                    # we write BEGIN and COMMIT ourselves
        begin(c)
    if how_many(asha, "Asha") >= 2 and how_many(bilal, "Bilal") >= 2:
        go_home(asha, "Asha")
        if not go_home(bilal, "Bilal"):
            begin(bilal)                       # try again from the start, with a fresh look
            if how_many(bilal, "Bilal") < 2:
                print("   Bilal stays")
                bilal.execute("COMMIT")
    left = [r[0] for r in db.execute("SELECT name FROM doctor WHERE on_call")]
    print("   on call tonight:", ", ".join(left) or "NOBODY")
    asha.close(), bilal.close()


night("REPEATABLE READ")
night("SERIALIZABLE")
'''

PRICE = r'''
# What does strictness cost? Eight workers move people on and off call, with and without a net.
import os
import random
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres user=postgres host=127.0.0.1")
WARDS, WORKERS, ROUNDS = 40, 8, 250            # 40 busy wards, two people in each
db = psycopg.connect(DSN, autocommit=True)


def worker(level, apart, seed, count):
    rnd, c = random.Random(seed), psycopg.connect(DSN, autocommit=True)
    c.execute("SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL " + level)
    for _ in range(ROUNDS):
        ward, person = rnd.randrange(WARDS) * apart, rnd.randrange(2)
        while True:
            try:
                with c.transaction():
                    rows = dict(c.execute("SELECT person, on_call FROM duty WHERE ward = %s", (ward,)).fetchall())
                    if rows[person] and sum(rows.values()) == 1:
                        break                  # the last one has to stay
                    c.execute("UPDATE duty SET on_call = %s WHERE ward = %s AND person = %s", (not rows[person], ward, person))
                break
            except psycopg.errors.SerializationFailure:
                count["again"] += 1
    c.close()


for level, apart in (("REPEATABLE READ", 1), ("SERIALIZABLE", 1), ("SERIALIZABLE", 500)):
    db.execute("DROP TABLE IF EXISTS duty")
    db.execute("CREATE TABLE duty (ward int, person int, on_call boolean, PRIMARY KEY (ward, person))")
    db.execute("INSERT INTO duty SELECT w, p, true FROM generate_series(0, %s) w, generate_series(0, 1) p", (WARDS * apart - 1,))
    db.execute("ANALYZE duty")
    empty, stop = set(), threading.Event()

    def watch():
        c = psycopg.connect(DSN, autocommit=True)
        while not stop.is_set():
            for (w,) in c.execute("SELECT ward FROM duty GROUP BY ward HAVING NOT bool_or(on_call)"):
                empty.add(w)
        c.close()

    count = {"again": 0}
    jobs = [threading.Thread(target=worker, args=(level, apart, s, count)) for s in range(WORKERS)]
    guard = threading.Thread(target=watch)
    guard.start()
    start = time.perf_counter()
    [j.start() for j in jobs]
    [j.join() for j in jobs]
    took = time.perf_counter() - start
    stop.set()
    guard.join()
    print(f"{level:15s} {WARDS * apart:5d} wards: {WORKERS * ROUNDS} changes in {took:4.1f} s, tried again {count['again']:4d} times, wards seen empty: {len(empty)}")
'''

TWOPHASE = r'''
# A transfer between two real Postgres servers, and a coordinator that dies at the worst moment.
import os
import shutil
import subprocess
import tempfile

import psycopg

BIN = os.environ.get("SD_PG_BIN", "/usr/lib/postgresql/16/bin")
PORT = dict(zip(("delhi", "london"), map(int, os.environ.get("SD_PG_PORTS", "5522 5523").split())))
AS = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []
home = tempfile.mkdtemp(prefix="pg-two-", dir="/tmp")
os.chmod(home, 0o777)


def tool(name, *args):
    subprocess.run([*AS, f"{BIN}/{name}", *args], cwd="/tmp", stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, check=True)


def connect(bank, **more):
    return psycopg.connect(host="127.0.0.1", port=PORT[bank], user="postgres", dbname="postgres", autocommit=True, **more)


def show(text):
    money = {b: connect(b).execute("SELECT money FROM account").fetchone()[0] for b in PORT}
    waiting = {b: [r[0] for r in connect(b).execute("SELECT gid FROM pg_prepared_xacts")] for b in PORT}
    print(f"{text}\n   money {money}, sum {sum(money.values())}, prepared {waiting}")


def vote(bank, change, name):
    """Phase 1. Do the work and promise. After this, the bank can no longer say no."""
    c = connect(bank)
    c.execute("BEGIN")
    c.execute("UPDATE account SET money = money + %s", (change,))
    c.execute(f"PREPARE TRANSACTION '{name}'")
    c.close()


try:
    for bank in PORT:
        tool("initdb", "-D", f"{home}/{bank}", "-U", "postgres", "-A", "trust")
        with open(f"{home}/{bank}/postgresql.auto.conf", "a") as f:
            f.write(f"port = {PORT[bank]}\nunix_socket_directories = '/tmp'\nmax_prepared_transactions = 10\n")
        tool("pg_ctl", "-D", f"{home}/{bank}", "-w", "-l", f"{home}/{bank}.log", "start")
        connect(bank).execute("CREATE TABLE account (money int CHECK (money >= 0))")
        connect(bank).execute("INSERT INTO account VALUES (100)")
    show("at the beginning")

    vote("delhi", -30, "t1"), vote("london", +30, "t1")
    show("both have promised, nothing is visible yet")
    for bank in PORT:
        connect(bank).execute("COMMIT PREPARED 't1'")
    show("both have carried it out")

    vote("london", +500, "t2")
    try:
        vote("delhi", -500, "t2")
    except psycopg.errors.CheckViolation:
        print("Delhi votes no, there is not enough money")
        connect("london").execute("ROLLBACK PREPARED 't2'")
    show("so London takes it back")

    decided = []                                # the log of the coordinator, on a disk in real life
    vote("delhi", -20, "t3"), vote("london", +20, "t3")
    decided.append("t3")                        # the moment of the decision
    connect("delhi").execute("COMMIT PREPARED 't3'")
    show("the coordinator dies after telling only Delhi")

    try:
        connect("london", options="-c lock_timeout=300").execute("UPDATE account SET money = money + 1")
    except psycopg.errors.LockNotAvailable as e:
        print("another customer in London:", e.diag.message_primary)
    tool("pg_ctl", "-D", f"{home}/london", "-w", "-m", "immediate", "-l", f"{home}/london.log", "restart")
    show("London crashes and starts again, and its promise is still there")

    for bank in PORT:                           # a new coordinator reads the log
        for (name,) in connect(bank).execute("SELECT gid FROM pg_prepared_xacts").fetchall():
            connect(bank).execute(("COMMIT" if name in decided else "ROLLBACK") + f" PREPARED '{name}'")
    show("a new coordinator reads the log and finishes")
finally:
    for bank in PORT:
        subprocess.run([*AS, f"{BIN}/pg_ctl", "-D", f"{home}/{bank}", "-m", "immediate", "stop"], cwd="/tmp",
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.rmtree(home, ignore_errors=True)
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('levels', 'Five accidents and four levels', f'''
<h3>The shared kitchen</h3>
<p>Four people share a kitchen. Each cooks well when he is alone. The trouble begins when two cook at the same time. One tastes a soup that the other is about to pour away. One looks into the fridge, sees three eggs, turns around to fetch a bowl, and finds two. One counts the plates for six guests while a seventh is being let in at the door. Nobody makes a mistake. Every recipe is right. Only the mixture is wrong.</p>
<p>The cooks are transactions, the kitchen is the database, and each accident has a name. In the chapter on database basics you saw one of them, the lost update, and three cures. Now we take all of them, in order, because the setting that protects you is chosen by knowing which accident it prevents. The kitchen has one advantage: the cooks see each other. A transaction never sees another one. It sees only the traces.</p>
<h3>The five accidents</h3>
<p>The first is the dirty read. You read something that another transaction has written and not yet committed. If it changes its mind, you have acted on something that never was. This is the soup that is poured away.</p>
<p>The second is the non-repeatable read. You read a row twice in one transaction and get two different values, because somebody committed a change in between. These are the eggs. The third is the phantom. You ask a question about many rows twice, such as how many guests there are, and the second time a new row fulfils the condition. The rows that you had read did not change. A new one appeared.</p>
<p>The fourth is the lost update. Two transactions read the same value, both calculate, both write, and the second overwrites the first. The fifth is the strangest: write skew. Two transactions read the same things and then write different things. Each one alone keeps a rule, and together they break it. The whole next lesson belongs to it.</p>
<h3>A snapshot</h3>
<p>Most of these accidents come from the world moving while you look at it. So let the world stand still. A database that keeps several versions of each row can give every transaction a picture of the moment at which it began. Whatever others commit later is invisible in this picture. This is called snapshot isolation. You know the versions from the lesson on MVCC. A reader does not block a writer and a writer does not block a reader, since they look at different versions.</p>
<p>A transaction may want to write a row that somebody else has changed since the picture was taken. Then the picture is out of date exactly where it matters. The database refuses, and the program starts again with a new picture. This removes the lost update.</p>
<h3>The same minute, three times</h3>
<p>Let us trace one small case by hand. Asha has 100 on her account. Transaction B wants to add 10. It reads at 9:00, thinks, and writes at 9:02. At 9:01 transaction A adds 10 as well and commits. After both, the account should hold 120.</p>
<p>At READ COMMITTED every statement sees the newest committed state. B read 100 at 9:00, so it calculates 110. When it writes at 9:02, the row holds the 110 of A. B writes its own 110 over it. The result is 110, and one deposit is gone. Nobody gets a message.</p>
<p>At REPEATABLE READ B has a picture of 9:00. It again calculates 110. Now it wants to write, and the database finds that the row was changed at 9:01, after the picture was taken. It stops B with an error. B begins again, takes a new picture, reads 110, and writes 120. The third way needs no higher level. If B sends one statement that says add 10 to whatever is there, the database takes the newest value under a lock, finds 110, and writes 120 at the first attempt.</p>
<p>Notice what differs. In the first case the loss is silent. In the second it is turned into an error that a program can answer. In the third there is no gap between reading and writing, so nothing can get in. Whenever you can close the gap, do that first.</p>
<h3>Let a real Postgres answer</h3>
<p>Tables about isolation levels are copied from book to book, and some of them are wrong for your database. So we ask the database itself. The program plays the five accidents with two real connections at each of the four levels and writes down what happened.</p>
{pg('levels', LEVELS, at(LEVELS, ('def dirty_read(a, b)', 'Each accident is a small play with two actors. It returns True if the accident happened.'), ('Rule: both accounts together', 'Each one checks a sum and changes only its own row.'), ('SET SESSION CHARACTERISTICS', 'All transactions of this connection run at this level.'), ('SerializationFailure', 'The error 40001. The database refuses in order to protect you.')), why='It plays with two real connections at once.')}
<p>Read the table line by line. A dirty read does not happen at any level, not even at READ UNCOMMITTED. The SQL standard allows it there, and Postgres treats this level like the next one. At READ COMMITTED, the normal setting, four of five accidents happen. At REPEATABLE READ the reads are stable, and the lost update is refused. The standard would still allow phantoms at this level, and Postgres does not have them, because it works with a snapshot. Only write skew is left. At SERIALIZABLE that is refused as well.</p>
<p>If you write the lost update differently, with SET money = money + 10 in one statement, it does not happen at READ COMMITTED either. The accident belongs to the combination of level and program. That is why the careful habits from the first chapter are worth so much: they work at every level.</p>
<h3>The names lie a little</h3>
<p>The four names come from the SQL standard of 1992, which describes the levels by the accidents they forbid. In 1995 Hal Berenson, Phil Bernstein, Jim Gray and three colleagues showed that these descriptions are not precise enough, and that an important level was missing: snapshot isolation. It has none of the accidents of the standard and is still not serializable. Because of this history, the same word means different things in different products. In Postgres, REPEATABLE READ is snapshot isolation. In other databases the level with the same name works with locks and behaves differently at the edges.</p>
{table(['Accident', 'In one sentence', 'Lowest level of Postgres without it'], [
    ['Dirty read', 'I saw something that was never committed', 'All levels'],
    ['Non-repeatable read', 'The same row, twice, was different', 'REPEATABLE READ'],
    ['Phantom', 'The same question found a new row', 'REPEATABLE READ'],
    ['Lost update', 'My write covered yours', 'REPEATABLE READ, with an error and a second try'],
    ['Write skew', 'Each kept the rule, both together broke it', 'SERIALIZABLE, with an error and a second try']])}
<p>To choose: stay at the normal level for single statements and for short programs that lock what they are going to change. Take REPEATABLE READ for reports that read many tables and must show one moment. Take SERIALIZABLE when a rule covers several rows and you cannot express it as a constraint.</p>
{field('isolation', [
    ['A report shows a sum that does not fit its own lines', 'Several statements at READ COMMITTED saw different moments. Run the report in one REPEATABLE READ transaction'],
    ['After changing the level, users see errors with the code 40001', 'That is the protection. Catch it and repeat the whole transaction from the first read'],
    ['A transaction stays open for hours', 'It holds its picture, so old versions cannot be removed. Set idle_in_transaction_session_timeout'],
    ['A team moves to another database and finds new errors', 'The names of the levels are the same and the behaviour is not. Run a program like this one']])}
<h3>A higher level is not a better program</h3>
<p>Some teams set the strictest level everywhere and forget the second half: someone must repeat the refused transactions. Without this, they have exchanged wrong data for error messages. Others stay at the normal level for years, trust in the word transaction, and have the accidents that you have just seen. Between them lies the sensible way. Know which of the five can hurt this piece of code, and choose what removes it.</p>
''', kw=['isolation level', 'dirty read', 'non-repeatable read', 'phantom', 'lost update', 'write skew', 'snapshot isolation', 'READ COMMITTED', 'REPEATABLE READ', 'SERIALIZABLE', 'MVCC'])

K.lesson('skew', 'Write skew: when everybody was right', f'''
<h3>Two doctors and a quiet evening</h3>
<p>A small hospital has a rule: at least one doctor must be on call. Tonight there are two, Asha and Bilal. Both feel ill. At half past eight Asha opens the program on her telephone. It counts two doctors on call. If she goes, one is left. She presses the button. At the same moment, in another room, Bilal opens the program. It counts two. If he goes, one is left. He presses the button. At nine an ambulance arrives, and nobody comes.</p>
<p>It is hard to find somebody to blame. Asha looked and decided correctly. So did Bilal. The program checked the rule both times. No row was overwritten, because each of them changed only his own. The database reports nothing unusual. In the hospital, somebody would have seen two people leaving at the door. In a database there is no door. This accident is called write skew, and the doctors have become its standard example.</p>
<h3>Why a snapshot does not help</h3>
<p>At REPEATABLE READ each transaction works on its own picture. In Asha's picture both are on call, and so it is in Bilal's. When I write a row, the database checks whether somebody else has changed this row. Asha writes the row of Asha, and Bilal writes the row of Bilal. Nothing is touched by both. For the database, these are two people working in different corners.</p>
<p>The rule, however, does not live in a row. It lives between the rows: the number of those who are on call. Each transaction destroys something that the other one had relied on, and neither writes anything at the place where the other one writes. That is the pattern to remember. Both read the same things, and each writes something else.</p>
{viz('sdskew')}
<p>Here is the same evening as a list, with the numbers that each of them has at each moment. At 8:30 Asha's picture says Asha yes, Bilal yes, count 2. At 8:30 Bilal's picture says the same. At 8:31 Asha writes no into her own row and commits. The truth is now Asha no, Bilal yes, count 1. Bilal's picture has not moved. It still says count 2. At 8:32 he writes no into his own row. The database looks at this row: nobody has touched it since 8:30, so there is no reason to refuse. The truth is now count 0.</p>
<p>The dangerous moment is 8:31. From then on Bilal's decision is based on something that is no longer true. If anybody told him, he would stay. So each cure does one of two things. It either prevents the change at 8:31 while Bilal is still deciding, or it notices the change before Bilal may commit.</p>
<p>Now play the four presets. In the first, Bilal works with an old picture until the end, and the rule is broken. In the second the database refuses him, and his second try counts one doctor and leaves everything as it is. In the third Asha has locked the rows that she counted, so Bilal waits and then counts correctly. In the last one they come one after the other, and the simple program is enough. This is why the accident never shows up in a test with one user.</p>
<h3>On a real server</h3>
{pg('doctors', DOCTORS, at(DOCTORS, ('BEGIN ISOLATION LEVEL', 'We write BEGIN and COMMIT ourselves, so that you see where the error comes.'), ('SELECT count(*) FROM doctor WHERE on_call', 'The rule is checked here, against the picture of this transaction.'), ('SET on_call = false WHERE name', 'Everybody changes only his own row.'), ('try again from the start', 'Repeat everything, including the check. Repeating only the UPDATE would be wrong.')), why='It needs two real transactions at the same time.')}
<p>At REPEATABLE READ both transactions count 2 and both get their COMMIT, and in the end nobody is on call. At SERIALIZABLE the first lines are the same. Then the database answers Bilal with the error 40001 and says that it could not serialize access because of read and write dependencies among transactions. The program begins again, counts 1, and Bilal stays. Look at the place at which the program repeats. It does not send the UPDATE again. It counts again, because the decision was based on the count. If you started the second try after the count, the accident would come back.</p>
<p>There is one more detail in the output. The first doctor was not disturbed. Asha pressed the button, and her COMMIT was accepted at both levels. The database never has to refuse both. It is enough to take one of them out, and the one who comes later is the natural choice, since the change of the other is already a fact. For the user this means a short delay. For the rule it means everything.</p>
<h3>The same pattern in ordinary products</h3>
<p>Hospitals are rare in our work, and the pattern is not. Two people book the same meeting room for overlapping hours. Each checks that there is no booking, and each inserts a new row. A customer has two accounts and may be below zero in one if the sum is positive, and he takes money from both at once. Two people choose the same user name, each after a check that it is free. A family has a limit of five devices, and the fifth and the sixth sign in together.</p>
<p>In three of these examples there is a further difficulty. The thing that would have to be locked does not exist yet. You cannot lock a booking that nobody has made. So FOR UPDATE, which locks the rows it finds, does not help when it finds none.</p>
{steps('Five ways out, from the simplest', [
    'A constraint. A unique index protects the user name. For overlapping hours Postgres has exclusion constraints. The database checks it at every level.',
    'One row that stands for the rule. Lock the row of the hospital, or the room, or the family, before you count. All who want to change something about it must pass this row.',
    'SELECT with FOR UPDATE on all rows that you counted, if they exist and nobody can add new ones.',
    'Write the rule into one place: a column on_call_count with CHECK (on_call_count > 0) that every change updates.',
    'SERIALIZABLE with a second try. It needs no idea about where the danger is, and all transactions that touch these data must use it.'])}
<p>The last half sentence is important. If one part of your program works at SERIALIZABLE and another one at READ COMMITTED, the second one is not included in the protection. The database can only find the dangerous patterns among those that take part.</p>
{table(['Situation', 'Good choice', 'Why'], [
    ['The rule fits into a constraint', 'Constraint', 'Short, quick, and nobody can forget it'],
    ['The rule belongs to one thing, such as a room', 'Lock the row of this thing', 'Easy to understand, and only this room waits'],
    ['Many rules over many rows', 'SERIALIZABLE with a second try', 'You do not have to find every danger yourself'],
    ['The rule covers several databases', 'None of these alone', 'The second half of this chapter']])}
<p>To choose, go from top to bottom. A constraint is the best friend that you have, because it also protects against the program that a colleague will write next year.</p>
{field('broken rules', [
    ['The table contains a state that the program forbids', 'Look for two transactions with nearly the same time that read the same and wrote different rows'],
    ['The check is in the program, and the logs show that it passed', 'Both checks were right for their own picture. The gap is between check and commit'],
    ['FOR UPDATE was added, and it still happens', 'The question found no rows, so nothing was locked. Lock a row that always exists']])}
<h3>It is not about being careful</h3>
<p>Programmers who hear of write skew for the first time look for the careless line. There is none. You can read the program of the doctors ten times and find nothing. The fault lies in the assumption that what I have read is still true when I write. In a system with many users this is a claim, and somebody has to guarantee it: a lock, a constraint, or the database itself. How the database can do this without making everybody wait is the subject of the next lesson.</p>
''', kw=['write skew', 'on call doctors', 'snapshot isolation', 'serialization failure', '40001', 'FOR UPDATE', 'materialising conflicts', 'exclusion constraint', 'unique index'])

K.lesson('ssi', 'Serializable without waiting', f'''
<h3>The detective with the string</h3>
<p>In old films the detective has a board with photographs and red strings between them. A string means: this one must have been in the house before that one. If he can walk along the strings and comes back to the photograph at which he started, somebody has lied, because nobody can have been there before himself.</p>
<p>A database can do the same with transactions. The photographs are transactions, and a string is an arrow with the meaning: must have come before. If there is no circle, one can put all of them into a row, and the result is the same as if they had run in this sequence. That is exactly what serializable means. If there is a circle, no such sequence exists, and one transaction must be taken out. The detective works after the crime. The database wants to act before it, and that makes the matter more interesting.</p>
<h3>The old way: everybody locks</h3>
<p>For decades serializability was built with locks. Whoever reads a row puts a shared lock on it, whoever writes takes an exclusive one, and all locks are kept until the end. This is called strict two phase locking. It has two phases, one of collecting locks and one of giving them back, and nothing to do with two phase commit. It is right. But now readers block writers and writers block readers. A long report stops the shop, and two transactions that wait for each other must be found and separated. Many people turned the strictest level off for this reason and never came back.</p>
<h3>Where the arrows come from</h3>
<p>The new way lets everybody work on his own snapshot without waiting and only takes notes. Consider the doctors. Asha has read the row of Bilal and saw on call. Bilal changes this row, and Asha did not see the change. So, in any sequence one after the other, Asha must have come before Bilal. This is one arrow. Bilal has read the row of Asha as well and did not see her change. So Bilal must have come before Asha. This is the second arrow, and the circle is closed.</p>
<p>This kind of arrow, from the one who read something old to the one who wrote something new, is the important one. It is called a read-write antidependency. In the animation it is dashed. There are also arrows from a transaction to a later one that saw its result, and these are drawn as full lines.</p>
{viz('sdssi')}
<h3>A pattern instead of a circle</h3>
<p>To look for circles among thousands of transactions would be expensive. Researchers found a shortcut. In every circle that can arise under snapshots, there are two dashed arrows directly one after the other, and the transaction at the end of the second one was the first of the three to commit. So it is enough to look for this small pattern. If it appears, one transaction is refused.</p>
<p>The price is a false alarm now and then. The third preset shows it. T1 must come before T2, and T2 before T3. That is a simple row and no circle at all. But the pattern is there, so T2 is refused. Nothing bad happens. The transaction tries again and passes. The database has exchanged some useless repetitions for a check that costs little.</p>
<p>This method is called serializable snapshot isolation, SSI. Postgres has had it since version 9.1, and Dan Ports and Kevin Grittner described in 2012 how it was built. To know who has read what, the database keeps special marks, called SIREAD locks. The name is unfortunate, because they do not lock anything. Nobody ever waits for them. The authors measured a cost of less than 7 percent compared with plain snapshots in their tests.</p>
<h3>What it costs on our server</h3>
<p>The next program puts it under pressure. There are 40 wards with two people in each. Eight workers pick a ward and a person at random and change whether he is on call, but never let the last one go. A watcher looks for empty wards all the time. The third run is like the second, with one difference: the table contains 20,000 wards, and the 40 busy ones are spread over it.</p>
{pg('price', PRICE, at(PRICE, ('dict(c.execute("SELECT person, on_call', 'The check reads both people of the ward.'), ('count["again"] += 1', 'Refused, so again from the beginning, with a new look.'), ('HAVING NOT bool_or(on_call)', 'Finds the wards in which nobody is on call.'), ('for level, apart in', 'The third run has a large table, in which the busy wards lie far apart.')), title='price.py', why='It uses eight connections at the same time.')}
<p>With plain snapshots it is quick, and in 20 of the 40 wards the watcher found nobody on call at some moment. At SERIALIZABLE this never happens. But look at the second line: 4,109 repetitions for 2,000 changes. This is far more than the doctors could cause. The reason is the size of the marks. The whole table has 80 rows and fits into one page, so Postgres reads it from beginning to end each time. Everybody has then read everything, and every change is in conflict with everybody.</p>
<p>In the third run the table is large. Now each question uses the index and touches only its own small part, and the repetitions fall to 92. The same 40 wards, the same workers, the same strictness. So the strictest level likes good indexes and short transactions, and a test on a tiny table says little about production. If you run the program yourself, your numbers will be different, since it depends on chance who meets whom.</p>
<h3>The loop around the transaction</h3>
<p>Whoever uses this level needs a loop. Begin, read, decide, write, commit. On the error 40001 roll back and start from the very first line. After several failures wait for a short random time and give up after some attempts. Three things do not belong inside this loop: sending an email, calling a payment service, and anything else that cannot be taken back. They would happen again with every attempt. Do them after the commit.</p>
{steps('Four habits that keep the strict level cheap', [
    'Keep transactions short. Each open one is a possible partner for a conflict.',
    'Declare transactions that only read as READ ONLY. Postgres can then drop its marks early.',
    'Look at the plans. A sequential scan reads everything and is in conflict with everybody.',
    'Watch the share of repetitions like any other number, and find out which pair of transactions meets most often.'])}
{story('A circle that should not have been there', 'Jepsen report on PostgreSQL 12.3, 12 June 2020', '<p>You met this report in the chapter on consistency. Now you can read its central sentence. The test found cycles with two read-write dependencies among transactions that had all been committed at SERIALIZABLE. That is our picture with the dashed arrows, on a healthy server and without any failure. The reason was a mistake in the code that remembers dependencies in a rare combination of an update and another transaction, and it had been there since the level was introduced in 2011. The report also states in passing that REPEATABLE READ in Postgres is really snapshot isolation. A correct theory does not protect against a wrong line of code, and a test with arrows can find it.</p>', 'https://jepsen.io/analyses/postgresql-12.3')}
{table(['', 'Two phase locking', 'SSI'], [
    ['Who waits', 'Readers and writers for each other', 'Only writers of the same row'],
    ['Who is refused', 'One of two that block each other', 'One in a dangerous pattern, sometimes without need'],
    ['Good when', 'Conflicts are frequent and repeating is expensive', 'Conflicts are rare and reads are many'],
    ['The program needs', 'A second try after a deadlock', 'A second try after 40001']])}
<p>To choose: this is mostly decided by your database. In Postgres you get SSI. In a product with locks, keep transactions very short. If the same few rows are changed all the time, neither is pleasant, and a lock on one row that everybody takes first is the calmest solution.</p>
<h3>Serializable does not mean one after the other</h3>
<p>The word sounds like a queue, and many people avoid the level because they imagine a queue. In our third run eight workers were busy at the same time. Nobody stood in line. The promise is about the result: it is a result that a queue could have produced. How the database gets there is its own business, and it refuses only when no queue in the world could explain what has happened.</p>
''', kw=['serializable snapshot isolation', 'SSI', 'antidependency', 'dependency cycle', 'SIREAD', 'two phase locking', 'retry loop', 'false positive', 'PostgreSQL 9.1'])

K.lesson('twopc', 'Two databases, one decision', f'''
<h3>The wedding</h3>
<p>The registrar asks the first one whether he wants to marry, and he says yes. She asks the second one, and she says yes too. Only then she says: I declare you married. It is not the first yes that counts, and not the second. If the second had said no, the first yes would mean nothing. And from the moment of the first yes until the last sentence, the first person stands there and waits. He cannot go for a coffee, and he cannot marry somebody else.</p>
<p>The registrar is a coordinator, the couple are two databases, and the ceremony is called two phase commit, 2PC. The comparison breaks at one point, and this point is the subject of this lesson. If the registrar faints before the last sentence, the couple talk to each other and call another one. Two databases that have said yes may not do that so easily.</p>
<h3>Why one commit is not enough</h3>
<p>A customer sends 30 from an account in Delhi to one in London. The two accounts lie in two databases. If the program commits in Delhi and then in London, it can die in between. The money has left Delhi and never arrived. The other way round, it exists twice. No matter how you order the two commits, there is a moment between them. A transaction inside one database has no such moment, because everything depends on one line in one log.</p>
<p>So we need one line again, and somebody who writes it. In phase 1 the coordinator asks all participants whether they can do their part. Each one does the work, keeps the rows locked, and writes to its disk everything it needs to finish later or to take it back. Then it says yes. With this yes it gives up a right: it may no longer decide alone. In phase 2 the coordinator writes the decision into its own log. If all said yes, it is commit, otherwise abort. Then it tells everybody. The line in its log is the moment of the wedding.</p>
{viz('sd2pc')}
<p>Play all four presets. When Delhi says no, London simply takes its work back. That is harmless. Now the third one. The coordinator has written its decision, told Delhi, and died. Delhi has paid. London has promised and hears nothing. It cannot take the work back, because Delhi may have committed. It cannot commit, because Delhi may have said no. Each guess can be wrong. This state is called in doubt. London must wait, with its rows locked, and everybody else who needs these rows waits too.</p>
<h3>What each disk knows</h3>
<p>The rules become clear when you ask what is on the three disks at each moment. We follow the transfer of 30, called t1. At the start all three logs are empty. If anything crashes now, nobody has promised, and everybody forgets the matter.</p>
<p>Next Delhi writes prepared t1, minus 30. London writes prepared t1, plus 30. The log of the coordinator is still empty. If the coordinator crashes at this point and comes back, it finds nothing about a decision and says abort. This is allowed, because nobody can have been told commit before the line exists. So a missing line has a meaning: it stands for no.</p>
<p>Then the coordinator writes commit t1. From here on there is no way back, even if both databases are switched off at this second. When they start again, each of them finds its promise and asks the coordinator, and the answer is always the same. At last both write committed t1, release their rows, and report that they have finished. Only after both reports may the coordinator forget the line. If it forgot earlier, a participant that comes back late would ask, find no line, and hear the wrong answer no.</p>
<p>Follow the direction of trust in this list. Before its yes, a participant may decide alone. After it, only the coordinator may. The time between the yes and the answer is the window in which the participant is helpless, and every design in the rest of this chapter tries to make this window short or harmless.</p>
<h3>Two real servers and a dead coordinator</h3>
<p>Postgres can be a participant. With PREPARE TRANSACTION a transaction is brought to its yes and gets a name. Its session may end, and the server may even be restarted. Later COMMIT PREPARED or ROLLBACK PREPARED finishes it, from any session. The program starts two servers and plays coordinator.</p>
{real('twophase', TWOPHASE, at(TWOPHASE, ("PREPARE TRANSACTION '{name}'", 'The yes. It is on the disk now, and the session is free.'), ('max_prepared_transactions = 10', 'The normal value is 0, which means that this feature is off.'), ('SELECT gid FROM pg_prepared_xacts', 'All transactions that have said yes and wait for the decision.'), ('decided.append("t3")', 'The one line that counts. Whatever is not in the log was never decided.'), ('options="-c lock_timeout=300"', 'Do not wait for the lock for ever, only for 300 ms.'), ('if name in decided else "ROLLBACK"', 'Found in the log: commit. Not found: take it back.')), title='twophase.py', needs=('pgs',), why='It starts two Postgres servers in a temporary folder and removes them at the end.')}
<p>Go through the output. After both promises the money is still 100 and 100, and the name t1 is in the list of both servers. After COMMIT PREPARED it is 70 and 130. In the second transfer Delhi refuses, because 500 is more than it has, and London takes its part back. In the third the coordinator dies after telling only Delhi. The sum is 180. Twenty have disappeared for now. Another customer of London cannot change his account and runs into the time limit.</p>
<p>Then London crashes and starts again. The promise is still there. A lock normally ends with its session, and this one survives even a restart. Only the new coordinator helps, who finds t3 in the log and finishes. If the line t3 were missing in the log, the same loop would roll it back, and this would be right too, but only if Delhi had not been told anything. That is why the log is written first and the messages are sent afterwards.</p>
<h3>The price of a promise</h3>
<p>The manual of Postgres is unusually clear about this. It is unwise to leave transactions in this state for a long time. They keep their locks, they hinder VACUUM from removing old versions, and in extreme cases the database has to shut down to protect its transaction numbers. If you have no program that watches over them, leave the feature off, which means max_prepared_transactions at zero.</p>
<p>There is also a price on good days. Each participant writes to its disk twice, and the messages travel there and back twice. During this time the rows are locked. If the participants are 100 ms apart, a popular row can be changed only a few times per second. And the chance that all participants are up at the same moment falls with their number, as you calculated in the chapter on partial failure.</p>
{field('two phase commit', [
    ['pg_prepared_xacts contains entries that are hours old', 'Their coordinator is gone. Find its log or ask the other side what happened, and only then finish them by hand'],
    ['Updates of one row hang, and no session holds the lock', 'A prepared transaction holds it. It has no process that you could stop'],
    ['Disk use of a database grows although nothing is added', 'An old prepared transaction keeps old versions alive'],
    ['Somebody has finished one by hand, and the sums are wrong', 'He guessed. Such a decision needs the state of all participants']])}
<h3>Two phase commit is not consensus</h3>
<p>The two are easily confused. Both have a leader and ask for a yes. But consensus needs a majority, and it goes on when some are missing. Two phase commit needs all, and it stops when the coordinator is missing. That is no mistake in its design. In consensus everybody does the same, so a majority can speak for the rest. Here each participant has its own part, and nobody can say yes on behalf of London. They also solve different problems. One keeps copies of the same data equal, and the other ties different data together.</p>
<p>And this shows the way out. The weak point is a coordinator that can die with its log. So one can replace the single machine by a group with consensus. Or one can put the decision into the data themselves, so that no separate log is needed. The next two lessons are these two ideas, in the opposite sequence.</p>
''', kw=['two phase commit', '2PC', 'coordinator', 'participant', 'in doubt', 'PREPARE TRANSACTION', 'COMMIT PREPARED', 'pg_prepared_xacts', 'atomic commit', 'blocking'])

K.lesson('percolator', 'A transaction without a coordinator', f'''
<h3>The note on the first box</h3>
<p>You are moving house. The things are packed into many boxes, which are carried by different people. You put a note on each box: belongs to the move of Monday, for its state see box 1. On box 1 there is a note as well. If the move takes place, you replace the note on box 1 by a green sticker. Nobody has to run through the house. Anybody who later finds a box with a note goes to box 1. If there is a green sticker, the move took place, and he puts this box into its new place. If the note is still there and nobody has been seen for hours, he calls the move off and removes the notes.</p>
<p>The boxes are rows in a big store, the notes are locks, and the green sticker is the commit. Even if the person who organised everything has gone home, a stranger can find out what happened and finish the work. The comparison is quite exact. The only thing that a store needs in addition is a way to change one row in one step, so that nobody sees box 1 with half a sticker.</p>
<h3>Where the idea comes from</h3>
<p>Google had a store named Bigtable with a simple promise: one row can be changed atomically, and nothing more. Daniel Peng and Frank Dabek wanted to update the index of the web in small steps, with transactions over many rows. They did not change the store. They wrote a library, called Percolator, that builds transactions out of single row changes. The web index has used it since April 2010. Several databases have taken over the idea. TiKV, the store under the database TiDB, says in its documentation that its transactions were inspired by Percolator, and lists what it does differently.</p>
<h3>Three columns</h3>
<p>Each value gets three columns. In data stand the values, each with the number of the transaction that wrote it. In lock stands a note as long as a transaction is under way. In write stands which value counts: at 4, the data of 3 became valid. The numbers come from one place, the oracle, which gives out ever larger ones. In Google's description a single machine gives out about two million per second, because it takes whole blocks of numbers in advance and answers many questions at once.</p>
<p>A reader with the number 5 looks into write for the newest entry that is not later than 5, and then takes the data it points to. So values that no write entry points to are invisible. This is a snapshot, built by hand.</p>
{viz('sdpercolator')}
<p>Follow the first preset with a finger on the table. In phase 1 the client writes the new data and the locks. Anybody who reads sees the old values, because in write nothing has changed. One of the keys is chosen as the first one, and the others point to it. In phase 2 the client replaces the lock of the first key by a write entry. This is one change in one row, so it happens or it does not. That is the commit. The rest is tidying up.</p>
<p>In the second preset the client dies before this point. A reader finds a lock, goes to the first key, finds no write entry and takes everything back. It begins with the first lock. The sequence matters. As soon as it is gone, the dead client can no longer commit, even if it was only asleep. In the third preset the client dies after the point. The reader finds the write entry at the first key and finishes the second key for the client.</p>
<h3>The library in one page</h3>
{run('percolator')}
<p>The transfer of 30 is committed at 5, and a look shows 70 and 130. In the transfer of 20 the client dies before the commit point. The next look finds both locks and takes them back, and the balances are as before. In the transfer of 10 it dies after the commit point. The reader finishes Bilal's row, and the look shows 60 and 140. In the last line two transactions want to change the same row. The first is committed, and the second finds a write entry that is newer than its start and gives up. So a lost update is impossible.</p>
<p>In the program a reader removes a foreign lock at once. In a real system the client might just be slow, so the reader first looks at how old the lock is or whether the client still reports. If it is wrong and the client is alive, nothing breaks. The client finds its first lock gone, cannot commit, and starts again. Safety does not depend on time here, only speed does. Compare this with the lock from the last chapter, and you see the difference between a lock that is checked at the moment of the decision and one that is believed.</p>
<h3>What it costs and what it lacks</h3>
<p>The work is spread, but there is more of it. Each write becomes several: data and lock, then the write entry. The authors report that Percolator used about 30 times more processor time per transaction than a classical database would. It was built to handle a huge amount of data in small steps and not to answer quickly, and with it the average age of the documents in the search results fell by half. A second weak point is the oracle. Every transaction needs two numbers from it, so it should be close by. If it stands on another continent, each transaction pays the way twice.</p>
<p>The third point you can find yourself. Percolator gives a snapshot and refuses if two transactions write the same row. It does not notice if they read the same and write different rows. So the two doctors can both go home. Write skew is possible, and the authors say so. A program that needs more must lock what it has read.</p>
{table(['', 'Two phase commit with a coordinator', 'Percolator'], [
    ['Where the decision lies', 'In the log of the coordinator', 'In the row of the first key'],
    ['If the leader dies', 'The others wait for its return', 'Any reader finds out and finishes'],
    ['Needs', 'Participants that can promise', 'Atomic change of one row, and numbers from an oracle'],
    ['Weak point', 'Rows locked while in doubt', 'More writes, and the way to the oracle']])}
<p>To choose: you will hardly ever write such a library yourself. But the idea with the first key is worth its weight in gold in small things too. If several objects must become valid together, write all of them first, invisible, and then change one single pointer.</p>
{field('stores in the style of Percolator', [
    ['Reads become slow on some keys', 'They meet locks of dead or slow clients and have to clean up. Look at the age of the locks'],
    ['Many transactions give up on the same key', 'It is popular, and each conflict costs a complete new try. Divide the key or put the changes into a queue'],
    ['The file list was updated, and some files are missing', 'The pointer was changed before all objects were written. First the content, then the pointer']])}
<h3>No coordinator does not mean no single point</h3>
<p>It is tempting to say that this design has no centre. Look again: the first key is the centre of each transaction, and the oracle is one for all. The gain is that the centre of a transaction is now an ordinary row, which is copied, secured and moved like all the others. If its machine dies, another one takes over the row, together with the decision. That is the real trick. The decision lives where the data live.</p>
''', kw=['Percolator', 'primary lock', 'commit point', 'timestamp oracle', 'lazy cleanup', 'snapshot isolation', 'Bigtable', 'TiKV', 'TiDB', 'roll forward'])

K.lesson('spanner', 'Spanner, and what to use yourself', f'''
<h3>Counting people in two rooms</h3>
<p>You want to know how many people are at a party that takes place in two rooms. You count the first room: 12. Then you go to the second one and count 9. But while you walked over, three guests went through the door with you. So you have counted them twice. If you had two cameras that take a picture at exactly the same moment, you could count at leisure, and the guests could go on walking.</p>
<p>The rooms are two databases, the guests are money, and the cameras are versions with stamps. The difficulty is hidden in the words at exactly the same moment. The cameras stand on different continents, and in the chapter on time you learned that no two clocks agree. Google's database Spanner solves both problems: how a decision survives the death of a coordinator, and how one gets a picture of one moment.</p>
<h3>A promise that does not die</h3>
<p>Spanner divides its data into pieces, and each piece is kept by a Paxos group, which is a consensus group as in the last chapter. If a transaction touches several pieces, it uses two phase commit between the groups. This sounds like the lesson before last, with one decisive difference. The participant is no longer one machine that says yes and dies. It is a group. Its yes and the decision of the coordinator are entries in lists that a majority holds. If the leader of a group dies, another member takes over and knows what was promised.</p>
<p>So the two ideas complete each other. Consensus keeps each participant alive, and two phase commit ties the participants together. Rows are still locked during this time, and it still needs several journeys. But the state of doubt lasts for the time of an election and not until somebody has repaired a computer.</p>
<h3>One stamp for all</h3>
<p>Each transaction gets a stamp, and every value is stored with the stamp of the transaction that wrote it. In the first phase each participant proposes a stamp that is later than everything it has given out. The coordinator takes one that is not smaller than any proposal and later than the latest possible time on its own clock. Then it waits until this stamp is surely in the past, and only then does it answer. This is the commit wait from the lesson on honest clocks. The effect: if a transaction begins after another one was finished, it has a larger stamp, everywhere in the world.</p>
{viz('sdmvread')}
<p>In the first preset the auditor asks Delhi for the newest value at time 7 and London at time 11. At 9 a transfer took place. Delhi says 70, London says 150, and the sum is 220. Twenty have been counted twice. In the second preset it asks both for the state at the stamp 7. London has long gone on, but it still has the version from 4, which says 130. The sum is 200. Nobody was stopped, and no lock was needed. For a large report, or a backup of the whole world, this is a gift.</p>
<h3>By hand and in a program</h3>
<p>Take the numbers of the next program. The true time is 1000, and nobody knows it exactly. The clock of Delhi is 2 ms ahead, the one of London 3 ms behind, and the one of the coordinator 3 ms ahead. The announced error is 4 ms. Delhi proposes 1003 and London 998. The latest possible time on the coordinator's clock is 1003 + 4 = 1007. The largest of the three numbers is 1007, and this is the stamp.</p>
{run('spanner')}
<p>While the promise is open, a reader for the moment 1005 gets no answer. Something may still receive a stamp before 1005, so the machine must not say anything. This is the small price that readers pay for transactions that are under way. Then the coordinator waits until even its earliest possible time is past 1007, and that takes until the true time 1009. Afterwards a read at 1006 shows 100 and 100, and one at 1007 shows 70 and 130. There is no moment with another sum. If you raise E_MS to 7, the stamp becomes 1010 and the wait 15 ms. The error of the clocks is paid by every transaction that writes.</p>
<h3>What a second group costs</h3>
<p>A small calculation shows why the place of the data matters more than any trick. Suppose that a leader needs 40 ms to reach a majority of its group and hear back. If all rows of a transaction lie in one group, one entry in its list is enough, and the commit takes about 40 ms. If the rows lie in two groups, both write their promise first, side by side, which takes 40 ms. Then the coordinator's group writes the decision, another 40 ms. That makes 80 ms, and the way between the two groups comes on top. The rows are locked for most of this time, so the number of changes per second on one popular row is halved as well.</p>
<p>Nothing is wrong with the database here. It does what was asked. The person who chose where the rows live has decided about the speed, often months earlier and without thinking about transactions.</p>
<h3>From hardest to easiest</h3>
<p>You have now seen what it costs to keep a change whole across machines. The most useful conclusion is to need it seldom. Work through this list from the top.</p>
{steps('Before you use a distributed transaction', [
    'Put the data together. If two things are always changed together, they belong into the same database, and into the same partition. An order and its lines should have the same partition key.',
    'Look at whether both must change at the same moment. An email may come a second later. Then write the order and a note about the email in one local transaction, and let another program work through the notes. This is the outbox, and it has a chapter of its own.',
    'Look at whether a step can be undone by another one, such as a booking by a cancellation. If so, use a chain of local transactions with a counter step for each. This is a saga, and it has a chapter too.',
    'If none of this fits, use a database that offers distributed transactions and has been tested for years.',
    'Build two phase commit between foreign systems yourself only if you can also run the coordinator, its log and its alarms.'])}
{table(['Way', 'Others see a half finished state', 'If somebody dies', 'Typical use'], [
    ['One database', 'No', 'It is taken back', 'Nearly everything'],
    ['Outbox', 'Yes, for a short time', 'The note is worked on later', 'Messages, search index, emails'],
    ['Saga', 'Yes, until the end', 'Counter steps are carried out', 'Travel with flight and hotel'],
    ['Percolator or Spanner style database', 'No', 'Another member or reader finishes', 'Large tables over many machines'],
    ['Two phase commit between systems', 'Each system for itself shows its part', 'Rows stay locked until the coordinator returns', 'Two databases that you cannot join']])}
<p>To choose: go down only when the line above does not fit. Each step down either shows a half finished state to others or lets them wait. There is no line without a price.</p>
{field('changes across machines', [
    ['Each order needs two phase commit over four shards', 'The partition key does not fit the work. Choose one that keeps an order together'],
    ['Commits became slow after a move to three continents', 'Each one needs a majority across an ocean. Put the leaders near the people who write'],
    ['A nightly report shows money that does not exist', 'It read the shards one after the other. Read all of them at one stamp'],
    ['Somebody suggests a transaction between the database and an email server', 'An email cannot be taken back. Write a note in the database and send it later']])}
{ladder(
    '<p>Two people can each keep a rule and break it together. A database can notice it and send one of them back. If a change touches two databases, one line in one place must decide.</p>',
    '<p>Snapshot isolation refuses two writes to the same row, and write skew slips through. SERIALIZABLE finds dangerous patterns of dependencies. Two phase commit asks all and then tells all, and it blocks when the coordinator is gone.</p>',
    '<p>Prefer constraints and one row that stands for the rule. Put a retry loop around strict transactions and nothing irreversible into it. Keep data that change together in one partition. Watch pg_prepared_xacts if you use two phase commit.</p>',
    '<p>Every cycle under snapshot isolation has two consecutive read-write antidependencies whose last transaction commits first, which SSI uses as a conservative test. Atomic commit blocks under coordinator failure unless its state is replicated by consensus. Timestamps with bounded uncertainty give external consistency and lock free reads at a stamp.</p>')}
{grow('Find three rules in an app you use that concern more than one row.', 'Add a retry loop for 40001 to a small program and prove with two connections that it works.', 'Take a system with a change across two databases, draw every moment at which a crash can happen, and say for each what users see and who repairs it.')}
{setup('Tools for this chapter', [
    ('Postgres 16', '<code>brew install postgresql@16</code> on macOS, <code>sudo apt install postgresql</code> on Debian, Ubuntu and WSL, the installer from postgresql.org on Windows.'),
    ('The driver', '<code>pip install "psycopg[binary]"</code> in a virtual environment.'),
    ('For twophase.py', 'The program starts its own servers. If your Postgres is not in <code>/usr/lib/postgresql/16/bin</code>, set <code>SD_PG_BIN</code> to its folder. <code>SD_PG_PORTS</code> chooses the ports. On Windows run it in WSL.')])}
{lab('Break a rule, then repair it three times', 'Create a table of bookings with a room, a start and an end, and write a program that books a room only if no other booking overlaps. Start two copies with a barrier between check and insert, and show that both succeed. Then repair it three times: with a row for each room that you lock with FOR UPDATE, with an exclusion constraint on the time range, and with SERIALIZABLE and a loop. For each version run 1,000 bookings from eight threads on ten rooms and note the time, the number of refused attempts and the number of overlaps, which must be zero. At last write one sentence about which version you would give to a new colleague, and why.')}
<p>With this the theory is complete. Machines fail in part, clocks disagree, copies lag, groups agree by majorities, and changes stay whole because one line decides. In the next part data begin to move: logs, messages and streams use every one of these ideas.</p>
''', kw=['Spanner', 'external consistency', 'commit wait', 'read at a timestamp', '2PC over Paxos', 'distributed transaction', 'outbox', 'saga', 'partition key'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Accidents</b>: dirty read, non-repeatable read, phantom, lost update, write skew. Each level removes some. Test your own database.',
    '<b>Write skew</b>: both read the same, each writes something else, and a rule between the rows is broken.',
    '<b>SSI</b>: nobody waits, dependencies are noted, and a dangerous pattern leads to error 40001. Repeat from the first read.',
    '<b>Two phase commit</b>: ask all, decide in one log, tell all. After its yes, a participant can only wait.',
    '<b>Percolator</b>: the decision lies in the row of the first key, and any reader can finish the work.',
    '<b>Spanner</b>: consensus keeps the participants alive, and honest clocks give one stamp for the world.',
    '<b>Practice</b>: keep together what changes together, and go to distributed transactions last.'],
    'This was the last chapter of the theory part. Data in motion comes next.')}
{files('Two tasks: find the circle among transactions, and recover the participants after a crash.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Two transactions read the same value, both add 10 and write. One change has no effect. What is this called?', ['Dirty read', 'Phantom', 'Lost update', 'Write skew'], 2, 'Both write the same row.', 'The second write covers the first. In write skew they would write different rows, and nothing would be covered.')
K.quiz('e', 'Which accident is still possible at REPEATABLE READ in Postgres?', ['Dirty read', 'Phantom', 'Lost update', 'Write skew'], 3, 'The last column of the table.', 'The snapshot removes the first two, and the check of written rows the third. Phantoms are allowed by the standard at this level, but Postgres does not have them.')
K.quiz('e', 'When is a two phase commit decided?', ['When the first participant says yes', 'When all have said yes', 'When the coordinator has written commit into its log', 'When all participants have carried it out'], 2, 'What survives a crash.', 'If the coordinator dies after all said yes and before the line, the result is abort. The line on the disk is the first thing that everybody can rely on later.')
K.quiz('m', 'Your transaction fails with the error 40001. What must the program do?', ['Send the last UPDATE again', 'Repeat the whole transaction from the first read', 'Lower the isolation level', 'Show the user an error and stop'], 1, 'What was the decision based on.', 'The reads are out of date, and the decision hangs on them. Repeating only the last statement would bring the accident back. Lowering the level only hides it.')
K.quiz('m', 'Two people book the same room for overlapping hours. FOR UPDATE on the check did not help. Why?', ['FOR UPDATE is only for one row', 'The check found no row, so there was nothing to lock', 'The level was too high', 'Bookings cannot be locked'], 1, 'What did the SELECT return.', 'It locks what it finds. Lock the row of the room, which always exists, or use an exclusion constraint.')
K.quiz('m', 'What does a dashed arrow from T1 to T2 mean in SSI?', ['T1 waits for T2', 'T1 read something that T2 changed, and did not see the change', 'T2 saw a write of T1', 'T1 locked T2'], 1, 'Who must have come first.', 'Since T1 saw the old value, it must have come before T2 in any sequence. Nobody waits. The third option is the full arrow.')
K.quiz('m', 'A participant has said yes and hears nothing more. What may it do?', ['Commit after a timeout', 'Abort after a timeout', 'Only wait or ask others what was decided', 'Ask the user'], 2, 'The person at the altar.', 'Both guesses can be wrong, because others may already have been told something. If another participant knows the decision, its answer helps. If nobody knows it, only the log of the coordinator does.')
K.quiz('m', 'A reader in Percolator finds a lock that points to the first key. The first key has a write entry for this transaction. What does it do?', ['It removes all data', 'It finishes the write entry for this key and goes on', 'It waits for the client', 'It asks the oracle'], 1, 'The green sticker on box 1.', 'The transaction was committed, only the tidying up is missing. If there were no write entry, it would take the work back.')
K.quiz('h', 'Why did the strictest level cause thousands of repetitions on the small table and few on the large one?', ['Large tables are quicker', 'On the small table each question read the whole table, so everybody was in conflict with everybody', 'The small table had no primary key', 'The marks are deleted on large tables'], 1, 'Which rows does a transaction read.', 'Postgres notes what was read, and a scan reads everything. With an index on a large table it is only a small part. Both tables had the same key.')
K.quiz('h', 'What is the main difference between consensus and two phase commit?', ['Consensus is slower', 'Consensus needs a majority to do the same thing, two phase commit needs every participant to do its own part', 'Two phase commit has no leader', 'They are the same'], 1, 'Can a majority speak for London.', 'With copies of the same data, a majority is enough. With different data on each side, everybody must agree. That is why one goes on with members missing and the other one blocks.')
K.quiz('h', 'A report reads the newest value of ten shards one after the other. The total is wrong, although all transfers are atomic. What is the cure?', ['Read faster', 'Lock all shards', 'Read all shards at the same stamp from old versions', 'Use READ COMMITTED'], 2, 'Two cameras.', 'Each answer belongs to another moment. One stamp makes them belong together, and nobody is stopped. Locks would also work, and they would stop everybody.')
K.quiz('x', 'Why does removing the first lock in Percolator stop a slow client from committing, even if it is still alive?', ['The oracle refuses it a number', 'Its commit is a change of this one row under the condition that its lock is still there', 'It gets a signal', 'Its data are deleted'], 1, 'One row, one step.', 'The commit replaces the lock by a write entry in one atomic step. If the lock is gone, the step fails. So a wrong suspicion costs a repetition and never two results.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Three doctors are on call, and the rule demands at least one. All three check at the same moment with a snapshot and go home. How many are left?', '0', 'Each picture shows three.', ['Each one counts 3, and 2 would be left.', 'All three changes are committed.', eq('3 − 3 = 0')], check=0)
K.calc('m', 'An account has two halves with 100 each. The sum must not go below 0. Two transactions check the sum at once, and one takes 150 from each half. What is the sum afterwards?', '-100', 'Both were allowed.', ['The sum was 200, and 200 − 150 is not below 0. Both checks pass.', '100 − 150 = −50 in each half.', eq('−50 − 50 = −100')], check=-100)
K.calc('m', 'A transaction is refused with a chance of 20 percent at each attempt. How many attempts are needed on average? Two digits after the point.', '1.25', 'One divided by the chance of success.', ['The chance of success is 0.8.', 'On average 1 ÷ 0.8 attempts.', eq('1.25 attempts')], check=1.25)
K.calc('m', 'In a two phase commit both participants are 40 ms away from the coordinator, one way. A disk write takes 5 ms. How many ms pass from the first question until the coordinator’s decision is on its disk?', '90', 'There, disk, back, disk.', ['Question: 40 ms. Writing the promise: 5 ms.', 'Yes: 40 ms. Writing the decision: 5 ms.', eq('40 + 5 + 40 + 5 = 90 ms')], check=90)
K.calc('m', 'The row is locked at a participant from the arrival of the question until the order arrives. How long is that with the numbers of the last task, in ms? The order needs 40 ms.', '90', 'Start counting when the question arrives.', ['Writing the promise 5, yes 40, writing the decision 5.', 'The order 40.', eq('5 + 40 + 5 + 40 = 90 ms')], check=90)
K.calc('h', 'Such a row can only be changed by one transaction at a time, each for 90 ms. How many changes per second are possible at most? One digit after the point.', '11.1', 'How often do 90 ms fit into a second.', ['One second has 1,000 ms.', '1,000 ÷ 90.', eq('11.1 changes per second')], check=1000 / 90, tol=0.05)
K.calc('h', 'Two participants propose the stamps 505 and 512. The coordinator’s clock shows 506, and the announced error is 5 ms. Which stamp does the transaction get?', '512', 'The largest of three numbers.', ['Latest possible time: 506 + 5 = 511.', 'Proposals: 505 and 512.', eq('max(505, 512, 511) = 512')], check=512)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('circle', 'm', 'Could they have run one after the other',
         '<p>Several transactions ran at the same time, each on a snapshot from the very beginning, and none of them saw the changes of another. A transaction is given as <code>(reads, writes)</code>, two strings of row names, for example <code>("xy", "x")</code>. If transaction a read a row that another transaction b wrote, then a must have come before b. Write <code>order(transactions)</code>. It returns a list of positions in which they could have run one after the other. If several are possible, always take the smallest position that may come next. If there is a circle, or if two transactions wrote the same row, return <code>None</code>.</p>',
         '''
def order(transactions):
    # your code here
    return list(range(len(transactions)))
''', [('order([("xy", "x"), ("xy", "y")])', None), ('order([("y", "a"), ("z", "y"), ("", "z")])', [0, 1, 2]),
      ('order([("", "z"), ("z", "y"), ("y", "a")])', [2, 1, 0]), ('order([("a", "a"), ("b", "b")])', [0, 1]),
      ('order([("", "x"), ("", "x")])', None), ('order([("b", "a"), ("c", "b"), ("a", "c")])', None)],
         '''
def order(transactions):
    n = len(transactions)
    before = {i: set() for i in range(n)}           # who must run before i
    for a, (reads, writes_a) in enumerate(transactions):
        for b, (_, writes) in enumerate(transactions):
            if a == b:
                continue
            if set(writes_a) & set(writes):
                return None
            if set(reads) & set(writes):
                before[b].add(a)
    result = []
    while len(result) < n:
        free = [i for i in range(n) if i not in result and before[i] <= set(result)]
        if not free:
            return None
        result.append(free[0])
    return result
''', 'Collect for each transaction who must come before it. Then take, again and again, the first one for which nobody is missing.', '<p>The first test is the pair of doctors. The third test shows that the sequence of the list means nothing, and the transaction that was written last must come first. In the last test the circle has three members. No pair of them is in conflict in both directions, so comparing only pairs would not find it.</p>')
K.assign('recover', 'h', 'After the crash',
         '<p>Several participants took part in a two phase commit, and the coordinator is gone. Each participant is in one of four states: <code>"working"</code> (it has not said yes), <code>"yes"</code> (it has said yes and heard nothing), <code>"committed"</code> or <code>"aborted"</code>. Write <code>decide(states, log)</code>. <code>log</code> is <code>"commit"</code>, <code>"abort"</code>, <code>""</code> if the log can be read and holds no decision, or <code>None</code> if the log is lost. Return <code>"commit"</code>, <code>"abort"</code> or <code>"wait"</code>. If one participant is committed and another one aborted, or if the states contradict the log, return <code>"broken"</code>. Nobody commits without a decision in the log, and a coordinator decides commit only when all have said yes.</p>',
         '''
def decide(states, log):
    # your code here
    return "wait"
''', [('decide(["yes", "yes"], "commit")', 'commit'), ('decide(["yes", "yes"], "")', 'abort'), ('decide(["yes", "yes"], None)', 'wait'),
      ('decide(["yes", "committed"], None)', 'commit'), ('decide(["yes", "working"], None)', 'abort'), ('decide(["yes", "aborted"], None)', 'abort'),
      ('decide(["committed", "aborted"], None)', 'broken'), ('decide(["committed", "yes"], "")', 'broken'), ('decide(["working", "yes"], "commit")', 'broken')],
         '''
def decide(states, log):
    yes = log == "commit" or "committed" in states
    no = log in ("abort", "") or "aborted" in states or "working" in states
    if yes and no:
        return "broken"
    return "commit" if yes else "abort" if no else "wait"
''', 'Collect all signs for a commit and all signs for an abort. Both together are a contradiction, and none at all means waiting.', '<p>Only one case is left in which nobody can decide: all have said yes, and the log is lost. This is the famous blocking state. In all other cases somebody knows enough. That is why participants should ask each other before they only wait. The fifth test is worth a second look. Somebody who has not said yes proves that no commit can have been decided.</p>')

K.must('Snapshot isolation', 'Every transaction sees the state of its beginning. Two writes to the same row are refused, write skew is not.')
K.must('Write skew', 'Read the same, write different rows. Cure: constraint, one row for the rule, or SERIALIZABLE.')
K.must('Error 40001', 'Repeat the whole transaction from the first read. Nothing irreversible belongs into the loop.')
K.must('SSI', 'Two dashed arrows in a row, and the last one committed first: refuse one. No waiting, some false alarms.')
K.must('Two phase commit', 'Ask, decide in one log, tell. After a yes, only the log or another participant knows the end.')
K.must('One key decides', 'Percolator: write everything invisibly, then change one row. Any reader can finish or take back.')
K.must('Keep it together', 'What changes together belongs into one database and one partition. Then outbox or saga. Distributed commit last.')

T = K.topic(
    slug='sd-transactions', topic='sd-transactions', step=(2, 'Agreeing on one truth', 'sd-t2', 'What readers may expect from many copies, how machines agree although some of them fail, and how a transaction stays whole when it touches several of them.', 'Advanced'),
    title='Isolation anomalies and distributed transactions', short='Transactions', badge='4.5', minutes=140,
    lead='Two doctors each follow the rule, and in the end nobody is on call. You will watch it happen on a real Postgres, see how the database finds such cases without letting anybody wait, let a coordinator die between two real servers, finish the work of a dead client, and learn how Spanner takes one picture of the whole world. At the end you will know when to avoid all of this.',
    desc='isolation levels, dirty read, phantom, lost update, write skew, snapshot isolation, serializable snapshot isolation, SSI, error 40001, two phase commit, 2PC, PREPARE TRANSACTION, coordinator, in doubt, Percolator, Spanner, distributed transactions',
    summary='The five anomalies on a real Postgres, write skew, SSI, two phase commit with a dead coordinator, Percolator and Spanner.',
    keywords=['write skew', 'serializable', 'SSI', 'two phase commit', 'Percolator', 'Spanner'],
    recap='<p>What you have read may be false when you write. Let a constraint, a lock or the database guarantee it. Across machines, one line in one place decides, and it must not die with one machine.</p>',
    added='2026-12-25')
