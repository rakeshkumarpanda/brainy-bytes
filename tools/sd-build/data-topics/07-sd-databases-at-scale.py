# Data and storage 3.7: databases at scale. How far one Postgres goes (connections and pools, old row versions and VACUUM, the
# clock of transaction numbers, tables cut by time), what DynamoDB and Cassandra do differently, and distributed SQL. Programs
# run on a real Postgres 16. Checked against the PostgreSQL 16 documentation (max_connections default 100, work_mem 4 MB for each
# operation, routine vacuuming: threshold 50 plus 0.2 of the rows, autovacuum_freeze_max_age 200 million, warnings when 40
# million numbers are left, no new numbers when fewer than 3 million are left, VACUUM FULL takes a full lock, heap-only tuples,
# table partitioning: rule of thumb that the table exceeds the memory of the server), the PgBouncer documentation (pool modes,
# default_pool_size 20, what never works with transaction pooling), OpenAI, "Scaling PostgreSQL to power 800 million ChatGPT
# users", 22 January 2026, Sentry, "Transaction ID Wraparound in Postgres", July 2015, the Amazon DynamoDB developer guide and
# cheat sheet (400 KB for each item, 1 MB for each page of a query, 20 global secondary indexes by default, a query adds up the
# items and rounds up to 4 KB, half a unit for eventually consistent reads, two units for transactions), Elhemali and others,
# "Amazon DynamoDB", USENIX ATC 2022, the Apache Cassandra 5.0 documentation (no joins, query first design, tombstones and
# gc_grace_seconds of ten days, repair is not automatic, lightweight transactions with Paxos), Corbett and others, "Spanner",
# OSDI 2012, and the CockroachDB documentation (ranges, leaseholders, write intents, parallel commits). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from pykit import chapter, run, files, grow
from coreaikit import recap
from sdkit import see, real, pg, story, field, cfg, setup, lab, tmpl

chapter('sd-databases-at-scale')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('items', r'''
import math
import random
from bisect import bisect_left, insort

class Table:
    """Items live in partitions by pk and are sorted by sk inside a partition."""
    def __init__(self):
        self.parts = {}

    def put(self, pk, sk, **data):
        insort(self.parts.setdefault(pk, []), (sk, data), key=lambda item: item[0])

    def query(self, pk, prefix="", newest=False, limit=None):
        items = self.parts.get(pk, [])
        a = bisect_left(items, prefix, key=lambda item: item[0])
        b = bisect_left(items, prefix + "\uffff", key=lambda item: item[0])
        found = items[a:b][::-1] if newest else items[a:b]
        return found[:limit]

def size(items):
    return sum(len(sk) + sum(len(k) + len(str(v)) for k, v in data.items()) for sk, data in items)

def units(items):                       # strongly consistent: 4 KB for each unit, rounded up for the whole answer
    return math.ceil(size(items) / 4096)

random.seed(4)
shop = Table()
for c in range(2000):
    shop.put(f"CUSTOMER#{c}", "PROFILE", name=f"customer {c}", city="Pune")
    for n in range(30):
        day = f"2026-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"
        shop.put(f"CUSTOMER#{c}", f"ORDER#{day}#{n:04d}", status=random.choice(["paid", "paid", "paid", "open"]), text="x" * 350)

profile = shop.query("CUSTOMER#42", "PROFILE")
latest = shop.query("CUSTOMER#42", "ORDER#", newest=True, limit=10)
march = shop.query("CUSTOMER#42", "ORDER#2026-03")
everything = shop.query("CUSTOMER#42")
for what, items in (("the profile", profile), ("the ten newest orders", latest), ("orders of March", march), ("profile and all orders", everything)):
    print(f"{what:24s} {len(items):3d} items {size(items):6d} bytes {units(items)} read units")

# a question that nobody planned for: all open orders of the whole shop
seen = [item for part in shop.parts.values() for item in part]
open_ones = [item for item in seen if item[1].get("status") == "open"]
print(f"all open orders: {len(open_ones):,} found, {len(seen):,} items read, {units(seen):,} read units")

# the same question with one more item for each open order, in partitions of its own, one for each month
for pk, part in list(shop.parts.items()):
    for sk, data in part:
        if data.get("status") == "open":
            shop.put("OPEN#" + sk[6:13], sk[14:] + pk, customer=pk)
june = shop.query("OPEN#2026-06")
print(f"open orders of June: {len(june)} items, {units(june)} read units")
''', long=True)

POOL = r'''
import os
import queue
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")

# 1. How many can come in at all?
guests, refused = [], None
while refused is None:
    try:
        guests.append(psycopg.connect(DSN))
    except psycopg.OperationalError as e:
        refused = str(e).split("FATAL:")[-1].strip()
print(f"{len(guests)} connections were opened, the next one: {refused}")
for g in guests:
    g.close()
time.sleep(0.5)


# 2. A pool. Ten connections that are lent out and given back.
class Pool:
    def __init__(self, size):
        self.free = queue.Queue()
        for _ in range(size):
            self.free.put(psycopg.connect(DSN, autocommit=True))

    def run(self, sql):
        c = self.free.get()                     # waits here if all of them are lent out
        try:
            return c.execute(sql).fetchone()
        finally:
            self.free.put(c)


def fresh(sql):
    with psycopg.connect(DSN, autocommit=True) as c:
        return c.execute(sql).fetchone()


def measure(work, n):
    began = time.perf_counter()
    for _ in range(n):
        work("SELECT 1")
    return (time.perf_counter() - began) / n * 1000


pool = Pool(10)
slow, fast = measure(fresh, 100), measure(pool.run, 100)
print("SELECT 1 with a new connection takes at least 5 times as long as with one from the pool:", slow > 5 * fast)

# 3. 400 clients at the same moment, ten connections
answers = []
clients = [threading.Thread(target=lambda: answers.append(pool.run("SELECT pg_backend_pid()")[0])) for _ in range(400)]
for t in clients:
    t.start()
for t in clients:
    t.join()
print(f"{len(answers)} clients were served by at most ten processes of Postgres: {len(set(answers)) <= 10}")

# 4. What the next client finds in a shared connection
one = Pool(1)
print("client B before:            ", one.run("SHOW statement_timeout")[0])
one.run("SELECT set_config('statement_timeout', '50ms', false)")            # client A changes the session
print("client B after client A:    ", one.run("SHOW statement_timeout")[0])
one.run("SELECT set_config('statement_timeout', '0', false)")
one.run("SELECT set_config('statement_timeout', '50ms', true)")             # true: only for this transaction
print("with a setting that is local:", one.run("SHOW statement_timeout")[0])
'''

VAC = r'''
import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE stock (id int PRIMARY KEY, amount int, note text) WITH (autovacuum_enabled = off)")
db.execute("INSERT INTO stock SELECT i, 0, repeat('x', 80) FROM generate_series(1, 100000) i")


def look(what):
    table = db.execute("SELECT pg_relation_size('stock') / 1024 / 1024.0").fetchone()[0]
    print(f"{what:52s} {table:6.1f} MB")


def change_all():
    db.execute("UPDATE stock SET amount = amount + 1")


look("100,000 rows")
for _ in range(3):
    change_all()
look("every row changed three times, no vacuum")
db.execute("VACUUM stock")
look("after VACUUM")
for _ in range(3):
    change_all()
    db.execute("VACUUM stock")
look("changed three times more, VACUUM after each round")

# somebody opens a transaction, looks at something and goes to lunch
lunch = psycopg.connect(DSN)
lunch.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
lunch.execute("SELECT 1").fetchone()
for _ in range(5):
    change_all()
    db.execute("VACUUM stock")
look("five times more, with an open transaction elsewhere")
print("who holds it back:", db.execute(
    "SELECT state, now() - xact_start > interval '0' AS open FROM pg_stat_activity WHERE backend_xmin IS NOT NULL AND pid <> pg_backend_pid()").fetchall())
lunch.close()

db.execute("VACUUM stock")
look("transaction closed, VACUUM again")
db.execute("VACUUM FULL stock")
look("VACUUM FULL writes a new, dense file")
'''

