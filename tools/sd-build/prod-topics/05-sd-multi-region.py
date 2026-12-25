# Production 7.5: regions and recovery. Checked against GitLab's own "Postmortem of database outage of January 31"
# (2017: snapshot of 17:20 UTC, about 300 GB removed on the primary, pg_dump 9.2 against 9.6, mails refused because of
# DMARC, copy of about 18 hours, at least 5,000 projects, 5,000 comments, roughly 700 accounts), GitLab's post on a
# delayed replica (8 hours), the AWS whitepaper "Disaster Recovery of Workloads on AWS" (four strategies, use only data
# plane operations for failover, replication does not protect from corruption), the AWS Well-Architected Framework of
# 31 March 2022, REL13-BP02 (RPO and RTO ranges), "AWS Fault Isolation Boundaries" (global services, control planes in
# us-east-1), the AWS guide on cell-based architecture, the AWS summary of the DynamoDB event of 19 and 20 October 2025,
# Google's report on the UniSuper incident (24 May 2024) and the PostgreSQL 16 manual, chapter 26.3 (continuous archiving,
# recovery.signal). The programs ran on Postgres 16. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-multi-region')
K = Kit()

K.code('objectives', r'''
# The two numbers of a recovery, worked out from the clock on the wall.
from datetime import datetime

def at(text):
    return datetime.strptime(text, "%H:%M")

last_backup  = at("02:00")
disaster     = at("13:20")
noticed      = at("13:35")
decided      = at("14:10")
data_gb      = 720
mb_per_s     = 100
checking_min = 30

lost = (disaster - last_backup).seconds / 60
copy = data_gb * 1000 / mb_per_s / 60
parts = {
    "until noticed": (noticed - disaster).seconds / 60,
    "until decided": (decided - noticed).seconds / 60,
    "copying": copy,
    "checking": checking_min,
}
closed = sum(parts.values())
print(f"work lost: {lost / 60:.1f} hours")
for name, minutes in parts.items():
    print(f"  {name:14s} {minutes:5.0f} min")
print(f"closed for: {closed / 60:.1f} hours")
print("promise of 1 hour lost work kept: ", lost <= 60)
print("promise of 4 hours closed kept:   ", closed <= 240)
''')

PITR = r'''
# A wrong DELETE, an obedient replica, and a journey back in time. Three real Postgres 16 servers.
import os, shutil, subprocess, tempfile, time
import psycopg

BIN = os.environ.get("SD_PG_BIN", "/usr/lib/postgresql/16/bin")
PORTS = [int(p) for p in os.environ.get("SD_PG_PORTS", "5522 5523 5524").split()]
AS = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []
home = tempfile.mkdtemp(prefix="pitr-", dir="/tmp")
os.chmod(home, 0o777)
archive = home + "/archive"
os.mkdir(archive)
os.chmod(archive, 0o777)
SHOP = f"host=127.0.0.1 port={PORTS[0]} user=postgres"

def tool(name, *args):
    out = subprocess.run([*AS, f"{BIN}/{name}", *args], cwd="/tmp", stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if out.returncode:
        raise RuntimeError(out.stdout)

def start(name, port, **settings):
    with open(f"{home}/{name}/postgresql.auto.conf", "a") as f:
        for key, value in dict(port=port, listen_addresses="127.0.0.1", unix_socket_directories="/tmp", **settings).items():
            f.write(f"{key} = '{value}'\n")
    tool("pg_ctl", "-D", f"{home}/{name}", "-w", "-l", f"{home}/{name}.log", "start")
    return psycopg.connect(f"host=127.0.0.1 port={port} user=postgres dbname=postgres", autocommit=True)

def one(db, sql, *args):
    return db.execute(sql, args).fetchone()[0]

def orders(db):
    return one(db, "SELECT count(*) FROM orders")

def add(db, n):
    db.execute("INSERT INTO orders (item) SELECT 'tea' FROM generate_series(1, %s)", (n,))

try:
    tool("initdb", "-D", f"{home}/shop", "-U", "postgres", "-A", "trust")
    shop = start("shop", PORTS[0], archive_mode="on", archive_command=f"test ! -f {archive}/%f && cp %p {archive}/%f")
    shop.execute("CREATE TABLE orders (id serial PRIMARY KEY, item text)")
    add(shop, 1000)
    tool("pg_basebackup", "-D", f"{home}/nightly", "-c", "fast", "-d", SHOP)
    print("night:     base backup taken with", orders(shop), "orders")
    tool("pg_basebackup", "-D", f"{home}/replica", "-R", "-c", "fast", "-d", SHOP)
    replica = start("replica", PORTS[1], archive_mode="off")

    add(shop, 250)
    good = one(shop, "SELECT clock_timestamp()")                # we note the time, as a log of the app would
    time.sleep(0.2)
    print("day:       the shop has", orders(shop), "orders")
    shop.execute("DELETE FROM orders")                          # somebody forgot the WHERE
    time.sleep(0.5)
    print("accident:  the shop has", orders(shop), "orders, the replica has", orders(replica))

    wal = one(shop, "SELECT pg_walfile_name(pg_switch_wal())")  # close the current log file, so that it is archived
    while not os.path.exists(f"{archive}/{wal}"):
        time.sleep(0.1)
    open(f"{home}/nightly/recovery.signal", "w").close()        # this empty file means: recover first
    back = start("nightly", PORTS[2], archive_mode="off", restore_command=f"cp {archive}/%f %p",
                 recovery_target_time=good.isoformat(), recovery_target_action="promote")
    while one(back, "SELECT pg_is_in_recovery()"):
        time.sleep(0.1)
    print("restored:  the new server has", orders(back), "orders")
    add(back, 1)
    print("and it takes new orders again:", orders(back))
finally:
    for name in ("shop", "replica", "nightly"):
        try:
            tool("pg_ctl", "-D", f"{home}/{name}", "-m", "immediate", "stop")
        except RuntimeError:
            pass
    shutil.rmtree(home, ignore_errors=True)
'''

DRILL = r'''
# Three backups lie in the cupboard, and all three files exist. Only one of them can save the shop.
import os, shutil, subprocess, tempfile
import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
folder = tempfile.mkdtemp(prefix="drill-")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE customer (id int PRIMARY KEY, name text)")
db.execute("CREATE TABLE orders (id int PRIMARY KEY, customer int REFERENCES customer, cents int)")
db.execute("INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 500) n")
db.execute("INSERT INTO orders SELECT n, 1 + n % 500, n % 900 FROM generate_series(1, 20000) n")

def dump(name, *options):
    path = f"{folder}/{name}.dump"
    subprocess.run(["pg_dump", "-Fc", "-d", DSN, "-f", path, *options], check=True)
    return path

files = [dump("good"), dump("broken"), dump("partial", "--table=customer")]     # the last one forgets a table
with open(files[1], "r+b") as f:
    f.truncate(os.path.getsize(files[1]) * 6 // 10)       # the disk was full, or the network broke off

def drill(path):
    """Restore into an empty database, then ask it questions."""
    db.execute("CREATE DATABASE drill_room")
    try:
        room_dsn = psycopg.conninfo.make_conninfo(DSN, dbname="drill_room")
        done = subprocess.run(["pg_restore", "--exit-on-error", "-d", room_dsn, path], capture_output=True, text=True)
        if done.returncode:
            return "FAIL  pg_restore: " + done.stderr.strip().splitlines()[-1].split("error: ")[-1]
        with psycopg.connect(room_dsn) as room:
            for table in ("customer", "orders"):
                if not room.execute("SELECT to_regclass(%s)", (table,)).fetchone()[0]:
                    return f"FAIL  the table {table} is missing"
                want = db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                have = room.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                if have < want * 0.95:
                    return f"FAIL  {table}: {have} of {want} rows"
            n, cents = room.execute("SELECT count(*), sum(cents) FROM orders").fetchone()
        return f"PASS  {n} orders worth {cents} cents"
    finally:
        db.execute("DROP DATABASE drill_room WITH (FORCE)")

for path in files:
    size = "yes" if os.path.getsize(path) else "no"
    print(f"{os.path.basename(path):13s} exists: yes   not empty: {size}   drill: {drill(path)}")
shutil.rmtree(folder)
'''

K.code('spare', r'''
# How full may each region be, so that the others can carry its customers when it is gone?
total = 900                       # requests per second of the whole shop, in hundreds

print("regions   load each   room each needs   bought in all   idle on a normal day")
for n in (2, 3, 4, 6):
    normal = total / n
    needed = total / (n - 1)      # one region is gone, the rest shares everything
    bought = needed * n
    print(f"{n:4d}      {normal:7.0f}      {needed:9.0f}       {bought:9.0f}          {1 - total / bought:8.0%}")
''')

