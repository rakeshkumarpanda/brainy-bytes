# 8.6 Design ticket booking and flash sales
# Program "hold.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A seat is held for some minutes while the buyer pays. We move our own clock, the database is a real Postgres.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("""CREATE TABLE seat (id text PRIMARY KEY, state text NOT NULL DEFAULT 'free',
                                 holder text, until int, CHECK (state = 'free' OR holder IS NOT NULL))""")
db.execute("INSERT INTO seat (id) SELECT 'A' || n FROM generate_series(1, 5) n")


def hold(who, seats, now, seconds=600):
    """All seats or none. A hold that has run out counts as free, nobody has to clean up first."""
    with db.transaction():
        got = db.execute("""
            WITH mine AS (SELECT id FROM seat WHERE id = ANY(%(seats)s)
                          AND (state = 'free' OR (state = 'held' AND until <= %(now)s)) ORDER BY id FOR UPDATE)
            UPDATE seat SET state = 'held', holder = %(who)s, until = %(end)s FROM mine WHERE seat.id = mine.id
            RETURNING seat.id""", {"seats": seats, "now": now, "who": who, "end": now + seconds}).rowcount
        if got < len(seats):
            raise psycopg.Rollback()                          # one seat was gone, so give the others back
        return True


def pay(who, seats, now):
    """The money has arrived. The seats are sold only if they still belong to this buyer."""
    with db.transaction():
        got = db.execute("""UPDATE seat SET state = 'sold', until = NULL
                            WHERE id = ANY(%s) AND holder = %s AND state = 'held' AND until > %s""", (seats, who, now)).rowcount
        if got < len(seats):
            raise psycopg.Rollback()
        return True


def show(now, what, answer):
    row = " ".join(f"{i}:{s if s != 'held' else 'held by ' + h if u > now else 'run out'}"
                   for i, s, h, u in db.execute("SELECT id, state, holder, until FROM seat ORDER BY id"))
    print(f"{now:4d} s  {what:28s} {'yes' if answer else 'no ':3s}   {row}")


show(0, "Asha holds A1 A2", hold("Asha", ["A1", "A2"], 0))
show(60, "Bela wants A2 A3", hold("Bela", ["A2", "A3"], 60))
show(90, "Bela holds A3 A4", hold("Bela", ["A3", "A4"], 90))
show(300, "Asha pays", pay("Asha", ["A1", "A2"], 300))
show(700, "Chen holds A3, Bela is late", hold("Chen", ["A3"], 700))
show(705, "Bela's money arrives", pay("Bela", ["A3", "A4"], 705))