XID = r'''
import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE note (id int, text text) WITH (autovacuum_enabled = off)")
db.execute("INSERT INTO note VALUES (1, 'old and never changed')")


def ages(what):
    row = db.execute("SELECT age(xmin) FROM note WHERE id = 1").fetchone()[0]
    table = db.execute("SELECT age(relfrozenxid) FROM pg_class WHERE relname = 'note'").fetchone()[0]
    print(f"{what:34s} age of the row {row:>6}   age of the table {table:>6}")


ages("just written")
for i in range(5000):
    db.execute("INSERT INTO note VALUES (2, 'another transaction')")
ages("5,000 transactions later")
db.execute("DELETE FROM note WHERE id = 2")
db.execute("VACUUM note")
ages("after an ordinary VACUUM")
db.execute("VACUUM (FREEZE) note")
ages("after VACUUM (FREEZE)")
left = db.execute("SELECT min(2147483648 - age(datfrozenxid)) > 2000000000 FROM pg_database").fetchone()[0]
print("more than two billion numbers left in this database:", left)
'''

MONTHS = r'''
SET max_parallel_workers_per_gather = 0;  -- only to keep the plans short
CREATE TABLE event (at date NOT NULL, shop int, amount int) PARTITION BY RANGE (at);
CREATE TABLE event_2026_01 PARTITION OF event FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
CREATE TABLE event_2026_02 PARTITION OF event FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');
CREATE TABLE event_2026_03 PARTITION OF event FOR VALUES FROM ('2026-03-01') TO ('2026-04-01');
INSERT INTO event SELECT date '2026-01-01' + i % 90, i % 500, i % 90 FROM generate_series(1, 300000) i;
ANALYZE event;
-- one day: only one of the three tables is touched
EXPLAIN (COSTS OFF) SELECT sum(amount) FROM event WHERE at = '2026-02-14';
-- a question without the date must look into all of them
EXPLAIN (COSTS OFF) SELECT sum(amount) FROM event WHERE shop = 7;
-- old data leaves in one step, and nothing is left for VACUUM
ALTER TABLE event DETACH PARTITION event_2026_01;
DROP TABLE event_2026_01;
SELECT min(at), count(*) FROM event;
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('ladder', 'The ladder: small steps before the big one', f'''
<h3>A bakery with a queue</h3>
<p>In front of a bakery the queue reaches the street. The owner thinks about opening three more shops. His sister spends a morning watching first. Every customer asks for the price, because the signs are missing. The slicing machine is in the back room, and the seller walks there forty times an hour. And the same customer comes in five times, because he forgets something each time. They put up signs, bring the machine to the front and hand out a list. The queue is gone, and it cost one afternoon.</p>
<p>The bakery is a database, the queue is slow queries, and the three new shops are sharding. The signs are an index, the walking is a query that reads far too much, and the forgetful customer is a program that sends a hundred small queries for one page. The comparison is fair up to the point where the bakery really sells more than one oven can bake. That point exists. It is much further away than most people believe.</p>
<h3>What the limit really is</h3>
<p>The sentence that the database is at its limit says too little. A machine has a few separate limits: the processors, the memory, the disk with its operations per second, the network and the number of connections. Each of them has its own cure. Measure which one is full before you buy anything.</p>
<p>A small calculation shows why. Suppose one query reads 50,000 rows to find 20, runs 200 times per second and takes 40 milliseconds of processor time. That is 200 × 0.04 = 8 seconds of work in each second, so 8 cores are busy with this one query. An index brings it to 0.2 milliseconds, and it now needs 0.04 of a core. A single line of SQL has given back 8 cores. No new machine is as cheap.</p>
<h3>The steps in order</h3>
<p>The order below is by effort and by how easily you can go back. Do not skip a step because the later one sounds more serious.</p>
{steps('Eight steps, from an hour of work to a year', [
    '<b>Find the expensive queries.</b> The extension pg_stat_statements adds up the time for each kind of query. Sort by total time, not by the slowest one. Often three queries make up half of the load.',
    '<b>Repair them.</b> An index that is missing, a column too many, a query inside a loop, a join of twelve tables that could be two simple questions.',
    '<b>Buy a larger machine.</b> Boring, quick and honest. If all data that is used often fits into memory, the disk has a holiday.',
    '<b>Share connections.</b> A pooler. This is the next lesson.',
    '<b>Keep results elsewhere.</b> A cache for what is asked again and again, as in the chapter on caching.',
    '<b>Read from copies.</b> Replicas for reports and for pages that may be a second old. The chapter on replication has shown the traps.',
    '<b>Take weight off.</b> Old rows into partitions that can be dropped, large files into object storage, events and logs into another system.',
    '<b>Divide the writing.</b> First give one very active group of tables its own database. Only then shard.'])}
