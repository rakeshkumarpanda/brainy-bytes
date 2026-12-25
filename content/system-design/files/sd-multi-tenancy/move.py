# 6.5 Multi-tenancy: many customers on one system
# Program "move.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A large customer moves from the shared database into one of its own, while people go on working.
import os
import threading
import time

import psycopg

dsn = os.environ["SD_PG_DSN"]
old = psycopg.connect(dsn, autocommit=True)
old.execute("DROP DATABASE IF EXISTS own_house WITH (FORCE)")
old.execute("CREATE DATABASE own_house")
new_dsn = dsn.replace("dbname=" + old.info.dbname, "dbname=own_house")
new = psycopg.connect(new_dsn, autocommit=True)
TABLE = "CREATE TABLE item (tenant_id int, id int, stock int, PRIMARY KEY (tenant_id, id))"
old.execute(TABLE)
new.execute(TABLE)
old.execute("""
    INSERT INTO item SELECT t, n, 100 FROM generate_series(1, 3) t, generate_series(1, 20000) n;
    CREATE TABLE home (tenant_id int PRIMARY KEY, place text NOT NULL);
    INSERT INTO home VALUES (1, 'shared'), (2, 'shared'), (3, 'shared');
    CREATE TABLE touched (seq bigint GENERATED ALWAYS AS IDENTITY, tenant_id int, id int);
    CREATE FUNCTION note() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN INSERT INTO touched (tenant_id, id) VALUES (COALESCE(NEW.tenant_id, OLD.tenant_id), COALESCE(NEW.id, OLD.id)); RETURN NULL; END $$;
    CREATE TRIGGER note AFTER INSERT OR UPDATE OR DELETE ON item FOR EACH ROW EXECUTE FUNCTION note();
""")
stop, sold, slowest = threading.Event(), 0, 0.0


def shop():                                                     # the application: sells one piece after another
    global sold, slowest
    a, b, n = psycopg.connect(dsn), psycopg.connect(new_dsn), 0
    while not stop.is_set():
        n, start = n % 20000 + 1, time.monotonic()
        with a.transaction():                                   # FOR SHARE: nobody can move the home during this sale
            place = a.execute("SELECT place FROM home WHERE tenant_id = 2 FOR SHARE").fetchone()[0]
            if place == "shared":
                a.execute("UPDATE item SET stock = stock - 1 WHERE tenant_id = 2 AND id = %s", (n,))
        if place == "own":
            with b.transaction():
                b.execute("UPDATE item SET stock = stock - 1 WHERE tenant_id = 2 AND id = %s", (n,))
        sold, slowest = sold + 1, max(slowest, time.monotonic() - start)


def catch_up(source):                                           # bring every touched row to its present state
    with source.transaction(force_rollback=False):
        ids = [r[0] for r in source.execute("DELETE FROM touched WHERE tenant_id = 2 RETURNING id")]
        rows = source.execute("SELECT * FROM item WHERE tenant_id = 2 AND id = ANY(%s)", (ids,)).fetchall()
        with new.transaction(), new.cursor() as c:
            c.execute("DELETE FROM item WHERE tenant_id = 2 AND id = ANY(%s)", (ids,))
            with c.copy("COPY item FROM STDIN") as out:
                for row in rows:
                    out.write_row(row)
    return len(ids)


def sums(db):
    return db.execute("SELECT count(*), sum(stock), sum(hashint8(id::bigint * 1000 + stock)) FROM item WHERE tenant_id = 2").fetchone()


worker = threading.Thread(target=shop)
worker.start()
last, copied = 0, 0
while True:                                                     # 1. copy in small pieces
    rows = old.execute("SELECT * FROM item WHERE tenant_id = 2 AND id > %s ORDER BY id LIMIT 2000", (last,)).fetchall()
    if not rows:
        break
    with new.cursor() as c, c.copy("COPY item FROM STDIN") as out:
        for row in rows:
            out.write_row(row)
    last, copied = rows[-1][1], copied + len(rows)
    time.sleep(0.05)
print("1 copied", f"{copied:,}", "rows, and meanwhile the shop went on selling:", sold > 100)
rounds = 0
while catch_up(old) > 20 and rounds < 50:                       # 2. catch up until almost nothing is left
    rounds += 1
print("2 caught up, the rest is small:", rounds < 50)
with old.transaction():                                         # 3. close the door for a moment
    old.execute("SELECT 1 FROM home WHERE tenant_id = 2 FOR UPDATE")
    catch_up(old)
    a, b = sums(old), sums(new)
    print("3 both sides equal:", a == b)
    if a == b:
        old.execute("UPDATE home SET place = 'own' WHERE tenant_id = 2")
before = sold
time.sleep(0.5)
stop.set()
worker.join()
print("4 the shop sells in the new house:", sold > before)
print("  sold pieces missing in the books:", sold - (2_000_000 - sums(new)[1]))
print("  slowest sale under half a second:", slowest < 0.5)
print("  the other customers did not move:", old.execute("SELECT count(*) FROM item WHERE tenant_id <> 2").fetchone()[0], "rows")
print("5 days later, remove the old copy: ", old.execute("DELETE FROM item WHERE tenant_id = 2").rowcount, "rows")
new.close()
old.execute("DROP DATABASE own_house WITH (FORCE)")
