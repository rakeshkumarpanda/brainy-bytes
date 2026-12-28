# 5.3 Sagas, durable execution, event sourcing and CQRS
# Program "events.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# An account that is stored as the list of what happened to it.
import json
import os
import threading
import time

import psycopg
from psycopg.errors import UniqueViolation

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("""CREATE TABLE event (nr bigint GENERATED ALWAYS AS IDENTITY, stream text, version int, type text, data jsonb,
              PRIMARY KEY (stream, version))""")
db.execute("CREATE TABLE snapshot (stream text PRIMARY KEY, version int, state jsonb)")


def apply(state, kind, data):
    """The only place that knows what an event means."""
    if kind in ("Opened", "PaidIn"):
        return {**state, "rupees": state.get("rupees", 0) + data["rupees"]}
    if kind == "PaidOut":
        return {**state, "rupees": state["rupees"] - data["rupees"]}
    return state                                             # a type we do not know changes nothing


def load(conn, stream, use_snapshot=True):
    state, version = {}, 0
    row = conn.execute("SELECT version, state FROM snapshot WHERE stream = %s", (stream,)).fetchone()
    if row and use_snapshot:
        version, state = row
    for version, kind, data in conn.execute(
            "SELECT version, type, data FROM event WHERE stream = %s AND version > %s ORDER BY version", (stream, version)).fetchall():
        state = apply(state, kind, data)
    return state, version


def append(conn, stream, expected, kind, rupees):
    conn.execute("INSERT INTO event (stream, version, type, data) VALUES (%s, %s, %s, %s)",
                 (stream, expected + 1, kind, json.dumps({"rupees": rupees})))


append(db, "acc-1", 0, "Opened", 1000)
append(db, "acc-1", 1, "PaidIn", 500)
append(db, "acc-1", 2, "PaidOut", 300)
print("now:", load(db, "acc-1"))
barrier, notes = threading.Barrier(2), []


def pay_out(rupees):
    """Load, decide, write. If somebody else was quicker, begin again."""
    with psycopg.connect(DSN, autocommit=True) as conn:
        for attempt in (1, 2, 3):
            state, version = load(conn, "acc-1")
            if attempt == 1:
                barrier.wait()                               # both have read the same state
            if state["rupees"] < rupees:
                return notes.append(f"refused at try {attempt}, only {state['rupees']} left")
            try:
                append(conn, "acc-1", version, "PaidOut", rupees)
                return notes.append(f"paid at try {attempt}")
            except UniqueViolation:
                pass                                         # version is taken


two = [threading.Thread(target=pay_out, args=(700,)) for _ in range(2)]
for t in two:
    t.start()
for t in two:
    t.join()
print("two want 700 at once:", sorted(notes))
print("now:", load(db, "acc-1"))
for version, kind, data in db.execute("SELECT version, type, data FROM event WHERE stream = 'acc-1' ORDER BY version"):
    print("  ", version, kind, data["rupees"])
past = {}
for kind, data in db.execute("SELECT type, data FROM event WHERE stream = 'acc-1' AND version <= 2 ORDER BY version"):
    past = apply(past, kind, data)
print("after event 2 it was:", past)

db.execute("""INSERT INTO event (stream, version, type, data) SELECT 'acc-2', n, CASE WHEN n = 1 THEN 'Opened' ELSE 'PaidIn' END, '{"rupees": 1}'
              FROM generate_series(1, 50000) n""")


def clock(**how):
    start = time.perf_counter()
    state = load(db, "acc-2", **how)
    return state, (time.perf_counter() - start) * 1000


(state, version), slow = clock(use_snapshot=False)
db.execute("INSERT INTO snapshot VALUES ('acc-2', %s, %s)", (version, json.dumps(state)))
append(db, "acc-2", version, "PaidIn", 5)
(state2, version2), quick = clock()
print(f"50,000 events: {state['rupees']} rupees, with a snapshot one event more: {state2['rupees']} at version {version2}")
print("the snapshot is more than 10 times quicker:", slow > 10 * quick)