<p>Steps five and six help with reading only. Writing is relieved by the last two and by repairing queries, because an index that nobody uses costs work on every insert. Before you add a replica, ask whether you suffer from reads or from writes.</p>
<h3>How far it goes</h3>
{story('One primary for 800 million people', '22 January 2026, OpenAI', '<p>OpenAI described how the Postgres database behind ChatGPT grew. The load rose more than tenfold in a year. There is still a single primary that takes all writes, with nearly 50 read replicas in several regions, and together they answer millions of queries per second. The report reads like the ladder above. Reads went to replicas wherever possible. One query that joined twelve tables turned out to be extremely expensive, and such joins are now taken apart and done in the program. A pooler, PgBouncer, brought the average time for getting a connection from 50 milliseconds to 5. When a cache entry is missing, only one request may fetch it from the database, and the others wait for the result. Important and unimportant requests go to separate machines, so that a badly written new feature cannot harm the rest. Workloads with very much writing that can be divided were moved to another, sharded database, and new tables are no longer added to this Postgres. In twelve months the team counted one incident of the highest severity on this database. It came when a new image feature was so popular that the writes suddenly rose more than tenfold.</p>', 'https://openai.com/index/scaling-postgresql/')}
<p>Two things in it deserve attention. The primary is not divided, because dividing an existing application would be very complex and take a long time. And writing is the weak point, as you would expect. Every update in Postgres copies the whole row, and the next lessons show what follows from this.</p>
<h3>Protecting what you have</h3>
<p>Large databases rarely die of steady growth. They die of a sudden wave: a cache that is emptied, a new feature, a retry loop in which every client asks again because the answer was slow. So a few limits belong to every database, whatever its size.</p>
{cfg('postgresql.conf, a few limits that every service should think about', '''statement_timeout = '5s'                       # no query of the web app may run longer
idle_in_transaction_session_timeout = '30s'    # nobody goes to lunch with an open transaction
lock_timeout = '2s'                            # a schema change gives up instead of blocking everybody
log_min_duration_statement = '500ms'           # slow queries leave a trace
''', {1: 'Set it for each role. Reports need another value than the web app.', 2: 'By default this limit is switched off.', 3: 'ALTER TABLE waits for old queries, and all new queries wait behind it.'}, 'ini')}
<p>The third line has saved many evenings. ALTER TABLE needs a strong lock for a moment. If one long report is still reading the table, the ALTER waits. Every new query then waits behind the ALTER, and the site stands still because of a change that would take a millisecond. With a lock timeout it gives up after two seconds and can be tried again.</p>
<h3>A larger machine is not cheating</h3>
<p>There is a widespread feeling that a larger machine is the lazy answer and that many small ones are the professional one. Count the cost of the second answer honestly: months of work, transactions that no longer cover everything, a new operations handbook. A machine with twice the memory often costs less than one week of a team. The real argument against a single large machine is another one. It is a single place that can fail, and there you need replicas and practised failovers, not shards.</p>
<p>So climb slowly. Measure, repair, enlarge, share, copy, move out, and divide last.</p>
''', kw=['scaling Postgres', 'pg_stat_statements', 'vertical scaling', 'read replicas', 'statement_timeout', 'lock_timeout', 'idle in transaction', 'OpenAI', 'workload isolation'])

K.lesson('pool', 'Connections and pools', f'''
<h3>A translator for each guest</h3>
<p>A conference has 500 guests, and each brings his own translator. The translators sit in the hall the whole day. They need chairs, coffee and air, although most guests listen or eat and only a few speak at any moment. The next year the organisers hire twenty translators. Whoever wants to say something takes the next free one and gives him back after the sentence. The hall is half as full, and everybody is served sooner.</p>
<p>In Postgres each guest is a connection and each translator is a process of the operating system, started for this connection alone. A pool is the group of twenty. There is one point where people differ from processes. A good translator may remember that you like to be called doctor. If a connection remembers something about you and is then given to the next guest, this becomes a fault, and we will see it happen.</p>
<h3>What a connection costs</h3>
<p>Opening one takes several steps: the network handshake, perhaps encryption, the password check, and the start of a new process that must first learn the catalogue of tables. For a query of half a millisecond, this preparation is often many times longer than the query. Then the process stays and needs some megabytes of memory. Each sorting operation inside it may take up to 4 MB more with the default settings, and a query can have several.</p>
<p>The more important cost is less obvious. A machine with 16 cores can calculate for 16 queries at the same instant. If 500 want to calculate, the operating system switches among them, their data push one another out of the processor caches, and they wait for the same locks. All together they finish later than if 30 had worked and 470 had waited in an orderly queue. For this reason the default allows only 100 connections, and raising the number to 5,000 is not a cure.</p>
<h3>Why it is so often exhausted</h3>
<p>Count the application servers. 40 of them, each with 4 processes, and each process with a pool of 10, make 1,600 connections at the busiest moment. Nobody decided this number. It came from three sensible settings multiplied together. And when the load grows, the platform starts further app servers, each of which opens new connections to a database that is already struggling.</p>
<p>The question is then how long each request holds its connection. In the animation, a request sends a query, waits for some other service and sends a second query. Two connections serve eight requests.</p>
{viz('sdpool')}
<p>With the first setting it took 20 ticks. The connections were lent out for 40 ticks and worked in only 16 of them. The rest was orange, held and idle. Given back after each transaction, the same two connections had finished after 8 ticks and were busy all the time. Even four connections in the wasteful way needed 10. So before you enlarge the pool, look at what the code does between two queries while it holds one. A call to another service inside an open transaction is the most common sin.</p>
<h3>How large should it be</h3>
<p>Little's law from the first section gives the answer. The number of connections in use is the number of transactions per second, times the time that each one takes. 2,000 transactions per second at 5 milliseconds make 2,000 × 0.005 = 10 busy connections on average. Allow for peaks, and 20 or 30 are enough. This surprises almost everybody who sees it for the first time.</p>
<h3>Watch it on a real server</h3>
{pg('pool', POOL, at(POOL, ('while refused is None', 'Open connections until the server says no.'), ('self.free = queue.Queue()', 'The whole pool is a queue of free connections.'), ('c = self.free.get()', 'Waiting happens here, in an orderly line, and not inside the database.'), ("'50ms', false", 'The third argument false means for the whole session.'), ("'50ms', true", 'And true means only until the end of the transaction, like SET LOCAL.')), title='pool.py, limits, a pool, and a trap', why='It opens connections until the server refuses.')}
<p>After 100 connections the server refused the next one with the words that you will meet in real logs. A new connection for each query made it at least five times slower than taking one from the pool, and this was on the same computer without encryption. Then 400 clients came at the same moment, and at most ten processes of Postgres served them all.</p>
<p>The last three lines show the trap. Client A set a time limit for his session and gave the connection back. Client B, who has never heard of client A, now has a limit of 50 milliseconds, and his reports are cancelled for no visible reason. If the setting is made only for the transaction, it disappears at the end, and the third line shows the normal value again.</p>
<h3>A pooler between all of them</h3>
<p>A pool inside each app process does not know of the others. That is why larger systems put a small separate program in between, for example PgBouncer. The app servers open as many connections to it as they like, since these are cheap there. The pooler itself keeps only a few to the database.</p>
<p>It has three modes. With session pooling, a client keeps its server connection until it goes away. This is safe and saves only the opening. With transaction pooling, the server connection returns after each transaction, and this brings the great gain from the animation. With statement pooling it returns after each statement, and transactions over several statements are no longer possible.</p>
<p>Transaction pooling has a price. Everything that lives in the session breaks, because the next transaction may run on another connection. The documentation of PgBouncer lists SET, LISTEN, prepared statements made by the SQL command PREPARE, temporary tables that survive the transaction, and advisory locks of the session. Prepared statements that the driver creates on the level of the protocol are supported in newer versions through a setting.</p>
{cfg('pgbouncer.ini, the lines that matter', '''[databases]
shop = host=10.0.0.5 dbname=shop

[pgbouncer]
pool_mode = transaction
max_client_conn = 5000
default_pool_size = 25
query_wait_timeout = 10
max_prepared_statements = 200
''', {5: 'The default is session.', 6: 'So many app connections may come in.', 7: 'So many go on to Postgres for each pair of user and database. The default is 20.', 8: 'Whoever has waited 10 seconds gets an error. That is better than waiting for ever.'}, 'ini')}
{field('connections', [
    ['Sorry, too many clients already', 'Multiply servers, processes and pool size. Then a pooler, not a higher limit'],
    ['Many connections with the state idle in transaction', 'Code that calls something else inside a transaction. Find it and set a timeout'],
    ['Requests wait, but the database is bored', 'The pool is too small, or something holds connections. Measure the waiting time for a connection as a value of its own'],
    ['Odd errors after switching on transaction pooling', 'Look for SET, LISTEN, advisory locks and temporary tables']])}
<h3>A larger pool often makes it slower</h3>
<p>When requests wait for a connection, the natural reaction is to double the pool. If the connections were idle, that hides the fault for a while. If they were working, the database now has twice as many queries at the same time on the same number of cores, and every one of them gets slower. Waiting in front of a full machine is better than crowding inside it.</p>
<p>Keep connections few and busy. Borrow one as late as possible, give it back as early as possible, and leave nothing of your own behind in it.</p>
''', kw=['connection pool', 'PgBouncer', 'transaction pooling', 'session pooling', 'max_connections', 'too many clients', 'idle in transaction', 'Little law', 'work_mem', 'prepared statements'])

K.lesson('vacuum', 'Old versions and VACUUM', f'''
<h3>The notice board that nobody tidies</h3>
<p>In a school hangs a notice board with the timetable. When a lesson changes, the secretary does not erase anything, because a teacher may be copying the board at this moment and would end up with half old and half new. She pins a new sheet beside the old one and writes on the old one that it has been replaced. The teachers who are already reading go on with the old sheets, and all who come later read the new ones. It works very well. But after a month the board is full of replaced sheets, and somebody has to take them down.</p>
<p>The board is the file of a table, the sheets are row versions, and the person who takes them down is VACUUM. You know the reason for the versions from the first chapter of this section: readers and writers do not block each other. The secretary would see when the last teacher has left. Postgres has to work it out, and one single reader who never leaves can hold up the whole tidying.</p>
<h3>What an update does to the file</h3>
<p>An UPDATE in Postgres never changes a row in place. It writes a complete new version, even if only one number of a long row has changed, and marks the old one as ended by this transaction. A DELETE only marks. A table with 100,000 rows in which every row is changed three times therefore holds 400,000 versions, of which 300,000 are dead. Reading the whole table means reading all of them. If the dead versions stay for ever, a small table becomes a slow giant. This is called bloat.</p>
<p>VACUUM goes through the table, looks for versions that nobody can see any more, and enters their places in a map of free space. The next inserts and updates use these places. In general the file does not become shorter. It stops growing. That is the normal and healthy state: a file with a certain share of free space that is used again and again.</p>
{viz('sdvacuum')}
<p>Four rows were changed three times. Without cleaning the file had four pages. With VACUUM after each round it stopped at two, since round three wrote into the places that round one had left. In the third run VACUUM worked just as often and freed nothing. A transaction from before the first change was still open. All versions that ended after its beginning must stay, because it might still ask for them.</p>
<h3>The same with real megabytes</h3>
{pg('vacuum', VAC, at(VAC, ('autovacuum_enabled = off', 'Only so that the automatic cleaning does not disturb the experiment. Never do this with a real table.'), ('pg_relation_size', 'The size of the file, without the indexes.'), ('REPEATABLE READ', 'This level keeps one picture of the data for the whole transaction.'), ('backend_xmin IS NOT NULL', 'Which session still holds back the cleaning.'), ('VACUUM FULL', 'Writes the table anew and locks it completely for this time.')), title='vacuum.py, a table in real megabytes', why='It rewrites 100,000 rows eleven times.')}
<p>The table began with 12 MB. Three changes without cleaning made it 48 MB, four times as much, one original and three generations of new versions. VACUUM did not make the file smaller, but the next three rounds cost no further space. Then somebody went to lunch with an open transaction, and the file grew to 72 MB, although VACUUM ran after each round. The view pg_stat_activity shows the culprit, with the state idle in transaction. In the end VACUUM FULL writes a new dense file of 12 MB. Do not run it on a living table without thought, because nobody may even read the table until it has finished. For large tables there are tools that build the copy beside the old one while work goes on.</p>
<h3>When the cleaning starts by itself</h3>
<p>Postgres has a background service called autovacuum. By default it visits a table when the number of dead versions exceeds 50 plus 20 percent of the rows. For a table with 1,000 rows that is after 250 changes. For one with 100 million rows it is after 20,000,050, and by then the cleaning is a job of hours. So set a smaller share for large tables.</p>
{cfg('For one large table, clean at one percent', '''ALTER TABLE orders SET (
    autovacuum_vacuum_scale_factor = 0.01,
    autovacuum_vacuum_threshold = 1000
);
''', {2: 'One percent in place of twenty. The cleaning comes more often and has less to do each time.'}, 'sql')}
<h3>Two more jobs of the same worker</h3>
<p>VACUUM does more than sweep. For every place that it wants to free in the table, it must first remove the entries of all indexes that point to it, otherwise an index would lead to a stranger who has moved in. This is why a table with many indexes takes so much longer to clean. It also keeps a small map with a mark for each page on which every row is visible to everybody. If a query needs only columns that are in the index, and the page carries this mark, Postgres answers from the index alone and never opens the table. A table that has not been cleaned for a long time loses these quick answers, and people then search for the reason in the query, where there is none.</p>
<h3>Changes that cost less</h3>
<p>Each new version normally needs a new entry in every index of the table. With eight indexes, one changed number means nine writes. Postgres can avoid this under two conditions: no indexed column was changed, and the same page still has room for the new version. This is called a heap-only tuple, or HOT. Such old versions can even be removed in passing, without VACUUM. For a table that is updated often, this gives you two pieces of advice. Do not put an index on a column that changes all the time, such as a counter or last_seen. And leave some room in each page with the setting fillfactor.</p>
{field('dead versions', [
    ['A table with few rows is slow', 'Compare the size of the file with the number of rows. Look at n_dead_tup in pg_stat_user_tables'],
    ['VACUUM runs and frees nothing', 'Search for the oldest open transaction, also on a replica with hot_standby_feedback, and for abandoned replication slots'],
    ['Autovacuum runs for days', 'It was started too late. Lower the share for this table, and do not switch it off because it disturbs'],
    ['A job queue in a table gets slower through the day', 'Rows are inserted and deleted all the time. Clean this table very often, or cut it into partitions']])}
