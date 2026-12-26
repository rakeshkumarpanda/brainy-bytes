# 8.4 Collaborative editing and offline sync
# Program "sync.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Sync by differences on a real Postgres: a phone in a tunnel, a lost answer, and a tablet that slept too long.
import json
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres"), autocommit=True)
db.execute("CREATE TABLE doc (id int PRIMARY KEY, last int, oldest int, card jsonb)")
db.execute("""CREATE TABLE change (doc int, n int, change_id text, field text, value text,
              PRIMARY KEY (doc, n), UNIQUE (doc, change_id))""")
start = {f"p{i}": "x" * 500 for i in range(1, 201)}                      # 200 paragraphs of 500 letters
db.execute("INSERT INTO doc VALUES (1, 0, 0, %s)", (json.dumps(start),))


def push(change_id, field, value):
    with db.transaction():
        last = db.execute("SELECT last FROM doc WHERE id = 1 FOR UPDATE").fetchone()[0]
        old = db.execute("SELECT n FROM change WHERE doc = 1 AND change_id = %s", (change_id,)).fetchone()
        if old:
            return old[0]
        db.execute("INSERT INTO change VALUES (1, %s, %s, %s, %s)", (last + 1, change_id, field, value))
        db.execute("UPDATE doc SET last = last + 1, card = jsonb_set(card, %s, %s) WHERE id = 1", ([field], json.dumps(value)))
        return last + 1


def pull(have):
    last, oldest, card = db.execute("SELECT last, oldest, card FROM doc WHERE id = 1").fetchone()
    if have < oldest:                                                    # the changes in between are gone
        return {"last": last, "whole": card}
    rows = db.execute("SELECT field, value FROM change WHERE doc = 1 AND n > %s ORDER BY n", (have,)).fetchall()
    return {"last": last, "changes": rows}


class Device:
    def __init__(self, name):
        self.name, self.card, self.have, self.waiting, self.made = name, dict(start), 0, {}, 0

    def edit(self, field, value):
        self.made += 1
        self.card[field] = value
        self.waiting[field] = (f"{self.name}-{self.made}", value)

    def sync(self, answer_lost=False):
        news = pull(self.have)
        for field, value in (news["whole"].items() if "whole" in news else news["changes"]):
            if field not in self.waiting:                                # my own change comes later and wins
                self.card[field] = value
        self.have = news["last"]
        for field, (change_id, value) in list(self.waiting.items()):
            n = push(change_id, field, value)
            if answer_lost:
                print(f"  {self.name}: sent {field}, saved as {n}, and the answer is lost")
                return
            del self.waiting[field]
            if n == self.have + 1:                                       # otherwise somebody wrote in between: ask again
                self.have = n
        kind = "the whole document" if "whole" in news else f"{len(news['changes'])} changes"
        print(f"  {self.name}: got {kind}, {len(json.dumps(news)):,} bytes, has up to {self.have}")


phone, laptop, tablet = Device("phone"), Device("laptop"), Device("tablet")
print("the phone is in a tunnel, both edit")
phone.edit("p1", "from the phone")
phone.edit("p7", "seven")
for field, value in (("p1", "from the laptop"), ("p2", "two"), ("p3", "three")):
    laptop.edit(field, value)
laptop.sync()
print("the phone comes out, and its first answer is lost")
phone.sync(answer_lost=True)
phone.sync()
laptop.sync()
print("  same document:", phone.card == laptop.card, "and p1 is", repr(phone.card["p1"]))
print("  changes stored:", db.execute("SELECT count(*) FROM change").fetchone()[0], "for 5 edits")
print("old changes are thrown away, then the tablet wakes up")
db.execute("DELETE FROM change WHERE n <= 4")
db.execute("UPDATE doc SET oldest = 4")
tablet.sync()
print("  same document:", tablet.card == laptop.card)
