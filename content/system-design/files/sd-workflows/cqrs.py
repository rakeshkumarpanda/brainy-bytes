# 5.3 Sagas, durable execution, event sourcing and CQRS
# Program "cqrs.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# One list of events, two pictures made from it. One is late, one is wrong and is painted again.
import json
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE event (nr bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, type text, data jsonb)")
db.execute("CREATE TABLE place (reader text PRIMARY KEY, nr bigint)")


def happened(kind, **data):
    return db.execute("INSERT INTO event (type, data) VALUES (%s, %s) RETURNING nr", (kind, json.dumps(data))).fetchone()[0]


class Picture:
    """Reads the events in order and keeps one table. Table and place change in one transaction."""
    def __init__(self, table, count_cancelled):
        self.table, self.count_cancelled = table, count_cancelled
        db.execute(f"CREATE TABLE {table} (dish text PRIMARY KEY, sold int)")
        db.execute("INSERT INTO place VALUES (%s, 0)", (table,))

    def place(self):
        return db.execute("SELECT nr FROM place WHERE reader = %s", (self.table,)).fetchone()[0]

    def catch_up(self, at_most=1000):
        with db.transaction():
            rows = db.execute("SELECT nr, type, data FROM event WHERE nr > %s ORDER BY nr LIMIT %s", (self.place(), at_most)).fetchall()
            for nr, kind, data in rows:
                change = {"Ordered": 1, "Cancelled": 0 if self.count_cancelled else -1}[kind]
                db.execute(f"INSERT INTO {self.table} VALUES (%s, %s) ON CONFLICT (dish) DO UPDATE SET sold = {self.table}.sold + %s",
                           (data["dish"], change, change))
            if rows:
                db.execute("UPDATE place SET nr = %s WHERE reader = %s", (rows[-1][0], self.table))
        return len(rows)

    def show(self):
        return dict(db.execute(f"SELECT dish, sold FROM {self.table} ORDER BY dish").fetchall())


sales = Picture("sales", count_cancelled=True)              # the programmer forgot that orders can be cancelled
for dish in ("dosa", "idli", "dosa", "vada", "dosa"):
    happened("Ordered", dish=dish)
happened("Cancelled", dish="dosa")
sales.catch_up()
print("picture:", sales.show())

mine = happened("Ordered", dish="idli")
print(f"my order is event {mine}, the picture is at {sales.place()}:", sales.show())
while sales.place() < mine:                                  # wait until the picture has seen my own change
    sales.catch_up(at_most=1)
print(f"after waiting, the picture is at {sales.place()}:", sales.show())

better = Picture("sales_v2", count_cancelled=False)          # a new table beside the old one
rounds = 0
while better.catch_up(at_most=3):
    rounds += 1
print(f"painted again in {rounds} rounds:", better.show())
db.execute("BEGIN")
db.execute("DROP TABLE sales")
db.execute("ALTER TABLE sales_v2 RENAME TO sales")
db.execute("COMMIT")
print("readers now see:", dict(db.execute("SELECT dish, sold FROM sales ORDER BY dish").fetchall()))
