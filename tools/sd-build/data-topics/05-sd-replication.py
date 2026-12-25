# Data and storage 3.5: replication. A primary and standbys on real Postgres 16 servers, what a commit waits for, what a
# reader of a lagging copy sees, a failover with two primaries and its repair, two leaders, quorums and mergeable data.
# Checked against the PostgreSQL 16 documentation sources (high-availability.sgml: streaming replication is asynchronous by
# default, eventually consistent standbys, replication slots, remote_apply and causal consistency, the STONITH paragraph,
# commits that may never finish when a synchronous standby is gone. config.sgml: synchronous_commit, wal_sender_timeout 60 s,
# max_standby_streaming_delay 30 s, max_slot_wal_keep_size. logical-replication.sgml: an update is applied even if the row was
# changed locally, a violated constraint stops the replication, sequences and DDL are not replicated.
# ref/create_subscription.sgml: origin. ref/pg_rewind.sgml), GitHub, "October 21 post-incident analysis", 30 October 2018,
# DeCandia and others, "Dynamo", SOSP 2007 (R + W > N, common setting 3,2,2, sloppy quorum, hinted handoff, a deleted item can
# resurface, 99.94 percent of requests saw one version), the Apache Cassandra documentation (page Dynamo: QUORUM, last write
# wins by timestamp, read repair, hints, Merkle tree repair. cassandra.yaml: max_hint_window 3h), and Shapiro, Preguica,
# Baquero, Zawirski, "A comprehensive study of Convergent and Commutative Replicated Data Types", Inria RR-7506, January 2011
# (G-Counter, PN-Counter, LWW register, OR-Set). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from pykit import chapter, run, files, grow
from coreaikit import recap
from sdkit import see, real, pg, story, field, cfg, setup, lab, tmpl

chapter('sd-replication')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('quorum', r'''
from itertools import combinations

def groups(n, w, r):
    """How many pairs of a write group and a read group have no member in common?"""
    apart = total = 0
    for wrote in combinations(range(n), w):
        for asked in combinations(range(n), r):
            total += 1
            if not set(wrote) & set(asked):
                apart += 1
    return apart, total

print(" N W R   pairs without a common copy   down copies that writing / reading survives")
for n, w, r in [(3, 1, 1), (3, 2, 1), (3, 2, 2), (3, 3, 1), (5, 3, 2), (5, 3, 3)]:
    apart, total = groups(n, w, r)
    print(f" {n} {w} {r}   {apart:3d} of {total:3d} = {apart / total:4.0%}                {n - w} / {n - r}")

# a majority read when the write reached only one copy before the writer crashed
print()
versions = [2, 1, 1]
for asked in combinations(range(3), 2):
    print("asked copies", [i + 1 for i in asked], "-> version", max(versions[i] for i in asked))
''', long=True)

K.code('crdt', r'''
from itertools import permutations

def merge(a, b):                               # the larger number in each place
    return {k: max(a.get(k, 0), b.get(k, 0)) for k in sorted(a.keys() | b.keys())}

# three phones counted alone. Likes and withdrawn likes are kept apart.
plus  = [{"a": 5}, {"b": 2}, {"c": 4}]
minus = [{"a": 1}, {}, {"c": 1}]

results = set()
for order in permutations([0, 1, 2, 0]):       # phone 0 even sends its state twice
    p, m = {}, {}
    for i in order:
        p, m = merge(p, plus[i]), merge(m, minus[i])
    results.add(sum(p.values()) - sum(m.values()))
print("counter, all orders give:", results)

# a shopping basket: every added thing gets a tag of its own, a removal lists the tags that it has seen
class Basket:
    def __init__(self):
        self.added, self.removed = set(), set()

    def add(self, thing, tag):
        self.added.add((thing, tag))

    def remove(self, thing):
        self.removed |= {pair for pair in self.added if pair[0] == thing}

    def merge(self, other):
        self.added |= other.added
        self.removed |= other.removed

    def things(self):
        return sorted({thing for thing, tag in self.added - self.removed})

phone, laptop = Basket(), Basket()
phone.add("milk", "p1"); phone.add("tea", "p2")
laptop.merge(phone)
print("both see:", laptop.things())
phone.remove("milk")                           # on the phone, without a network
laptop.add("milk", "l1")                       # at the same time on the laptop
laptop.remove("tea")
phone.merge(laptop); laptop.merge(phone)
print("phone: ", phone.things(), " laptop:", laptop.things())
phone.remove("milk"); laptop.merge(phone)
print("after one more removal:", laptop.things(), " tags kept:", len(laptop.added), "added,", len(laptop.removed), "removed")
''', long=True)

CLUSTER = r'''
# Starts and stops a small family of Postgres 16 servers: one primary and up to two standbys. The other programs import it.
import os, shutil, subprocess, tempfile, time
import psycopg

BIN = os.environ.get("SD_PG_BIN", "/usr/lib/postgresql/16/bin")
PORTS = [int(p) for p in os.environ.get("SD_PG_PORTS", "5522 5523 5524").split()]
AS = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []

class Cluster:
    def __init__(self, names):
        self.home = tempfile.mkdtemp(prefix="pg-family-", dir="/tmp")
        os.chmod(self.home, 0o777)
        self.port = dict(zip(names, PORTS))

    def run(self, tool, *args):
        out = subprocess.run([*AS, f"{BIN}/{tool}", *args], cwd="/tmp", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True)
        if out.returncode:
            raise RuntimeError(out.stdout)
        return out.stdout

    def dir(self, name):
        return f"{self.home}/{name}"

    def start(self, name, **settings):
        with open(self.dir(name) + "/postgresql.auto.conf", "a") as f:
            for key, value in dict(port=self.port[name], **settings).items():
                f.write(f"{key} = '{value}'\n")
        self.run("pg_ctl", "-D", self.dir(name), "-w", "-l", self.dir(name) + ".log", "start")

    def primary(self, name, **settings):
        self.run("initdb", "-D", self.dir(name), "-U", "postgres", "-A", "trust")
        self.start(name, listen_addresses="127.0.0.1", unix_socket_directories="/tmp", wal_log_hints="on", **settings)

    def standby(self, name, source, **settings):
        # copies all files of the running primary, and -R writes down where to stream from
        self.run("pg_basebackup", "-D", self.dir(name), "-R", "-X", "stream", "-c", "fast", "-d",
                 f"host=127.0.0.1 port={self.port[source]} user=postgres application_name={name}")
        self.start(name, **settings)

    def stop(self, name, how="fast"):
        self.run("pg_ctl", "-D", self.dir(name), "-m", how, "stop")

    def promote(self, name):
        self.run("pg_ctl", "-D", self.dir(name), "-w", "promote")

    def connect(self, name):
        return psycopg.connect(f"host=127.0.0.1 port={self.port[name]} user=postgres dbname=postgres", autocommit=True)

    def close(self):
        for name in self.port:
            try:
                self.stop(name, "immediate")
            except RuntimeError:
                pass                               # it was not running
        shutil.rmtree(self.home, ignore_errors=True)

def one(db, sql, *args):
    return db.execute(sql, args).fetchone()[0]

def wait_for(db, lsn):
    while not one(db, "SELECT pg_last_wal_replay_lsn() >= %s::pg_lsn", lsn):
        time.sleep(0.01)

if __name__ == "__main__":
    c = Cluster(["delhi", "mumbai"])
    try:
        c.primary("delhi")
        delhi = c.connect("delhi")
        delhi.execute("CREATE TABLE stock (item text PRIMARY KEY, pieces int)")
        delhi.execute("INSERT INTO stock VALUES ('rice', 40)")
        c.standby("mumbai", "delhi")
        mumbai = c.connect("mumbai")
        print("in Mumbai:", mumbai.execute("SELECT * FROM stock").fetchall(), " came with the copy")

        delhi.execute("INSERT INTO stock VALUES ('salt', 15)")
        delhi.execute("UPDATE stock SET pieces = 39 WHERE item = 'rice'")
        lsn = one(delhi, "SELECT pg_current_wal_lsn()")
        wait_for(mumbai, lsn)
        print("in Mumbai:", mumbai.execute("SELECT * FROM stock ORDER BY item").fetchall(), " came with the log")

        same = one(mumbai, "SELECT pg_last_wal_replay_lsn()") == lsn
        print("both have reached the same place in the log:", same)
        try:
            mumbai.execute("UPDATE stock SET pieces = 38 WHERE item = 'rice'")
        except psycopg.Error as e:
            print("a write in Mumbai:", e)
        row = delhi.execute("SELECT application_name, state, sync_state FROM pg_stat_replication").fetchone()
        print("Delhi knows its copies:", row)
    finally:
        c.close()
'''

WAITING = r'''
# What a commit waits for. A standby that is slow at carrying out, and one that has stopped answering.
import os
import signal
import threading
import time

from cluster import Cluster, one, wait_for

c = Cluster(["primary", "standby"])
try:
    c.primary("primary")
    c.standby("standby", "primary")
    db, watcher, standby = c.connect("primary"), c.connect("primary"), c.connect("standby")
    db.execute("CREATE TABLE orders (id int PRIMARY KEY)")
    db.execute("ALTER SYSTEM SET synchronous_standby_names = 'standby'")     # from now on, commits wait for it
    db.execute("SELECT pg_reload_conf()")
    while one(watcher, "SELECT sync_state FROM pg_stat_replication") != "sync":
        time.sleep(0.05)

    def order(n, level):
        db.execute(f"SET synchronous_commit = '{level}'")
        db.execute("INSERT INTO orders VALUES (%s)", (n,))
        here = one(watcher, "SELECT pg_current_wal_flush_lsn()")
        has_log = one(standby, "SELECT pg_last_wal_receive_lsn() >= %s::pg_lsn", here)
        visible = one(standby, "SELECT count(*) = 1 FROM orders WHERE id = %s", n)
        print(f"   order {n}, {level:12s} confirmed. In the log of the standby: {has_log}, visible there: {visible}")

    print("the standby receives, but is held back in carrying out")
    wait_for(standby, one(db, "SELECT pg_current_wal_lsn()"))
    standby.execute("SELECT pg_wal_replay_pause()")
    order(1, "on")
    standby.execute("SELECT pg_wal_replay_resume()")
    print("the standby is healthy again")
    order(2, "remote_apply")

    print("the standby is frozen, and the connection still looks open")
    receiver = one(standby, "SELECT pid FROM pg_stat_wal_receiver")
    os.kill(receiver, signal.SIGSTOP)
    order(3, "local")

    def patience():
        time.sleep(2)
        what = one(watcher, "SELECT wait_event FROM pg_stat_activity WHERE pid = %s", db.info.backend_pid)
        print("   order 4 is still waiting after 2 seconds, for", what)
        watcher.execute("SELECT pg_cancel_backend(%s)", (db.info.backend_pid,))

    db.add_notice_handler(lambda n: print("   warning:", n.message_detail))
    threading.Thread(target=patience).start()
    order(4, "on")
    os.kill(receiver, signal.SIGCONT)
finally:
    c.close()
'''