<h3>Switching it off is the wrong lesson</h3>
<p>Autovacuum shows up in the charts, it reads and writes, and so people look for a way to turn it off. The load disappears for a week. Then the tables have grown, the queries read four times the data, and the cleaning that must be done now is a mountain. There is another reason too, and it is much more serious than slow queries. It gets a lesson of its own.</p>
<p>Each update leaves litter, and somebody has to be allowed to take it away. Clean early and often, and keep transactions short.</p>
''', kw=['VACUUM', 'autovacuum', 'bloat', 'dead tuples', 'MVCC', 'VACUUM FULL', 'HOT update', 'fillfactor', 'long transaction', 'xmin horizon'])

K.lesson('wraparound', 'The clock of transaction numbers', f'''
<h3>Two digits for the year</h3>
<p>A cellar archive writes the year on each box with two digits. For decades 87 comes before 93, and everybody finds what he needs. Then the year 2005 arrives, and the archivist looks at a box with 87. The rule says a larger number means later. So this box is from the future, and he sends the visitor away: we do not have that yet. The box is there, nobody has touched it, and it cannot be found.</p>
<p>The boxes are rows and the digits are transaction numbers. Postgres has 32 bits for them, which makes about four billion. In one respect the archivist is better off. He sees that the box is dusty and thinks again. The database follows its rule.</p>
<h3>Before and after on a circle</h3>
<p>Each transaction that writes gets a number, and each row version carries the number of the transaction that created it. A query may see a row if this transaction lies in the past. With numbers that always grow this would be a simple comparison. But after four billion they begin again from the start.</p>
<p>So the numbers are placed on a circle. From the current one, the two billion behind it are the past and the two billion ahead are the future. That works for ever, as long as no row is older than two billion transactions. A row that crosses this line jumps from the distant past into the distant future, and no query can see it. The animation has a circle with 16 numbers instead of four billion.</p>
{viz('sdxid')}
<p>Row A was written by transaction 2. At number 10 its age was 8, and it was still visible. At 11 it was gone, though nobody had deleted anything. With the emergency stop the database refuses to give out new numbers at age 7. And with freezing, VACUUM puts a mark on every row that is old enough for everybody to see. A marked row is always visible, and its number no longer plays a role.</p>
<h3>How quickly two billion are used up</h3>
<p>Two billion sounds like for ever. Calculate it once. With 5,000 writing transactions per second, 2,147,483,648 ÷ 5,000 = 429,497 seconds, and that is just under 5 days. The margin is not as large as it seems, and freezing is not something for one night in the year. By default Postgres begins a forced cleaning of a table as soon as its oldest number has reached an age of 200 million. In our example that happens after about 11 hours, even if autovacuum has been switched off.</p>
{pg('xid', XID, at(XID, ('age(xmin)', 'xmin is a hidden column: the number of the transaction that wrote this version. age() counts how many came after it.'), ('relfrozenxid', 'All rows of this table with older numbers are guaranteed to be frozen.'), ('for i in range(5000)', 'Every insert is a transaction of its own and uses up one number.'), ('VACUUM (FREEZE)', 'Mark everything that everybody can see, now and not later.'), ('datfrozenxid', 'The oldest table decides about the whole database.')), title='xid.py, the age of a row', why='It runs 5,000 small transactions.')}
<p>5,000 transactions later the row was 5,000 older. The ordinary VACUUM changed nothing about it. It skips freezing when the row is still so young, because the row may be changed again soon and the work would have been for nothing. After VACUUM with FREEZE the age of the table fell to 0. The row still shows its old number. Postgres keeps it for people who want to look, and sets a mark beside it that says that the number no longer counts.</p>
<h3>What happens at the end</h3>
<p>If the cleaning does not keep up, the warnings begin when 40 million numbers are left. When fewer than three million remain, the server gives out no more numbers. Reading still works. Every insert, update and delete fails until the oldest tables have been vacuumed. For a large table this can take many hours, and the shop is closed during all of them.</p>
{story('A Monday without writes', '20 July 2015, Sentry', '<p>Sentry collects error reports from other programs, and at that time it kept them in Postgres. The database wrote a great deal. On this Monday it reached the limit and stopped accepting writes, because the cleaning had not kept up. The team could only wait for hours while VACUUM worked its way through, and the service was down for most of the working day in the United States. In the end every table had been cleaned except one very large one. Its content was not critical, and they decided to empty it. Five minutes later the system was fully restored. In their report they describe what they changed: more workers for the cleaning, no artificial pauses, better hardware, and a plan to divide the tables over several databases. They also argue against the common advice to run autovacuum less often.</p>', 'https://blog.sentry.io/transaction-id-wraparound-in-postgres')}
<h3>One number to watch</h3>
<p>The nice thing about this danger is that it announces itself weeks ahead. One query shows the age of the oldest number in each database.</p>
{cfg('The query for your monitoring', '''SELECT datname, age(datfrozenxid) AS age,
       round(100.0 * age(datfrozenxid) / 2147483648, 1) AS percent
FROM pg_database ORDER BY age DESC;
''', {1: 'Normal is a value that climbs to about 200 million and falls again.'}, 'sql')}
<p>Set an alarm at 500 million. Normal operation never gets there, and at this point you still have three quarters of the way before you. If the value climbs and does not fall, look for the same suspects as in the last lesson: an open transaction, a forgotten prepared transaction, an abandoned replication slot, or a table that autovacuum cannot finish because somebody cancels it every night.</p>
{field('the clock', [
    ['autovacuum with the words to prevent wraparound', 'Leave it alone. It is doing the most important work of the day. It also does not give way to locks as easily as the normal one'],
    ['Numbers are used up very quickly', 'Combine many small writes into one transaction. A thousand rows in one transaction use one number'],
    ['The limit has been reached', 'Find and close old transactions and slots, then VACUUM the oldest tables in the normal way. Do not use VACUUM FULL here. The documentation warns against it']])}
