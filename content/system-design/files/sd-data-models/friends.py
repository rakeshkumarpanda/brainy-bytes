# 3.2 Choosing a data model
# Program "friends.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Friends of friends in Postgres: a table of edges and a query that calls itself.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE knows (a bigint, b bigint, PRIMARY KEY (a, b))")
PEOPLE, FRIENDS = 100000, 20
# everybody gets 20 friends, spread over the whole network by a simple formula
db.execute("""INSERT INTO knows SELECT p, (p * 31 + k * 7919 + p * k) %% %s + 1
              FROM generate_series(1, %s) p, generate_series(1, %s) k ON CONFLICT DO NOTHING""", (PEOPLE, PEOPLE, FRIENDS))
db.execute("VACUUM ANALYZE knows")

QUERY = """
WITH RECURSIVE reach (person, hops) AS (
    SELECT 1::bigint, 0
  UNION                                     -- UNION drops duplicates, so a pair is followed once
    SELECT k.b, r.hops + 1 FROM reach r JOIN knows k ON k.a = r.person WHERE r.hops < {depth}
)
SELECT count(DISTINCT person) - 1 FROM reach"""

for depth in (1, 2, 3, 4):
    plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + QUERY.format(depth=depth)).fetchone()[0][0]["Plan"]
    found = db.execute(QUERY.format(depth=depth)).fetchone()[0]
    print(f"up to {depth} hops: {found:7,} people reached, {plan['Shared Hit Blocks'] + plan['Shared Read Blocks']:9,} page reads")