CELLS = r'''
# A bad release and a poisonous customer, with one big system and with ten cells.
import hashlib

customers = [f"shop-{i}" for i in range(1, 5001)]

def cell_of(name, cells):
    number = int(hashlib.sha256(name.encode()).hexdigest(), 16)
    return number % cells

for cells in (1, 10, 50):
    size = [0] * cells
    for name in customers:
        size[cell_of(name, cells)] += 1
    hit = cell_of("shop-777", cells)
    print(f"{cells:2d} cells: smallest {min(size):4d}, largest {max(size):4d} customers")
    print(f"          shop-777 is poisonous and takes down {size[hit]:4d} of 5000 = {size[hit] / 5000:.1%}")
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('clocks', 'How much may be lost, and for how long', f'''
<h3>The bakery after the flood</h3>
<p>A bakery keeps all its orders in one thick book. Every Sunday evening the baker copies the book by hand and takes the copy home. On a Thursday morning a pipe bursts, and the book in the shop turns to pulp. He fetches the copy from his house, buys new shelves and opens again on Saturday.</p>
<p>Two different things have hurt him. The first is that the orders from Monday to Thursday are in no book at all. He has to phone his customers and ask. The second is that the shop was closed for two days. These two damages have nothing to do with each other. If he had copied the book every evening, he would have lost one day of orders and would still have been closed until Saturday. If he had kept spare shelves, he would have opened on Thursday afternoon and would still have missed four days of orders.</p>
<p>The book is the database, the copy at home is the backup, and the new shelves are the servers that must be set up again. The comparison is too kind in one respect. The baker noticed the water at once. In a computer system the damage may stay unseen for hours, and that time counts as well.</p>
<h3>Two promises with ugly names</h3>
<p>Because the two damages are separate, a plan for bad days needs two numbers. The recovery point objective, RPO, says how much work may be lost, and it is measured in time. An RPO of one hour means that after any disaster at most the last hour of changes may be missing. The recovery time objective, RTO, says how long the service may be away until it works again.</p>
<p>The easiest way to keep them apart is the direction in which they look. Stand at the moment of the disaster. The RPO looks back, to the last good copy. The RTO looks forward, to the moment when customers can work again. Both are objectives, which means promises made before anything happens. What you really get on the day is the achieved loss and the achieved time, and the whole craft of this chapter is to make the achieved numbers smaller than the promised ones.</p>
<h3>Watch both clocks run</h3>
<p>In the animation a shop makes one backup at midnight, and its database dies at hour 17. The upper half looks back and the lower half looks forward. Watch which of the blocks in the lower half is the longest. Then run the second example, with a backup every hour, and see which of the two results changes.</p>
{viz('sdrgap')}
<p>In the first run the last copy was 17 hours old, so 17 hours of work were gone. The shop was closed for 3 hours and 30 minutes, of which 2 hours were pure copying. In the second run the lost work fell from 17 hours to nothing, because a backup happened to run in the hour of the disaster. In the worst case it would have been almost one hour. The time without the shop did not change by a minute, since the same 720 GB had to travel at the same speed.</p>
<h3>The sum by hand</h3>
<p>A real evening has a clock on the wall, so let us do it with times. The last backup ended at 02:00. The database died at 13:20, and an alarm rang at 13:35. For a while the team hoped that a restart would help. At 14:10 they decided to restore. The data has 720 GB and the disks take 100 MB each second.</p>
<p>The lost work reaches from 02:00 to 13:20, which is 11 hours and 20 minutes, or 11.3 hours. Copying takes 720,000 MB ÷ 100 MB per second = 7,200 seconds, so 120 minutes. Now add up the time without a shop: 15 minutes until somebody noticed, 35 minutes until somebody decided, 120 minutes of copying and 30 minutes of checking. That is 200 minutes, or 3.3 hours. The program does the same sum and compares it with two promises.</p>
{run('objectives')}
<p>The first line repeats the 11.3 hours, and the four lines below show where the 3.3 hours went. The promise about the closed time was four hours, and it was kept. The promise about lost work was one hour, and it was broken by more than ten. If you change <code>last_backup</code> to 13:00, the first promise is kept as well and nothing else moves. If you change <code>mb_per_s</code> to 50, the copying doubles to four hours and the second promise breaks.</p>
<h3>The parts people forget</h3>
<p>When a team is asked how long a restore takes, it usually gives the time for copying. The honest number has at least four parts. Somebody must notice. Somebody must decide, and this is hard, because a restore throws away work and people wait in the hope of a smaller cure. The data must travel. And somebody must check that what came back is complete before the customers are let in. In the example the parts without copying took 80 of 200 minutes.</p>
<p>The speed of the copy is also different from what the brochure of the disk says. The backup may come from a cheap and slow storage. It may have to be unpacked. Indexes may have to be built again, and the caches are empty, so the first hour after opening is slow. The only number you can trust is one that you have measured with your real data.</p>
<h3>Not everything deserves the same promise</h3>
<p>Smaller numbers cost more money, and the price rises steeply at the end. So the right question is what an hour costs you. An hour without payments may cost a shop 50,000 euros, and an hour without the page about the history of the company costs nothing. Sort your parts into a few classes. For payments you may want to lose nothing and be back within minutes. For the catalogue, which can be loaded again from the suppliers, a day may be fine.</p>
<p>These numbers belong to the people who run the business, together with the engineers. An engineer alone will guess, and a manager alone will say zero. When he hears what zero costs, a sensible talk begins. Write the result down, one line for each part, and put the date of the last test beside it.</p>
{table(['Part of the shop', 'May lose (RPO)', 'May be away (RTO)', 'Why'], [
    ['Payments', 'Nothing', '15 minutes', 'Lost payments mean angry customers and trouble with the bank'],
    ['Orders', '1 minute', '1 hour', 'Orders can be repeated, but people will go elsewhere'],
    ['Catalogue', '24 hours', '4 hours', 'It can be loaded again from the suppliers'],
    ['Reports', '24 hours', '3 days', 'Nobody buys less because a chart is missing']])}
<p>The numbers in this table are an example for one shop. Read it from right to left: the reason in the last column comes first, and the two numbers follow from it.</p>
<h3>High availability is not the same as recovery</h3>
<p>Many people believe that a system with three servers in three buildings needs no recovery plan, since it survives the loss of any of them. This protects from broken machines, and that is a good thing. It does nothing against a wrong command, a faulty program or an attacker with a password, because all three servers faithfully carry out the same wrong order. The chapter on requirements counted the nines of availability. This chapter is about the days on which counting copies does not help, and the next lesson shows such a day.</p>
<p>Keep the two directions in mind. The age of your last good copy decides what you lose, and everything that happens after the disaster decides how long you are closed.</p>
''', kw=['RPO', 'RTO', 'recovery point objective', 'recovery time objective', 'disaster recovery', 'backup', 'restore time'])

K.lesson('rewind', 'A replica is not a backup, and how to travel back', f'''
<h3>The twin who repeats everything</h3>
<p>Imagine a writer who fears for his manuscript. He hires a twin who sits in another house and copies each word the moment it is written. If the first house burns down, the twin has everything. That is a comfort. Then one evening the writer, half asleep, strikes out chapter seven. A second later the twin strikes out chapter seven as well. He is an excellent twin, and that is exactly the trouble.</p>
<p>The twin is a replica, the second copy of a database that follows every change, as you saw in the chapter on replication. What the writer needed on that evening was something else, an old copy that does not follow. That is a backup. A replica protects from the loss of a machine. A backup protects from a change that should never have been made.</p>
<p>The picture has one gap. A writer would notice the missing chapter the next morning. A deleted table is often noticed at once, but a faulty program that spoils one row in a hundred may work quietly for three weeks. For such damage even the backup of yesterday is already spoiled, and you need one from last month.</p>
<h3>From one copy each night to every moment</h3>
<p>Say you make a full backup each night. That is simple, and after a mistake in the evening you lose the whole day. You could make a full backup each hour. But with 720 GB at 100 MB per second one copy takes two hours, so the next one would begin before the last one has ended.</p>
<p>Here an old friend helps. In the chapter on storage engines you met the write ahead log, WAL. Postgres writes every change into this log before it touches the tables. The log is small, since it holds only what changed. So we keep two things: a full copy from the night, which is called a base backup, and all pieces of the log written since then. With both together we can rebuild any moment of the day. We restore the base backup and let the new server read the log, change after change, and we tell it where to stop. This is called point in time recovery.</p>
<p>The stopping is the beautiful part. If somebody deleted all orders at 14:03:20, we replay until 14:03:19. The mistake itself is in the log as well, and we simply do not read that far.</p>
<h3>Three ways back, on the same day</h3>
<p>The animation shows a day with orders, a backup, more orders and a wrong delete. In the first run we ask the replica for help. In the second run we use only the backup, and in the third one the backup and the log. Before the last step of each run, say how many orders will come back.</p>
{viz('sdrwal')}
<p>The replica held only the three orders that came after the mistake, because the delete had reached it a moment after the live database. The backup alone gave back 15 orders and missed the 28 that came later. Backup and log together gave back all 43. Look at the last step as well. No recovery brings the three late orders back by itself, for they exist only in the damaged database, after the point at which we stopped. Therefore keep the damaged server and do not wipe it. Somebody will have to pick the last good pieces out of it.</p>
<h3>Now with real servers</h3>
<p>The next program does the same with three real Postgres 16 servers. The first one is the shop, and it copies each finished piece of its log into an archive folder. The second one is a replica. The third one does not run yet. It is only a folder with the backup of the night. Then a DELETE without a WHERE clause arrives. The program will show that the replica obeys it, and that the third server comes back with the state from just before.</p>
{real('pitr', PITR, {41: 'Every finished file of the log is copied into the archive. The command refuses to overwrite a file, as the Postgres manual advises.', 44: 'The base backup, a copy of all files of the running server.', 46: 'The option -R makes the copy a replica that follows the shop.', 50: 'A moment at which all was well. In real life you find it in the log of the app.', 53: 'The mistake. It is a perfectly valid command.', 57: 'The current piece of the log is closed early, so that the archive has it.', 60: 'With this empty file in its folder a server begins with recovery.', 61: 'How to fetch a piece of the log, at which time to stop, and to open for writing afterwards.'},
       why='It starts three Postgres servers and makes real backups between them.', needs=('pgs',))}
