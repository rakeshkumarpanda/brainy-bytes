# 2.5 Queues and async work
# Program "dedupe.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The same message arrives twice. Three ways to handle it, on a real Postgres.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE account (name text PRIMARY KEY, rupees int)")
db.execute("CREATE TABLE handled (message_id text PRIMARY KEY)")


class Crash(Exception):
    pass


def pay(rupees):
    db.execute("UPDATE account SET rupees = rupees + %s WHERE name = 'asha'", (rupees,))


def naive(mid, rupees, crash):
    pay(rupees)
    if crash:
        raise Crash


def two_steps(mid, rupees, crash):
    new = db.execute("INSERT INTO handled VALUES (%s) ON CONFLICT DO NOTHING", (mid,)).rowcount
    if crash:
        raise Crash                          # the note is saved, the work is not
    if new:
        pay(rupees)


def one_transaction(mid, rupees, crash):
    with db.transaction():                   # the note and the work are saved together or not at all
        new = db.execute("INSERT INTO handled VALUES (%s) ON CONFLICT DO NOTHING", (mid,)).rowcount
        if new:
            pay(rupees)
        if crash:
            raise Crash


def deliver(handler, crashes):
    db.execute("TRUNCATE account, handled")
    db.execute("INSERT INTO account VALUES ('asha', 0)")
    for crash in crashes:                    # one delivery for each entry, all with the same message
        try:
            handler("msg-7", 500, crash)
        except Crash:
            pass                             # no ack, so the queue delivers the message again
    return db.execute("SELECT rupees FROM account").fetchone()[0]


print("asha should get 500 rupees")
print("handler            delivered twice   crash, then again")
for handler in (naive, two_steps, one_transaction):
    print(f"{handler.__name__:18s} {deliver(handler, [False, False]):8d} {deliver(handler, [True, False]):19d}")