LAG = r'''
# One primary and two standbys. One of them is held back, as if it were busy. We look at what a reader sees.
from cluster import Cluster, one, wait_for

c = Cluster(["primary", "near", "far"])
try:
    c.primary("primary")
    c.standby("near", "primary")
    c.standby("far", "primary")
    primary, near, far = (c.connect(n) for n in ("primary", "near", "far"))
    primary.execute("CREATE TABLE comments (id int PRIMARY KEY, name text, words text)")
    start = one(primary, "SELECT pg_current_wal_lsn()")
    wait_for(near, start)
    wait_for(far, start)
    far.execute("SELECT pg_wal_replay_pause()")              # still receives the log, does not carry it out

    def page(server):
        return [w for w, in server.execute("SELECT words FROM comments ORDER BY id")]

    primary.execute("INSERT INTO comments VALUES (1, 'Asha', 'Who has the key?')")
    mine = one(primary, "SELECT pg_current_wal_lsn()")
    wait_for(near, mine)
    print("1. Asha writes, then reloads on far: ", page(far))
    print("2. Bilal opens the page on near:     ", page(near))
    print("   Bilal reloads, now from far:      ", page(far))

    behind = one(primary, "SELECT pg_wal_lsn_diff(%s, %s)", mine, one(far, "SELECT pg_last_wal_replay_lsn()"))
    print("3. far is behind by some bytes:      ", behind > 0)

    def read_after(lsn, servers):
        """Take the first copy that has reached this place in the log, else ask the primary."""
        for name, server in servers:
            if one(server, "SELECT pg_last_wal_replay_lsn() >= %s::pg_lsn", lsn):
                return name, page(server)
        return "primary", page(primary)

    print("4. with a marker, only far to choose:", read_after(mine, [("far", far)]))
    print("   with a marker, both to choose:    ", read_after(mine, [("far", far), ("near", near)]))
    far.execute("SELECT pg_wal_replay_resume()")
    wait_for(far, mine)
    print("5. far has caught up:                ", read_after(mine, [("far", far)]))
finally:
    c.close()
'''

FAILOVER = r'''
# A failover that loses orders, two primaries at the same time, and the repair with pg_rewind.
import re

from cluster import Cluster, one, wait_for

c = Cluster(["east", "west"])
try:
    c.primary("east", wal_keep_size="256MB")
    c.standby("west", "east")
    east, west = c.connect("east"), c.connect("west")
    east.execute("CREATE TABLE orders (id int PRIMARY KEY, what text)")
    for n, what in enumerate(("tea", "rice", "salt"), 1):
        east.execute("INSERT INTO orders VALUES (%s, %s)", (n, what))
    wait_for(west, one(east, "SELECT pg_current_wal_lsn()"))

    def orders(db):
        return " ".join(f"{i}:{w}" for i, w in db.execute("SELECT id, what FROM orders ORDER BY id"))

    # the line between the two is cut. West stops receiving, and both keep running.
    west.execute("ALTER SYSTEM SET primary_conninfo = ''")
    west.execute("SELECT pg_reload_conf()")
    while one(west, "SELECT count(*) FROM pg_stat_wal_receiver"):
        pass
    east.execute("INSERT INTO orders VALUES (4, 'lamp')")
    east.execute("INSERT INTO orders VALUES (5, 'pen')")
    print("east has confirmed:   ", orders(east))

    c.promote("west")                                        # the watchman cannot reach east, so west takes over
    west.execute("INSERT INTO orders VALUES (4, 'soap')")
    west.execute("INSERT INTO orders VALUES (5, 'milk')")
    east.execute("INSERT INTO orders VALUES (6, 'cup')")     # some customers still reach east
    print("two primaries:   east ", orders(east))
    print("                 west ", orders(west))
    print("still a standby? east ", one(east, "SELECT pg_is_in_recovery()"), " west", one(west, "SELECT pg_is_in_recovery()"))

    a, b = (dict(db.execute("SELECT id, what FROM orders").fetchall()) for db in (east, west))
    print("one number, two orders:", [i for i in a if i in b and a[i] != b[i]], " only in east:", [i for i in a if i not in b])

    # the repair: east has to follow west. The orders that only east knows were saved in a above.
    c.stop("east")
    said = c.run("pg_rewind", "-D", c.dir("east"), "-R", "--source-server",
                 f"host=127.0.0.1 port={c.port['west']} user=postgres dbname=postgres")
    print("pg_rewind:            ", "they diverged on", re.search(r"timeline \d+", said).group(), "/", said.splitlines()[-1].split(": ")[-1])
    c.start("east")
    east = c.connect("east")
    wait_for(east, one(west, "SELECT pg_current_wal_lsn()"))
    print("after it:        east ", orders(east))
    print("still a standby? east ", one(east, "SELECT pg_is_in_recovery()"))
finally:
    c.close()
'''

MULTI = r'''
# Two servers that both accept writes, each one a subscriber of the other. The line between them is cut for a while.
import time

from cluster import Cluster, one

c = Cluster(["delhi", "london"])
try:
    for name in ("delhi", "london"):
        c.primary(name, wal_level="logical")
    delhi, london = c.connect("delhi"), c.connect("london")
    for name, db in (("delhi", delhi), ("london", london)):
        db.execute("CREATE TABLE note (id int PRIMARY KEY, words text)")
        db.execute("INSERT INTO note VALUES (1, 'draft')")
        db.execute("CREATE PUBLICATION changes FOR TABLE note")
    for me, db, other in (("delhi", delhi, "london"), ("london", london, "delhi")):
        db.execute(f"CREATE SUBSCRIPTION from_{other} CONNECTION 'host=127.0.0.1 port={c.port[other]} user=postgres dbname=postgres' "
                   "PUBLICATION changes WITH (copy_data = false, origin = none)")      # none: do not send on what came from others

    def words(db, n):
        row = db.execute("SELECT words FROM note WHERE id = %s", (n,)).fetchone()
        return row and row[0]

    def until(test):
        for _ in range(400):
            if test():
                return True
            time.sleep(0.05)
        return False

    delhi.execute("INSERT INTO note VALUES (2, 'from Delhi')")
    london.execute("INSERT INTO note VALUES (3, 'from London')")
    until(lambda: words(london, 2) and words(delhi, 3))
    print("both write, no quarrel:  Delhi has", words(delhi, 3), "/ London has", words(london, 2))

    def line(state):
        delhi.execute(f"ALTER SUBSCRIPTION from_london {state}")
        london.execute(f"ALTER SUBSCRIPTION from_delhi {state}")
        want = 0 if state == "DISABLE" else 1
        for db in (delhi, london):
            until(lambda: one(db, "SELECT count(*) FROM pg_stat_subscription WHERE pid IS NOT NULL") == want)

    line("DISABLE")
    delhi.execute("UPDATE note SET words = 'Delhi version' WHERE id = 1")
    london.execute("UPDATE note SET words = 'London version' WHERE id = 1")
    line("ENABLE")
    until(lambda: words(delhi, 1) == "London version" and words(london, 1) == "Delhi version")
    time.sleep(1)
    print("the same note, changed on both sides while the line was cut")
    print("   Delhi now says: ", words(delhi, 1))
    print("   London now says:", words(london, 1))

    line("DISABLE")
    delhi.execute("INSERT INTO note VALUES (4, 'four from Delhi')")
    london.execute("INSERT INTO note VALUES (4, 'four from London')")
    delhi.execute("INSERT INTO note VALUES (5, 'five from Delhi')")
    delhi.execute("ALTER SUBSCRIPTION from_london ENABLE")
    london.execute("ALTER SUBSCRIPTION from_delhi ENABLE")
    until(lambda: one(london, "SELECT apply_error_count FROM pg_stat_subscription_stats") > 0)
    print("the same new number on both sides")
    print("   errors counted in London:", one(london, "SELECT apply_error_count > 0 FROM pg_stat_subscription_stats"))
    print("   note 5 arrived in London:", words(london, 5))
finally:
    c.close()
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('copies', 'One leader and its followers', f'''
<h3>The choir book and its copies</h3>
<p>A village choir sings from one book. The conductor writes every correction into it: this note longer, that verse left out. On the day the book falls into the river, the choir is silent. So the conductor asks two singers to keep copies. From now on, whenever he writes a correction into his book, he also reads it aloud, and the two singers write it into theirs, in the same order. If his book is lost, one of the copies takes its place. And on long evenings, three groups can practise from three books at once.</p>
<p>The book of the conductor is the primary, also called the leader. The copies are standbys, replicas or followers, three words for the same thing. The corrections that are read aloud are the log. Keeping the same data on several machines in this way is called replication. The comparison holds in the most important point: only one person decides what is correct, and everybody else repeats it. It fails in one point. The singers hear a correction at the same moment as it is written. A copy on another machine hears it later, and this small word will fill most of the chapter.</p>
<h3>Three reasons for having copies</h3>
<p>One machine is a poor place for something that must not disappear. Suppose a single server is out of order for four hours in a year on average, for repairs, crashes and updates. Then your shop is closed for four hours, and if the disk is broken, it opens again with the backup of last night. With a second machine that holds the same data, the shop continues after a short break.</p>
<p>The second reason is reading. Most systems read far more than they write. If one server answers 5,000 questions per second and you have 14,000, three machines with the same data can share the work. Notice what this does not solve. Every copy must also carry out every write. If the writes alone fill one machine, ten copies are ten full machines. Dividing the writes needs another idea, and the next chapter is about it.</p>
<p>The third reason is distance. A reader in Mumbai who asks a database in Virginia waits for light in a glass fibre, as the chapter on networking showed. A copy in Mumbai answers from around the corner.</p>
<h3>What exactly is sent</h3>
<p>We need a way to bring a change to the other machine so that the result is the same. The first thought is to send the SQL command. But a command such as INSERT with the current time or a random number gives another result on each machine. The second thought is to compare the files now and then. That is slow, and in between the copy is old.</p>
<p>The answer has been lying on the disk since the chapter on storage engines. A database writes each change into its write ahead log before it touches a page. This log says precisely which bytes change in which page, and in which order. After a crash the database reads it and repeats everything. A standby does the same thing without a crash. It starts from a copy of all files, receives the log of the primary as a stream, and repeats it for ever. It is a server that never stops recovering.</p>
<p>Each place in the log has a number, the LSN, short for log sequence number. It is simply the count of bytes written since the beginning. Because everybody uses the same numbers, a single comparison tells how far a copy has come. If the primary is at 5,000 and the copy at 4,200, the copy is 800 bytes behind.</p>
<h3>Watch five orders</h3>
<p>In the animation the primary answers the customer at once and sends the record afterwards. Compare the top row, which shows what customers were told, with the bottom row, which shows what the standby has. At the end the primary is destroyed.</p>
{viz('sdreplog')}
<p>Orders 4 and 5 had been confirmed and had not yet arrived. No program made a mistake. The rule that the customer gets the answer before the copy has the record makes this loss possible, and only luck decides how large it is. Choose the second preset to see the other rule. We will compare the two in the next lesson.</p>
<h3>A real primary and a real standby</h3>
<p>Now we do it with Postgres. The program below starts a server that we call Delhi, writes one row, makes a copy of the running server with the tool pg_basebackup, and starts the copy as Mumbai. The option -R writes two things for us: where to stream the log from, and a small empty file named standby.signal, which tells the copy that it must follow and not lead. The first half of the listing is a helper that all programs of this chapter use. Skim it now and read the part at the bottom carefully.</p>
{real('cluster', CLUSTER, at(CLUSTER, ('AS = [', 'Postgres refuses to run as root. If you are root, its commands are handed to the user postgres.'), ('wal_log_hints', 'Needed later, for the repair with pg_rewind.'), ('"pg_basebackup"', 'The copy is taken while the primary goes on working.'), ('def wait_for', 'Waits until a standby has carried out the log up to this place.'), ('c.standby("mumbai", "delhi")', 'From here on, two servers run on your computer.'), ('pg_stat_replication', 'A view on the primary with one line for each copy.')), title='cluster.py, a primary and a standby', needs=('pgs',), why='It starts two Postgres servers in a temporary folder and removes them at the end.')}
<p>The first line shows the rice, which came with the copy of the files. After that, the program wrote only in Delhi. The second line shows the salt and the new number of rice in Mumbai. Nobody inserted them there. They came through the log. The third line compares the two numbers: both servers stand at the same place.</p>
<p>Then the program tries to write in Mumbai and is refused: cannot execute UPDATE in a read-only transaction. This is not a missing right that you could grant. A standby repeats what the primary has decided, page by page. If it changed a page on its own, the next record for this page would no longer fit. The last line is what Delhi knows of its copies. The word streaming means that the connection is alive, and async means that Delhi does not wait for it.</p>
<h3>When a copy was away for an hour</h3>
<p>A standby that restarts remembers its last LSN and asks for the log from there. The primary, however, does not keep old log for ever. After a checkpoint it recycles files that it no longer needs itself. If the copy was away too long, its next record is gone, and it has to be made afresh from a full copy.</p>
<p>A replication slot prevents this. It is a note on the primary that says which copy has received how much, and the primary keeps everything from there on. Now the danger is on the other side. If a copy is switched off and somebody forgets its slot, the log grows until the disk of the primary is full, and then the primary stops. A forgotten slot on a small test server can take down the real shop. The setting max_slot_wal_keep_size sets a limit, and its default is no limit at all.</p>
{field('a primary with standbys', [
    ['The disk of the primary fills with log', 'Look in pg_replication_slots for a slot that nobody uses, and set max_slot_wal_keep_size'],
    ['A long report on a standby is cancelled', 'It needed rows that the log wants to remove. The standby waits 30 seconds by default. Send reports to a copy of their own, with a larger max_standby_streaming_delay'],
    ['The copy falls behind every night', 'A large job writes more log than one process can repeat. Split the job into portions'],
    ['Nobody knows how far the copies are', 'Put the difference in bytes and in seconds on a chart, with an alarm']])}
