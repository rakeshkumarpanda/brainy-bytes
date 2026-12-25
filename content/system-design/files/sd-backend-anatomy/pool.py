# 6.6 Anatomy of a production service
# Program "pool.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# What a connection costs, and what the size of a pool really decides. On a real Postgres.
import os
import queue
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")


class Pool:
    def __init__(self, size):
        self.free = queue.LifoQueue()
        for _ in range(size):
            self.free.put(psycopg.connect(DSN, autocommit=True))

    def run(self, work, wait=5.0):
        conn = self.free.get(timeout=wait)            # stand in line, but not for ever
        try:
            return work(conn)
        finally:
            self.free.put(conn)                       # give it back, also after an error

    def close(self):
        while not self.free.empty():
            self.free.get().close()


start = time.perf_counter()
for _ in range(100):
    with psycopg.connect(DSN) as c:
        c.execute("SELECT 1")
fresh = time.perf_counter() - start
pool = Pool(1)
start = time.perf_counter()
for _ in range(100):
    pool.run(lambda c: c.execute("SELECT 1"))
kept = time.perf_counter() - start
pool.close()
print("100 queries, each with a new connection, are more than 10 times slower:", fresh > 10 * kept)


def crowd(size, job):
    """60 requests arrive together. How long until the last one is done, and how many connections were open?"""
    pool = Pool(size)
    start = time.perf_counter()
    people = [threading.Thread(target=job, args=(pool,)) for _ in range(60)]
    for p in people:
        p.start()
    for p in people:
        p.join()
    took = time.perf_counter() - start
    pool.close()
    return round(took, 1)


def query(conn):
    conn.execute("SELECT pg_sleep(0.02)")             # a query of 20 ms


def tidy(pool):
    pool.run(query)
    time.sleep(0.08)                                  # talk to another service, without a connection


def greedy(pool):
    def both(conn):
        query(conn)
        time.sleep(0.08)                              # the same talk, with the connection in the hand
    pool.run(both)


for size in (2, 6, 20):
    print(f"pool of {size:2d}: tidy {crowd(size, tidy):.1f} s, greedy {crowd(size, greedy):.1f} s")
