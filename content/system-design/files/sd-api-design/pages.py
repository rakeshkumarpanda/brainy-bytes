# 6.1 API design: REST, GraphQL, gRPC and webhooks
# Program "pages.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Two ways to turn pages over the same 200,000 orders in a real Postgres.
import base64
import json
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE orders (id bigint PRIMARY KEY, placed timestamptz NOT NULL, cups int NOT NULL)")
db.execute("""INSERT INTO orders SELECT g, timestamptz '2026-01-01' + (g / 3) * interval '1 second', g % 9 + 1
              FROM generate_series(1, 200000) g""")            # three orders share each second
db.execute("CREATE INDEX newest ON orders (placed DESC, id DESC)")
db.execute("VACUUM ANALYZE orders")


def blocks(sql, args):                                          # pages of 8 kB that Postgres had to look at
    plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql, args).fetchone()[0][0]["Plan"]
    return plan["Shared Hit Blocks"] + plan["Shared Read Blocks"]


OFFSET = "SELECT id, placed FROM orders ORDER BY placed DESC, id DESC LIMIT %s OFFSET %s"
FIRST = "SELECT id, placed FROM orders ORDER BY placed DESC, id DESC LIMIT %s"
AFTER = "SELECT id, placed FROM orders WHERE (placed, id) < (%s, %s) ORDER BY placed DESC, id DESC LIMIT %s"


def encode(row):                                                # the cursor: where the last page stopped
    return base64.urlsafe_b64encode(json.dumps([row[1].isoformat(), row[0]]).encode()).decode()


def page(size, cursor=None):
    if cursor is None:
        rows = db.execute(FIRST, (size + 1,)).fetchall()
    else:
        placed, number = json.loads(base64.urlsafe_b64decode(cursor))
        rows = db.execute(AFTER, (placed, number, size + 1)).fetchall()
    more = len(rows) > size                                     # one row too many tells us that a next page exists
    rows = rows[:size]
    return [r[0] for r in rows], encode(rows[-1]) if more else None


print("blocks read for a page of 20 orders")
for deep in (0, 1000, 10000, 100000):
    row = db.execute(OFFSET, (1, deep)).fetchone()
    print(f"  after {deep:7,d} orders: offset {blocks(OFFSET, (20, deep)):5,d}   cursor {blocks(AFTER, (row[1], row[0], 20)):3d}")

print("a reader turns the page while 2 new orders arrive")
first = [r[0] for r in db.execute(OFFSET, (4, 0))]
ids, cursor = page(4)
db.execute("INSERT INTO orders VALUES (200001, '2026-02-01', 1), (200002, '2026-02-01', 1)")
print("  offset: page 1", first, " page 2", [r[0] for r in db.execute(OFFSET, (4, 4))])
print("  cursor: page 1", ids, " page 2", page(4, cursor)[0])
print("  the cursor looks like", cursor)
print("  and means            ", base64.urlsafe_b64decode(cursor).decode())

seen, cursor, pages = [], None, 0
while True:
    ids, cursor = page(5000, cursor)
    seen += ids
    pages += 1
    if cursor is None:
        break
print(f"walked {pages} pages, {len(seen):,d} orders, each once: {len(seen) == len(set(seen)) == 200002}")
