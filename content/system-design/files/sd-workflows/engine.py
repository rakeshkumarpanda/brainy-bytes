# 5.3 Sagas, durable execution, event sourcing and CQRS
# Program "engine.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A small engine for durable execution on Postgres. Workers die, the trip goes on.
import json
import os
import random
import subprocess
import sys
import time

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)


class Asleep(Exception):
    pass


class Flow:
    """Every result goes into the journal. A new run reads what is there and does only what is missing."""
    def __init__(self, name):
        self.name, self.nr = name, 0

    def step(self, what, do):
        self.nr += 1
        row = db.execute("SELECT what, result FROM journal WHERE flow = %s AND nr = %s", (self.name, self.nr)).fetchone()
        if row:
            if row[0] != what:
                raise RuntimeError(f"step {self.nr} was '{row[0]}' in the journal, the code says '{what}'")
            print(f"  {what:12s} from the journal: {row[1]}")
            return row[1]
        result = do(f"{self.name}/{self.nr}")                     # the key for the other company
        if os.environ.get("CRASH_AT") == what:
            print(f"  {what:12s} done, and the worker dies", flush=True)
            os._exit(1)
        db.execute("INSERT INTO journal VALUES (%s, %s, %s, %s)", (self.name, self.nr, what, json.dumps(result)))
        print(f"  {what:12s} done now: {result}")
        return result

    def sleep(self, seconds):
        wake = self.step("timer", lambda key: round(time.time() + seconds))
        if time.time() < wake:
            raise Asleep


def company(what, rupees):
    """Another company. It knows idempotency keys, as every good one does."""
    def call(key):
        db.execute("INSERT INTO booking VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", (key, what, rupees))
        return db.execute("SELECT rupees FROM booking WHERE key = %s", (key,)).fetchone()[0]
    return call


def trip(flow, new_code=False):
    code = flow.step("code", lambda key: random.randint(1000, 9999))    # chance only inside a step
    if new_code:
        flow.step("insurance", company("insurance", 300))
    price = flow.step("flight", company("flight", 5200))
    price += flow.step("hotel", company("hotel", 3100))
    flow.sleep(2)                                                       # in real life: three days before the trip
    flow.step("reminder", lambda key: f"trip {code}, {price} rupees")
    return "finished"


if len(sys.argv) > 1:
    try:
        print("  result:", trip(Flow("trip-7"), new_code=sys.argv[1] == "new"))
    except Asleep:
        print("  nothing to do until the timer rings, the worker ends")
    except RuntimeError as e:
        print("  stopped:", e)
    sys.exit()

db.execute("CREATE TABLE journal (flow text, nr int, what text, result jsonb, PRIMARY KEY (flow, nr))")
db.execute("CREATE TABLE booking (key text PRIMARY KEY, what text, rupees int)")


def worker(title, how="old", **env):
    print(title, flush=True)
    subprocess.run([sys.executable, __file__, how], env=dict(os.environ, **env))


worker("worker 1", CRASH_AT="hotel")
worker("worker 2")
time.sleep(3)
worker("worker 3, with changed code", how="new")
worker("worker 4")
print("bookings:", db.execute("SELECT what, rupees FROM booking ORDER BY key").fetchall())
