# 1.5 The design interview method
# Program "schema.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The scan table of the parcel service in a real Postgres: a good key, a poor key, and the same scan sent twice.
import json
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres"), autocommit=True)
db.execute("DROP TABLE IF EXISTS scan")
db.execute("""
    CREATE TABLE scan (
        parcel_id  bigint      NOT NULL,
        scanned_at timestamptz NOT NULL,
        event_id   bigint      NOT NULL,
        place      text        NOT NULL,
        status     text        NOT NULL
    )""")
db.execute("""
    INSERT INTO scan
    SELECT p, timestamptz '2026-12-01 08:00+00' + n * interval '3 hours', p * 100 + n, 'depot ' || n, 'moved'
    FROM generate_series(1, 12) n, generate_series(1, 20000) p""")
db.execute("ANALYZE scan")

QUESTION = "SELECT scanned_at, place, status FROM scan WHERE parcel_id = 777 ORDER BY scanned_at DESC"


def look(label):
    plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + QUESTION).fetchone()[0]
    plan = plan if isinstance(plan, list) else json.loads(plan)
    top = plan[0]["Plan"]
    pages = top["Shared Hit Blocks"] + top["Shared Read Blocks"]
    print(f"{label:28s} {top['Actual Rows']:.0f} rows found, {pages:>5,} pages of 8 kB read")


print("rows in the table:", f"{db.execute('SELECT count(*) FROM scan').fetchone()[0]:,}")
look("no key")
db.execute("ALTER TABLE scan ADD PRIMARY KEY (event_id)")
look("key on event_id")
db.execute("ALTER TABLE scan DROP CONSTRAINT scan_pkey")
db.execute("ALTER TABLE scan ADD PRIMARY KEY (parcel_id, scanned_at, event_id)")
look("key starts with parcel_id")

for attempt in (1, 2):
    done = db.execute("""
        INSERT INTO scan VALUES (777, '2026-12-03 09:00+00', 77799, 'depot 13', 'delivered')
        ON CONFLICT DO NOTHING""")
    print(f"attempt {attempt} to store event 77799: {done.rowcount} row added")
