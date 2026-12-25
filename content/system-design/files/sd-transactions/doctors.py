# 4.5 Isolation anomalies and distributed transactions
# Program "doctors.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# At least one doctor must be on call. Two doctors go home at the same moment.
import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres user=postgres host=127.0.0.1")
db = psycopg.connect(DSN, autocommit=True)


def night(level):
    db.execute("DROP TABLE IF EXISTS doctor")
    db.execute("CREATE TABLE doctor (name text PRIMARY KEY, on_call boolean)")
    db.execute("INSERT INTO doctor VALUES ('Asha', true), ('Bilal', true)")
    asha, bilal = psycopg.connect(DSN), psycopg.connect(DSN)
    print(level)

    def begin(c):
        c.execute("BEGIN ISOLATION LEVEL " + level)

    def go_home(c, name):
        """The last lines of the program. Returns False if the database refuses."""
        try:
            c.execute("UPDATE doctor SET on_call = false WHERE name = %s", (name,))
            c.execute("COMMIT")
            print(f"   {name} goes home, COMMIT ok")
            return True
        except psycopg.errors.SerializationFailure as e:
            c.execute("ROLLBACK")
            print(f"   {name}: ERROR {e.sqlstate}: {e.diag.message_primary}")
            return False

    def how_many(c, name):
        n = c.execute("SELECT count(*) FROM doctor WHERE on_call").fetchone()[0]
        print(f"   {name} counts {n} doctors on call")
        return n

    for c in (asha, bilal):
        c.autocommit = True                    # we write BEGIN and COMMIT ourselves
        begin(c)
    if how_many(asha, "Asha") >= 2 and how_many(bilal, "Bilal") >= 2:
        go_home(asha, "Asha")
        if not go_home(bilal, "Bilal"):
            begin(bilal)                       # try again from the start, with a fresh look
            if how_many(bilal, "Bilal") < 2:
                print("   Bilal stays")
                bilal.execute("COMMIT")
    left = [r[0] for r in db.execute("SELECT name FROM doctor WHERE on_call")]
    print("   on call tonight:", ", ".join(left) or "NOBODY")
    asha.close(), bilal.close()


night("REPEATABLE READ")
night("SERIALIZABLE")