<p>At night the backup held 1,000 orders. During the day 250 more came, so the shop had 1,250. After the wrong command the shop had 0 orders, and so had the replica, half a second later. Then the third server started from the backup of the night, read the archived log and stopped at the noted time. It has 1,250 orders, among them the 250 that no full backup had ever seen. The last line shows that it is a normal server again, which takes the next order.</p>
<p>If you noted the time after the DELETE and not before it, the server would replay the mistake too and stand there with 0 orders. In real life you may not know the exact moment. Then you restore, look, and if you went too far, you begin again from the base backup, because a server can only read the log forwards.</p>
<h3>What must be true for this to work</h3>
<p>The log must have no gap. If one file between the backup and the target is missing, the journey ends at the gap. That is why the archive command must report success only when the file is really stored. Postgres trusts this answer and throws its own copy away afterwards. If the command reports a failure, Postgres keeps the file and tries again, and so the disk of the live server fills up slowly. An alarm on the age of the last archived file finds both problems.</p>
<p>The archive must also live somewhere else. A backup on the same disk dies with the disk. A backup in the same account dies when the account is closed or taken over. A widespread rule asks for three copies, on two kinds of storage, with one in another place. A good modern addition is that at least one copy cannot be deleted for some weeks, not even by an administrator. Object stores offer this as a lock on each object. It is the best answer to attackers who delete the backups first and then ask for money.</p>
{table(['Copy', 'Survives a dead machine', 'Survives a wrong delete', 'Typical loss'], [
    ['Replica that follows at once', 'Yes', 'No', 'Seconds or nothing'],
    ['Replica that follows eight hours late', 'Partly', 'Yes, if you notice in time', 'Depends on when you stop it'],
    ['Full backup each night', 'Yes', 'Yes', 'Up to a day'],
    ['Base backup and archived log', 'Yes', 'Yes, to the second', 'The last piece of log that was not archived']])}
<p>The second row is a clever trick. GitLab wrote about a replica that applies each change only eight hours later. After somebody had deleted a label by mistake, they stopped it, let it read up to the moment before the mistake and had the data back in under 90 minutes. In the same post they warn that it is still no backup. Choose the fourth row as your base, add a replica for dead machines, and take the late replica as a luxury for large databases, where a full restore takes many hours.</p>
<h3>Storage that keeps versions helps in the same way</h3>
<p>Files in an object store can be protected with less effort. If versions are switched on, a delete only hides the object and an overwrite keeps the old one. The idea is the same as with the log. Nothing is destroyed at the moment of the command. It becomes history, and you decide later how long you keep the history.</p>
<h3>More copies do not make a backup</h3>
<p>The wrong belief of this lesson sounds sensible: we have five copies in three cities, so our data is safe. Five copies that obey the same command are one copy as far as commands are concerned. Ask of each copy whether a wrong command, given now, would reach it. A copy that would survive this question is a backup.</p>
<p>So the lesson is short. Replicas are for broken machines, history is for broken commands, and you need both.</p>
{see('system-design', 'sd-replication', 'Replication', 'How a replica follows the log, why it can lag behind, and what happens in a failover.')}
''', kw=['replica', 'backup', 'point in time recovery', 'PITR', 'WAL archiving', 'base backup', 'recovery_target_time', 'immutable backup', 'delayed replica'])

K.lesson('drills', 'The night on which five safety nets had holes', f'''
<h3>The fire drill that nobody held</h3>
<p>A school has five fire exits. They are marked on every plan, and the plans hang in every room. One evening there is a fire. The first door is locked, and the key is with a caretaker who has retired. Behind the second one stand boxes. The third leads into a yard without a gate. Nobody had lied. Each door had been fine on the day when it was built. But nobody had walked through them for years.</p>
<p>Backups are such doors. They are used on one bad day in several years, so faults in them stay unseen until that day. A thing that is never used is not known to work. The comparison ends at one point, and it ends in our favour. A school cannot practise with a real fire, but we can practise with a real restore, every night, and it disturbs nobody.</p>
<h3>GitLab, 31 January 2017</h3>
<p>GitLab runs a site where programmers keep their code. After the night of 31 January 2017 the company published an unusually open report, and it has taught more people about backups than any book. All times are UTC.</p>
<p>In the evening the database was under heavy load. Around 23:00 the replica fell so far behind that the primary had already thrown away the pieces of the log that the replica still needed. The archive for old pieces was not switched on. So the replica had to be built again from the beginning. An engineer emptied its data folder and started the copy, and the copy command seemed to hang without a message. In truth it was only waiting for the primary, but the instructions did not say that.</p>
<p>At about 23:30 an engineer thought that leftovers from the earlier attempts were in the way. He wanted to empty the data folder of the replica once more. He was on the other machine. He noticed it and stopped the command after a second or two, and by then about 300 GB of the live database were gone.</p>
<h3>One door after another</h3>
<p>Now they went to look for the backups. The table shows what they found. Read the middle column as the plan on the wall and the last one as the door.</p>
{table(['Safety net', 'What it promised', 'What they found that night'], [
    ['Replica', 'A second copy, always fresh', 'Its folder had just been emptied, to build it again'],
    ['Daily dump into the object store', 'A full copy every 24 hours', 'The bucket was empty. The dump program was of version 9.2, the database of version 9.6, and the program refused to work'],
    ['Mail when the dump fails', 'Somebody hears about it', 'The mail servers rejected these mails, because they were not signed in the required way'],
    ['Snapshots of the disks', 'A copy of each disk every day', 'Switched on for the file servers, and not for the database servers'],
    ['Snapshot for the test system', 'Fresh data for testing, once a day', 'It existed. One engineer had made an extra one by hand, about six hours before']])}
<p>The last row saved them, and it was luck. At about 17:20 somebody had taken a snapshot because he wanted to try something in the test system. It was never meant as a backup. Without it the next copy would have been almost 24 hours old.</p>
<p>The way back was slow as well. The copy lay on the test system, which had cheap and slow disks. Moving it took about 18 hours. The site came back in the evening of the following day. The changes to the database since 17:20 were lost. GitLab estimates at least 5,000 projects, 5,000 comments and roughly 700 new user accounts. The code itself was kept in another place and was not harmed.</p>
{story('Postmortem of database outage of January 31', '31 January and 1 February 2017, GitLab', '<p>The report asks five times why, and it does not stop at the engineer with the wrong window. It asks why the procedure was done by hand and why it was not written down, why nobody knew that the dumps had failed, and why nobody had tested a restore. The last answer is the most useful one. There was no owner. Everybody had believed that the backups were the work of somebody else. Afterwards the company gave the durability of the data to one named person, planned automatic tests of the restore, and made a public page on which everybody can see the state of the backups.</p>', 'https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/')}
<h3>What a drill has to ask</h3>
<p>Many teams check that the backup job ended without an error, that a file exists and that it is not empty. All of these can be true for a useless file. The question that counts is whether you can restore it and whether the result is what you expect. So a drill has four steps. Take the newest backup, exactly the file that you would take on the bad day. Restore it into an empty database. Ask that database some questions whose answers you know, such as the number of orders and the time of the newest one. Then write down how long all of this took, for this is your real restore time.</p>
<p>The program plays this with three files on a real Postgres. One is good. One was cut off after 60 percent, as it happens when a disk is full. One was made with an option that somebody once added for a test, and it contains only one of two tables. The simple check will find nothing suspicious in any of them.</p>
{real('drill', DRILL, {12: 'A shop with 500 customers and 20,000 orders.', 19: 'Two complete dumps and one that forgets the orders.', 21: 'We cut the second file. It still exists, and it is still large.', 25: 'Each drill gets an empty database of its own.', 28: 'The real test: pg_restore reads the file as it would on the bad day.', 32: 'Then we ask questions: are the tables there, and are nearly all rows in them.', 40: 'The room is cleaned up again, whatever happened.'},
       why='It makes three real dumps and restores each of them.', needs=('pg',))}
