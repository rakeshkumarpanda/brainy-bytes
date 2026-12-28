# 2.5 Queues and async work
# Program "pgqueue.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A job queue in one Postgres table. Four workers take jobs at the same time, first with plain row locks,
# then with SKIP LOCKED. At the end a worker dies in the middle of a job.
import os
import threading
import time
from collections import Counter

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE job (id int PRIMARY KEY, task text, state text DEFAULT 'ready')")

TAKE = """SELECT id FROM job WHERE state = 'ready'
          ORDER BY id LIMIT 1 FOR UPDATE {skip}"""


def worker(name, skip, log):
    with psycopg.connect(DSN) as conn:                        # each worker has its own connection
        while True:
            with conn.transaction():                          # one job, one transaction
                row = conn.execute(TAKE.format(skip=skip)).fetchone()
                if row is None:
                    return
                time.sleep(0.05)                              # the work itself
                conn.execute("UPDATE job SET state = 'done' WHERE id = %s", row)
                log.append((row[0], name))


def shift(skip):
    db.execute("TRUNCATE job")
    db.execute("INSERT INTO job SELECT n, 'send receipt ' || n FROM generate_series(1, 40) n")
    log = []
    team = [threading.Thread(target=worker, args=(f"w{i}", skip, log)) for i in range(4)]
    start = time.perf_counter()
    for t in team:
        t.start()
    for t in team:
        t.join()
    took = time.perf_counter() - start
    most = max(Counter(job for job, _ in log).values())
    print(f"{skip or 'plain lock':12s} 40 jobs in {took:.1f} s, most often done: {most} time")


shift("")
shift("SKIP LOCKED")

print("jobs left:", db.execute("SELECT count(*) FROM job WHERE state = 'ready'").fetchone()[0])
db.execute("INSERT INTO job VALUES (41, 'send receipt 41')")
dying = psycopg.connect(DSN)                                  # this worker takes job 41 and will crash
print("dying worker holds job", dying.execute(TAKE.format(skip="SKIP LOCKED")).fetchone()[0])
other = db.execute(TAKE.format(skip="SKIP LOCKED")).fetchone()
print("another worker sees", other)
dying.close()                                                 # the connection breaks, no commit
time.sleep(0.2)
print("after the crash another worker sees job", db.execute(TAKE.format(skip="SKIP LOCKED")).fetchone()[0])
