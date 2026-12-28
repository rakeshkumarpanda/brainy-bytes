# 3.1 Database basics for design
# Program "two_at_once.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Two people buy the last concert seats at the same moment. Four ways to write the same purchase.
import os
import threading

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE show (id integer PRIMARY KEY, seats integer NOT NULL)")
db.execute("INSERT INTO show VALUES (1, 10)")


def read_then_write(c, meet):
    seats = c.execute("SELECT seats FROM show WHERE id = 1").fetchone()[0]
    meet()                                                  # both have read the same number now
    c.execute("UPDATE show SET seats = %s WHERE id = 1", (seats - 1,))


def lock_first(c, meet):
    meet()
    seats = c.execute("SELECT seats FROM show WHERE id = 1 FOR UPDATE").fetchone()[0]
    c.execute("UPDATE show SET seats = %s WHERE id = 1", (seats - 1,))


def one_statement(c, meet):
    meet()
    c.execute("UPDATE show SET seats = seats - 1 WHERE id = 1")


def buy(style, level, barrier, notes):
    with psycopg.connect(DSN) as c:
        c.isolation_level = level
        met = []

        def meet():
            if not met:
                met.append(barrier.wait(timeout=10))
        for attempt in (1, 2, 3):
            try:
                with c.transaction():
                    style(c, meet)
                return
            except psycopg.errors.SerializationFailure as e:
                notes.append(f"{e.sqlstate} {e.diag.message_primary}, so it tries again")


READ_COMMITTED, REPEATABLE_READ = psycopg.IsolationLevel.READ_COMMITTED, psycopg.IsolationLevel.REPEATABLE_READ
for label, style, level in (("read, then write", read_then_write, READ_COMMITTED),
                            ("read with FOR UPDATE", lock_first, READ_COMMITTED),
                            ("one UPDATE statement", one_statement, READ_COMMITTED),
                            ("read, then write, REPEATABLE READ", read_then_write, REPEATABLE_READ)):
    db.execute("UPDATE show SET seats = 10 WHERE id = 1")
    barrier, notes = threading.Barrier(2), []
    buyers = [threading.Thread(target=buy, args=(style, level, barrier, notes)) for _ in range(2)]
    for b in buyers:
        b.start()
    for b in buyers:
        b.join()
    left = db.execute("SELECT seats FROM show WHERE id = 1").fetchone()[0]
    print(f"{label:35s} 2 sold, {left} left   {'correct' if left == 8 else 'ONE SALE WAS LOST'}")
    for n in notes:
        print("    one buyer got", n)