<p>All three files exist and none of them is empty, so a simple check would show three green lights. The drill tells them apart. The good file gives back 20,000 orders. The broken one stops with a message about the end of the file. The third one is the most dangerous, because <code>pg_restore</code> has no complaint at all. The file is healthy, it only contains the wrong thing. Without the question about the orders table nobody would have found out.</p>
<p>The limit of 95 percent in the code is a choice. The live database goes on growing while the backup gets older, so the two counts will never be exactly equal. If you set the limit to 100 percent, a busy shop would see an alarm each night, and after two weeks nobody would look any more.</p>
<h3>Making it a habit</h3>
<p>Let a machine do this drill every night, and let it report the result to the same place as all other alarms. Turn the alarm around, too. A job that fails can send a message, but a job that never started cannot. So let the watcher expect a sign of life. If the last successful drill is older than 26 hours, it rings. This would have found the refused mails at GitLab, since silence would have been the alarm.</p>
<p>Once or twice a year, hold the large drill with people. Choose a colleague who has not written the instructions. Give him only the instructions and a clock. Where he gets stuck, the text is wrong. This is also how you find the key that lies in a safe whose password is stored in the system that is down.</p>
{field('backups and drills', [
    ['The restore works, and it takes nine hours', 'Now you know your real restore time. Cut the database into parts, use a faster disk for the drill, or keep a warm copy'],
    ['The drill is red because the live table has grown', 'Compare with the time of the backup, or allow a few percent'],
    ['Two terminal windows look the same, one live and one test', 'Colour the live one red, show the name of the server in the prompt, and let dangerous scripts ask for that name'],
    ['The person who knows the restore is on holiday', 'Let somebody else do the next drill with the written steps only']])}
<h3>A green job is not a backup</h3>
<p>People often say that the backup ran without errors, and they mean that the data is safe. These are two claims. The first one is about a program that wrote a file. The second one is about a future in which this file brings a shop back to life, and only a restore can prove it. At GitLab the job was not even green, it was red without anybody seeing it.</p>
<p>Take this from that night. You do not have backups, you have restores, and the ones you have not tried are hopes.</p>
''', kw=['GitLab', 'restore drill', 'pg_dump', 'pg_restore', 'postmortem', 'dead man switch', 'backup monitoring', 'runbook'])

K.lesson('strategies', 'Four strategies, from a box in the cellar to a second kitchen', f'''
<h3>Four restaurants prepare for a fire</h3>
<p>Four restaurants in the same street fear a fire. The first one keeps its recipes in a bank safe. After a fire it would rent a room, buy ovens and begin again, and this would take weeks. The second one has rented a small room in another part of the town. The recipes are there and the gas is connected, and the ovens are there but cold. The third one runs a small second kitchen, which already cooks lunch for the staff every day. The fourth one has two full restaurants, and half of the guests go to each.</p>
<p>All four are insured against the same fire. They differ in what is ready before it, in how long the guests must wait, and in what it costs every month in which nothing burns. Only the fourth one pays double, and only the fourth one would hardly notice the fire. In one point a restaurant has it easier. Bread does not need to be the same in both kitchens at the same second. Data does, and we return to this at the end.</p>
<h3>What a region is</h3>
<p>Cloud providers group their buildings. A zone is one or more data centres with their own power and network. A region is a group of zones in one part of the world, near enough to one another that data can be copied between them in a millisecond or two. The loss of a building is survived with several zones. For the loss of a whole region, through a flood, a wide power cut or a fault in the software of the provider itself, you need a second region. The four strategies are four answers to the question of what stands in it on a quiet day.</p>
<h3>The first two: data only, or data and a small flame</h3>
<p>In backup and restore, the second region holds copies of the data and nothing else. When the disaster comes, everything must be built. That is only possible if the building plan exists as code, a file which describes the networks, servers and settings, and from which a tool can create them. Without this file people must remember years of clicking, in the worst night of their career.</p>
<p>A pilot light is the small flame in a gas heater which burns all the time and can light the large one. Here the data is copied continuously, and a small database in the second region reads along. The app servers are prepared but switched off. On the bad day they are switched on and enlarged. The database, which takes the longest to restore, is already there. That is why this step shortens the time so much.</p>
<h3>The last two: a small shop, or two full ones</h3>
<p>In a warm standby, a small but complete copy of the whole system runs in the second region. It could serve a customer at any moment, only not all of them. The difference to the pilot light is easy to remember. Ask whether the second region can answer one real request right now, without anybody touching it. If yes, it is warm. If somebody must first switch something on, it is a pilot light. A warm copy has another great advantage. You can send test visitors to it every minute, so you know that it works.</p>
<p>In the fourth strategy both regions serve customers all the time. It is called active/active or multi site. When one region fails, you only stop sending people there. Nothing is started, and nothing needs to be tried for the first time, because the second region proves every day that it works. A quieter version sends all customers to one region and keeps the other at full size without customers. This is called hot standby.</p>
<h3>The same disaster, four times</h3>
<p>Choose each strategy once in the animation. In the right box you see what is ready before the first step. A dashed frame means that nothing is there yet. Count how many frames are dashed at the moment of the disaster, for each of them will become time.</p>
{viz('sdrstrat')}
<p>With backup and restore the shop was away for 5 hours and 5 minutes, and most of it was the loading of the data. The pilot light needed 30 minutes, since the data was already there. The warm standby was open again after 10 minutes and grew while it was already serving. With two active regions one minute was enough. The minutes are examples, but the order is always the same, and so is the reason. What is not ready before the disaster is work during the disaster.</p>
<p>The money goes the other way. In our example the extra cost rose from 5 to 20, to 45 and to 100 percent of the first region. This is the trade in one picture. You pay a little every month, or a lot on one day that may never come.</p>
{table(['Strategy', 'Ready in the second region', 'AWS gives for lost work', 'AWS gives for time away'], [
    ['Backup and restore', 'Copies of the data', 'Hours', '24 hours or less'],
    ['Pilot light', 'Data and a small database', 'Minutes', 'Tens of minutes'],
    ['Warm standby', 'Everything, in small', 'Seconds', 'Minutes'],
    ['Active in both', 'Everything, full size', 'Near zero', 'Potentially zero']])}