<h3>Restarting does not help</h3>
<p>Under pressure someone will suggest a restart. The numbers are written in the rows on the disk, so they are the same after the restart, and the cleaning that had been running for six hours begins again. The only way out leads through the tables.</p>
<p>Other databases number their transactions with 64 bits or clean in another way, and do not have this particular problem. They have others. Learn the one clock that your database could run out of, and put it on the first page of your monitoring.</p>
''', kw=['transaction id wraparound', 'freeze', 'xid', 'relfrozenxid', 'datfrozenxid', 'autovacuum_freeze_max_age', 'Sentry', 'anti-wraparound vacuum'])

K.lesson('months', 'Large tables cut into months', f'''
<h3>One diary for each month</h3>
<p>A doctor writes all visits into one thick book. After twenty years it weighs as much as a child. To look something up from last week he turns the same heavy pages as for a visit of 1998. When the law says that entries older than ten years must be destroyed, he sits for days with a black pen. His colleague has a thin book for each month. She takes the right one from the shelf, and what is too old goes into the shredder as a whole.</p>
<p>The thick book is a table with a billion rows, and the thin ones are its partitions. In the last chapter partitions lay on many machines. Here they are all in the same database on the same machine, and the program still sees one table. The colleague has to remember which book belongs to which month. In Postgres, the planner does this from the condition in the query.</p>
<h3>What it is good for</h3>
<p>The main gain is not speed in finding one row. An index over a billion rows is only one or two levels deeper than one over ten million, as you calculated in the chapter on storage engines. The gain is in three other places.</p>
<p>First, deleting. DELETE of 100 million old rows marks each one as dead, writes all this into the log, and leaves the work to VACUUM. Dropping a partition removes a few files, and it takes moments. Second, memory. New rows go into the newest partition, whose index is small and stays in memory. With one gigantic index, inserts of random keys touch pages all over it. Third, the cleaning. VACUUM works table by table. Twelve old partitions that nobody changes any more are frozen once and then left in peace, and the work is on one small table.</p>
{pg('months', MONTHS, at(MONTHS, ('PARTITION BY RANGE', 'The parent holds no rows itself. It only knows the rule.'), ("'2026-01-01') TO", 'The beginning belongs to it, the end does not.'), ('INSERT INTO event SELECT', 'Written to the parent. Each row finds its partition.'), ("at = '2026-02-14'", 'The plan names a single partition.'), ('DETACH PARTITION', 'First cut it off. Then it is an ordinary table that can be saved or dropped.')), title='months.sql, three months and the end of January', why='It fills 300,000 rows into partitions.')}
<p>Look at the two plans. The question about 14 February reads only event_2026_02. Leaving out the others is called partition pruning. The second question has no date, and the plan reads all three partitions. With three it does not matter. With 500 partitions it does, because each one must be opened, even if it has no matching row. Then January leaves with two short commands. The 103,353 rows are gone, and there is nothing for VACUUM to clean up.</p>
<h3>Rules that surprise people</h3>
<p>A primary key or a unique constraint must contain the partition key. Postgres can only guarantee uniqueness within each partition, for the same reason as with shards. So the key becomes the pair of id and date, and the id alone could in theory appear twice. If a row arrives for which there is no partition, the insert fails. Somebody has to create the partition for the next month in time, and if this job fails silently, the site stops at midnight on the first. Create several months in advance and set an alarm for when fewer than two are left.</p>
{steps('Turn a large table into partitions while the service runs', [
    '<b>Create the new table beside it.</b> With the same columns and the partitions for the past and the next months.',
    '<b>Write into both.</b> New rows go to the old and the new table, by a trigger or in the program.',
    '<b>Copy the old rows in small portions.</b> 10,000 rows at a time, with a pause, and a note of how far you are. Use ON CONFLICT DO NOTHING, since some are already there.',
    '<b>Compare.</b> Count the rows for each day in both tables.',
    '<b>Switch.</b> Rename both tables in one short transaction. Keep the old one for some days.'])}
<h3>Other ways of cutting</h3>
<p>Besides ranges there are lists and hashes. A list fits when there are few fixed values, for example one partition for each country with its own rules for keeping data. A hash of the customer number divides a table without a natural date into, say, 16 equal parts. Nothing can be thrown away as a whole then, but VACUUM has 16 moderate jobs that can run side by side in place of one endless job. A partition may itself be partitioned again, first by month and then by customer. Use this only if you have measured the need, because the number of tables is multiplied.</p>
<h3>When it is worth it</h3>
<p>The Postgres documentation gives a rule of thumb: the benefits normally appear only when a table would otherwise be larger than the memory of the server. For smaller ones the partitions cost only planning and care. A good sign is a table with a natural end of life, such as logs, events, measurements or messages with a retention time. A bad sign is a table that is mostly asked without its partition key.</p>
{table(['Retention', 'Good size of a partition', 'Partitions to manage'], [
    ['30 days', 'One day', 'About 32'],
    ['2 years', 'One month', 'About 26'],
    ['10 years, rarely asked', 'One quarter or one year', '10 to 42']])}
<p>In words: choose the size so that you have a few dozen, and so that one of them is what you want to throw away at one time. Thousands of partitions are possible if nearly all queries can leave out nearly all of them, but each additional one costs memory and planning time.</p>
{field('partitioned tables', [
    ['A query became slower after the change', 'It does not contain the date. Add it, or this table should not be cut by date'],
    ['Inserts fail on the first of the month', 'The partition is missing. Create them well ahead, and check them every day'],
    ['The function around the column', 'WHERE extract(month from at) = 2 prevents pruning. Write a range from the first to the first'],
    ['Detaching waits for ever', 'It needs a lock. There is a variant with CONCURRENTLY. Do it at a quiet time and with a lock timeout']])}
<h3>It does not make a slow query fast</h3>
<p>Partitioning is often suggested as a cure for slow queries. If a query is slow because an index is missing, it will be slow on each of the 24 partitions as well. Try the index first. Partitions are a tool for the life of data: how it arrives, ages and leaves.</p>
<p>Give data with an expiry date a shelf for each month, and throw away shelves and not single sheets.</p>
''', kw=['table partitioning', 'partition pruning', 'retention', 'drop partition', 'detach partition', 'declarative partitioning', 'time series', 'unique constraint'])

K.lesson('keyvalue', 'DynamoDB and Cassandra: the questions come first', f'''
<h3>A kitchen that prepares for the menu</h3>
<p>In a home kitchen you have ingredients and cook whatever somebody wishes. It takes as long as it takes. A canteen for 3,000 people works the other way round. The menu is fixed on Monday, and everything is prepared for exactly these dishes, cut and portioned, some of it twice for two dishes. On Wednesday every plate is ready in ten seconds. If someone asks for an omelette, the answer is no, even though there are eggs.</p>
<p>Postgres is the home kitchen. You store facts, and the planner finds a way to answer almost any question. DynamoDB and Cassandra are canteens. You decide the questions in advance and store the data so that each question reads one place. The same fact may lie there twice, for two questions. In a canteen, too much food is thrown away in the evening. Here the second copy stays, and you have to keep it correct.</p>
<h3>What they promise</h3>
<p>The two are related by origin. Both have a hash of the partition key for choosing the machines, a sort key inside the partition, and several copies. Both leave out joins. The promise in return is steadiness. Finding one item costs the same with a thousand items as with a trillion, because it is always one partition and one place inside it. You add machines, and the total grows with them.</p>
<p>They differ in who does the work. DynamoDB is a service of Amazon. You see no machines, you pay for units of reading and writing, and splitting and repairing happen out of sight. A partition has three copies in three zones with one leader, who is chosen by a consensus protocol, and whoever asks for strong consistency is answered by the leader. In the 2022 paper the team reports a peak of 89.2 million requests per second during the Prime Day sale of 2021, with answers in single milliseconds. Cassandra is a program that you run yourself. It has no leader. Any copy takes a write, and the client chooses how many of them must answer, with R and W as in the chapter on replication.</p>
<h3>Designing backwards</h3>
<p>On paper you begin with the questions and not with the tables. For a shop: the profile of a customer, his ten newest orders, his orders of a month, all open orders of a month. Then build a key for each. If the customer is the partition key and the sort key begins with a word for the kind of item, the profile and the orders lie side by side, sorted by date.</p>
{run('items')}
<p>The first four questions were planned, and each costs between 1 and 3 read units. A query adds up the bytes of all items it reads and rounds up to 4 KB for the whole answer, so ten small orders together cost a single unit. Then comes a question that nobody had planned: all open orders of the shop. It reads all 62,000 items and costs 5,656 units, and most of what it read is thrown away. A filter does not help, because it works after the reading. The last lines add a second item for each open order, in partitions for each month. Now June costs 12 units. The price is that the program must remove this item as soon as the order is paid. A global secondary index does the same automatically, a moment later.</p>
<p>In real life one would not put every open order of a month into a single partition when there are very many of them, since a partition of DynamoDB takes 1,000 write units per second. The salt from the last chapter helps then.</p>
<h3>Limits that shape the design</h3>
{table(['', 'DynamoDB', 'Cassandra'], [
    ['One item or row', 'At most 400 KB', 'Keep it small as well'],
    ['One partition', '3,000 read and 1,000 write units per second', 'Slow when it gets very large. Add the month to the key'],
    ['One answer', 'At most 1 MB, then a mark for the next page', 'Pages as well'],
    ['Check and write in one step', 'A condition on the write, transactions at double price', 'Lightweight transactions, several rounds between copies'],
    ['Deleting', 'Done by the service', 'Writes a mark that is kept for ten days by default']])}
