# 8.10 Design ad click counting, top lists, metrics and leaderboards
# Program "clicks.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# 1,000 clicks lie in a log. The counter that reads them falls over three times. Two ways to remember how far it came.
import os
import random

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE per_minute (ad int, minute int, clicks int NOT NULL, PRIMARY KEY (ad, minute))")
db.execute("CREATE TABLE progress (name text PRIMARY KEY, next int NOT NULL)")
db.execute("CREATE TABLE seen (click_id int PRIMARY KEY)")

rnd = random.Random(7)
log = [(n, rnd.randrange(5), rnd.randrange(3)) for n in range(1000)]         # (click id, ad, minute in which it happened)
for n in rnd.sample(range(1000), 40):                                        # 40 phones got no answer and sent their click again
    log.append(log[n])
BATCH, CRASHES = 100, {200, 500, 900}


class Crash(Exception):
    pass


def add_up(batch, dedupe):
    if dedupe:                                                               # only clicks whose id is new count
        ids = [c[0] for c in batch]
        fresh = {r[0] for r in db.execute("INSERT INTO seen SELECT unnest(%s::int[]) ON CONFLICT DO NOTHING RETURNING click_id", (ids,))}
        batch = [c for c in batch if c[0] in fresh]
    sums = {}
    for _, ad, minute in batch:
        sums[ad, minute] = sums.get((ad, minute), 0) + 1
    for (ad, minute), n in sorted(sums.items()):
        db.execute("""INSERT INTO per_minute VALUES (%s, %s, %s)
                      ON CONFLICT (ad, minute) DO UPDATE SET clicks = per_minute.clicks + excluded.clicks""", (ad, minute, n))


def step(at, crashes, together, dedupe):
    batch = log[at:at + BATCH]
    if together:
        with db.transaction():                                               # sums and place in the log, both or none
            add_up(batch, dedupe)
            if at in crashes:
                crashes.remove(at)
                raise Crash
            db.execute("UPDATE progress SET next = %s", (at + BATCH,))
    else:
        add_up(batch, dedupe)
        if at in crashes:                                                    # the sums are saved, the place is not
            crashes.remove(at)
            raise Crash
        db.execute("UPDATE progress SET next = %s", (at + BATCH,))


def count(name, together, dedupe):
    db.execute("TRUNCATE per_minute, progress, seen")
    db.execute("INSERT INTO progress VALUES ('clicks', 0)")
    crashes, restarts = set(CRASHES), 0
    while (at := db.execute("SELECT next FROM progress").fetchone()[0]) < len(log):
        try:
            step(at, crashes, together, dedupe)
        except Crash:
            restarts += 1                                                    # a new process starts and reads the table progress
    total = db.execute("SELECT sum(clicks) FROM per_minute").fetchone()[0]
    print(f"{name:38s} {restarts} restarts, {total:5d} clicks on the bill")


print("true number of clicks:", len({c[0] for c in log}), "  lines in the log:", len(log))
count("place saved after the sums", together=False, dedupe=False)
count("place and sums in one transaction", together=True, dedupe=False)
count("the same, and each click id once", together=True, dedupe=True)
