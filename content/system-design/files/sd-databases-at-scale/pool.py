# 3.7 Databases at scale
# Program "pool.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

import os
import queue
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")

# 1. How many can come in at all?
guests, refused = [], None
while refused is None:
    try:
        guests.append(psycopg.connect(DSN))
    except psycopg.OperationalError as e:
        refused = str(e).split("FATAL:")[-1].strip()
print(f"{len(guests)} connections were opened, the next one: {refused}")
for g in guests:
    g.close()
time.sleep(0.5)


# 2. A pool. Ten connections that are lent out and given back.
class Pool:
    def __init__(self, size):
        self.free = queue.Queue()
        for _ in range(size):
            self.free.put(psycopg.connect(DSN, autocommit=True))

    def run(self, sql):
        c = self.free.get()                     # waits here if all of them are lent out
        try:
            return c.execute(sql).fetchone()
        finally:
            self.free.put(c)


def fresh(sql):
    with psycopg.connect(DSN, autocommit=True) as c:
        return c.execute(sql).fetchone()


def measure(work, n):
    began = time.perf_counter()
    for _ in range(n):
        work("SELECT 1")
    return (time.perf_counter() - began) / n * 1000


pool = Pool(10)
slow, fast = measure(fresh, 100), measure(pool.run, 100)
print("SELECT 1 with a new connection takes at least 5 times as long as with one from the pool:", slow > 5 * fast)

# 3. 400 clients at the same moment, ten connections
answers = []
clients = [threading.Thread(target=lambda: answers.append(pool.run("SELECT pg_backend_pid()")[0])) for _ in range(400)]
for t in clients:
    t.start()
for t in clients:
    t.join()
print(f"{len(answers)} clients were served by at most ten processes of Postgres: {len(set(answers)) <= 10}")

# 4. What the next client finds in a shared connection
one = Pool(1)
print("client B before:            ", one.run("SHOW statement_timeout")[0])
one.run("SELECT set_config('statement_timeout', '50ms', false)")            # client A changes the session
print("client B after client A:    ", one.run("SHOW statement_timeout")[0])
one.run("SELECT set_config('statement_timeout', '0', false)")
one.run("SELECT set_config('statement_timeout', '50ms', true)")             # true: only for this transaction
print("with a setting that is local:", one.run("SHOW statement_timeout")[0])
