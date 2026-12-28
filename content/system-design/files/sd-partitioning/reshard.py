# 3.6 Partitioning and sharding
# Program "reshard.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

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