<p>The two right columns come from the framework of advice that AWS published in March 2022. Treat them as sizes and not as promises. To choose, begin with your own numbers from the first lesson. If a day is acceptable, take the first row and spend the saved money on drills. If you need minutes, the third row is often the best value, since it can be tested all day. Move to the fourth only if minutes are too long, or if you want servers near to your customers for another reason.</p>
<h3>Choosing for a real shop</h3>
<p>Let us do the sum for one shop. It earns 6,000 euros per hour, and a serious failure of its region may happen once in five years. With backup and restore it loses about 5 hours, which is 30,000 euros every five years, or 6,000 per year. The second region would cost it 5 percent of 200,000 euros a year, so 10,000. With a warm standby the loss is 10 minutes, 1,000 euros in five years, and the second region costs 45 percent, which is 90,000 per year.</p>
<p>By pure arithmetic the warm standby costs 80,000 more each year to save 5,800. The sum does not include lost trust or a contract that demands more, and these may tip the scales. But it shows why most companies do not run everything twice, and why it is wise to give the expensive strategy only to payments and logins and the cheap one to the rest.</p>
<h3>Where it goes wrong in practice</h3>
<p>The second region grows old. Somebody opens a door in the firewall of the first region and forgets the second one. After a year the copy no longer resembles the original. The cure is to build both from the same code and to release every change to both.</p>
<p>The second region has no room. Accounts in a cloud have limits, for example on the number of servers, and in the second region they still stand at the small default. And when a whole region fails, thousands of other companies want servers in the neighbouring one in the same minute. Raise the limits beforehand, and reserve what you cannot do without.</p>
<p>The way back is forgotten. After the first region has returned, its data is old, and new orders exist only in the second one. Returning is a second move, with copying, checking and switching, and it deserves its own page in the instructions.</p>
{story('A whole private cloud was deleted by a forgotten field', 'May 2024, UniSuper and Google Cloud', '<p>UniSuper is a pension fund in Australia. When a part of its system had been set up a year earlier with an internal tool of Google, one field had been left empty. The tool then took a default value that nobody knew: the environment was given a fixed life of one year. At the end of this year it was deleted without a warning. Google writes that both teams worked day and night for several days to bring it back, and that the backups in the object store, together with backup software from a third party, were instrumental. Copies that hang on the same switch die together. A copy that lives under a different switch does not.</p>', 'https://cloud.google.com/blog/products/infrastructure/details-of-google-cloud-gcve-incident')}
<h3>The cloud does not do it for you</h3>
<p>Many people think that a system in the cloud is safe from the loss of a region, because the cloud is large. The provider promises that its regions are separate. That your system can live in another one is your work, and by default it cannot. Your database, your files and your keys sit in the region in which you made them.</p>
<p>To sum up, a strategy is a decision about what stands ready on a quiet day. Buy as much readiness as an hour of silence is worth to you.</p>
''', kw=['backup and restore', 'pilot light', 'warm standby', 'active active', 'hot standby', 'region', 'availability zone', 'infrastructure as code', 'failback'])

K.lesson('distance', 'What two active regions really cost', f'''
<h3>Two branches of one library</h3>
<p>A library opens a second branch in a city 7,000 km away, and both share one catalogue. If a reader in the first city borrows the only copy of a rare book, the second branch must know it, or it will promise the same book to somebody else. There are two ways. The librarian can phone the other branch for each loan and wait until it has written down the change. Or she can lend the book at once and send a list over in the evening. The first way is slow for every reader. The second one is quick, and now and then two people are promised the same book.</p>
<p>That is the whole problem of two active regions. The branches are regions, the phone call is a synchronous copy and the evening list is an asynchronous one. In a library this happens a few times a year. In a shop with a thousand orders a second even a rare collision happens every day.</p>
<h3>The distance has a price in milliseconds</h3>
<p>Light in a glass fibre travels about 200 km in one millisecond, as the chapter on networking showed. For 7,000 km that makes 35 ms one way and 70 ms there and back. No money can shorten it. Real cables are longer than the straight line, so expect more.</p>
<p>If every order waits for the other region, every order is at least 70 ms slower. Worse, if the line between the regions is cut, no order can be finished at all. We wanted to be safer and made ourselves depend on two regions and a long cable. That is why most systems copy asynchronously between regions. A customer is answered as soon as his own region has stored the order, and the copy follows a moment later. The price is that the last second of work can be lost, so the RPO is small and not zero.</p>
<h3>Who may write</h3>
<p>The simplest arrangement has one writer. Both regions answer reading requests from their own copy, and all writing goes to one region. A customer far away waits 70 ms longer for an order and feels nothing when he browses. When the writing region fails, the other one takes over. It is a good and honest design, and many shops need nothing more.</p>
<p>The second arrangement gives each customer a home. Customers in Asia write in the Asian region and customers in Europe in the European one. Nobody writes the same row in two places, so there are no collisions. It fits everything that belongs to one person, such as carts, profiles and messages. What belongs to all, such as the stock of a product, does not fit so easily. You can divide it, 60 pieces for Asia and 40 for Europe, and move pieces when one side runs low.</p>
<p>The third arrangement lets everybody write everywhere. Then two regions can change the same row at the same time, and somebody has to decide who wins. The chapter on replication showed what this means: a later clock that silently throws away the other change, or data types that can be merged without a loss. Choose this only for data for which you can say in one sentence how two changes become one.</p>
{versus('Who writes where', ['', 'One region writes', 'Each customer has a home', 'Everybody writes everywhere'], [
    ['Time for a write', 'Long for far customers', 'Short', 'Short'],
    ['Collisions', 'None', 'None within a home', 'Yes, you need a rule'],
    ['Region of the writer fails', 'The other must take over', 'Only its customers must move', 'The other simply goes on'],
    ['Fits', 'Most shops', 'Carts, profiles, chats', 'Counters, likes, presence']],
    'Begin with one writing region. Give customers a home when distance or law demands it.')}
<p>In words: go from left to right only when the column on the left really hurts. Each step to the right makes writes quicker and reasoning harder.</p>
<h3>The room that must stay empty</h3>
<p>Active regions carry a hidden cost that is easy to calculate and often forgotten. When one of them fails, the others must carry its customers in the same minute. So each one must have room for more than its normal share. Take 900 units of load. With two regions each carries 450 on a normal day, but must be able to carry all 900. You buy 1,800 and use half. With three regions each carries 300, and if one is gone, the other two carry 450 each. You buy 3 × 450 = 1,350.</p>
{run('spare')}
<p>The last column is the share of your machines that has nothing to do on a normal day. It falls from 50 percent with two regions to 33 with three, 25 with four and 17 with six. The rule behind it is short: with n regions each may be filled to (n − 1) ÷ n at most. With three this is two thirds. A team that sees 80 percent in each of its three regions and is proud of the good use of its money has in truth no spare region. The first failure will take the second one with it. If you change <code>total</code>, the first columns grow, and the last column stays as it is.</p>
{fx('Highest safe load with n regions', '<p>load of each region ≤ (n − 1) ÷ n of its capacity</p>', 'After the loss of one region, the other n − 1 carry everything.', key=True)}
<h3>Sending the customers elsewhere</h3>
<p>Somebody must turn the customers around. There are three usual ways. DNS can answer with the address of the other region. This is simple and slow, because the old answer lives in many places until its time is over, and some programs keep it much longer than allowed. An anycast address is announced from many places at once, and the network finds the next healthy one within seconds. And an app can carry a list of both addresses and try the second one by itself. The chapter on networking explained the first two.</p>
<p>Whatever you choose, someone must also decide that the region is dead. A machine decides quickly, and it can be wrong. If the line between the regions is cut, each sees the other as dead, and both may want to be the writer. That is the split brain from the chapter on replication. For a change of the writing region many teams therefore let the machine prepare everything, and a person presses the button. For reading traffic, where a mistake does little harm, the machine may decide alone.</p>
<h3>Lost seconds have names</h3>
<p>When the second region takes over, the orders of the last second may be missing. Some customers got a confirmation for an order that no longer exists. Plan for them. Keep the identity of each request, so that the first region, when it comes back, can be compared with the second one. Then the missing orders can be found and entered or refunded. The idempotency keys from the chapter on delivery do exactly this job. Without them you cannot tell a lost order from one that was sent again.</p>
{field('two regions', [
    ['A customer changes his address and sees the old one after a reload', 'He read in a region that had not received the change. Keep a customer in one region for some time after a write'],
    ['The lag between the regions grows each afternoon', 'The copy cannot keep up with the writes. It is your real RPO, so put it on the dashboard beside the promised one'],
    ['The bill has a large line called data transfer', 'Every change is paid for on its way to the other region. Send only what is needed there'],
    ['A test without region A fails, although region B is healthy', 'Something in B still calls A. Find it with a drill, and not with the real failure']])}
<h3>Two regions are not twice as safe by themselves</h3>
<p>The common belief is that a second region halves the danger. It does so only if the two are independent. If both get the same faulty release in the same minute, both fail together. If region B asks region A for a password check, B fails with A. A second region adds new parts as well, the copying, the switching and the decision, and each can break. Many outages with two regions were caused by the switching and not by the loss.</p>
<p>So count the costs before you begin: milliseconds for every write that must wait, rules for every row that two may change, and empty room for the day on which one region is gone.</p>
''', kw=['active active', 'latency', 'asynchronous replication', 'home region', 'conflict', 'spare capacity', 'failover', 'DNS failover', 'anycast', 'split brain'])

K.lesson('cells', 'Cells: many small ships in place of a large one', f'''
<h3>The egg boxes</h3>
<p>A farmer carries 5,000 eggs to the market. He could lay them all into one large crate. It is easy to carry, and one stumble breaks everything. Or he packs ten to a box. He stumbles as often as before, but each time only one box is lost. He has more boxes to handle, and he sleeps well.</p>
<p>So far we have protected ourselves from the loss of a place. But many failures have nothing to do with places. A bad release, a poisonous request, a table that has grown beyond a hidden limit, all of these hit the whole system in every region at once, because every region runs the same software for the same customers. Cells are the egg boxes against such failures. Eggs differ from customers in one way that matters. An egg does not care in which box it lies, while a customer must find his own data again, so we need to know the box of each customer.</p>
<h3>What a cell is</h3>
<p>A cell is a complete copy of the system for a part of the customers. It has its own app servers, its own database, its own cache and its own queue. It shares nothing with the other cells. If you have 5,000 customers and ten cells, each cell serves about 500, and it knows nothing about the remaining 4,500.</p>
<p>In front of the cells stands a router. It reads who is asking, looks up his cell and passes the request on. That is all it does. The guide of AWS on this subject calls it the thinnest possible layer. It is the one part that all customers share, so it must be so simple that it hardly ever changes. All clever logic belongs into the cells, where a mistake hurts only a few.</p>
<p>You met bulkheads and shuffle sharding in the chapter on resilience. Bulkheads divide the resources inside one service. Cells take the same thought to its end and divide everything, from the front door to the disk.</p>
<h3>One poisonous customer</h3>
<p>The animation has 24 customers. One of them sends a request that crashes every server it reaches, and like most programs his program tries again after an error. First there is only one large system. Then play the example with four cells, and watch the router at the end. It does something that looks unkind.</p>
{viz('sdrcells')}
<p>With one system the retries of a single customer took down all three servers, and 24 of 24 customers were without service. With four cells the same customer crashed the same three servers, but only the servers of his own cell. Six customers suffered, a quarter. With six cells there were four. The number of crashes was equal each time, and nobody repaired anything faster. There was only a wall around the damage.</p>
<p>The unkind thing is that the router did not send the customer to another cell when his own was down. If it did, he would carry the poison from cell to cell until all of them were dead. So a cell never helps out for another one. A customer belongs to one cell, in good and in bad times.</p>
<h3>How customers are spread</h3>
<p>The program places 5,000 customers with a hash of their name, for one, ten and fifty cells. It shows how even the cells become and how far one poisonous customer reaches.</p>
{real('cells', CELLS, {5: 'Five thousand customers with a name each.', 8: 'A hash turns the name into a large number that is always the same for this name.', 9: 'The rest of the division by the number of cells is the number of the cell.', 15: 'We count how many customers each cell gets.'}, why='It places 5,000 customers three times.', needs=())}
<p>With one cell the damage is 100 percent. With ten cells the hash gives between 463 and 519 customers to each, and shop-777 takes down 517 of them, which is 10.3 percent. With fifty cells it is 113 customers or 2.3 percent, though the cells are now less even, from 88 to 115 customers. A perfect split would give 100 to each, so one cell in fifty is not always exactly two percent. A hash gives fairness only on average, and the smaller the groups are, the more they differ.</p>
<p>In practice many teams do not use a hash but a table which notes for each customer the number of his cell. The table must be stored and copied to the routers, and in return you can place a customer where you like. A very large customer gets a cell of his own. A new customer goes to the emptiest cell. A customer who grows can be moved. With a hash you would have to move many others along with him.</p>
<h3>Releases become smaller too</h3>
<p>Cells give a second gift that is perhaps larger than the first. A new version can be installed in one cell first. If it is bad, one tenth of the customers sees it for ten minutes, and the other nine tenths never hear of it. Then come two cells, then five, then all. For this to be worth anything the cells must really wait for one another. If a tool pushes a new setting to all cells in the same second, there is only one cell in truth.</p>
<h3>How large a cell should be</h3>
<p>A small cell limits the damage and is easy to test at full load, because full load is not much. But fifty small cells are fifty systems to watch, and each has some spare room, so together they waste more. A cell must also be large enough for the largest customer you do not want to split.</p>
<p>The most useful rule is to fix a highest size and to measure it. Say a cell has been tested with 20,000 requests per second. When a cell comes near to this number, you do not enlarge it. You build another one. So growth no longer means that a part becomes larger than anything you have ever tried. It means one more copy of something you know well. Systems that only grow in size meet a new hidden limit every year, in the worst week of the year.</p>
{table(['Question', 'Few large cells', 'Many small cells'], [
    ['Customers hit by a failure', 'Many', 'Few'],
    ['Test at full load', 'Expensive', 'Cheap'],
    ['Work for the operators', 'Little', 'Much, it needs good tools'],
    ['Idle machines', 'Fewer in all', 'More in all'],
    ['Danger of unknown limits', 'Higher', 'Lower']])}
