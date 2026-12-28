# 3.3 Logs, LSM trees and B-trees
# Program "crash.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A real crash. We kill one server process of Postgres in the middle of the work and look at what is left.
# Run this only on a database that you can throw away. It needs the superuser and Linux or macOS.
import os
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE orders (id integer)")
db.execute("CREATE UNLOGGED TABLE clicks (id integer)")          # unlogged: changes are not written to the WAL
db.execute("CHECKPOINT")                                          # all pages are on disk now, both tables are empty

db.execute("INSERT INTO orders SELECT generate_series(1, 5000)")  # committed, but only the WAL knows it for certain
db.execute("INSERT INTO clicks SELECT generate_series(1, 5000)")
unfinished = psycopg.connect(DSN)
unfinished.execute("INSERT INTO orders SELECT generate_series(5001, 9000)")      # no COMMIT
print("before the crash: 5,000 orders and 5,000 clicks committed, 4,000 orders not committed")

victim = unfinished.info.backend_pid
try:
    db.execute(f"COPY (SELECT 1) TO PROGRAM 'kill -9 {victim}'")  # the hardest way to stop a process
    time.sleep(1)
    db.execute("SELECT 1")
except psycopg.Error as e:
    print("our connection broke:", type(e).__name__)

for attempt in range(100):                                        # the server restarts and reads its log
    try:
        db = psycopg.connect(DSN, autocommit=True)
        break
    except psycopg.OperationalError:
        time.sleep(0.1)
print("after recovery:  ", f"{db.execute('SELECT count(*) FROM orders').fetchone()[0]:,} orders,",
      f"{db.execute('SELECT count(*) FROM clicks').fetchone()[0]:,} clicks")