<p>To put the table into words: both want small items, many partitions of moderate size, and answers in pages. A message history needs the month or the week in its partition key, otherwise the partition of a busy channel grows for ever. And both offer checks such as only if this name is still free, for a higher price than a plain write.</p>
<h3>Deleting in Cassandra</h3>
<p>The last line of the table needs an explanation, because it causes real outages. If a machine is down while a row is deleted, it still has the row when it comes back. Without a trace of the deletion, the repair would see one copy with the row and two without it, and would kindly restore the row. So a delete writes a mark, the tombstone. By default it is kept for 864,000 seconds, which is ten days, and the repair has to run at least once in this time on every machine. It does not run by itself. You must schedule it.</p>
<p>The marks have a second effect. A table used as a queue, with rows written at one end and deleted at the other, has thousands of tombstones at its beginning. Each read for the next job must step over all of them. A queue is the classic example of what not to build with it.</p>
{field('key value and wide column stores', [
    ['The product team wants a new filter', 'A new question needs a new index or a new copy of the data and a run over all old rows. Plan days, not hours'],
    ['Some requests are throttled while the total is low', 'A hot partition. See the last chapter'],
    ['A deleted row is back', 'The repair did not run within the ten days'],
    ['Two copies of a fact differ', 'One of the two writes failed. Use a transaction, or derive the second from the stream of changes']])}
<h3>Not simply faster</h3>
<p>One hears that such databases are faster than SQL. For one row by its key, a Postgres with everything in memory answers just as quickly. The difference is what happens when data and load grow a hundredfold, and that nobody can write a query that brings down everything, since such queries are not offered. The price is flexibility. A young product that changes its questions every week suffers under it. A mature one with five questions and a billion users thrives.</p>
<p>Write down the questions, then the keys, then the data. If you cannot name the questions yet, stay with the home kitchen.</p>
''', kw=['DynamoDB', 'Cassandra', 'single table design', 'sort key', 'read unit', 'write unit', 'tombstone', 'gc_grace_seconds', 'repair', 'query first', 'denormalisation', 'wide column'])

K.lesson('newsql', 'Distributed SQL, and how to choose', f'''
<h3>One account book for three branches</h3>
<p>A bank has three branches in three towns. Customers want to walk into any of them and see the same book, with every payment in the same order. The directors also insist that nothing may stop if one branch burns down. So before any page counts, the clerk calls the others, and as soon as two of the three have written it down, it is valid. Each customer sees one book. Every line costs a telephone call.</p>
<p>This is the idea of distributed SQL, also called NewSQL: tables, joins and transactions as in Postgres, spread over many machines, with a majority of copies for each write. A clerk can hear on the phone whether the other is confused. A machine only has messages, some of which are lost, and a careful protocol replaces the common sense. The next section of the course explains such protocols from the ground up. Here we look at what they cost.</p>
<h3>From a table to ranges</h3>
<p>Inside, there is a single sorted map from keys to values. A row becomes one entry, with a key made of the table and the primary key. An index entry becomes another. The map is cut into ranges, and a range that has grown too large is split. Each range has three or more copies on different machines, which form a small group with a leader. All this you know from the last two chapters. What is new is that a transaction may touch any number of ranges and is still all or nothing.</p>
<p>The first widely known system of this kind was Spanner from Google, described in 2012. Google's advertising business had used a sharded MySQL, and the last resharding had taken over two years of intense effort. CockroachDB, YugabyteDB and TiDB brought similar ideas to everybody.</p>
{viz('sdnewsql')}
<p>The simple case is the second preset. Both rows are in one range, and one round between the zones was enough. With two ranges it took two rounds: first the provisional values had to be safe, then the record that says committed. In the third preset the record is sent along with the values and lists them. If all of them have arrived, the transaction counts, and the second round is saved. CockroachDB works this way and calls it parallel commits. The last two presets show failure. With one zone down, nothing changed for the client. With two down there is no majority, and the database refuses.</p>
<h3>What it costs</h3>
<p>Suppose a round takes 2 milliseconds between neighbouring zones and 100 milliseconds between two continents. A transaction with ten statements, sent one after the other, where each must ask a leader on the other continent, takes 10 × 100 milliseconds, a whole second. On a single Postgres with the disk beside it, the same ten statements need a few milliseconds. So the first rule is to keep the leaders near the users who write, and the second is to send as few separate statements as possible.</p>
<p>There is also a new kind of error. If two transactions touch the same rows, one of them may be told to begin again, more often than you are used to. The program must repeat the complete transaction, including its reads. A program that has never been written for this will show the error to the customer.</p>
<p>And growing primary keys, harmless in Postgres, put all inserts into the last range. Use random keys, or hash the first part.</p>
{fx('Time of a distributed commit', 'latency ≈ rounds between the copies × time of one round', 'One round for a single range, one or two for several ranges, depending on the protocol. Each statement that needs an answer from far away adds its own round.', key=True)}
<h3>Three questions for choosing</h3>
<p>You now have the whole shelf before you. Do not begin with the products. Begin with three questions. Do the writes fit on one machine, now and in three years? Are your questions fixed, or do they change? And must changes of several things be all or nothing?</p>
{table(['Situation', 'First choice', 'Why'], [
    ['Almost every new product', 'One Postgres with a standby', 'Any question, full transactions, one machine to understand'],
    ['Many reads, moderate writes', 'The same, with replicas and a cache', 'The ladder is far from its end'],
    ['Data divides cleanly by customer', 'Sharded Postgres', 'Transactions stay inside one customer'],
    ['Few fixed questions, huge and steady load', 'DynamoDB or Cassandra', 'The same cost for each request at any size'],
    ['Transactions over everything, more writes than one machine, or survival of a region', 'Distributed SQL', 'You pay with latency and money, and keep SQL'],
    ['Sums over billions of rows', 'A column store beside the main database', 'Another way of storing, see storage engines']])}
<p>In words: stay with one Postgres until a number forces you to leave. If the data falls apart into customers, shard by customer. If the questions are few and the load is enormous, take a key value store. If money moves between any two rows of a gigantic data set, pay for distributed SQL. And nothing forbids two of them side by side, as long as one is the source of truth and the other is filled from it.</p>
{steps('A decision written out: a chat app with 2 million daily users', [
    '<b>Count.</b> 2 million × 40 messages = 80 million per day. 80,000,000 ÷ 86,400 = 926 per second on average, and at a peak of five times that about 4,600.',
    '<b>Size.</b> 80 million × 300 bytes = 24 GB per day, 8.8 TB per year.',
    '<b>Questions.</b> The newest 50 messages of a conversation, and older ones on scrolling. Fixed since the first day.',
    '<b>Transactions.</b> A message stands alone. Users, friendships and payments do not.',
    '<b>Decision.</b> Users and payments in one Postgres. Messages in a store with the conversation and the month as the key. In the first year, a Postgres table partitioned by month would do as well.'])}