<p>To choose, start with the share of customers you could bear to disappoint at one time. If the answer is ten percent, you need at least ten cells. Then check that the largest customer fits into one, and that your tools can release to ten places without a human in each.</p>
<h3>What becomes difficult</h3>
<p>Questions about all customers have no home any more. A report of all sales must collect from every cell, so you need the data streams from the earlier chapters to bring copies together in one place. Two customers in different cells cannot easily do something together, such as sending money to each other. That becomes a workflow between two systems. If your customers do this all the time, as in a social network, cells by customer may be the wrong cut.</p>
<p>Moving a customer is the hardest operation. His data must be copied while he works, the last changes must follow, and at one moment the table of the router is switched. Build this tool early and use it often, on small customers first.</p>
<h3>Several regions are not yet cells</h3>
<p>It is tempting to say that we already have three regions, so we have three cells. If each region can serve every customer, a poisonous customer can visit all three, and after an error the balancer will even take him there. Cells are defined by who belongs to them and not by where they stand. You can well have ten cells in one region, or a cell that spans three zones.</p>
<p>A cell does not prevent a single failure. It decides beforehand how many people will hear about it.</p>
{see('system-design', 'sd-resilience#shuffle', 'Shuffle sharding', 'The cousin of this idea for servers that are shared, with the maths of the overlap.')}
''', kw=['cell', 'cell-based architecture', 'blast radius', 'cell router', 'poison request', 'thinnest possible layer', 'cell size', 'tenant migration'])

K.lesson('planes', 'Hidden strings: control planes and other surprises', f'''
<h3>The locksmith inside the locked house</h3>
<p>A man has a clever plan for the day on which he loses his key. He knows an excellent locksmith, and the number is written on a card. One night he stands before his door without a key and remembers that the card is on the kitchen table. The plan was good. But a part of it was behind the door that it was supposed to open.</p>
<p>Recovery plans often fail like this. The instructions are in a wiki which runs in the dead region. The script needs a password from a store which needs a login which needs the database that is gone. The chat in which the team meets is hosted by the same cloud. Each of these is a string between two things that everybody believed to be separate. The difference to the man at the door is that he sees the card in his mind at once. In a large system nobody knows all strings. You have to pull at them on purpose.</p>
<h3>Two parts of every service</h3>
<p>One string is so common that it has a name of its own. Almost every service consists of two parts. The data plane does the daily work. It answers requests, passes packets on and reads objects. The control plane changes things. It creates a server, adds a rule or moves an address. In a town the running trams are the data plane, and the office that makes a new timetable is the control plane. If the office burns down, the trams go on running by the last timetable.</p>
<p>The two are built differently. The data plane is simple and spread over many machines. The control plane is complicated, has databases and workflows, and is used far less. So it fails more often. AWS says so openly in its paper on recovery: data planes typically have higher goals for availability than control planes, and therefore a failover should use only operations of the data plane.</p>
<p>You know the consequence from the chapter on resilience, where it was called static stability. A system should be able to go on in its present state when the control plane is silent. Now we apply it to the whole rescue. Look at each step of your plan and ask whether it changes something or only uses something that exists.</p>
<h3>Two plans on the same bad day</h3>
<p>In the animation region A fails, and the control plane fails with it, as it has happened in reality. The first plan starts new servers in region B. The second one only moves the customers. Then try both with a lower load.</p>
{viz('sdrplane')}
<p>The first plan got stuck in its first step, and nothing in region B was broken. It simply asked for help from an office that was closed. The second plan could begin at once, but with a load of 70 in each region 140 units came together where only 100 fit, and 40 had to be turned away. Only the third example worked, with 45 in each region. So both are needed, a plan without the control plane and room that is already there.</p>
<h3>Global services with one home</h3>
<p>Some services of a cloud look as if they were everywhere and still have one home. AWS lists them in a paper on fault isolation. The control planes of IAM, which manages users and rights, of Route 53, the DNS service, and of CloudFront, the CDN, are all in the region us-east-1 in Virginia. Their data planes are spread. So if us-east-1 has trouble, existing rights are still checked and existing DNS names are still answered all over the world. But you may not be able to create a user or change a DNS entry, even if your own company has nothing in Virginia.</p>
<p>Think about what this means for a failover that begins with the step to change the DNS entry. It needs the office in Virginia. The way out is to prepare the change beforehand. Both addresses stand in the DNS already, and a health check decides which one is given out. Checking and answering belong to the data plane and go on. A similar trap is the global address of the login service. AWS advises to use the address of your own region, since a global address leads to a single region.</p>
{story('A race in the DNS of one database service', '19 and 20 October 2025, AWS, us-east-1', '<p>In the region us-east-1 two automatic helpers updated the DNS entry of the database service DynamoDB at the same time. Through a rare race the entry ended up empty, so programs could no longer find the service. AWS dates the event from 11:48 PM on 19 October to 2:20 PM on 20 October, Pacific time. The entry itself was repaired in less than three hours. The rest of the time was needed for everything that hung on it. The system that manages the machines of EC2 had lost its leases during the pause, and afterwards it had so much to catch up on that it made no progress. New servers could not be started for a long time. The effects also crossed the borders of the region. The report mentions that the analysis service Redshift could not check certain users in any region, because it called an interface in us-east-1.</p>', 'https://aws.amazon.com/message/101925/')}
<p>Read the story again with the two planes in mind. Servers that were already running kept running for the most part. What failed for hours was the ability to start new ones. Customers whose rescue plan began with new servers had no plan on that day.</p>
<h3>Finding the strings</h3>
<p>There are three ways to find hidden dependencies, and each finds others. The first is to ask on paper. Take the plan and write behind each step what it needs: which login, which key, which file, which person, which tool. Then ask where each of these lives. The list is often a shock.</p>
<p>The second is to look at the wires. Collect for a week the names to which the servers in region B open connections. Every name that belongs to region A is a string. The program that nobody remembers will be among them.</p>
<p>The third is to cut. Block all traffic between the regions for ten minutes, on a quiet morning, with everybody at their desks. What fails now would have failed in the night. Start in the test system, then with one cell. This is the chaos method from the chapter on testing, and it is the only one that also finds what nobody thought of.</p>
{table(['What the plan needs', 'Where it often lives', 'A better place'], [
    ['The instructions', 'A wiki in the dead region', 'A copy on paper or on the laptops of those on duty'],
    ['The login', 'A login service in the dead region', 'Two sealed emergency accounts, tested each quarter'],
    ['Passwords and keys', 'A store that runs in one region', 'A store that is copied to the second region'],
    ['The program image', 'A registry in the dead region', 'A copy of the registry in each region'],
    ['The chat for the team', 'The same cloud', 'A telephone conference with another provider']])}
