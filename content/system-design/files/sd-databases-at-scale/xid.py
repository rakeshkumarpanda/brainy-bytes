# 3.7 Databases at scale
# Program "xid.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE note (id int, text text) WITH (autovacuum_enabled = off)")
db.execute("INSERT INTO note VALUES (1, 'old and never changed')")


def ages(what):
    row = db.execute("SELECT age(xmin) FROM note WHERE id = 1").fetchone()[0]
    table = db.execute("SELECT age(relfrozenxid) FROM pg_class WHERE relname = 'note'").fetchone()[0]
    print(f"{what:34s} age of the row {row:>6}   age of the table {table:>6}")


ages("just written")
for i in range(5000):
    db.execute("INSERT INTO note VALUES (2, 'another transaction')")
ages("5,000 transactions later")
db.execute("DELETE FROM note WHERE id = 2")
db.execute("VACUUM note")
ages("after an ordinary VACUUM")
db.execute("VACUUM (FREEZE) note")
ages("after VACUUM (FREEZE)")
left = db.execute("SELECT min(2147483648 - age(datfrozenxid)) > 2000000000 FROM pg_database").fetchone()[0]
print("more than two billion numbers left in this database:", left)
