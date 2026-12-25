# 7.4 Changing data while the system runs
# Program "ddl.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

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
