# 3.3 Logs, LSM trees and B-trees
# Program "random_keys.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The same 280,000 rows with keys that grow, and with random keys. We compare the size of the index and the log.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("CREATE EXTENSION pgstattuple")                       # reports how full the pages of an index are
db.execute("CREATE TABLE growing (id bigint PRIMARY KEY, note text)")
db.execute("CREATE TABLE random  (id bigint PRIMARY KEY, note text)")
FILL = {
    "growing": "INSERT INTO growing SELECT n, 'x' FROM generate_series({a}, {b}) n",
    # multiplying by a large odd number scatters the keys over the whole range and repeats none of them
    "random": "INSERT INTO random SELECT (n * 2654435761) % 4294967296, 'x' FROM generate_series({a}, {b}) n",
}
for table, sql in FILL.items():
    log = 0
    db.execute("CHECKPOINT")
    for part in range(14):                                       # fourteen portions of 20,000 rows
        before = db.execute("SELECT pg_current_wal_insert_lsn()").fetchone()[0]
        db.execute(sql.format(a=part * 20000 + 1, b=part * 20000 + 20000))
        log += db.execute("SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), %s)", (before,)).fetchone()[0]
        db.execute("CHECKPOINT")
    pages, density = db.execute("SELECT leaf_pages, avg_leaf_density FROM pgstatindex(%s)", (table + "_pkey",)).fetchone()
    print(f"{table:8s} keys: index has {pages:5,} leaf pages, {density:.0f}% full, log written {float(log) / 1e6:5.0f} MB")