<h3>A copy is not a backup</h3>
<p>This belief has cost many people their data. A standby repeats everything faithfully, and quickly. If somebody runs DELETE without a WHERE, the rows disappear from all copies within a moment. Replication protects you from the loss of a machine. A backup protects you from the loss of data, because it lies still while the world changes. You need both, and the backup is only worth something if you have tried to restore it.</p>
<p>In short: one leader decides on the order of all changes, writes them into a log, and the followers repeat the log. All else in this chapter grows from one question, namely what happens in the time between the leader and the followers.</p>
''', kw=['replication', 'leader', 'follower', 'primary', 'standby', 'replica', 'streaming replication', 'LSN', 'pg_basebackup', 'replication slot', 'read replica', 'WAL'])

K.lesson('sync', 'To wait or not to wait', f'''
<h3>Two ways to send a parcel</h3>
<p>Your aunt lives in another town, and you send her the only photograph of your grandfather. You can drop the parcel into the box and go home. Or you can wait on the telephone until she says that it lies in front of her. The first way takes a minute, and if the van burns, you learn of it never or much later. The second way takes a day of waiting, and if your aunt has gone to the mountains and does not pick up the telephone, you stand there with the receiver in your hand and cannot do anything else.</p>
<p>Dropping the parcel is asynchronous replication. The primary writes to its own disk, answers the customer, and sends the record when it can. Waiting on the telephone is synchronous replication. The primary answers only after a standby has said that it has the record. The mountain holiday is the part that people forget. When a synchronous standby does not answer, the primary cannot confirm anything any more, although the primary itself is perfectly healthy.</p>
<h3>What each choice costs in numbers</h3>
<p>Take a primary that needs 1 ms to write its log to the disk. The standby stands in a neighbouring building, and a message there and back takes 1 ms. Its own disk needs another 1 ms. Without waiting, a commit takes 1 ms. With waiting it takes roughly 1 + 1 + 1 = 3 ms. That is noticeable and bearable. Now put the standby on another continent, with 80 ms there and back. The commit takes 82 ms. A purchase that needs five commits one after the other grows from 5 ms to 410 ms.</p>
<p>And the loss, if you do not wait. Say the shop takes 200 orders per second and the copy is usually 50 ms behind. If the primary burns down, 200 × 0.05 = 10 confirmed orders are gone. If the copy happens to be 30 seconds behind because of a large job, it is 6,000. The time that can be lost has a name in contracts: the recovery point objective, RPO. Synchronous replication is the way to an RPO of zero. The time until the service runs again is the recovery time objective, RTO, and it depends on the failover, which comes in a later lesson.</p>
<h3>Received, written, carried out</h3>
<p>Waiting for the standby can mean several things, because a record passes through stations. First it arrives in memory. Then it is written safely to the disk. Then it is carried out, so that the row becomes visible to a reader of the standby. Postgres lets you choose the station with the setting synchronous_commit, and even for each transaction separately.</p>
{table(['synchronous_commit', 'The customer waits until', 'What it protects from'], [
    ['off', 'nothing has reached a disk yet', 'A crash of the primary may lose the last moments'],
    ['local', 'the primary has it on its disk', 'A crash of the primary, but not the loss of its disk'],
    ['on', 'the standby has it on its disk too', 'The loss of one whole machine'],
    ['remote_apply', 'the standby has carried it out', 'The same, and a reader of this standby sees it at once']])}
<p>In words: on is the choice for orders and money, together with a named standby. The value off suits things such as page views, where losing the last half second hurts nobody. The value remote_apply is for the rare case that the next request reads from the copy and must find the row. Without any named standby the values on, local and remote_apply all mean the same, because there is nobody to wait for.</p>
<h3>Four orders, four promises</h3>
<p>The next program makes these differences visible. First it tells the standby to receive the log but not to carry it out. Then the standby is healthy. Then we freeze the process on the standby that receives the log. The connection remains open, so the primary has no way to see that nobody is listening. It is the aunt in the mountains.</p>
{real('waiting', WAITING, at(WAITING, ('synchronous_standby_names', 'Without this name, no commit ever waits for a standby.'), ('pg_last_wal_receive_lsn', 'How far the standby has written the log to its disk.'), ('pg_wal_replay_pause', 'Receiving goes on, carrying out stops.'), ('signal.SIGSTOP', 'Freezes the process. It neither answers nor closes the connection.'), ('pg_cancel_backend', 'What an administrator does when a session hangs.')), needs=('pgs',), uses=('cluster',), why='It starts two servers and freezes one of their processes. This needs Linux or macOS.')}
<p>Order 1 was confirmed with the value on. The log of the standby contains it, so it is safe, but a reader of the standby does not see it. Safe and visible are two different things. Order 2 used remote_apply and is both. Order 3 was sent with local while the standby was frozen. The customer got a confirmation, and the standby has nothing. If the primary were lost now, the order would be lost with it.</p>
<p>Order 4 is the interesting one. After two seconds it was still waiting, and Postgres names what it waits for: SyncRep. It would have waited until the connection is given up, which takes 60 seconds of silence by default, and even then it would go on waiting for a standby to return. We cancelled it, and then came the surprise. The warning says that the transaction has already committed locally. The row is in the primary. Cancelling did not take the order back, it only ended the waiting. A program that treats this as a failure and sends the order again has two orders.</p>
<h3>Why one synchronous standby is worse than none</h3>
<p>Think it through with numbers. Each of the two machines works 99.9 percent of the time. Without waiting, you can sell when the primary runs, so 99.9 percent. With one standby that must answer, you can sell only when both run. As the chapter on requirements showed, chances of things that are all needed are multiplied: 0.999 × 0.999 = 0.998. You wanted more safety, and you doubled the time in which you cannot sell.</p>
<p>The way out is a group. With the line ANY 1 (a, b) in synchronous_standby_names, Postgres waits for whichever of two standbys answers first. One may fail and the shop goes on. Writing now fails only if both standbys are down at once, which is 0.001 × 0.001, or one in a million. This is the usual form in practice: three machines in three buildings of one region, waiting for one of two, and perhaps a fourth copy far away that nobody waits for.</p>
{steps('Choose for a shop that takes 200 orders a second', [
    '<b>State the loss you can accept.</b> No confirmed order may disappear when a machine is lost. So the RPO is zero.',
    '<b>Pick the distance.</b> The second building is 1 ms away there and back. Another region would be 80 ms. The building it is.',
    '<b>Count the machines.</b> One primary and two standbys, and the commit waits for any one of the two.',
    '<b>Look at the delay.</b> About 3 ms for a commit instead of 1. Nobody will notice.',
    '<b>Say what is not covered.</b> If the whole region is lost, the far copy is used, and the last second or so is gone. Write this down, so that nobody is surprised.'])}
