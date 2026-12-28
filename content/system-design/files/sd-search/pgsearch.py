# 2.7 Search and typeahead
# Program "pgsearch.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# 60,000 product texts in a real Postgres. How many pages of 8 KB must be read to find one word?
import json
import os
import random

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True, client_encoding="utf8")
random.seed(5)
vocabulary = [a + b for a in ("lum", "tor", "vek", "san", "mil", "dra", "pon", "kel", "bri", "zug")
              for b in ("a", "io", "en", "ur", "ix", "ola", "eth", "und", "ist", "ay")]
db.execute("CREATE TABLE product (id int PRIMARY KEY, text text)")
with db.cursor().copy("COPY product FROM STDIN") as copy:
    for i in range(60_000):
        text = " ".join(random.choices(vocabulary, k=25))
        if i % 1000 == 7:
            text += " teapots"                               # 60 of them sell teapots
        copy.write_row((i, text))
db.execute("ALTER TABLE product ADD COLUMN words tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED")
db.execute("VACUUM FULL ANALYZE product")


def explain(title, query):
    plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query).fetchone()[0][0]["Plan"]
    kinds, todo = [], [plan]
    while todo:
        node = todo.pop()
        kinds.append(node["Node Type"])
        todo += node.get("Plans", [])
    pages = plan["Shared Hit Blocks"] + plan["Shared Read Blocks"]
    print(f"{title:28s} rows {plan['Actual Rows']:3.0f}   pages read {pages:5d}   {kinds[-1]}")


db.execute("SET max_parallel_workers_per_gather = 0")
explain("LIKE '%teapot%'", "SELECT id FROM product WHERE text LIKE '%teapot%'")
MATCH = "SELECT id FROM product WHERE words @@ to_tsquery('english', 'teapot')"
explain("word match, no index", MATCH)
db.execute("CREATE INDEX product_words ON product USING gin (words)")
db.execute("ANALYZE product")
explain("word match, inverted index", MATCH)

print(db.execute("SELECT to_tsvector('english', 'The runners were running past two Teapots')").fetchone()[0])
print(db.execute("""SELECT to_tsvector('english', 'red red red scarf') @@ to_tsquery('english', 'red & teapot'),
                           to_tsvector('english', 'a red teapot') @@ phraseto_tsquery('english', 'teapot red')""").fetchone())
