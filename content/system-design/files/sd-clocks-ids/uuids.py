# 4.2 Time, order and unique ids
# Program "uuids.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The same 200,000 rows with a random key and with a key that begins with the time.
import os
import random
import uuid

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres user=postgres host=127.0.0.1"), autocommit=True)
random.seed(1)
ROWS = 200_000


def v4():
    return uuid.UUID(int=random.getrandbits(128), version=4)


def v7(ms):
    """RFC 9562: 48 bits of time, 4 bits version, 12 random bits, 2 bits variant, 62 random bits."""
    value = ms << 80 | 7 << 76 | random.getrandbits(12) << 64 | 2 << 62 | random.getrandbits(62)
    return uuid.UUID(int=value)


def one(sql):
    return db.execute(sql).fetchone()[0]


print("example v4:", v4())
print("example v7:", v7(1_765_000_000_000), "and one second later", str(v7(1_765_000_001_000))[:13] + "...")
print()
print("key    index   rows per page   pages touched by the last 1,000 rows   log written")
for name in ("v4", "v7"):
    db.execute(f"CREATE TABLE {name} (id uuid PRIMARY KEY, n int)")
    start = one("SELECT pg_current_wal_lsn()")
    for part in range(0, ROWS, 1000):
        with db.cursor() as cur, cur.copy(f"COPY {name} FROM STDIN") as copy:
            for n in range(part, part + 1000):
                copy.write_row((v4() if name == "v4" else v7(1_765_000_000_000 + n), n))
    log = float(one(f"SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), '{start}')"))
    size = one(f"SELECT pg_relation_size('{name}_pkey')")
    db.execute("CREATE EXTENSION IF NOT EXISTS pageinspect")
    pages = size // 8192
    touched = one(f"""
        WITH leaf AS (SELECT p, (bt_page_stats('{name}_pkey', p)).type AS t FROM generate_series(1, {pages - 1}) p)
        SELECT count(DISTINCT p) FROM leaf, LATERAL bt_page_items('{name}_pkey', p) i
        WHERE t = 'l' AND i.htid IN (SELECT ctid FROM {name} WHERE n >= {ROWS - 1000})""")
    print(f"{name}   {size / 1e6:5.1f} MB  {ROWS / pages:10.0f}   {touched:17d} of {pages:4d}   {log / 1e6:18.0f} MB")
