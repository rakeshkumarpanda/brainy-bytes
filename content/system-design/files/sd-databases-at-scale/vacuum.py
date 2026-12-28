# 3.7 Databases at scale
# Program "vacuum.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE stock (id int PRIMARY KEY, amount int, note text) WITH (autovacuum_enabled = off)")
db.execute("INSERT INTO stock SELECT i, 0, repeat('x', 80) FROM generate_series(1, 100000) i")


def look(what):
    table = db.execute("SELECT pg_relation_size('stock') / 1024 / 1024.0").fetchone()[0]
    print(f"{what:52s} {table:6.1f} MB")


def change_all():
    db.execute("UPDATE stock SET amount = amount + 1")


look("100,000 rows")
for _ in range(3):
    change_all()
look("every row changed three times, no vacuum")
db.execute("VACUUM stock")
look("after VACUUM")
for _ in range(3):
    change_all()
    db.execute("VACUUM stock")
look("changed three times more, VACUUM after each round")

# somebody opens a transaction, looks at something and goes to lunch
lunch = psycopg.connect(DSN)
lunch.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
lunch.execute("SELECT 1").fetchone()
for _ in range(5):
    change_all()
    db.execute("VACUUM stock")
look("five times more, with an open transaction elsewhere")
print("who holds it back:", db.execute(
    "SELECT state, now() - xact_start > interval '0' AS open FROM pg_stat_activity WHERE backend_xmin IS NOT NULL AND pid <> pg_backend_pid()").fetchall())
lunch.close()

db.execute("VACUUM stock")
look("transaction closed, VACUUM again")
db.execute("VACUUM FULL stock")
look("VACUUM FULL writes a new, dense file")
