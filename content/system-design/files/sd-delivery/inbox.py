# 5.2 Idempotency, the outbox, CDC and exactly once
# Program "inbox.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The same event arrives more than once and in the wrong order. A stock program with and without an inbox.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE stock (item text PRIMARY KEY, pieces int)")
db.execute("CREATE TABLE inbox (event_id text PRIMARY KEY, done_at timestamptz DEFAULT now())")
db.execute("CREATE TABLE price (item text PRIMARY KEY, rupees int, version int)")


def sold_naive(event):
    db.execute("UPDATE stock SET pieces = pieces - %s WHERE item = %s", (event["pieces"], event["item"]))


def sold(event):
    with db.transaction():                                # the note and the change, together
        new = db.execute("INSERT INTO inbox VALUES (%s) ON CONFLICT DO NOTHING", (event["id"],)).rowcount
        if new:
            sold_naive(event)
    return new


arrived = [{"id": "e1", "item": "tea", "pieces": 2}, {"id": "e2", "item": "tea", "pieces": 1},
           {"id": "e2", "item": "tea", "pieces": 1},        # the relay crashed after sending
           {"id": "e1", "item": "tea", "pieces": 2}, {"id": "e2", "item": "tea", "pieces": 1},   # our own restart
           {"id": "e3", "item": "tea", "pieces": 4}]

for handler in (sold_naive, sold):
    db.execute("DELETE FROM stock")
    db.execute("INSERT INTO stock VALUES ('tea', 20)")
    for event in arrived:
        handler(event)
    left = db.execute("SELECT pieces FROM stock").fetchone()[0]
    print(f"{handler.__name__:11s} {len(arrived)} deliveries of 3 events, 20 pieces became {left}")
print("in the inbox:", [r[0] for r in db.execute("SELECT event_id FROM inbox ORDER BY event_id")])


def new_price(item, rupees, version):
    return db.execute("""INSERT INTO price VALUES (%s, %s, %s)
                         ON CONFLICT (item) DO UPDATE SET rupees = excluded.rupees, version = excluded.version
                         WHERE price.version < excluded.version""", (item, rupees, version)).rowcount


for rupees, version in ((40, 1), (45, 3), (42, 2), (45, 3)):
    print(f"price {rupees}, version {version}:", "taken" if new_price("tea", rupees, version) else "ignored, it is not newer")
print("price of tea:", db.execute("SELECT rupees FROM price").fetchone()[0])
