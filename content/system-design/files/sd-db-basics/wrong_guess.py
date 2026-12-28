# 3.1 Database basics for design
# Program "wrong_guess.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The planner chooses by estimates. We give it old statistics, look at its guess, then refresh them.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("SET max_parallel_workers_per_gather = 0")
db.execute("CREATE TABLE customer (id bigint PRIMARY KEY, name text)")
db.execute("INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 50000) AS n")
db.execute("CREATE TABLE job (id bigint PRIMARY KEY, customer_id bigint, state text) WITH (autovacuum_enabled = false)")
db.execute("CREATE INDEX job_state ON job (state)")
db.execute("INSERT INTO job SELECT n, n % 50000 + 1, 'done' FROM generate_series(1, 200000) AS n")
db.execute("ANALYZE customer")
db.execute("ANALYZE job")                                   # statistics: every job is done
db.execute("UPDATE job SET state = 'waiting' WHERE id <= 60000")      # then the world changes

QUERY = "SELECT count(c.name) FROM job j JOIN customer c ON c.id = j.customer_id WHERE j.state = 'waiting'"


def walk(node, depth=0):
    pages = node["Shared Hit Blocks"] + node["Shared Read Blocks"]
    name = node["Node Type"] + (" on " + node["Relation Name"] if "Relation Name" in node else "")
    if depth:
        print(f"  {'  ' * depth}{name:<{34 - 2 * depth}s} guessed {node['Plan Rows']:>6,} rows, got {node['Actual Rows'] * node['Actual Loops']:>6,}, pages {pages:>7,}")
    for child in node.get("Plans", []):
        walk(child, depth + 1)


for label in ("old statistics", "after ANALYZE job"):
    print(label)
    walk(db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + QUERY).fetchone()[0][0]["Plan"])
    db.execute("ANALYZE job")