<h3>Synchronous does not mean that everybody has the same</h3>
<p>Many people believe that synchronous replication makes all copies equal at every moment. Your first order has just disproved it. The word promises that the record is on the disk of one other machine. It says nothing about what a reader there sees, and nothing about the copies that nobody waits for. Whoever reads from copies has to think about lag in any case, and that is our next subject.</p>
<p>Keep the question in this form: which station must be reached before I say thank you. Every setting is an answer to it, and each safer answer is paid for with time and with one more machine that can stop you.</p>
''', kw=['synchronous replication', 'asynchronous replication', 'synchronous_commit', 'remote_apply', 'RPO', 'RTO', 'durability', 'SyncRep', 'quorum commit', 'commit latency'])

K.lesson('lag', 'What readers of a late copy see', f'''
<h3>Two notice boards in one school</h3>
<p>A school has the main notice board at the entrance and two copies on the upper floors. The caretaker carries every new notice upstairs, first to the first floor, then to the second. Asha pins a note at the entrance: who has the key to the music room. She walks up to the second floor, looks at the board there, and her note is missing. She thinks that somebody tore it down and writes it again. Bilal reads the note on the first floor, walks up to answer in peace, and on the second floor it does not exist. For him, time has run backwards.</p>
<p>The entrance is the primary, the upper boards are replicas, and the caretaker is the stream of the log. The time that he needs for the stairs is called replication lag. In most systems it is a few milliseconds, and nobody notices. During a large job, a restart or a busy hour it may be seconds or minutes. In the school you see the caretaker on the stairs and understand. A web page gives no hint that it is showing you an old board.</p>
<p>If writing stopped, all boards would be the same after a while. This is what people mean by eventual consistency. The word eventual promises that it will happen, and it does not say when.</p>
<h3>Three things that go wrong, and their names</h3>
<p>Asha did not find what she had written herself. The rule that was broken is called read your own writes. It is the most common of the three, because after pressing Save almost everybody looks at the result at once. And the reaction is always the same: people press Save again.</p>
<p>Bilal saw something and then saw it no longer. The broken rule is called monotonic reads. Monotonic means that something moves in one direction only. A reader may see old data, but never older data than a moment ago.</p>
<p>The third one needs two people. Chen asks a question, and Dina answers. Someone reads from a copy that has already received the answer and not yet the question, and sees an answer to nothing. The rule is called consistent prefix reads: whoever reads should see the changes in an order in which they could have happened. With one leader and one log this cannot happen, because the log keeps the order. It happens when data is divided over several leaders, each with a log of its own, as in the next chapter.</p>
<h3>Nine seconds with Asha</h3>
<p>In the animation Asha writes a comment in second 1 and another one in second 4, and reloads each second. The quick copy is one second behind, the slow one three. The reloads go to the two copies in turn, as a simple load balancer would do it. Watch the last column of the table.</p>
{viz('sdlag')}
<p>Four of nine reloads were wrong. Three times her own comment was missing, and in second 3 the page went backwards. Nothing had failed and nothing was lost. Now play the second preset, in which she always gets the same copy. Going backwards has disappeared, because one copy alone only moves forward. But six reloads lack her own comment, since the copy that she is tied to is the slow one. With the third preset, all nine are right.</p>
<h3>The cures, from simple to exact</h3>
<p>The first cure needs no technology. Read from the primary whatever the user can change himself: his own profile, his own basket, his own comments. Read all else from the copies. This works well if few people change much. It fails for a shared document that everybody edits, because then everything would be read from the primary.</p>
<p>The second cure is a clock. For one minute after a write, all reads of this user go to the primary. It is easy to build and usually right. It is a bet that no copy is ever more than a minute behind, and on the day of the large job you lose the bet.</p>
<p>The third cure is exact. When the write is done, the application asks the primary for its present place in the log and gives this LSN to the user, in the session or in a cookie. At the next read the marker comes back, and only a copy that has reached this place may answer. If none has, the primary answers. The marker of the last read can be treated in the same way, and then the page cannot go backwards either.</p>
<p>The program does this with a real primary and two standbys. One of them, far, is told to receive the log without carrying it out, so that it is behind for as long as we wish.</p>
{real('lag', LAG, at(LAG, ('pg_wal_replay_pause', 'In real life this is a busy machine or a long report. Here we can switch it on and off.'), ('mine = one', 'The marker: the place in the log right after her write.'), ('def read_after', 'The whole cure is these few lines.'), ('return "primary"', 'Nobody has reached the place, so the primary must do it.')), needs=('pgs',), uses=('cluster',), why='It starts three Postgres servers.')}
<p>Lines 1 and 2 show both complaints on real servers. Asha gets an empty list after her write. Bilal sees the comment and, one reload later, sees nothing. Line 3 confirms that far is behind in the log. In line 4 the marker is used. With only far to choose from, the primary answered. With both to choose from, near did, because it had reached the place. In line 5 far has caught up and is allowed to answer again.</p>
<p>Note what the function compares. It does not ask how many seconds a copy is behind. It asks whether this copy knows what this reader already knows. A copy that is five seconds late is perfectly good for somebody who has not written for an hour.</p>
<h3>Measuring the lag</h3>
<p>There are two measures, and each can mislead you. The distance in bytes is the difference of two LSNs. It is exact, but 10 MB may be a blink on one system and a minute on another. The time since the last transaction that was carried out is easier to understand. However, if nobody writes at night, this time grows although the copy is complete. So good dashboards show both, and count the seconds only when the bytes are not zero.</p>
<p>Lag has another habit that you should know. It grows slowly and then suddenly. One process carries out the log on a standby, while many processes write it on the primary. As long as this one process is 60 percent busy, the lag is invisible. When the primary writes twice as much for ten minutes, the process needs 120 percent, and the copy falls 0.2 seconds behind in every second. After ten minutes that is 120 seconds, and to work them off again takes further minutes.</p>
{field('reading from replicas', [
    ['Users save twice or complain that changes vanish', 'Send reads to the primary for the user who has just written, or pass the LSN along'],
    ['A page jumps between old and new', 'Tie a user to one copy, or use the marker for reads as well'],
    ['One copy is minutes behind', 'Take it out of the pool above a limit, and find the job or the report that causes it'],
    ['A job reads a row that was announced in a queue and does not find it', 'The message was faster than the log. Read from the primary in the job, or send the LSN with the message']])}
