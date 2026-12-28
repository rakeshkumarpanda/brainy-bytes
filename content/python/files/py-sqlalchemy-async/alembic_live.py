# 1.2 SQLAlchemy 2.1 and Alembic: a real database behind the API
# Example "alembic_live" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Migrations that a running service survives: the rename trap, NOT NULL on a full table, and a lock that blocks readers.
# Needs a running PostgreSQL. pip install alembic sqlalchemy asyncpg "psycopg[binary]"
import os
import threading
import time

import psycopg
from alembic.autogenerate import compare_metadata, render_python_code
from alembic.autogenerate import produce_migrations
from alembic.migration import MigrationContext
from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine

PG_DSN = os.environ.get("PG_DSN", "postgresql://postgres:postgres@localhost:5432/bookshop")
engine = create_engine(PG_DSN.replace("postgresql://", "postgresql+psycopg://"))
db = psycopg.connect(PG_DSN, autocommit=True)
db.execute("CREATE TABLE customer (id int PRIMARY KEY, mail varchar(200))")
db.execute("INSERT INTO customer SELECT n, 'c' || n || '@example.com' FROM generate_series(1, 200000) n")

# 1. The model renames mail to email. What does autogenerate write?
model = MetaData()
Table("customer", model, Column("id", Integer, primary_key=True), Column("email", String(200)))
with engine.connect() as conn:
    script = produce_migrations(MigrationContext.configure(conn), model)
print("1. autogenerate for a renamed column:")
for line in render_python_code(script.upgrade_ops).splitlines():
    if line.strip().startswith("op."):
        print("  ", line.strip())

# 2. Add a required column in one step
print("2. ADD COLUMN country text NOT NULL")
try:
    db.execute("ALTER TABLE customer ADD COLUMN country text NOT NULL")
except psycopg.errors.NotNullViolation as error:
    print("  ", str(error).splitlines()[0])

# 3. The same in small steps
print("3. in small steps")


def step(sql, note):
    n = db.execute(sql).rowcount
    print(f"   {note:34} {'rows ' + str(n) if n > 0 else 'no rows touched'}")


step("ALTER TABLE customer ADD COLUMN country text", "add it, NULL allowed")
low = 0
while low < 200000:                                             # fill in batches, each its own short transaction
    db.execute("UPDATE customer SET country = 'IN' WHERE id > %s AND id <= %s", (low, low + 50000))
    low += 50000
print(f"   {'fill old rows, 50,000 at a time':34} rows {low} in {low // 50000} transactions")
step("ALTER TABLE customer ADD CONSTRAINT country_set CHECK (country IS NOT NULL) NOT VALID", "rule for new rows only")
step("ALTER TABLE customer VALIDATE CONSTRAINT country_set", "check the old rows, no write lock")
step("ALTER TABLE customer ALTER COLUMN country SET NOT NULL", "now NOT NULL needs no scan")
step("ALTER TABLE customer DROP CONSTRAINT country_set", "drop the helper rule")


# 4. A long report is running. A tiny ALTER waits for it, and everybody waits behind the ALTER.
def reader(wait_before):
    time.sleep(wait_before)
    with psycopg.connect(PG_DSN, autocommit=True) as c:
        t = time.perf_counter()
        c.execute("SELECT mail FROM customer WHERE id = 7").fetchone()
        TIMES.append(time.perf_counter() - t)


for timeout in ("0", "200ms"):
    TIMES = []
    with psycopg.connect(PG_DSN) as report:
        report.execute("SELECT count(*) FROM customer")         # the transaction stays open and keeps a read lock
        web = threading.Thread(target=reader, args=(0.1,))
        done = threading.Timer(1.0, report.commit)              # the report ends after 1 second
        web.start(), done.start()
        db.execute(f"SET lock_timeout = '{timeout}'")
        try:
            db.execute("ALTER TABLE customer ADD COLUMN note text")
            what = "ALTER done after the report ended"
        except psycopg.errors.LockNotAvailable:
            what = "ALTER gave up, try again later"
        web.join(), done.join()
    db.execute("ALTER TABLE customer DROP COLUMN IF EXISTS note")
    print(f"4. lock_timeout {timeout:5}  a web reader waited {round(TIMES[0], 1)} s   {what}")