<h3>Moving is possible</h3>
<p>It is said that the choice of the database is for ever. It is expensive to change, but it is done all the time: write to both, copy, compare, switch the reading, switch the writing. A whole chapter later is about such moves. What really binds you is a different thing. If program code all over the company sends its own SQL to your tables, nobody can move them any more. Keep the access behind one service or one module, and the decision stays open.</p>
{ladder(
    '<p>One big, tidy cupboard is easier than ten small ones. Tidy it, throw away old things and let people take turns. Get more cupboards only when the big one is really full.</p>',
    '<p>One Postgres goes a long way with good indexes, a pool, replicas and partitions by month. It needs VACUUM. DynamoDB and Cassandra are quick for questions planned in advance. Distributed SQL keeps transactions and costs time.</p>',
    '<p>Watch connections, the oldest transaction, dead rows and the age of the transaction numbers. Use transaction pooling, short transactions and a lock timeout. Choose a new store because of a number, not because of a fashion.</p>',
    '<p>Every engine decides where coordination happens. A single node does it in memory, a key value store refuses it across partitions, and distributed SQL performs it over the network with consensus and two phase commit. The physical distance of the quorum sets the lowest possible latency of a write.</p>')}
{grow('Connect to a Postgres that you may use, and find the age of its oldest transaction number and the size of its three largest tables.', 'Run pgbench with 10, 50 and 90 clients against your own server, and draw the transactions per second. Find the point from which more clients do not help.', 'Take a service you know and write down for each step of the ladder whether it has been done, with one number as proof.')}
{setup('Tools for this chapter', [
    ('Postgres', 'Version 16. <code>brew install postgresql@16</code> on macOS, the packages of your distribution on Linux, or the installer or WSL on Windows. All programs here use only a local server.'),
    ('The driver', '<code>pip install "psycopg[binary]"</code> in a virtual environment.'),
    ('A load generator', 'pgbench comes with Postgres. <code>pgbench -i -s 10 test</code> creates the tables, <code>pgbench -c 20 -T 30 test</code> runs 20 clients for 30 seconds.'),
    ('A pooler', '<code>sudo apt install pgbouncer</code> or <code>brew install pgbouncer</code>, if you want to try the real one.')])}
{lab('A day in the life of a large table', 'Create a table with two million rows and an index on a column that you update often. Measure with pgbench or your own script how many updates per second are possible. Then do three things one after the other and measure again after each: remove the index on the column that changes, set fillfactor to 80 and rewrite the table with VACUUM FULL, and open a transaction in a second window and leave it open for ten minutes. Write down the size of the table and the updates per second after each step. In the end write a short note to a colleague who wants to switch off autovacuum.')}
<p>All these systems are answers to the same question, namely where the agreement takes place. Knowing where that is in yours tells you what it can do quickly, and what it never will.</p>
''', kw=['NewSQL', 'distributed SQL', 'Spanner', 'CockroachDB', 'parallel commits', 'two phase commit', 'choosing a database', 'majority', 'retry error', 'ranges'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The ladder</b>: find the expensive queries, repair, enlarge, pool, cache, replicate, move out, and divide last.',
    '<b>Connections</b>: few and busy. Give them back after each transaction, and leave no settings behind.',
    '<b>VACUUM</b>: updates leave dead versions. Clean early, and keep transactions short, because one open one holds everything back.',
    '<b>Transaction numbers</b>: two billion are the past. Freezing protects old rows. Watch the age and set an alarm.',
    '<b>Partitions by time</b>: throw away a month with one command, and always ask with the date.',
    '<b>DynamoDB and Cassandra</b>: questions first, then keys. An unplanned question reads everything.',
    '<b>Distributed SQL</b>: transactions over many machines, paid with rounds between the copies.'],
    'Next: Counting and checking at scale, with tables that are far too small to be exact.')}
{files('Two tasks: a check that finds the tables in danger, and a small table that charges read units like DynamoDB.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'The database is slow. What do you do first?', ['Add shards', 'Find the queries that use the most time in total', 'Add a replica', 'Change to another database'], 1, 'What would the sister in the bakery do.', 'Without a measurement you do not know which limit has been reached. A replica may help with reads, but a missing index would be slow on the replica as well.')
K.quiz('e', 'Why does each connection to Postgres cost something even when it is idle?', ['It blocks a table', 'A process of the operating system with its own memory exists for it', 'It writes to the log all the time', 'It costs nothing'], 1, 'The translators in the hall.', 'Each connection has its own process. Idle ones do not block tables, unless they are idle inside a transaction, and that is a different and more serious matter.')
K.quiz('e', 'What does an ordinary VACUUM normally do with the file of a table?', ['It makes it shorter', 'It marks places of dead versions as free, and the file mostly keeps its size', 'It deletes old rows that nobody has read for long', 'It rebuilds it completely'], 1, 'Look at the megabytes in the program.', 'The space is used again by later versions. Rebuilding is what VACUUM FULL does, with a lock on the whole table.')
K.quiz('m', 'VACUUM runs every minute, and the table grows all the same. What is the most likely reason?', ['VACUUM is broken', 'A transaction has been open for a long time', 'The table has too few indexes', 'The disk is too slow'], 1, 'Whom does VACUUM have to respect.', 'Versions that the open transaction could still see must stay. An abandoned replication slot can have the same effect.')
K.quiz('m', 'After switching to transaction pooling, some requests suddenly run with a wrong time zone. Why?', ['The pooler changes the time zone', 'Another client had used SET on this server connection', 'Postgres forgets settings', 'The clocks differ'], 1, 'What did client A leave behind.', 'SET belongs to the session, and the session is now shared. SET LOCAL inside the transaction, or a setting for the role, solves it.')
K.quiz('m', 'A table with events of two years is cut by month. Which query has no advantage from it?', ['All events of yesterday', 'The number of events in March', 'All events of user 7, without a date', 'Deleting everything older than two years'], 2, 'Which partitions can be left out.', 'Without a date, all partitions must be asked. The deletion is the greatest winner, because it becomes a DROP.')
K.quiz('m', 'In DynamoDB you query 40 orders and use a filter so that only 2 come back. What do you pay for?', ['2 orders', '40 orders', 'Nothing, if the filter is indexed', 'The whole table'], 1, 'When does the filter work.', 'The filter is applied after reading. The key condition decides what is read, so put into the sort key whatever you want to select by.')
K.quiz('m', 'A deleted row reappears in Cassandra after three weeks. What happened?', ['Somebody restored a backup', 'A machine had missed the delete, and no repair ran before the tombstone was thrown away', 'Cassandra never deletes', 'The clock was changed'], 1, 'Think about the ten days.', 'After ten days the tombstone may be removed. The old copy on the forgotten machine then looks like a row that the others are missing, and it is copied back.')
K.quiz('h', 'Postgres warns that only 35 million transaction numbers are left. What is the right reaction?', ['Restart the server', 'Switch off autovacuum to save load', 'Close old transactions, remove abandoned slots and VACUUM the oldest tables', 'VACUUM FULL on all tables'], 2, 'Where are the old numbers written.', 'They are in the rows, so a restart changes nothing. VACUUM FULL locks each table and needs space for a second copy, and the documentation warns against it in this situation.')
K.quiz('h', '30 app servers have a pool of 20 connections each, and the database has 16 cores. Requests wait for a connection. The database is at 95 percent processor load. What helps?', ['Pools of 50', 'A higher max_connections', 'Fewer and cheaper queries at the same time, for example repairing the most expensive one', 'More app servers'], 2, 'Where is the real bottleneck.', '600 connections already compete for 16 cores. More of them only increase the crowd. The waiting is a sign and not the cause.')
K.quiz('h', 'In a distributed SQL database a transaction of 8 single statements takes 700 ms from another continent, but only 20 ms in the region of the leader. What is the best change?', ['More replicas', 'Send the whole transaction as one request to a service that runs in the region of the leader', 'Larger machines', 'Use fewer indexes'], 1, 'How often is the ocean crossed.', 'The statements cross the ocean one after the other. One request that starts all of them near the leader crosses it once. More replicas do not shorten the way.')
K.quiz('x', 'A startup with 5,000 users plans a sharded database with 64 shards, because it expects growth. What is the best advice?', ['Do it, later it will be harder', 'Use one Postgres, put the customer id into every table and every query, and define at which load you will think again', 'Use Cassandra, it grows without limits', 'Use distributed SQL to be safe'], 1, 'What can be prepared cheaply.', 'The customer id everywhere is almost free today and makes a later division possible. The other three pay the full price now, with slower development, for a load that may never come or may look quite different.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '25 app servers run 4 processes each, and each process has a pool of 8 connections. How many connections can reach the database?', '800', 'Multiply all three.', ['25 × 4 = 100 processes.', '100 × 8.', eq('800 connections')], check=800)
K.calc('e', 'A service has 3,000 transactions per second, each holding its connection for 4 ms. How many connections are busy on average?', '12', 'Little\'s law.', ['4 ms = 0.004 s.', '3,000 × 0.004.', eq('12 connections')], check=12)
K.calc('m', 'With the default settings, autovacuum starts at 50 plus 20 percent of the rows. A table has 40 million rows and 400,000 dead versions arise in an hour. After how many hours does the cleaning start? One digit after the point.', '20.0', 'First the limit, then the division.', ['0.2 × 40,000,000 + 50 = 8,000,050.', '8,000,050 ÷ 400,000.', eq('20.0 hours')], check=20, tol=0.05)
K.calc('m', 'A database uses 8,000 transaction numbers per second. How many days until 2,147,483,648 are used up, if nothing is frozen? One digit after the point.', '3.1', 'Seconds first, then days.', ['2,147,483,648 ÷ 8,000 = 268,435 s.', '268,435 ÷ 86,400 = 3.107.', eq('3.1 days')], check=3.1, tol=0.05)
K.calc('m', 'A table has rows of 200 bytes, 10 million of them. Each row is updated 4 times without any VACUUM. How large is it afterwards, in GB, without overhead?', '10', 'Count the versions.', ['Each row has 1 + 4 = 5 versions.', '10,000,000 × 5 × 200 bytes.', eq('10 GB')], check=10)
K.calc('m', 'A strongly consistent query in DynamoDB returns 25 items of 700 bytes. How many read units of 4 KB (4,096 bytes) does it cost?', '5', 'Add first and round once.', ['25 × 700 = 17,500 bytes.', '17,500 ÷ 4,096 = 4.27.', eq('5 units')], check=5)
K.calc('h', 'One round between the zones takes 3 ms. A transaction sends 5 statements one after the other, and each needs one round. The commit needs 2 more rounds. With a better design, all 5 are sent together in one round and the commit is done in the same round. How many ms are saved?', '18', 'Count the rounds before and after.', ['Before: 5 + 2 = 7 rounds, 21 ms.', 'After: 1 round, 3 ms.', eq('21 − 3 = 18 ms')], check=18)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('tablecheck', 'm', 'Which tables are in danger',
         '<p>Write <code>in_danger(tables, oldest_tx_minutes)</code>. Each table is a dictionary with <code>name</code>, <code>rows</code>, <code>dead</code>, <code>age</code> and optionally <code>scale</code> (default 0.2). Return a list of texts in the order of the tables. For each table, in this order: if dead is greater than 50 + scale × rows, add <code>"NAME: vacuum due"</code>. If dead is greater than rows, add <code>"NAME: bloated"</code>. If age is greater than 500,000,000, add <code>"NAME: freeze now"</code>. At the end, if any table is due or bloated and the oldest transaction has been open for more than 30 minutes, add <code>"close the old transaction first"</code>.</p>',
         '''