<p>The last row surprises many teams. A program stores an order, puts a message into a queue, and a worker reads the order from a replica some milliseconds later. The message has overtaken the log.</p>
<h3>A few milliseconds are not nothing</h3>
<p>The tempting thought is that our lag is only 20 ms and that no human is so fast. But it is not a human who asks. After Save, the browser loads the next page by itself, and the request arrives perhaps 30 ms later. With thousands of users some of them will hit the gap every day. They will report an error that no developer can repeat, because on his own computer there is only one database.</p>
<p>A copy tells the truth about the past. It is your task to know how far in the past is acceptable for this reader and this page.</p>
''', kw=['replication lag', 'eventual consistency', 'read your own writes', 'monotonic reads', 'consistent prefix', 'sticky reads', 'LSN marker', 'pg_last_wal_replay_lsn', 'causal consistency'])

K.lesson('failover', 'Failover, and two leaders by mistake', f'''
<h3>The captain does not answer</h3>
<p>A ship has a captain and a first officer. There is one rule: if the captain is lost, the officer commands. One stormy night the telephone to the bridge is silent. The officer in the engine room calls once, twice, three times. He could decide that the captain is lost and give orders himself. But perhaps only the telephone is broken. Then the captain stands on the bridge and commands left, while the officer commands right, and both have good reasons.</p>
<p>Making the standby the new primary is called failover. The step itself is promotion. The state in which two machines both believe that they are the primary is called split brain. The part of the picture that you should remember is the telephone. Seen from the engine room, a lost captain and a broken line sound exactly the same: silence. No amount of listening tells them apart. A machine has the same trouble. It sends a heartbeat, a small message every second that asks whether the other is there, and all that it can count is how many answers are missing.</p>
<h3>How patient should the watchman be</h3>
<p>So we choose a number of seconds. With a small number, a failover happens for nothing: a short hiccup of the network, a pause of the machine, a restart of a switch. With a large number, real failures last long, and in all this time nobody can buy anything. Teams choose anything from a few seconds to a minute. There is no right value, there is only a price on each side.</p>
<p>Then the standby must be chosen. The one with the highest LSN has lost the least. After it is promoted, the customers must find it. Either a name in the DNS is changed, or a proxy in front of the databases is told, or the drivers know all addresses and ask each server whether it accepts writes. Each of these steps takes time, and forgotten connections to the old machine live on.</p>
<h3>Play the cut line</h3>
<p>In the animation East is the primary. In second 3 the line between East, West and the watchman is cut. East itself is healthy, and customers near it still reach it. The watchman waits for 3 silent seconds. Keep an eye on the red squares. They are orders that East has confirmed and that West does not know.</p>
{viz('sdsplit')}
<p>Eight orders are in dispute. The first of them were lost at once, because replication was asynchronous and the line was cut. The larger part was added while both sides were selling. Now play the second preset, in which East refuses to write when it has been alone as long as the watchman is patient. There is never more than one primary, and only two red orders remain, those of the first silent seconds. For them you need synchronous replication. The third preset shows a short cut and a nervous watchman, and you see how two seconds of silence turn into an afternoon of work.</p>
<h3>The same thing on two real servers</h3>
<p>We repeat it with Postgres. East confirms three orders, and they arrive in West. Then West loses the connection, East takes orders 4 and 5, West is promoted and takes orders of its own. And because nobody has told East, it takes order 6.</p>
{real('failover', FAILOVER, at(FAILOVER, ('wal_keep_size', 'Keep enough old log, so that the repair can find the place where the two went apart.'), ("ALTER SYSTEM SET primary_conninfo = ''", 'The standby no longer knows where to listen. For it, the line is cut.'), ('c.promote("west")', 'The standby stops following and begins a history of its own, a new timeline.'), ('pg_is_in_recovery', 'The question that a driver or a proxy asks: false means that I accept writes.'), ('"pg_rewind"', 'Sets the pages of East back to the state of West. The changes that only East had are gone.')), needs=('pgs',), uses=('cluster',), why='It starts two servers and lets both of them believe that they are the primary.')}
<p>Look at the two lines after two primaries. In East, order 4 is a lamp. In West, order 4 is soap. Both servers answer that they are not standbys, and both are sure of themselves. There is no error message anywhere. The next line counts the damage: the numbers 4 and 5 each stand for two different orders, and order 6 exists only in East. If a parcel service has printed labels with the number 4 in the meantime, the parcel and the database disagree.</p>
<p>The repair is done by pg_rewind. It finds the place where the two histories went apart, on timeline 1, and makes East equal to West from there on. Read the result: soap and milk are there, and lamp, pen and cup are gone. That is the honest meaning of the word repair here. One of the two histories is given up. This is why the program first copied the orders of East, so that a person can later look at them and call the customers.</p>
<h3>GitHub, 21 October 2018</h3>
{story('43 seconds that took a day', '21 and 22 October 2018, GitHub', '<p>At 22:52 UTC a piece of worn out network equipment was replaced, and the connection between the network hub on the East Coast of the United States and the main data centre there was lost. It was restored after 43 seconds. In this time Orchestrator, the program that manages the MySQL clusters of GitHub, did what it was made for. The part of it that sat in the West and in the cloud formed a majority and moved the primaries of the databases to the West Coast. But the data centre in the East held a brief period of writes that had never reached the West. When the line came back, the West was already taking new writes, for nearly 40 minutes in the end. Each side had something that the other lacked, so going back was not safe. Staying was not good either, because the applications in the East now needed a journey across the continent for every write. GitHub decided that the data was more important than the time. It paused webhooks and Pages builds, restored backups of several terabytes, let the replicas catch up, and went back to normal after 24 hours and 11 minutes. In one of the busiest clusters, 954 writes were in the window that had not been copied. They were kept and examined one by one.</p>', 'https://github.blog/news-insights/company-news/oct21-post-incident-analysis/')}
<p>Read this story with the animation in mind. The line was cut for 43 seconds. The watchman was impatient, and he was even right by his own rules, since he had a majority. The writes that were not copied are the red squares of the first seconds. The long part of the disaster came from the other question, whether the applications could live with a primary far away. Among the measures that GitHub announced was a simple one: Orchestrator is no longer allowed to move a primary across the borders of a region.</p>
<h3>How to have at most one leader</h3>
<p>Two ideas work together. The first is a majority. Three watchmen in three places vote, and West is promoted only if two of them agree. If the line is cut, one side has at most one vote and cannot decide anything. With two watchmen there is no majority after a cut, and this is why such groups have an odd number. How machines vote correctly even while messages get lost is the subject of consensus, a chapter in the next section.</p>
<p>The second idea makes sure that the old leader stops. The Postgres documentation calls it by its blunt old name, STONITH, shoot the other node in the head. The watchman switches off the power of the old machine, or takes away its network. A softer form is a lease. The leader may lead only for, say, 10 seconds, and has to renew this right again and again. If it cannot reach the majority, its right runs out, and it refuses writes by itself. The new leader starts only after the lease has surely ended. The second preset of the animation is a lease.</p>
<p>Notice that the majority alone was not enough. In our program, West could have been elected quite correctly, and East would still have sold order 6.</p>
{table(['Way', 'Good for', 'Weak point'], [
    ['A person decides', 'Small systems, rare failures', 'Half an hour until somebody is awake'],
    ['One watchman', 'Nothing important', 'Cannot tell a dead server from a cut line'],
    ['Majority of watchmen and a lease', 'Most systems, for example Patroni with etcd', 'More parts, and a short pause at each change'],
    ['The database votes by itself', 'Newer distributed databases', 'Each write waits for a majority']])}
<p>To choose: let a person decide as long as half an hour is acceptable, because a wrong automatic failover does more harm than a slow correct one. When it is not acceptable, use a tried product and not a script of your own.</p>
<h3>The belief that failover is a feature you switch on</h3>
<p>Managed databases offer failover with one tick, and it is good. But it is not free of consequences for your program. Connections break in the middle of a transaction, and the program does not know whether the last commit took place. Confirmed writes may be missing if the copy was asynchronous. Caches may know things that the database has forgotten. So practise it. Trigger a failover on a quiet Tuesday morning and watch what your own system does. If you do not dare to do it on Tuesday, you know what a Saturday night will be like.</p>
<p>Silence proves nothing. Therefore a failover needs two safeguards, a majority that decides and a way to make the old leader stop, and it needs people who have done it before.</p>
''', kw=['failover', 'promotion', 'split brain', 'heartbeat', 'fencing', 'STONITH', 'lease', 'majority', 'pg_rewind', 'timeline', 'GitHub 2018', 'Orchestrator', 'Patroni'])

K.lesson('multi', 'More than one leader', f'''
<h3>Two offices, one address book</h3>
<p>A company has an office in Delhi and one in London, and one address book for both. At first the book lies in Delhi, and London telephones for every change. That is slow, and when the line is down, London cannot work. So each office gets its own book and may write into it. In the evening they read the changes to each other. On most days it goes well, because Delhi changes customers in India and London those in Britain. Then one day the telephone is dead, and both offices change the entry of the same customer. In the evening Delhi reads its version out, and London writes it down. London reads its version out, and Delhi writes it down. The two have carefully exchanged their mistakes.</p>
<p>This is multi leader replication. Each office is a leader, reading out is replication in both directions, and the customer with two entries is a write conflict. You know such systems from your pocket. A calendar on the telephone that you can change in an aeroplane is a leader of its own. So is every notebook with notes that works without a network.</p>
<h3>What one gains, and what gets lost</h3>
<p>With one leader in Delhi, a write from London takes a journey of, say, 130 ms there and back. With a leader in each city it takes a few milliseconds, and the exchange happens afterwards. If one region fails, the other goes on without a failover, because it was a leader all the time. These are real advantages.</p>
<p>What gets lost is the single order of events. Until now the log of the leader said what came first. Now there are two logs, and between two entries in different logs there is often no before and after. When both change the same row in the same minute without knowing of each other, the two changes are concurrent. Concurrent does not mean at the same second. It means that neither knew of the other. And a rule such as this seat may be sold only once cannot be kept, because each leader sees the seat free.</p>
<h3>Two real servers that disagree for ever</h3>
<p>Postgres can send the changes of single tables to another server that also accepts writes. This is called logical replication. It sends rows and not pages. The next program connects two servers in both directions. The option origin = none says that a server passes on only its own changes, since otherwise each change would travel in a circle for ever. Then we cut the line, change the same note on both sides, and repair the line.</p>
{real('multi', MULTI, at(MULTI, ('wal_level="logical"', 'The log must contain enough to rebuild whole rows.'), ('CREATE PUBLICATION', 'What this server offers to others.'), ('origin = none', 'Without this option each change would be sent back and forth without end.'), ('line("DISABLE")', 'The line is cut. Both servers go on working.'), ("VALUES (4, 'four from Delhi')", 'Now both sides invent the same new number.')), needs=('pgs',), uses=('cluster',), why='It starts two servers that are both primaries.')}
<p>The first line is the happy case. Each side added a note, and each side has the note of the other. Then comes the note that both have changed. Delhi says London version, and London says Delhi version. Each server took the incoming change and wrote it over its own. They have swapped. Both have done what they were told, no error was reported, and from now on the two databases are different until somebody happens to notice.</p>
<p>The last part is louder. Both sides inserted a note with the number 4. The incoming row violates the primary key, and Postgres stops the replication and tries again and again. The error counter in London rises. And note 5, which has nothing to do with the quarrel, does not arrive either, because it stands behind note 4 in the queue. One conflict blocks everything that follows, until a person repairs it.</p>
<h3>Five ways to deal with conflicts</h3>
<p>The best way is to avoid them. Give each row a home. Customers from India are changed only in Delhi, British ones only in London, and requests for a foreign customer are passed on. Within one row there is only one leader again, and all the difficulties are gone. New numbers get a home as well: Delhi uses odd ones, London even ones, or both use random ids.</p>
<p>The second way is last write wins. Each change carries a time, and the later one stays. All copies reach the same result, and that is why many systems do it. Say clearly what happens to the other change, though: it is thrown away, although its author was told that it was saved. In addition, the clocks of two machines never agree completely. If the clock in London is 200 ms ahead, London wins even against changes that were made 100 ms later. The chapter on clocks takes this further.</p>
<p>The third way keeps both versions and asks. The next reader gets two entries for the same customer and decides, or the program decides with knowledge of the matter. A basket, for instance, can be the union of two baskets. The fourth way merges by itself with data types that are made for it, and the last lesson of this chapter gives a first look at them. The fifth way belongs to texts written by several people at once, and a later chapter on collaborative editing is devoted to it.</p>
{table(['Way', 'Result', 'Take it when'], [
    ['A home for each row', 'No conflicts', 'Rows belong to a region or a person. Always try this first'],
    ['Last write wins', 'Equal copies, silent loss', 'Losing one of two changes does not matter, for example the last seen time'],
    ['Keep both, decide later', 'Nothing is lost, more work', 'The program or a person can decide sensibly'],
    ['Mergeable types', 'Equal copies, no loss', 'Counters, sets, lists of things']])}
