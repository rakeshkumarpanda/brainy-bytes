# 4.5 Isolation anomalies and distributed transactions
# Program "price.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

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
