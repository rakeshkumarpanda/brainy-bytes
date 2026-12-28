# 3.1 Database basics for design
# Program "find_one.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Find one customer among a million, first without an index on the email, then with one.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("SET max_parallel_workers_per_gather = 0")       # one worker, so the plan is easy to read
db.execute("CREATE TABLE customer (id bigint PRIMARY KEY, email text NOT NULL, city text NOT NULL)")
db.execute("""INSERT INTO customer
              SELECT n, 'user' || n || '@shop.example', 'city ' || n % 500 FROM generate_series(1, 1000000) AS n""")
db.execute("VACUUM ANALYZE customer")


def pages_read(sql):
    plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql).fetchone()[0][0]["Plan"]
    return plan["Node Type"], plan["Shared Hit Blocks"] + plan["Shared Read Blocks"]


def table_pages(name):
    return db.execute("SELECT pg_relation_size(%s) / 8192", (name,)).fetchone()[0]


QUERY = "SELECT * FROM customer WHERE email = 'user777777@shop.example'"
print(f"the table has 1,000,000 rows in {table_pages('customer'):,} pages of 8 KB")
print("without an index:  %s, %s pages read" % (pages_read(QUERY)[0], f"{pages_read(QUERY)[1]:,}"))

db.execute("CREATE UNIQUE INDEX customer_email ON customer (email)")
print("with an index:     %s, %s pages read" % pages_read(QUERY))

db.execute("CREATE EXTENSION pageinspect")                  # lets us look inside the index
root, level = db.execute("SELECT root, level FROM bt_metap('customer_email')").fetchone()
print(f"the index has {table_pages('customer_email'):,} pages in {level + 1} levels")
print("entries in the root page:", db.execute("SELECT count(*) FROM bt_page_items('customer_email', %s)", (root,)).fetchone()[0])
for sql in ("SELECT * FROM customer WHERE email LIKE '%777777%'", "SELECT * FROM customer WHERE upper(email) = 'USER777777@SHOP.EXAMPLE'"):
    print("cannot use it:", sql.split("WHERE ")[1][:28], "->", pages_read(sql)[0])
