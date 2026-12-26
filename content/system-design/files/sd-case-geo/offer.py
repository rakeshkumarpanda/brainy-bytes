# 8.5 Design nearby search and ride hailing
# Program "offer.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Twenty riders want a car in the same second. Two ways to give out drivers, on a real Postgres.
import os
import threading
import time
from collections import Counter

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE driver (id int PRIMARY KEY, km float8, state text NOT NULL, rider int)")


def look_then_write(con, rider):
    d = con.execute("SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1").fetchone()[0]
    time.sleep(0.05)                                          # the app thinks for a moment
    con.execute("UPDATE driver SET state = 'offered', rider = %s WHERE id = %s", (rider, d))
    return d


def claim(con, rider):
    return con.execute("""
        UPDATE driver SET state = 'offered', rider = %s
        WHERE id = (SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1 FOR UPDATE SKIP LOCKED)
        RETURNING id""", (rider,)).fetchone()[0]


def rush(way):
    db.execute("TRUNCATE driver")
    db.execute("INSERT INTO driver SELECT n, n * 0.1, 'free' FROM generate_series(1, 30) n")
    got, together = [], threading.Barrier(20)

    def one(rider):
        with psycopg.connect(DSN) as con:
            together.wait()
            got.append(way(con, rider))

    people = [threading.Thread(target=one, args=(n,)) for n in range(1, 21)]
    for p in people:
        p.start()
    for p in people:
        p.join()
    crowd = Counter(got).most_common(1)[0]
    print(f"{way.__name__:16s} 20 riders were promised {len(set(got))} different drivers, the busiest got {crowd[1]} promises")


rush(look_then_write)
rush(claim)
row = db.execute("UPDATE driver SET state = 'on trip' WHERE id = 1 AND state = 'offered'").rowcount
again = db.execute("UPDATE driver SET state = 'on trip' WHERE id = 1 AND state = 'offered'").rowcount
print("driver 1 accepts:", row, "row changed. The phone sends it again:", again, "rows changed")
