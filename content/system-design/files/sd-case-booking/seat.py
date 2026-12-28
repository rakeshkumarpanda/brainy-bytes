# 8.6 Design ticket booking and flash sales
# Program "seat.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Fifty people press Buy for the last seat in the same moment. Four ways to sell it, on a real Postgres.
import os
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE seat (id int PRIMARY KEY, state text NOT NULL, version int NOT NULL)")
db.execute("CREATE TABLE ticket (seat int NOT NULL, buyer int NOT NULL)")


def hope(con, buyer):                                          # look, think, write
    state = con.execute("SELECT state FROM seat WHERE id = 1").fetchone()[0]
    time.sleep(0.02)                                           # checking the name, the price, the age
    if state != "free":
        return False
    con.execute("UPDATE seat SET state = 'sold' WHERE id = 1")
    return True


def lock(con, buyer):                                          # pessimistic: hold the row while thinking
    state = con.execute("SELECT state FROM seat WHERE id = 1 FOR UPDATE").fetchone()[0]
    time.sleep(0.02)
    if state != "free":
        return False
    con.execute("UPDATE seat SET state = 'sold' WHERE id = 1")
    return True


def version(con, buyer):                                       # optimistic: think freely, check when writing
    state, seen = con.execute("SELECT state, version FROM seat WHERE id = 1").fetchone()
    time.sleep(0.02)
    if state != "free":
        return False
    return con.execute("UPDATE seat SET state = 'sold', version = version + 1 WHERE id = 1 AND version = %s", (seen,)).rowcount == 1


def one_statement(con, buyer):                                 # think first, then one change with a condition
    time.sleep(0.02)
    return con.execute("UPDATE seat SET state = 'sold' WHERE id = 1 AND state = 'free'").rowcount == 1


def rush(way):
    db.execute("TRUNCATE seat, ticket")
    db.execute("INSERT INTO seat VALUES (1, 'free', 1)")
    ready = threading.Barrier(51)

    def person(n):
        with psycopg.connect(DSN) as con:                      # commits at the end
            con.execute("SELECT 1")
            con.commit()
            ready.wait()
            if way(con, n):
                con.execute("INSERT INTO ticket VALUES (1, %s)", (n,))

    people = [threading.Thread(target=person, args=(n,)) for n in range(50)]
    for p in people:
        p.start()
    ready.wait()
    start = time.perf_counter()
    for p in people:
        p.join()
    took = time.perf_counter() - start
    sold = db.execute("SELECT count(*) FROM ticket").fetchone()[0]
    print(f"{way.__name__:14s} tickets sold for one seat: {sold:2d}   all 50 have an answer after {'more' if took > 0.5 else 'less'} than half a second")


for way in (hope, lock, version, one_statement):
    rush(way)

db.execute("TRUNCATE ticket")
db.execute("ALTER TABLE ticket ADD UNIQUE (seat)")             # the last net below all of them
db.execute("INSERT INTO ticket VALUES (1, 7)")
try:
    db.execute("INSERT INTO ticket VALUES (1, 8)")
except psycopg.errors.UniqueViolation as e:
    print("second ticket for seat 1:", str(e).split("\n")[0])
