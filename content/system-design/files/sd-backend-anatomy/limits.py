# 6.6 Anatomy of a production service
# Program "limits.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Three limits that Postgres offers, tried on a real server.
import os
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
setup = psycopg.connect(DSN, autocommit=True)
setup.execute("CREATE TABLE seat (id int PRIMARY KEY, guest text)")
setup.execute("INSERT INTO seat VALUES (1, NULL), (2, NULL)")


def attempt(name, conn, sql):
    start = time.perf_counter()
    try:
        conn.execute(sql)
        result = "done"
    except psycopg.Error as e:
        result = str(e).split("\n")[0]
        if not conn.closed:
            conn.rollback()
    print(f"{name:22s} {time.perf_counter() - start:.1f} s  {result}")


app = psycopg.connect(DSN)
app.execute("SET statement_timeout = '300ms'")
app.commit()
attempt("a slow query", app, "SELECT pg_sleep(10)")

forgetful = psycopg.connect(DSN)                              # opens a transaction and never ends it
forgetful.execute("SET idle_in_transaction_session_timeout = '1s'")
forgetful.commit()
forgetful.execute("UPDATE seat SET guest = 'Asha' WHERE id = 1")

app.execute("SET statement_timeout = '5s'")
app.execute("SET lock_timeout = '200ms'")
app.commit()
attempt("a row that is locked", app, "UPDATE seat SET guest = 'Ben' WHERE id = 1")
attempt("another row", app, "UPDATE seat SET guest = 'Ben' WHERE id = 2")
app.commit()

time.sleep(1.2)                                               # Postgres loses patience with the forgetful one
attempt("the forgetful session", forgetful, "SELECT 1")
attempt("the row, once more", app, "UPDATE seat SET guest = 'Ben' WHERE id = 1")
app.commit()
print("seat 1 belongs to", setup.execute("SELECT guest FROM seat WHERE id = 1").fetchone()[0])
