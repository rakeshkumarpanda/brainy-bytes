# 3.2 Choosing a data model
# Program "one_document.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The same profile stored as rows in four tables and as one JSON document. We count pages and compare a change.
import json
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE person (id bigint PRIMARY KEY, name text)")
for part in ("job", "school", "link"):
    db.execute(f"CREATE TABLE {part} (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, person_id bigint, label text)")
db.execute("CREATE TABLE profile (id bigint PRIMARY KEY, doc jsonb)")

PEOPLE = 20000
db.execute("INSERT INTO person SELECT n, 'person ' || n FROM generate_series(1, %s) n", (PEOPLE,))
for part, many in (("job", 5), ("school", 2), ("link", 3)):
    # written in the order of time, so the rows of one person end up in different pages
    db.execute(f"INSERT INTO {part} (person_id, label) SELECT p, '{part} ' || k || ' at company ' || p %% 100 "
               f"FROM generate_series(1, %s) k, generate_series(1, %s) p", (many, PEOPLE))
    db.execute(f"CREATE INDEX ON {part} (person_id)")
db.execute("""INSERT INTO profile SELECT p.id, jsonb_build_object('name', p.name,
    'jobs',    (SELECT jsonb_agg(label) FROM job    WHERE person_id = p.id),
    'schools', (SELECT jsonb_agg(label) FROM school WHERE person_id = p.id),
    'links',   (SELECT jsonb_agg(label) FROM link   WHERE person_id = p.id)) FROM person p""")
db.execute("VACUUM ANALYZE")


def pages(sql):
    top = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql).fetchone()[0][0]["Plan"]
    return top["Shared Hit Blocks"] + top["Shared Read Blocks"]


who = 777
tables = [f"SELECT label FROM {part} WHERE person_id = {who}" for part in ("job", "school", "link")]
print("whole profile from 4 tables: ", pages(f"SELECT * FROM person WHERE id = {who}") + sum(map(pages, tables)), "pages")
print("whole profile as a document: ", pages(f"SELECT doc FROM profile WHERE id = {who}"), "pages")

doc = db.execute("SELECT doc FROM profile WHERE id = %s", (who,)).fetchone()[0]
print("the document:", json.dumps(doc)[:88], "...")

db.execute("CREATE TABLE company (id bigint PRIMARY KEY, name text)")
db.execute("INSERT INTO company VALUES (77, 'company 77')")
a = db.execute("UPDATE company SET name = 'Lotus Labs' WHERE id = 77").rowcount
b = db.execute("""UPDATE profile SET doc = replace(doc::text, 'company 77"', 'Lotus Labs"')::jsonb
                  WHERE doc::text LIKE '%company 77"%'""").rowcount
print(f"rename one company: {a} row in a company table, {b} documents when the name is copied into each profile")