def in_danger(tables, oldest_tx_minutes):
    # your code here
    return []
''', [('in_danger([{"name": "a", "rows": 1000, "dead": 250, "age": 5}], 0)', []),
      ('in_danger([{"name": "a", "rows": 1000, "dead": 251, "age": 5}], 0)', ['a: vacuum due']),
      ('in_danger([{"name": "a", "rows": 10, "dead": 40, "age": 5}], 90)', ['a: bloated', 'close the old transaction first']),
      ('in_danger([{"name": "big", "rows": 1000000, "dead": 20000, "age": 600000000, "scale": 0.01}], 5)', ['big: vacuum due', 'big: freeze now']),
      ('in_danger([{"name": "x", "rows": 100, "dead": 0, "age": 500000001}], 90)', ['x: freeze now'])],
         '''
def in_danger(tables, oldest_tx_minutes):
    out, dirty = [], False
    for t in tables:
        due = t["dead"] > 50 + t.get("scale", 0.2) * t["rows"]
        bloated = t["dead"] > t["rows"]
        dirty = dirty or due or bloated
        if due:
            out.append(f"{t['name']}: vacuum due")
        if bloated:
            out.append(f"{t['name']}: bloated")
        if t["age"] > 500_000_000:
            out.append(f"{t['name']}: freeze now")
    if dirty and oldest_tx_minutes > 30:
        out.append("close the old transaction first")
    return out
''', 'Remember in one variable whether any table was dirty.', '<p>The numbers for a real check come from pg_stat_user_tables, pg_class and pg_stat_activity. The last message is the most useful one, because without it people start VACUUM by hand again and again and wonder why nothing changes.</p>')
K.assign('readunits', 'h', 'A table that charges for reading',
         '<p>Write a class <code>Table</code> with <code>put(pk, sk, size)</code>, which stores or replaces an item, and <code>query(pk, prefix="", newest=False, limit=None, strong=False, where=None)</code>. The query takes the items of this partition whose sort key begins with the prefix, sorted by sort key, in reverse if newest is true, and only the first <code>limit</code> of them. These are the items that are read. If <code>where</code> is a function, only those items whose sort key passes it are returned, but all items read are charged. Return the pair (list of sort keys, units). Units: the total size of the read items divided by 4,096 and rounded up, at least 1, and half of that if strong is false.</p>',
         '''
class Table:
    def __init__(self):
        pass

    def put(self, pk, sk, size):
        pass

    def query(self, pk, prefix="", newest=False, limit=None, strong=False, where=None):
        # your code here
        return [], 0


def demo():
    t = Table()
    for n in range(1, 10):
        t.put("c1", f"ORDER#{n}", 1000)
    t.put("c1", "PROFILE", 200)
    t.put("c2", "ORDER#1", 9000)
    return t
''', [('demo().query("c1", "PROFILE", strong=True)', (['PROFILE'], 1)),
      ('demo().query("c1", "ORDER#", newest=True, limit=3)', (['ORDER#9', 'ORDER#8', 'ORDER#7'], 0.5)),
      ('demo().query("c1", "ORDER#", strong=True)[1]', 3),
      ('demo().query("c1", "ORDER#", strong=True, where=lambda k: k.endswith("4"))', (['ORDER#4'], 3)),
      ('demo().query("c2", strong=False)', (['ORDER#1'], 1.5)),
      ('demo().query("nobody", strong=True)', ([], 1))],
         '''
import math


class Table:
    def __init__(self):
        self.parts = {}

    def put(self, pk, sk, size):
        self.parts.setdefault(pk, {})[sk] = size

    def query(self, pk, prefix="", newest=False, limit=None, strong=False, where=None):
        part = self.parts.get(pk, {})
        read = sorted((k for k in part if k.startswith(prefix)), reverse=newest)[:limit]
        units = max(1, math.ceil(sum(part[k] for k in read) / 4096))
        found = [k for k in read if where is None or where(k)]
        return found, units if strong else units / 2


def demo():
    t = Table()
    for n in range(1, 10):
        t.put("c1", f"ORDER#{n}", 1000)
    t.put("c1", "PROFILE", 200)
    t.put("c2", "ORDER#1", 9000)
    return t
''', 'First find the items that are read, then charge, and apply the condition only afterwards.', '<p>The fourth test is the heart of it. The filter returns one order and pays for nine. Since the limit also works before the filter, a query with a limit of 10 and a filter can return nothing at all, although there are matches further on. This surprises many people in real projects.</p>')

K.must('The ladder', 'Measure, repair queries, enlarge, pool, cache, replicate, move out. Divide the data last.')
K.must('Connections', 'Each one is a process. Few and busy ones win. Transaction pooling breaks everything that lives in the session.')
K.must('VACUUM', 'Updates leave dead versions, and VACUUM frees their places. One long open transaction stops it for all tables.')
K.must('Wraparound', 'Two billion transaction numbers are the past. Rows must be frozen before that. Alarm at an age of 500 million.')
K.must('Partition by time', 'Dropping a month is quick and leaves no litter. Queries need the date.')
K.must('Key value stores', 'Fixed questions, steady cost, no joins. Filters are paid for in full.')
K.must('Distributed SQL', 'Full transactions over many machines. A commit costs one or two rounds between the copies.')

T = K.topic(
    slug='sd-databases-at-scale', topic='sd-databases-at-scale', step=(2, 'Data on many machines', 'sd-d2', 'Copies of the same data and what happens when they disagree, data divided over many machines, how real databases grow, and counting with very little memory.', 'Intermediate'),
    title='Databases at scale', short='Databases at scale', badge='3.7', minutes=140,
    lead='How far a single Postgres can go, and what comes after it. You exhaust the connections of a real server, watch a table grow because somebody left a transaction open, see how old rows could vanish when the transaction numbers come round, cut a table into months, and then compare DynamoDB, Cassandra and distributed SQL.',
    desc='scaling Postgres, connection pool, PgBouncer, transaction pooling, VACUUM, autovacuum, bloat, transaction id wraparound, freeze, table partitioning, partition pruning, DynamoDB, Cassandra, tombstones, single table design, Spanner, CockroachDB, distributed SQL, choosing a database',
    summary='Pools, VACUUM, wraparound and partitions on a real Postgres, then DynamoDB, Cassandra and distributed SQL, and how to choose.',
    keywords=['PgBouncer', 'VACUUM', 'wraparound', 'partitioning', 'DynamoDB', 'Cassandra', 'NewSQL'],
    recap='<p>One well kept Postgres goes further than most products ever need. Leave it only because of a number, and know what you give up.</p>',
    added='2026-12-25')
