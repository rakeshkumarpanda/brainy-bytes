# 7.4 Changing data while the system runs
# Program "backfill.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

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
