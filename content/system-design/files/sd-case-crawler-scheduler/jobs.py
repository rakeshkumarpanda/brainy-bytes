# 8.9 Design a web crawler and a job scheduler
# Program "jobs.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# An alarm clock for many machines: two schedulers, workers that borrow a job, and one worker that wakes up too late.
import os
import threading

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("""CREATE TABLE run (id bigserial PRIMARY KEY, job text NOT NULL, planned int NOT NULL,
                                state text NOT NULL DEFAULT 'waiting', until int NOT NULL DEFAULT 0,
                                token int NOT NULL DEFAULT 0, result text, UNIQUE (job, planned))""")


def plan(con, job, planned):
    """A scheduler writes down that this job is due. The key is the job and the planned time."""
    return con.execute("INSERT INTO run (job, planned) VALUES (%s, %s) ON CONFLICT DO NOTHING", (job, planned)).rowcount


def take(con, now, lease=60):
    """A worker borrows the oldest run that is due and that nobody holds. Rows locked by others are skipped."""
    return con.execute("""
        UPDATE run SET state = 'running', until = %(end)s, token = token + 1 WHERE id = (
            SELECT id FROM run WHERE planned <= %(now)s AND (state = 'waiting' OR (state = 'running' AND until <= %(now)s))
            ORDER BY planned, id LIMIT 1 FOR UPDATE SKIP LOCKED)
        RETURNING id, job, token""", {"now": now, "end": now + lease}).fetchone()


def finish(con, run, token, result):
    """The result counts only if the run still carries the number that this worker got."""
    return con.execute("UPDATE run SET state = 'done', result = %s WHERE id = %s AND token = %s AND state = 'running'",
                       (result, run, token)).rowcount


print("two schedulers plan the invoice run of minute 0:", plan(db, "invoices", 0), "and", plan(db, "invoices", 0), "row")
a = take(db, now=5)
print("  5 s  worker A borrows", a[1], "with number", a[2], "until second 65, and then stands still")
print(" 30 s  worker B looks for work:", take(db, now=30))
b = take(db, now=70)
print(" 70 s  worker B borrows", b[1], "with number", b[2])
print(" 90 s  worker B finishes: ", finish(db, b[0], b[2], "sent by B"), "row changed")
print(" 95 s  worker A wakes up: ", finish(db, a[0], a[2], "sent by A"), "rows changed")
print("       the run says:", db.execute("SELECT state, result FROM run").fetchone())

for n in range(400):
    plan(db, f"report {n}", 100)
got, guard = [], threading.Lock()


def worker():
    with psycopg.connect(DSN, autocommit=True) as con:
        while (r := take(con, now=100)):
            assert finish(con, r[0], r[2], "ok") == 1
            with guard:
                got.append(r[0])


crew = [threading.Thread(target=worker) for _ in range(8)]
for w in crew:
    w.start()
for w in crew:
    w.join()
print("eight workers, 400 runs due at once: done", len(got), "  done twice", len(got) - len(set(got)),
      "  still waiting", db.execute("SELECT count(*) FROM run WHERE state <> 'done'").fetchone()[0])
