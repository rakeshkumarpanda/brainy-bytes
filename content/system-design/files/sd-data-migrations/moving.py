# 7.4 Changing data while the system runs
# Program "moving.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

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
