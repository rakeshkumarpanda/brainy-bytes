# 3.1 Database basics for design
# Program "rules.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The database refuses rows that break the rules of the tables. We try one good order and four bad ones.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("""
    CREATE TABLE customer (
        id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        name  text NOT NULL,
        email text NOT NULL UNIQUE
    )""")
db.execute("""
    CREATE TABLE orders (
        id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        customer_id bigint NOT NULL REFERENCES customer (id),
        amount      integer NOT NULL CHECK (amount > 0)
    )""")
db.execute("INSERT INTO customer (name, email) VALUES ('Asha', 'asha@shop.example')")

tries = [
    ("a normal order",            "INSERT INTO orders (customer_id, amount) VALUES (1, 450)"),
    ("same email again",          "INSERT INTO customer (name, email) VALUES ('Asha K', 'asha@shop.example')"),
    ("order of nobody",           "INSERT INTO orders (customer_id, amount) VALUES (77, 450)"),
    ("negative amount",           "INSERT INTO orders (customer_id, amount) VALUES (1, -5)"),
    ("delete a buyer in use",     "DELETE FROM customer WHERE id = 1"),
]
for name, sql in tries:
    try:
        db.execute(sql)
        print(f"{name:22s} accepted")
    except psycopg.Error as e:
        print(f"{name:22s} refused  {e.sqlstate}  {e.diag.message_primary}")
print("customers:", db.execute("SELECT count(*) FROM customer").fetchone()[0],
      " orders:", db.execute("SELECT count(*) FROM orders").fetchone()[0])