<p>To choose, ask what the user would say. If two people set the same alarm clock, the later one may win. If two people add something to one basket, losing one of the things is a bug.</p>
<h3>The price in daily work</h3>
<p>With several leaders, everything that relies on a single order becomes difficult: unique user names, account balances that must not go below zero, foreign keys between rows that arrive in different order, and automatic numbers. Changing a table needs care too, since logical replication in Postgres does not carry over changes of the schema or the state of the sequences. And you need a new kind of supervision, one that compares the two databases, because the swapped notes would never appear in any error log.</p>
{note('Many teams want several leaders because it sounds like more safety. Ask first whether you need to write in two places at the same time. If you only want to survive the loss of a region, one leader and a copy in the other region is far simpler.', 'warn')}
<h3>The conflict is not the fault of the network</h3>
<p>People often say that conflicts are rare because the line is rarely down. Look again at the program. The line was cut only to make the overlap certain. With a healthy line and 130 ms between the cities, two changes within these 130 ms collide just the same. A popular row, such as the stock of a product on sale, will meet this many times on a busy day.</p>
<p>Several leaders give you speed nearby and independence, and they take away the one thing that made replication easy, a single order. If you can give each row a home, you can have most of the advantages without the quarrel.</p>
''', kw=['multi leader', 'active active', 'write conflict', 'logical replication', 'publication', 'subscription', 'last write wins', 'concurrent writes', 'conflict avoidance', 'offline', 'origin'])

K.lesson('quorum', 'No leader at all: quorums', f'''
<h3>Asking for the time of the wedding</h3>
<p>A wedding is moved from four to five o'clock. The bride tells three relatives, and she is content as soon as two of them have confirmed, because the third is always hard to reach. The next day you want to know the time. If you ask one relative, you may be unlucky and get the third one, who still says four. So you ask two. The bride reached at least two of three, you ask two of three, and two groups of two among three people must have a member in common. At least one of your two knows the new time. The answers may differ, one says four and one says five, and then you need to know which is newer. So the bride has given each message a number.</p>
<p>The relatives are the copies, usually called nodes. No one among them is the leader. The writer sends the value to all of them and waits for some. The reader asks several and compares. The number is a version. Such a system is called leaderless, and it became famous through Dynamo, the store for baskets that Amazon described in a paper in 2007. Cassandra took over many of its ideas.</p>
<h3>Three letters</h3>
<p>N is the number of copies of each value. W is the number of copies that must confirm a write before the writer is told that it worked. R is the number of copies that must answer a read. If W and R together are larger than N, the two groups cannot avoid each other. Suppose they had no member in common. Then they would be W + R different nodes, but there are only N of them, and N is smaller. So they must share at least one. Such a group is called a quorum, and the rule is written like this.</p>
{fx('Quorum rule', 'R + W &gt; N', 'N copies of each value, W confirmations for a write, R answers for a read. Then every read meets at least one copy with the latest confirmed write.', key=True)}
<p>The Dynamo paper gives N = 3, R = 2 and W = 2 as the setting that several of its installations used. In Cassandra the level QUORUM means more than half of the copies, and with it for reading and writing the rule holds by itself.</p>
{viz('sdquorum')}
<p>The animation always plays the worst case. The reader first asks the copies that have not received the write. Copy 3 answered with version 1, and copy 2 with version 2, so the reader knew the new value. With one and one it went wrong without any failure at all. And the last preset, with W = 3 and one node down, refuses the write, since there will be no third confirmation.</p>
<h3>Count all the groups</h3>
<p>The program tries every possible group of writers and every possible group of readers and counts the pairs without a common node. In the last column it says how many nodes may be down while writing or reading still works.</p>
{run('quorum')}
<p>With 3, 1, 1, two thirds of the pairs miss each other. With 3, 2, 1 it is still a third. From 3, 2, 2 on, the count is 0, and one node may be down for both. The line 3, 3, 1 also has 0, and it reads quickly, but no node may be down when you write. With five nodes, 3 and 3 allow two failures, and 3 and 2 fail in 10 of 100 pairs, since 3 + 2 is not more than 5.</p>
<p>The lower part shows a trap. A writer wanted to reach two nodes and crashed after the first. The write was never confirmed. Now a reader who asks nodes 1 and 2 sees version 2, and one who asks nodes 2 and 3 sees version 1. A failed write is not the same as a write that did not happen. The value may appear, disappear and appear again, depending on whom you ask.</p>
<h3>How the forgotten copy catches up</h3>
<p>There is no log and no leader who would send the rest. So the system has three helpers. The first is read repair. When a reader gets version 2 from one node and version 1 from another, it writes version 2 to the late one on the way. Values that are read often repair themselves.</p>
<p>The second is hinted handoff. When a node is down, another one accepts the write for it and keeps a note: this belongs to node 3. When node 3 is back, it gets its letters. Cassandra collects such notes for three hours by default. If a node was away for longer, hints are not enough.</p>
<p>The third is a comparison in the background, called anti-entropy or simply repair. Two nodes compare all their data. To do it cheaply, each one calculates a check number for small pieces, then a check number over these numbers, and so on up to a single one at the top. This is a Merkle tree. If the top numbers are equal, everything is equal, and one comparison was enough. If they differ, the nodes go down only into the branches that differ. With a million pieces, a single difference is found after about 20 steps down. The Cassandra documentation says plainly that the first two helpers do their best and that only this one guarantees that all copies become equal.</p>
<h3>A sloppy quorum</h3>
<p>Suppose N is 3 and two of the three nodes for a key are unreachable, while seven other nodes of the cluster are fine. A strict system refuses the write. Dynamo did not want this, because a customer who cannot put something into the basket is lost. It let the write go to the next healthy nodes on the list, with a hint. This is called a sloppy quorum. The write is safe on two machines, but they are not the machines that a reader asks. So the rule R + W &gt; N does not protect this reader any more. It is a deliberate choice of being able to write over always reading the newest.</p>
{story('Things that come back into the basket', 'Dynamo, Amazon, SOSP 2007', '<p>The paper tells how the basket deals with two versions that were made at the same time. The program unites them. So something that was put into the basket never gets lost. The authors add honestly that things that a customer has removed can come back. They measured this over 24 hours for the basket service. In 99.94 percent of the requests there was exactly one version, and in the small rest there were two, three or four. A store with a simple rule of last write wins would have looked cleaner and would have lost goods.</p>', 'https://www.cs.princeton.edu/courses/archive/fall15/cos518/papers/dynamo.pdf')}
<h3>When to take it, and what it does not promise</h3>
<p>Leaderless systems shine when the store must always accept writes and when each value stands for itself: baskets, sensor values, messages in a channel. There is no failover, because there is nobody who could fail over. A dead node is simply one answer less. A slow node does not slow anybody down either, since the reader takes the first R answers, which is a good cure for the long tail from the chapter on numbers.</p>
<p>The price is that nobody decides on the order. Two writers who change the same key at the same time create a conflict, exactly as with several leaders. Cassandra solves it with last write wins, by time, separately for each column. To read a value, change it and write it back is therefore not safe. Two clients that both read 5 and write 6 have counted once. For such steps these databases have special and slower commands, or you use another database.</p>
{field('leaderless stores', [
    ['Reads sometimes return old values', 'Check the levels of both sides. ONE for writing and ONE for reading is a common default in programs'],
    ['Deleted rows come back', 'A node was away for longer than the marks for deletions are kept, and nobody ran the repair'],
    ['Writes fail when one node is down', 'N is 2 or W equals N. Use three copies and a quorum'],
    ['Values from a server with a wrong clock win', 'Watch the clocks. The largest time wins, also when it lies in the future']])}
