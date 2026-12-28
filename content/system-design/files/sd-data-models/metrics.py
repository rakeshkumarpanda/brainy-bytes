# 3.2 Choosing a data model
# Program "metrics.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# One day of measurements of 100 sensors, one point every 10 seconds, in Postgres.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("SET max_parallel_workers_per_gather = 0")
db.execute("""CREATE TABLE point (at timestamptz NOT NULL, sensor integer NOT NULL, celsius real NOT NULL)
              PARTITION BY RANGE (at)""")
for h in range(24):                                          # one partition for each hour
    db.execute(f"""CREATE TABLE point_{h:02d} PARTITION OF point
                   FOR VALUES FROM ('2026-12-01 00:00+00'::timestamptz + interval '{h} hours')
                   TO ('2026-12-01 00:00+00'::timestamptz + interval '{h + 1} hours')""")
db.execute("""INSERT INTO point SELECT t, s, 20 + s % 10 + extract(hour FROM t AT TIME ZONE 'UTC') / 4
              FROM generate_series('2026-12-01 00:00+00'::timestamptz, '2026-12-01 23:59:50+00', interval '10 seconds') t,
                   generate_series(1, 100) s""")
db.execute("VACUUM ANALYZE point")
rows = db.execute("SELECT count(*) FROM point").fetchone()[0]
size = int(db.execute("SELECT sum(pg_relation_size(inhrelid)) FROM pg_inherits WHERE inhparent = 'point'::regclass").fetchone()[0])
print(f"raw points: {rows:,} rows, {size / 1e6:.0f} MB, {size / rows:.0f} bytes for each point")

plan = db.execute("""EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT avg(celsius) FROM point
                     WHERE at >= '2026-12-01 22:00+00' AND at < '2026-12-01 23:00+00' AND sensor = 7""").fetchone()[0][0]["Plan"]
print(f"one hour of one sensor: {plan['Shared Hit Blocks'] + plan['Shared Read Blocks']:,} of {size // 8192:,} pages, the other hours are skipped")

db.execute("""CREATE TABLE per_minute AS SELECT date_trunc('minute', at) AS minute, sensor, count(*) AS n,
              min(celsius) AS low, max(celsius) AS high, sum(celsius) AS total FROM point GROUP BY 1, 2""")
rows2, size2 = db.execute("SELECT count(*), pg_relation_size('per_minute') FROM per_minute").fetchone()
print(f"one row per minute: {rows2:,} rows, {size2 / 1e6:.0f} MB")

a = db.execute("SELECT avg(celsius)::numeric(8,4) FROM point WHERE sensor = 7").fetchone()[0]
b = db.execute("SELECT (sum(total) / sum(n))::numeric(8,4) FROM per_minute WHERE sensor = 7").fetchone()[0]
print(f"average of the day for sensor 7: {a} from the raw points, {b} from the minutes")

db.execute("DROP TABLE point_00")                            # retention: the oldest hour goes at once
print(f"after dropping the first hour: {db.execute('SELECT count(*) FROM point').fetchone()[0]:,} rows")