<p>The table lists the five that are found most often. Do not try to remove every string. Some are cheap to cut and some are not worth it. What matters is that you know them and that the first ten minutes of the plan do not hang on any of them.</p>
<h3>The page for the bad night</h3>
<p>All of this ends in one page that a tired person can follow. It says who decides, what is checked first, which steps follow and how to see that each one worked. Here is a form to begin with.</p>
{tmpl('Failover of the shop to the second region', """
SERVICE  ____________   PROMISE: may lose ______ , may be away ______
LAST DRILL  date ______   lost ______   took ______   by ______

WHO DECIDES      name, deputy, telephone numbers
BEGIN WHEN       (1) region A answers fewer than ___ % of the test calls for ___ minutes
                 (2) and the test calls from two other places agree

STEPS                                         HOW YOU SEE THAT IT WORKED
 1 Stop all writes in region A                test write is refused, or A cannot be reached at all
 2 Note the lag of the copy                   write the number down here: ______ seconds
 3 Make the database in B the writer          a test row can be written and read
 4 Send 5 % of the customers to B             error rate below ___ %
 5 Send all customers to B                    load of B below ___ %
 6 Tell customers and staff                   notice is visible on the status page

NEEDS FROM REGION A        nothing (checked on ______)
NEEDS THE CONTROL PLANE    nothing in steps 1 to 5 (checked on ______)
WAY BACK                   see page 2, never on the same day
""")}
<p>The two lines about needs are the most important ones, and they are the ones that are usually missing. Step 1 looks strange when region A is dead. It is there for the case in which A is not dead but only cut off. Without it, there would be two writers.</p>
{setup('A small region at home', [
    ('Windows', 'Install Ubuntu in WSL with <code>wsl --install</code>, then follow the Linux line inside it.'),
    ('macOS', '<code>brew install postgresql@16</code>. Set SD_PG_BIN to the folder printed by <code>brew --prefix postgresql@16</code>, followed by /bin.'),
    ('Linux', '<code>sudo apt install postgresql</code> on Debian or Ubuntu. If the version is not 16, set SD_PG_BIN to the folder with initdb.'),
    ('Python client', 'In a virtual environment: <code>pip install \"psycopg[binary]\"</code>.')])}
{lab('Destroy a shop and bring it back', 'Download pitr.py and run it. Then change it so that the DELETE hits only the orders with an even number, and add 100 good orders after the mistake. Restore to the moment before it. Now write a query that finds the 100 late orders in the damaged server, and carry them over to the new one. Measure the time from the DELETE to the first new order with a stopwatch, and write down your achieved RPO and RTO.')}
{ladder(
    '<p>Keep an old copy somewhere else, and try now and then whether you can really use it.</p>',
    '<p>Write down for each part how much may be lost and how long it may be away. Keep base backups and the log, restore them every night by machine, and choose one of the four strategies.</p>',
    '<p>Copy between regions asynchronously, keep one writer or a home for each customer, leave (n − 1) ÷ n as the highest load, and put walls between groups of customers with cells.</p>',
    '<p>Remove control planes and hidden strings from the path of the rescue. Independence is a property that decays with every release, so it must be measured by cutting the regions apart on purpose.</p>')}
{grow('Restore the newest backup of one real database into an empty one and write down how long it took.', 'Write a drill that runs each night, asks three questions of the restored data and rings when it was silent for 26 hours.', 'Cut the line between two regions in a planned test, and make a list of all strings that you find.')}
<h3>A plan is not an ability</h3>
<p>Companies often have a document of forty pages called recovery plan, and it was accepted by an auditor. The document describes what people believed on the day of writing. Since then servers were renamed, people have left and a new login service was introduced. Only what was done in the last months is an ability. A one page plan that was played in October is worth more than forty pages from three years ago.</p>
<p>Leave the chapter with this check. Read each step of your rescue and ask what it needs. If the answer is something that may be broken in the same hour, prepare it today.</p>
''', kw=['control plane', 'data plane', 'static stability', 'us-east-1', 'global service', 'hidden dependency', 'AWS October 2025', 'failover runbook', 'break glass'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Two numbers</b>: RPO looks back to the last good copy, RTO looks forward to the first served customer. Noticing and deciding count.',
    '<b>Replica and backup</b>: a replica obeys a wrong delete. A base backup and the archived log bring back any moment before it.',
    '<b>Drills</b>: a file that exists proves nothing. Restore it, ask it questions, and ring when the drill is silent.',
    '<b>Four strategies</b>: backup and restore, pilot light, warm standby, active in both. What is not ready is work during the disaster.',
    '<b>Two active regions</b>: they cost milliseconds, rules for collisions, and room. Fill each only to (n − 1) ÷ n.',
    '<b>Cells</b>: complete small copies for groups of customers, a very thin router, and no help between cells.',
    '<b>Control planes</b>: rescue with what already runs, and cut the hidden strings before the bad night does it.'],
    'Next: containers and Kubernetes, the way in which most of these copies are started today.')}
{files('Two tasks: find the best restore point, and test a recovery plan for hidden strings.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does an RPO of one hour promise?', ['The service is back within one hour', 'At most the changes of the last hour before the disaster are lost', 'A backup takes at most one hour', 'Failures happen at most one hour per year'], 1, 'It looks back.', 'RPO is about lost work, counted back from the disaster. The time until the service is back is the RTO, and the two are easily swapped. How long a backup runs is a different matter.')
K.quiz('e', 'Somebody runs DELETE FROM orders without WHERE. What does the replica that follows at once hold a second later?', ['All orders', 'No orders', 'The orders of last night', 'Half of the orders'], 1, 'The obedient twin.', 'The delete is a change like any other, and the replica carries it out. It would hold the orders of last night only if it were a backup.')
K.quiz('e', 'Which strategy has app servers that are ready but switched off in the second region?', ['Backup and restore', 'Pilot light', 'Warm standby', 'Active in both'], 1, 'A small flame that can light the large one.', 'In a pilot light the data and a small database are live, and the rest must be switched on. A warm standby already runs in small and could answer a request now. With backup and restore there are not even prepared servers.')
K.quiz('e', 'What is the task of a cell router?', ['To run the business rules', 'To find the cell of a customer and pass the request on, and nothing else', 'To copy data between cells', 'To send customers to another cell when theirs is down'], 1, 'The thinnest possible layer.', 'All customers share the router, so it must stay simple. Sending customers of a dead cell elsewhere sounds helpful, and it would carry the poison into the next cell.')
K.quiz('m', 'The backup job is green each night. What do you still not know?', ['Whether the file exists', 'Whether the data can be restored and is complete', 'At what time the job ran', 'Whether the program ended without an error'], 1, 'The third file of the drill.', 'A dump of the wrong tables is a healthy file, and the job is green. Only a restore with questions shows it. The other three are what a green job does tell you.')
K.quiz('m', 'Three active regions each run at 80 percent of their capacity. One fails. What happens?', ['The other two carry it easily', 'Each of the two would need 120 percent, so both are overloaded', 'Each of the two runs at 90 percent', 'Nothing, that is what active regions are for'], 1, '3 × 80 = 240, shared by two.', '240 divided by two is 120. The safe limit for three regions is two thirds, about 67 percent. 90 is the result if you wrongly add half of 20 percent.')
K.quiz('m', 'Which backup is best protected against an attacker who has the password of an administrator?', ['A replica in another region', 'A copy in the same account with a clear name', 'A copy that nobody can delete for 30 days, in another account', 'A snapshot on the same disk'], 2, 'What would a wrong command reach?', 'An attacker with the password gives valid commands. The replica obeys them, and copies in the same account can be deleted. Only a copy that refuses deletion for a time survives.')
K.quiz('m', 'You restore a base backup and one file of the archived log between the backup and the target is missing. How far does the recovery get?', ['To the target, the gap is skipped', 'To the last change before the gap', 'It is back at the start of the backup', 'It repairs the gap from the replica'], 1, 'The log is read in order, without holes.', 'Later changes may build on those in the gap, so the server cannot skip them. That is why the archive command must report success only when the file is stored.')
K.quiz('h', 'Region A cannot be reached from region B. Why does a careful plan first stop the writes in A, although A seems dead?', ['To save money', 'A may be alive and only cut off, and then there would be two writers', 'Because the DNS demands it', 'To make the copy quicker'], 1, 'Dead and cut off look the same from outside.', 'If A still serves its customers while B becomes the writer, both take orders which nobody can merge. This is split brain. Money and speed have nothing to do with it.')
K.quiz('h', 'Your failover changes an entry in the DNS through the interface of the provider. What is the weak point?', ['DNS answers are not encrypted', 'The change needs the control plane, which can be ill in the same hour', 'DNS cannot point to two regions', 'Changes in the DNS cost money'], 1, 'Who works in the office at night?', 'Answering DNS questions belongs to the data plane and goes on, but a change goes through the control plane. Prepare both entries and let a health check choose. DNS can very well hold two regions.')
K.quiz('h', 'A shop has three regions, and each serves every customer. A poisonous request crashes the servers. How much is at risk?', ['One third', 'Everything, because after an error the request is sent to the next region', 'Nothing', 'Only the region of the customer'], 1, 'Cells are defined by who belongs to them.', 'Regions without fixed customers are no walls. Retries carry the request into each of them. It would be one third if every customer were bound to one region.')
K.quiz('x', 'Two regions are 7,000 km apart. Each write waits for both. What is true?', ['Lost work is zero, and each write is at least about 70 ms slower and fails when the line is cut', 'Lost work is zero without any price', 'Writes are 35 ms slower, and a cut line does no harm', 'It is quicker, since two databases share the work'], 0, '200 km per millisecond, there and back.', '7,000 ÷ 200 = 35 ms one way and 70 ms for the round trip. The write needs the answer of the other side, so without a line nothing can be finished. Half of the time is the mistake of counting only one way.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'The last backup ended at 01:30. The disaster is at 16:00. How many hours of work are lost?', '14.5', 'Look back from the disaster.', ['From 01:30 to 16:00.', '16.0 − 1.5.', eq('14.5 hours')], check=14.5)
K.calc('e', 'A database of 1,800 GB is copied at 250 MB per second. How many hours does the copy take? (1 GB = 1,000 MB)', '2', 'First the seconds.', ['1,800 GB = 1,800,000 MB.', '1,800,000 ÷ 250 = 7,200 seconds.', eq('7,200 ÷ 3,600 = 2 hours')], check=2)
K.calc('m', 'It takes 10 min to notice, 25 min to decide, 90 min to copy and 40 min to check. The promise is 2 hours. By how many minutes is it broken?', '45', 'Add all four parts.', ['10 + 25 + 90 + 40 = 165 minutes.', 'The promise is 120 minutes.', eq('165 − 120 = 45 minutes')], check=45)
K.calc('m', 'Five regions share the load, and the loss of one must be survived. To how many percent may each be filled at most?', '80', '(n − 1) ÷ n.', ['After the loss, 4 regions carry the work of 5.', 'Highest load: 4 ÷ 5.', eq('80 percent')], check=80)
K.calc('m', 'A shop has 12,000 customers in 40 cells of equal size. Two cells fail at the same time. How many customers are hit?', '600', 'Customers for each cell first.', ['12,000 ÷ 40 = 300 customers in each cell.', '2 cells.', eq('2 × 300 = 600')], check=600)
K.calc('h', 'An outage costs 8,000 euros per hour, and one is expected every 4 years. Strategy A is away for 6 hours, strategy B for half an hour and costs 9,000 euros more per year. How many euros does B cost more per year when you include the outages?', '-2,000', 'Compare the outage cost of a year.', ['A: 6 × 8,000 ÷ 4 = 12,000 per year.', 'B: 0.5 × 8,000 ÷ 4 = 1,000 per year.', 'B saves 11,000 and costs 9,000 more.', eq('9,000 − 11,000 = −2,000, so B is cheaper')], check=-2000)
K.calc('h', 'The copy to the second region lags by 4 seconds. The shop takes 350 orders per second. How many confirmed orders may be missing after a sudden failover?', '1400', 'Orders on their way.', ['The last 4 seconds are not in the second region.', '350 orders per second.', eq('4 × 350 = 1,400 orders')], check=1400)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('plan', 'm', 'Choose the way back',
         '<p>Write <code>way_back(backups, gap, mistake)</code>. All times are minutes. backups is a list of the times at which base backups ended. The log is archived without a hole up to the time <code>gap</code>, or completely if gap is None. The mistake happened at the time <code>mistake</code>. We want the state one minute before it. Choose the latest backup that is not later than mistake − 1. Replay from there, but not over the gap if it lies at or after the chosen backup and before the target. Return a pair: the time of the backup and the time that is reached. Return None if no backup is early enough. A gap before the chosen backup does no harm.</p>',
         '''