<h3>The rule is not magic</h3>
<p>The formula R + W &gt; N is often read as a guarantee of perfect consistency. It guarantees that the groups meet, and nothing more. You have already seen three gaps: a write that failed half way, a sloppy quorum, and two writers at the same time. A fourth is a read that runs while a write is under way. One reader may see the new value, and another, who asks a moment later, the old one. The chapter on consistency gives these differences exact names.</p>
<p>So quorums replace trust in one leader by an overlap of two groups. The arithmetic takes one line, and all the rest of the work lies in the nodes that were not in the group.</p>
''', kw=['quorum', 'leaderless', 'Dynamo', 'Cassandra', 'N R W', 'read repair', 'hinted handoff', 'anti-entropy', 'Merkle tree', 'sloppy quorum', 'version', 'last write wins'])

K.lesson('crdt', 'Data that merges by itself: a first look at CRDTs', f'''
<h3>Tally sheets at the village fair</h3>
<p>At a fair there are three entrances, and somebody counts visitors at each. In the evening they want the total. If each of them carries only one number and they keep telling each other their totals, nobody knows any more what is already included. So they do it differently. Everybody has a sheet with three columns, one for each entrance. You add only in your own column. When two of them meet, they compare sheets, and in each column both take the larger number. The larger number is always the newer one, because a column only grows. They may meet in any order, as often as they like, and one of them may even show an old sheet from an hour ago. Nothing is counted twice, and nothing is lost.</p>
<p>The sheet is a CRDT, a conflict free replicated data type. Free of conflict does not mean that nobody changes anything at the same time. It means that the data is built so that any two versions can be put together, with one certain result. The picture is accurate in everything except the number of columns. A real system may have thousands of devices, and each one needs its column.</p>
<h3>Why a plain number cannot be merged</h3>
<p>Two telephones both show 10 likes. Without a network, one goes to 12 and the other to 11. Now they meet. The right answer is 13, because two and one were added. If we take the larger number we get 12, and one like is lost. If we add, we get 23, and ten are counted double. With the plain numbers alone, no rule can be right, because it cannot be seen how much both had in common. The number has forgotten its own history. The sheet with columns remembers just enough of it.</p>
<h3>Three properties that make it work</h3>
<p>Look at what the rule of the larger number does. It does not matter who shows the sheet to whom: the larger of 3 and 5 is the larger of 5 and 3. It does not matter in which groups they meet: first a with b and then with c, or a with the result of b and c. And it does not matter if they meet twice: the larger of 5 and 5 is 5. In mathematics these are called commutative, associative and idempotent. A network may delay messages, change their order and send them twice. These are exactly the three things that the three properties make harmless.</p>
<p>So the recipe is this. Find a form of the data in which a change only ever adds something, and in which two versions can be united by a rule with these three properties. Marc Shapiro and three colleagues described the theory and a whole catalogue of such types in 2011.</p>
{viz('sdcrdt')}
<p>The message from b to c was sent twice, and the second time nothing changed. All three telephones reached 7, and 7 likes had been given. Now play the second preset, in which the totals are simply added. The same messages lead to 12, 13 and 10. None of them is right, and they are not even equal. Then invent your own order of messages and try to break the first rule. You cannot.</p>
<h3>Taking away, and a basket</h3>
<p>What about a like that is withdrawn? The rule of the larger number would ignore a smaller number. So we use two sheets, one for everything that was added and one for everything that was taken away. Both only grow. The value is the total of the first minus the total of the second. This type is called a PN-Counter, for positive and negative.</p>
<p>A basket is harder. Suppose the telephone removes the milk, and at the same time the laptop adds milk. If we keep only names, we cannot say whether the removal meant the old milk or the new one. So every added thing gets a tag that is used only once. A removal lists the tags that it has seen. The milk of the laptop has a tag that the telephone has never seen, and so it survives. This type is called an observed remove set, OR-Set for short.</p>
{run('crdt')}
<p>The first line tried the messages of three telephones in every possible order, and one of the telephones even sent its state twice. The set of all results has only one member, 9. You can check it by hand: 5 + 2 + 4 = 11 were added, 1 + 1 = 2 were taken away. Then the basket. Both devices see milk and tea. The telephone removes the milk, the laptop removes the tea and adds milk again. After they have exchanged their states both show milk, the one with the tag l1. This is what a person would expect who has just put milk into the basket. The later removal on the telephone has seen all tags, and so the basket is empty.</p>
<p>Now read the last numbers. The basket is empty, and yet 3 added tags and 3 removed tags are kept. This is the price. A CRDT remembers things that are gone, because an old message from a device that was asleep for a week might bring them back.</p>
<h3>What it costs and where it fits</h3>
<p>The memory grows with the number of devices and of removals. Cleaning up needs certainty that every device has heard of a removal, and that needs the very agreement which we wanted to avoid. Practical types use cleverer marks, but nobody gets rid of the problem completely.</p>
<p>The second limit is one of meaning. Merging always gives a result, and the result is the same everywhere. It may still be nonsense. Two people book the last seat at the same time without a network. A set of bookings can be merged perfectly, and now it has two bookings for one seat. A CRDT can count, collect and unite. It cannot keep a promise such as at most one, or never below zero. For such rules somebody has to ask before acting, and that means a leader or a vote.</p>
{table(['Data', 'Mergeable form', 'What wins in a conflict'], [
    ['Views, likes', 'Counter with a column for each device', 'Nothing is lost'],
    ['A single value such as a colour', 'Value with a time', 'The later one, the other is lost'],
    ['Basket, labels, members', 'Set with tags', 'Adding wins over a removal that did not know of it'],
    ['Seats, stock, money', 'None', 'Ask a leader first']])}
<p>In words: use mergeable data where people should be able to work without a connection and where every contribution counts. Use a leader where a limit must never be broken. Many products do both. The text of a document merges by itself, and the payment for it goes through one database.</p>
<h3>Mergeable does not mean without thinking</h3>
<p>One often hears that CRDTs solve conflicts. They decide conflicts, by a rule that you chose when you picked the type. Perhaps the user would have wanted the milk to stay away. The type cannot know. So the real design work is to choose the rule that surprises people least, and to write it down.</p>
{ladder(
    '<p>Everybody writes into a column of his own, and when two sheets meet, the larger number in each column is right. So it does not matter who meets whom, or how often.</p>',
    '<p>A leader sends its log to followers. Followers are late, so a reader may miss his own write. With several leaders the same row can be changed twice. With quorums, R + W &gt; N makes sure that a reader meets the newest confirmed value.</p>',
    '<p>Choose synchronous commit to one of several standbys nearby, asynchronous copies far away, and pass an LSN with the session. Automatic failover needs a majority and a lease. Give rows a home before you think of several leaders.</p>',
    '<p>Convergence needs a join semilattice: states that only move upward and a merge that takes the least upper bound. It gives strong eventual consistency without coordination, and by the same argument it cannot keep invariants that need coordination, such as uniqueness or a lower bound.</p>')}
<p>You have now met three ways to keep copies: one leader, several leaders and none. Each of them answers the same question differently, namely who decides on the order. With one leader it is he. With several it is a rule for conflicts. With mergeable data the order has become unimportant, and that is the most elegant answer, for the data that allows it.</p>
{grow('Write down for an app you use which screens may show data that is ten seconds old and which may not.', 'Add the LSN marker to a small web application with one primary and one standby, and test it with the replay paused.', 'Plan a failover exercise for your team: who triggers it, what you measure, how you go back, and which confirmed writes you would check afterwards.')}
{setup('Tools for this chapter', [
    ('Postgres 16', '<code>brew install postgresql@16</code> on macOS, <code>sudo apt install postgresql</code> on Debian, Ubuntu or Ubuntu in WSL. On Windows use WSL, because one program freezes a process.'),
    ('The driver', '<code>pip install "psycopg[binary]"</code> in a virtual environment.'),
    ('Where the tools are', 'The programs look in <code>/usr/lib/postgresql/16/bin</code>. If yours are elsewhere, set <code>SD_PG_BIN</code>, for example to <code>$(brew --prefix postgresql@16)/bin</code>.'),
    ('Ports', 'The servers use the ports 5522, 5523 and 5524. Set <code>SD_PG_PORTS</code> to three others if they are taken.')])}
{lab('Break your own cluster', 'Save cluster.py and failover.py in one folder and run failover.py. Then change it in three ways and write down what you expect before each run. First, name west as a synchronous standby and see what happens to the orders 4 and 5 when the line is cut. Second, before you promote west, make east read only with ALTER SYSTEM SET default_transaction_read_only, and find out which order is no longer accepted and which are still lost. Third, leave out wal_keep_size, run CHECKPOINT and SELECT pg_switch_wal() several times in east after the cut, and see whether pg_rewind still finds what it needs. Finish with half a page: which of your changes prevented the second primary, and which prevented the lost orders.')}
''', kw=['CRDT', 'G-Counter', 'PN-Counter', 'OR-Set', 'merge', 'convergence', 'commutative', 'idempotent', 'offline', 'strong eventual consistency'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>One leader</b>: it writes a log, and the followers repeat it. Copies help with failures and with reading, never with writing, and they do not replace a backup.',
    '<b>Waiting</b>: asynchronous is quick and may lose confirmed writes. Synchronous is safe and stops when the standby is silent, so wait for any one of two.',
    '<b>Lag</b>: readers miss their own writes or see time run backwards. Send a marker with the reader and let only a copy answer that has reached it.',
    '<b>Failover</b>: silence does not prove death. A majority decides, and a lease or a power switch stops the old leader.',
    '<b>Several leaders</b>: quick nearby, with conflicts. Give each row a home, or choose a rule on purpose.',
    '<b>Quorums</b>: R + W &gt; N lets the groups meet. Read repair, hints and Merkle trees bring late copies up to date.',
    '<b>CRDTs</b>: changes only add, and merging works in any order and any number of times. They cannot keep a limit.'],
    'Next: Partitioning, how data is divided when one machine cannot hold it or cannot write it fast enough.')}
{files('Two tasks: a reader that never goes back in time, and a counter that can be merged.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a standby in Postgres receive from its primary?', ['The SQL commands of the users', 'The write ahead log, which it repeats', 'A fresh copy of all files every night', 'Only the rows that somebody asked for'], 1, 'It is the same thing that is read after a crash.', 'The log says which bytes change in which order, so the result is the same on both machines. Commands sound natural, but one with a random number or the current time would give different results.')
K.quiz('e', 'Which problem is not solved by adding read replicas?', ['Too many reads', 'Too many writes', 'Readers far away', 'The loss of one machine'], 1, 'What does every copy have to do as well.', 'Each replica repeats every write, so ten copies carry ten times the same load of writes. The other three are precisely the reasons for having copies.')
K.quiz('e', 'Somebody deletes a table by mistake on the primary. What helps?', ['The standby, it still has the table', 'A backup', 'Synchronous replication', 'A failover'], 1, 'A copy repeats faithfully.', 'The deletion reaches all copies within moments, with synchronous replication even before the answer. Only something that does not follow, such as a backup, still has the table.')
K.quiz('m', 'A user saves his profile, the page reloads and shows the old profile. What was violated?', ['Monotonic reads', 'Read your own writes', 'Durability', 'The quorum rule'], 1, 'He was the one who wrote.', 'His own change is missing, because the reload went to a copy that is behind. Monotonic reads would be violated if he had already seen the new profile and then the old one again.')
K.quiz('m', 'What does tying each user to one replica achieve?', ['He always sees his own writes', 'He does not see time run backwards, but may miss his own writes', 'He always sees the newest data', 'Nothing'], 1, 'One copy only moves forward.', 'A single copy never goes back, so going backwards is cured. It can still be late, so his own write may be missing. The first answer is tempting, because both complaints look alike to the user.')
K.quiz('m', 'A primary waits for one named synchronous standby. The standby is switched off. What happens to commits?', ['They go on as before', 'They wait, although the primary is healthy', 'They are rolled back', 'The primary becomes a standby'], 1, 'The aunt in the mountains.', 'The primary may not say thank you before the standby has answered. That is why one names two standbys and waits for any one of them. Nothing is rolled back, since the row is already in the log of the primary.')
K.quiz('m', 'N = 5 and W = 3. What is the smallest R with which every read meets the latest confirmed write?', ['1', '2', '3', '5'], 2, 'R + W must be larger than N.', '3 + 3 = 6 is more than 5. With R = 2 the sum is exactly 5, and then the two groups can just miss each other. This is the tempting answer.')
K.quiz('m', 'Two leaders change the same row while the line is cut. With plain logical replication in Postgres, what is the result?', ['An error on both sides', 'The later change wins', 'The two servers end with swapped values', 'Both changes are undone'], 2, 'Each side writes what comes in over what it has.', 'An incoming update is applied even if the row was changed locally. So Delhi has the version of London and the other way round, without any error. An error comes only when a constraint is violated, as with two equal new numbers.')
K.quiz('h', 'In GitHub\'s incident of October 2018 the line was back after 43 seconds. Why did the repair take a day?', ['The disks were broken', 'Each coast had writes that the other lacked, and applications in the East could not work with primaries in the West', 'Nobody noticed the failure', 'The backups were missing'], 1, 'What was different on the two coasts after the failover.', 'Going back would have thrown away nearly 40 minutes of writes in the West, and staying was too slow. So data was restored and copied until both agreed. Backups existed, but restoring terabytes takes hours.')
K.quiz('h', 'A majority of watchmen has correctly elected a new leader. Why can there still be two leaders?', ['Because majorities can be wrong', 'Because the old leader has not been told and goes on accepting writes', 'Because the new leader is slower', 'Because of the replication lag'], 1, 'The captain on the bridge.', 'The election decides who is the new leader, and it cannot reach the old one behind the cut line. Only a lease that runs out, or cutting its power, makes the old one stop.')
K.quiz('h', 'A write with W = 2 fails after it has reached one of three nodes. What may a reader with R = 2 see?', ['Always the old value', 'Always the new value', 'Sometimes the new and sometimes the old value', 'An error'], 2, 'It depends on which two nodes answer.', 'If the node with the new value is among the two, the reader sees it, otherwise not. A failed write is not undone in such systems. The first answer would be true only if failure meant that nothing had happened.')
K.quiz('x', 'Which rule can a CRDT not keep, whatever type you choose?', ['Every like is counted once', 'A thing that was added at the same time as it was removed stays', 'At most 100 tickets are sold', 'All devices show the same in the end'], 2, 'Which one needs to know what the others are doing right now.', 'Two devices without a connection can each sell ticket 100. Merging gives 101 on every device, equal and wrong. The other three are what counters and sets with tags are made for.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A primary is at log position 84,000 and a standby at 79,500. How many bytes is the standby behind?', '4500', 'A simple difference.', ['The positions count bytes from the same beginning.', '84,000 − 79,500.', eq('4,500 bytes')], check=4500)
K.calc('e', 'A shop confirms 300 orders per second. The asynchronous copy is 0.4 seconds behind when the primary is lost. How many confirmed orders are gone?', '120', 'Rate times time.', ['Everything from the last 0.4 seconds is missing.', '300 × 0.4.', eq('120 orders')], check=120)
K.calc('m', 'A commit writes to the local disk in 1 ms, then waits for a standby that is 4 ms away there and back and needs 1 ms for its own disk. How long do 6 commits one after the other take, in ms?', '36', 'First one commit.', ['One commit: 1 + 4 + 1 = 6 ms.', 'Six in a row: 6 × 6.', eq('36 ms')], check=36)
K.calc('m', 'A standby carries out the log at 40 MB per second at most. For 5 minutes the primary writes 50 MB per second. How many MB is the standby behind at the end?', '3000', 'What is left over in each second.', ['Each second 50 − 40 = 10 MB remain.', '5 minutes are 300 seconds.', eq('10 × 300 = 3,000 MB')], check=3000)
K.calc('m', 'After that, the primary writes only 15 MB per second. How many seconds does the standby need to catch up with the 3,000 MB?', '120', 'How much it gains in each second.', ['It can do 40, and 15 of it are needed for new log.', '40 − 15 = 25 MB gained per second.', eq('3,000 ÷ 25 = 120 seconds')], check=120)
K.calc('m', 'N = 7. Reads and writes should both survive as many failed nodes as possible, and R + W must be larger than N. How many nodes may be down?', '3', 'Take R and W equal.', ['With R = W the smallest value with 2 × W &gt; 7 is 4.', 'Four of seven must be alive.', eq('7 − 4 = 3 nodes')], check=3)
K.calc('h', 'Three watchmen each fail 1 percent of the time, independently. A decision needs at least two of them. How often is no decision possible? Answer in percent with four digits after the point.', '0.0298', 'Two or three must be down.', ['Exactly two down: 3 × 0.01 × 0.01 × 0.99 = 0.000297.', 'All three down: 0.01 × 0.01 × 0.01 = 0.000001.', 'Together 0.000298.', eq('0.0298 percent')], check=0.0298, tol=0.0001)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('marker', 'm', 'A reader that never goes back',
         '<p>Copies are given as a list of dictionaries with <code>name</code>, <code>lsn</code> (how far this copy has come) and <code>lag_ms</code> (how long it takes to answer). The primary has the same form. Write <code>choose(marker, copies, primary)</code>, which returns the name of the quickest copy whose <code>lsn</code> is at least <code>marker</code>, or the name of the primary if there is none. If two are equally quick, take the first. Then write <code>session(events, copies, primary)</code>. An event is <code>("write", lsn)</code> or <code>("read",)</code>. A write sets the marker to its lsn if this is larger. A read chooses a server, moves the marker to the lsn of the chosen server if that is larger, and adds the name to the result. Return the list of names.</p>',
         '''
def choose(marker, copies, primary):
    # your code here
    return primary["name"]


def session(events, copies, primary):
    # your code here
    return []
''', [('choose(100, [{"name": "a", "lsn": 90, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', 'b'),
      ('choose(125, [{"name": "a", "lsn": 90, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', 'p'),
      ('choose(0, [{"name": "a", "lsn": 90, "lag_ms": 5}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', 'a'),
      ('session([("read",), ("write", 110), ("read",), ("write", 130), ("read",)], [{"name": "a", "lsn": 90, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', ['a', 'b', 'p']),
      ('session([("write", 100), ("read",), ("read",)], [{"name": "a", "lsn": 99, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 9}, {"name": "c", "lsn": 100, "lag_ms": 9}], {"name": "p", "lsn": 130, "lag_ms": 2})', ['b', 'b'])],
         '''
def choose(marker, copies, primary):
    ready = [c for c in copies if c["lsn"] >= marker]
    if not ready:
        return primary["name"]
    return min(ready, key=lambda c: c["lag_ms"])["name"]


def session(events, copies, primary):
    position = {s["name"]: s["lsn"] for s in [*copies, primary]}
    marker, answers = 0, []
    for event in events:
        if event[0] == "write":
            marker = max(marker, event[1])
        else:
            name = choose(marker, copies, primary)
            marker = max(marker, position[name])
            answers.append(name)
    return answers
''', 'min returns the first of several equal ones, which is what the task asks for.', '<p>The marker does two jobs. After a write it makes sure that the reader finds his own change. After a read it makes sure that the page does not go back, because the next copy must know at least as much as the last one. Forgetting the second job is the usual mistake, and then only half of the complaints disappear.</p>')
K.assign('pncounter', 'm', 'A counter that can be merged',
         '<p>A state is a pair of dictionaries, <code>(plus, minus)</code>, each from the name of a device to a number. Write <code>change(state, me, n)</code>, which returns a new state in which device <code>me</code> has counted <code>n</code>. A negative <code>n</code> goes into <code>minus</code> as a positive number. Do not change the old state. Write <code>merge(a, b)</code> and <code>value(state)</code>.</p>',
         '''
def change(state, me, n):
    # your code here
    return state


def merge(a, b):
    # your code here
    return a


def value(state):
    # your code here
    return 0
''', [('value(change(({}, {}), "a", 5))', 5), ('value(change(change(({}, {}), "a", 5), "a", -7))', -2),
      ('merge(({"a": 5}, {}), ({"a": 3, "b": 2}, {"a": 1}))', ({'a': 5, 'b': 2}, {'a': 1})),
      ('value(merge(merge(({"a": 5}, {}), ({"b": 2}, {"b": 1})), ({"b": 2}, {"b": 1})))', 6),
      ('(lambda s: (change(s, "a", 1), s)[1])(({"a": 1}, {}))', ({'a': 1}, {}))],
         '''
def change(state, me, n):
    plus, minus = dict(state[0]), dict(state[1])
    side = plus if n >= 0 else minus
    if n:
        side[me] = side.get(me, 0) + abs(n)
    return plus, minus


def merge(a, b):
    def larger(x, y):
        return {k: max(x.get(k, 0), y.get(k, 0)) for k in sorted(x.keys() | y.keys())}
    return larger(a[0], b[0]), larger(a[1], b[1])


def value(state):
    return sum(state[0].values()) - sum(state[1].values())
''', 'Copy the dictionaries first, then change your own place only.', '<p>The fourth test merges the same state twice, and the result must not change. If you had added in place of taking the larger number, it would give 7. The last test finds the mistake of changing the old state. A state that was already sent to somebody must stay as it was.</p>')

K.must('Leader and followers', 'The followers repeat the log of the leader. They help reading and survive a lost machine. They do not help writing and are no backup.')
K.must('Synchronous or not', 'Ask which station a record must reach before you confirm. Wait for any one of two standbys, never for a single one.')
K.must('Replication lag', 'Pass the log position with the user. Only a copy that has reached it may answer.')
K.must('Failover', 'A dead server and a cut line look the same. Majority to decide, lease or power switch to stop the old one.')
K.must('Conflicts', 'Give each row one home. If you cannot, choose the rule for conflicts on purpose and know what it throws away.')
K.must('R + W > N', 'The groups of writers and readers share a member. It says nothing about failed writes or two writers at once.')

T = K.topic(
    slug='sd-replication', topic='sd-replication', step=(2, 'Data on many machines', 'sd-d2', 'Copies of the same data and what happens when they disagree, data divided over many machines, how real databases grow, and counting with very little memory.', 'Intermediate'),
    title='Replication', short='Replication', badge='3.5', minutes=140,
    lead='How the same data is kept on several machines. You run a real Postgres primary with standbys, watch a reader lose his own comment, let two servers both believe that they are the leader, repair it, and then meet two other worlds: quorums without a leader and data that merges by itself.',
    desc='replication, primary, standby, streaming replication, LSN, synchronous replication, replication lag, read your own writes, monotonic reads, failover, split brain, fencing, GitHub 2018, multi leader, conflicts, quorum, Dynamo, read repair, hinted handoff, CRDT, G-Counter, OR-Set',
    summary='Leaders, followers and leaderless copies on real Postgres servers, with lag, failover, split brain, quorums and CRDTs.',
    keywords=['replication', 'replication lag', 'failover', 'split brain', 'quorum', 'multi leader', 'CRDT'],
    recap='<p>Decide which station a write must reach before you confirm it, give every reader a marker, and never let silence alone choose a new leader.</p>',
    added='2026-12-25')