def way_back(backups, gap, mistake):
    # your code here
    return None
''', [('way_back([0, 1440], None, 2000)', (1440, 1999)), ('way_back([0, 1440], 1700, 2000)', (1440, 1700)), ('way_back([0, 1440], 900, 2000)', (1440, 1999)), ('way_back([0, 1440], None, 1440)', (0, 1439)), ('way_back([500], None, 300)', None)],
         '''
def way_back(backups, gap, mistake):
    target = mistake - 1
    usable = [b for b in backups if b <= target]
    if not usable:
        return None
    base = max(usable)
    if gap is not None and base <= gap < target:
        return (base, gap)
    return (base, target)
''', 'First find the backup, then look whether the gap lies on the way.', '<p>The third test is the interesting one. The hole lies before the newest backup, and the newest backup already contains all of that time. So a fresh base backup also heals old holes in the archive, which is a good reason to make one each night. The fourth test shows that a backup taken in the minute of the mistake is of no use, since it already contains the damage.</p>')
K.assign('strings', 'm', 'Pull at the hidden strings',
         '<p>Write <code>broken_steps(steps, needs, dead)</code>. steps is the plan, a list of names in order. needs is a dictionary from a name to the list of things it needs. These things may need other things again, which stand in the same dictionary. dead is a set of names that are gone. Return the list of steps, in the order of the plan, that cannot be done because they are dead or need something dead, directly or through others. The needs may form a circle, so do not run in it for ever.</p>',
         '''
def broken_steps(steps, needs, dead):
    # your code here
    return []
''', [("broken_steps(['login', 'promote', 'dns'], {'login': ['idp'], 'idp': ['db-a'], 'dns': ['control']}, {'db-a'})", ['login']),
      ("broken_steps(['login', 'promote', 'dns'], {'login': ['idp'], 'idp': ['db-a'], 'dns': ['control']}, {'db-a', 'control'})", ['login', 'dns']),
      ("broken_steps(['a'], {'a': ['b'], 'b': ['a']}, {'c'})", []),
      ("broken_steps(['a', 'b'], {}, {'b'})", ['b'])],
         '''
def broken_steps(steps, needs, dead):
    def hit(name):
        seen, todo = set(), [name]
        while todo:
            x = todo.pop()
            if x in dead:
                return True
            if x in seen:
                continue
            seen.add(x)
            todo.extend(needs.get(x, []))
        return False
    return [s for s in steps if hit(s)]
''', 'Walk along the needs and remember where you have been.', '<p>In the first test the step called login does not mention the database at all. It needs the login service, and that one needs the database. Such strings of length two are the ones that people miss when they read a plan. The set called seen is what stops the walk in the third test, where two things need each other.</p>')

K.must('RPO and RTO', 'RPO: how much work may be lost, looking back to the last good copy. RTO: how long until customers are served, with noticing and deciding.')
K.must('Replica and backup', 'A replica helps against dead machines and obeys wrong commands. Base backup + archived log = any moment before the mistake.')
K.must('Four strategies', 'Backup and restore (hours), pilot light (tens of minutes), warm standby (minutes), active in both (about zero). Cost rises in the same order.')
K.must('Spare room', 'With n regions, fill each to at most (n − 1) ÷ n. Two: 50 percent, three: 67 percent.')
K.must('Rescue path', 'Use only data plane operations and things that already run. Test by cutting the regions apart.')

T = K.topic(
    slug='sd-multi-region', topic='sd-multi-region', step=(2, 'Where it runs and how it is protected', 'sd-p2', 'Second regions and tested restores, containers and Kubernetes from zero, what computing really costs, and how data and people are protected.', 'Advanced'),
    title='Several regions and disaster recovery', short='Regions and recovery', badge='7.5', minutes=140,
    lead='What you do when a whole region, or a whole table, is gone. The two numbers of every recovery, why a replica is not a backup, a journey back in time on real Postgres servers, the night at GitLab, the four strategies, two active regions and their price, cells, and the hidden strings that break rescue plans.',
    desc='disaster recovery, RPO, RTO, backup, restore drill, point in time recovery, WAL archiving, GitLab 2017, pilot light, warm standby, active active, multi region, cell-based architecture, blast radius, control plane, data plane, static stability, us-east-1, failover, failback',
    summary='RPO and RTO, real point in time recovery, restore drills, the four recovery strategies, active regions, cells, control planes and hidden dependencies.',
    keywords=['disaster recovery', 'RPO', 'RTO', 'multi-region', 'backup', 'cells', 'control plane', 'failover'],
    recap='<p>Know the age of your last good copy, try to restore it, keep room and walls ready, and rescue with what already runs.</p>',
    added='2026-12-25')
