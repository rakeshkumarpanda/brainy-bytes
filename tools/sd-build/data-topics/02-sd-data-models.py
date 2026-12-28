# Data and storage 3.2: choosing a data model by the questions that are asked. Relational, document, key and value, wide
# column, graph and time series. Programs run on a real Postgres 16 and a real Redis. Checked against the PostgreSQL 16
# documentation source json.sgml (jsonb is a decomposed binary format, does not keep the order of keys or duplicates,
# can be indexed), the Apache Cassandra documentation source data-modeling/intro.adoc (query driven modelling, no joins,
# one table per query, partition key and clustering keys), the DynamoDB developer guide "NoSQL design for DynamoDB" (do
# not design the schema before you know the questions), Discord's posts of 13 January 2017 (first MongoDB, about 100
# million messages no longer fit in RAM, key ((channel_id, bucket), message_id), about 10 days in a bucket, 100 MB
# partitions) and 6 March 2023 (177 Cassandra nodes in early 2022, 72 ScyllaDB nodes, hot partitions, p99 of reading
# history from 40 to 125 ms down to 15 ms), and Pelkonen and others, "Gorilla", PVLDB 8(12), 2015 (delta of deltas, about
# 96 percent of time stamps in one bit, 1.37 bytes per point, 12 times smaller). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, pg, redis, story, field, cfg, setup, lab, tmpl

chapter('sd-data-models')
K = Kit()

K.code('questions', r'''
# The questions of one product with their rates. Which ones does each model answer with a single lookup?
questions = [
    # name                               per second   can be answered by
    ("open one profile by its id",           4_000, {"document", "key value", "tables"}),
    ("log in: find a person by email",         300, {"tables"}),
    ("change the name of a company",             1, {"tables"}),
    ("all people of one company",               50, {"tables"}),
    ("friends of the friends of a person",      20, {"graph"}),
]
total = sum(rate for _, rate, _ in questions)
for model in ("key value", "document", "tables", "graph"):
    good = [(name, rate) for name, rate, models in questions if model in models]
    share = sum(rate for _, rate in good) / total
    print(f"{model:10s} answers {len(good)} of {len(questions)} questions directly, {share:.1%} of the traffic")
''')

K.code('partitions', r'''
# A tiny wide column table: a hash of the partition key picks the machine, the rows inside stay sorted.
from bisect import insort

MACHINES = 3

def machine_of(key):                        # a simple hash, so that every run gives the same result
    h = 7
    for letter in str(key):
        h = (h * 31 + ord(letter)) % 9973
    return h % MACHINES

store = [{} for _ in range(MACHINES)]       # machine -> partition key -> sorted rows

def insert(channel, day, hour, text):
    key = (channel, day)                    # the partition key
    rows = store[machine_of(key)].setdefault(key, [])
    insort(rows, (hour, text))              # hour is the clustering key

def newest(channel, day, n):
    key = (channel, day)
    rows = store[machine_of(key)].get(key, [])
    return rows[-n:][::-1]                  # one machine, one partition, the last rows

insert("family", 1, 9, "good morning")
insert("work", 1, 10, "meeting at noon")
insert("family", 1, 12, "lunch is ready")
insert("family", 1, 11, "a late message")
insert("family", 2, 8, "new day")

print("newest two of family on day 1:", newest("family", 1, 2))
for i, partitions in enumerate(store, 1):
    print("machine", i, "holds", {key: len(rows) for key, rows in partitions.items()})

wanted = "lunch is ready"
looked = sum(len(rows) for partitions in store for rows in partitions.values())
print(f"who wrote '{wanted}'? no key given, so all {looked} rows on all {MACHINES} machines must be read")
''')

ONE_DOC = r'''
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
'''

JSONB = r'''
CREATE TABLE product (
    id    bigint PRIMARY KEY,
    name  text    NOT NULL,
    price integer NOT NULL CHECK (price > 0),
    extra jsonb   NOT NULL DEFAULT '{}'            -- what differs from product to product
);
INSERT INTO product VALUES
    (1, 'T shirt', 500,  '{"size": "M", "colour": "blue"}'),
    (2, 'Lamp',    1200, '{"watt": 9, "socket": "E27"}'),
    (3, 'T shirt', 550,  '{"size": "L", "colour": "blue", "organic": true}'),
    (4, 'Cap',     300,  '{"color": "blue"}');

-- Everything blue. The arrow ->> takes one field out of the document as text.
SELECT id, name, extra ->> 'size' AS size FROM product WHERE extra ->> 'colour' = 'blue' ORDER BY id;

-- The same question with @>, which means: the left document contains the right one. A GIN index can answer it.
CREATE INDEX product_extra ON product USING gin (extra);
SELECT id FROM product WHERE extra @> '{"colour": "blue"}' ORDER BY id;

-- Who is missing, and why?
SELECT id, name, extra FROM product WHERE NOT extra ? 'colour' ORDER BY id;
'''

BASKET = r'''
# Three jobs for a key value store: a session that expires, a basket, and a list of best sellers. On a real Redis.
import json
import os
import time

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)

# 1. A session: one key, one value, and a time to live
r.set("session:ab12", json.dumps({"user": 7, "name": "Asha"}), px=300)      # 300 milliseconds
print("session now:       ", r.get("session:ab12"))
time.sleep(0.4)
print("after 0.4 seconds: ", r.get("session:ab12"))

# 2. A basket: a hash, so that one item can change without rewriting the others
r.hset("basket:7", mapping={"book:10": 1, "book:11": 2})
r.hincrby("basket:7", "book:10", 1)
print("basket of user 7:  ", r.hgetall("basket:7"))

# 3. Best sellers: a sorted set keeps its members in order of their score
for book, sold in (("Dune", 41), ("Emma", 17), ("The Hobbit", 63), ("Dune", 5)):
    r.zincrby("sold:2026-12", sold, book)
print("top two:           ", r.zrevrange("sold:2026-12", 0, 1, withscores=True))

# 4. The question that this model cannot answer directly
for u in range(100, 1100):
    r.hset(f"basket:{u}", mapping={f"book:{u % 40}": 1})
asked = found = 0
for key in r.scan_iter("basket:*", count=500):
    asked += 1
    found += r.hexists(key, "book:10")
print(f"who has book 10 in the basket? looked into {asked:,} baskets to find {found}")
'''

FRIENDS = r'''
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
'''

METRICS = r'''
# One day of measurements of 100 sensors, one point every 10 seconds, in Postgres.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("SET max_parallel_workers_per_gather = 0")
db.execute("""CREATE TABLE point (at timestamptz NOT NULL, sensor integer NOT NULL, celsius real NOT NULL)
              PARTITION BY RANGE (at)""")
for h in range(24):                                          # one partition for each hour
    db.execute(f"""CREATE TABLE point_{h:02d} PARTITION OF point
                   FOR VALUES FROM ('2026-12-01 00:00+00'::timestamptz + interval '{h} hours')
                   TO ('2026-12-01 00:00+00'::timestamptz + interval '{h + 1} hours')""")
db.execute("""INSERT INTO point SELECT t, s, 20 + s % 10 + extract(hour FROM t AT TIME ZONE 'UTC') / 4
              FROM generate_series('2026-12-01 00:00+00'::timestamptz, '2026-12-01 23:59:50+00', interval '10 seconds') t,
                   generate_series(1, 100) s""")
db.execute("VACUUM ANALYZE point")
rows = db.execute("SELECT count(*) FROM point").fetchone()[0]
size = int(db.execute("SELECT sum(pg_relation_size(inhrelid)) FROM pg_inherits WHERE inhparent = 'point'::regclass").fetchone()[0])
print(f"raw points: {rows:,} rows, {size / 1e6:.0f} MB, {size / rows:.0f} bytes for each point")

plan = db.execute("""EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT avg(celsius) FROM point
                     WHERE at >= '2026-12-01 22:00+00' AND at < '2026-12-01 23:00+00' AND sensor = 7""").fetchone()[0][0]["Plan"]
print(f"one hour of one sensor: {plan['Shared Hit Blocks'] + plan['Shared Read Blocks']:,} of {size // 8192:,} pages, the other hours are skipped")

db.execute("""CREATE TABLE per_minute AS SELECT date_trunc('minute', at) AS minute, sensor, count(*) AS n,
              min(celsius) AS low, max(celsius) AS high, sum(celsius) AS total FROM point GROUP BY 1, 2""")
rows2, size2 = db.execute("SELECT count(*), pg_relation_size('per_minute') FROM per_minute").fetchone()
print(f"one row per minute: {rows2:,} rows, {size2 / 1e6:.0f} MB")

a = db.execute("SELECT avg(celsius)::numeric(8,4) FROM point WHERE sensor = 7").fetchone()[0]
b = db.execute("SELECT (sum(total) / sum(n))::numeric(8,4) FROM per_minute WHERE sensor = 7").fetchone()[0]
print(f"average of the day for sensor 7: {a} from the raw points, {b} from the minutes")

db.execute("DROP TABLE point_00")                            # retention: the oldest hour goes at once
print(f"after dropping the first hour: {db.execute('SELECT count(*) FROM point').fetchone()[0]:,} rows")
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('questions', 'Begin with the questions, not with the data', f'''
<h3>Two kitchens with the same knives</h3>
<p>Two families move into flats with the same kitchen, and each owns the same pots, plates and spices. A year later the kitchens look quite different. In the first one, coffee, cups and spoons stand side by side next to the kettle, because somebody makes coffee ten times a day. In the second one all the spices stand by the stove, sorted by letter, because that family cooks from recipes. Neither kitchen is the right one. Each is arranged around what happens in it.</p>
<p>A data model is such an arrangement. The pots and spices are your data: people, orders, messages. The cupboards are the shapes that a database offers. What the family does every day is the list of questions that your program will ask. The same facts can stand in rows and tables, in documents, under simple keys, in wide partitions or as a network of points and lines. Which one is good cannot be seen from the facts. It can only be seen from the questions. The picture has a weak side as well. A kitchen can be rearranged on a Sunday. Moving a billion rows into another shape takes months, as you will see in this chapter, and so it pays to think before.</p>
<h3>What happens when the data comes first</h3>
<p>A common way to begin goes like this. The team writes down everything it knows about a customer, about a product, about an order. Then somebody picks a database that he has read about, and the lists are poured into it. Only then the pages are built. Now it turns out that the start page needs the ten newest orders of all friends, and that no arrangement of the stored data gives this answer without reading nearly everything.</p>
<p>Let us put numbers to it. There are 5 million orders. The page needs 10 of them. If the store has no path to these ten, it reads 5 million rows to show 10, for every visitor. A faster machine makes this three times better. The right path makes it a hundred thousand times better. No later repair gives you as much as the right model at the start.</p>
<h3>Write the questions down</h3>
<p>So we begin with the other list. In the language of the trade each entry is called an access pattern. It says who asks, what is given, what is wanted, how often, and how fresh the answer must be. Given an id, I want the whole profile, 4,000 times per second. Given an email address, I want the id and the password hash, 300 times per second. Given a company, I want all its people, 50 times per second.</p>
<p>Two words in this list decide the most. The first is given. Whatever is given must be the beginning of a path in the store, a key or an index. The second is how often. A question that comes 4,000 times per second deserves its own arrangement. A question that comes once a month from the bookkeeping department can read the whole store at night.</p>
{tmpl('the list of questions, filled in for a network of professionals', """who asks        given             wanted                         how often      how fresh
profile page    person id         name, jobs, schools, links     4,000 per s    a minute old is fine
sign in         email             person id, password hash       300 per s      exact
company page    company id        its people, newest first       50 per s       a minute old is fine
suggestions     person id         friends of friends             20 per s       a day old is fine
admin           company id        change its name                1 per s        everybody sees it soon
bookkeeping     month             paid invoices                  1 per month    exact, may take an hour""")}
<p>The makers of such systems say the same. The guide to DynamoDB, a large key and value store of Amazon, tells its readers that they should not start designing the schema until they know the questions it will need to answer. The guide to Cassandra calls this query driven modelling. Relational databases are more forgiving, and that is one of their greatest strengths: you can store the facts cleanly first and add an index when a new question comes.</p>
<h3>Counting which model fits</h3>
<p>The next program takes our list and asks, for each kind of store, which questions it can answer with a direct path. The table inside the program is a simplification. It says which model has a natural path, and not that the others can never do it.</p>
{run('questions')}
<p>Look at the first line. A key and value store answers only one of the five questions, and this one question makes up 91.5 percent of the traffic. The tables answer four of five and 99.5 percent of the traffic. The graph answers a single question that hardly anybody asks. So if you count questions, the tables win, and if you count requests, the simplest store is nearly as good. This tension is the subject of the chapter. Change the rate of the last question from 20 to 20,000, as in a product whose main page shows friends of friends, and the graph suddenly carries most of the traffic.</p>
<h3>Six shapes in one glance</h3>
<p>Before we visit them one by one, here is the map. In a relational model the facts stand in tables, each fact once, and are joined when somebody asks. In a document model, everything that is read together is stored together in one nested piece. A key and value store is a huge cloakroom. You hand over a ticket and get your coat, and nothing else is possible. A wide column store keeps long sorted lists, each list on one machine. A graph stores the connections as the main thing. A time series store expects points that arrive in order of time and are asked for by ranges.</p>
{table(['Model', 'You give', 'You get', 'Typical systems'], [
    ['Relational', 'Any condition on columns', 'Rows, joined from several tables', 'Postgres, MySQL, SQL Server'],
    ['Document', 'An id, or a field inside with an index', 'One nested document', 'MongoDB, or JSONB in Postgres'],
    ['Key and value', 'The exact key', 'The value', 'Redis, DynamoDB used simply, etcd'],
    ['Wide column', 'The partition key and a range', 'A sorted piece of one partition', 'Cassandra, ScyllaDB, HBase, Bigtable'],
    ['Graph', 'A starting point and a pattern', 'Paths and neighbours', 'Neo4j, or recursive SQL'],
    ['Time series', 'A series and a range of time', 'Points, or averages over them', 'Prometheus, TimescaleDB, InfluxDB']])}
<p>Do not read this table as a menu from which each project orders one dish. Most products need exactly one of the lines, the first one, for a long time. The other five are answers to particular pains, and each of the following lessons begins with the pain.</p>
<h3>The cost of a clear decision</h3>
<p>A model that is shaped around today's questions fits badly to tomorrow's. That is its price, and you should say it aloud when you choose. The more a store gives you for one question, the less it gives you for all the others. You notice the price later by a certain kind of code: programs that read whole collections in order to filter them, nightly jobs that build a second copy in another order, and the sentence that this report is not possible.</p>
<h3>There is no store without a schema</h3>
<p>Some systems are advertised as free of a schema, that is, without a fixed description of the data. It sounds like freedom. But the program that reads the data must still know that the price is under the name price and is a number. The description has only moved from the database into the code, where it is harder to see. People call this schema on read. The relational way, in which the database checks each value when it is written, is schema on write. Both have a schema. The question is only who notices the mistake, and when.</p>
<p>In short: write down what is asked, how often, and what is given. The shape of the data follows from that list.</p>
''', kw=['data model', 'access pattern', 'schema on read', 'schema on write', 'relational', 'document', 'key value', 'wide column', 'graph', 'time series'])

K.lesson('document', 'Tables or documents', f'''
<h3>The folder and the card index</h3>
<p>An old doctor keeps one folder for each patient. In it are the address, all visits, all X rays and the letters from the hospital. When Mrs Rao comes in, he takes one folder from the shelf and has everything. The library next door works with a card index. One drawer for books, one for readers, one for loans, and every card points to others by number. To find out what Mrs Rao has borrowed, the librarian opens three drawers.</p>
<p>The doctor is quick with a question about one patient. Then a medicine is withdrawn, and he wants to know who takes it. He has to open every folder. For the librarian the corresponding question, who has borrowed this book, is one walk to one drawer. The folder is a document. The drawers are tables. The visits inside the folder are nested data, and the numbers on the cards are foreign keys. In one respect the picture is unfair to documents. A document database can keep a register for things inside the folders, so not every question of this kind means opening all of them.</p>
<h3>Where the tables hurt</h3>
<p>Think of the profile page in a network for professionals. It shows a name, five jobs, two schools and three links. In tables these are four queries, or one with three joins, and the rows of one person are scattered. The five jobs were written in five different years, so they lie in five different pages of the table. The program then puts the pieces together into one nested object, because that is what the page needs. Every program that stores such objects in tables does this translation again and again. The mismatch between objects in the program and rows in the database is called the impedance mismatch, a term borrowed from electricity.</p>
<p>A document removes it. The whole profile is one piece of JSON, a text format with names and values that can be nested. It is stored as one piece, read as one piece, and it already has the shape of the page. The data is kept together, and this is called locality.</p>
<h3>Where the documents hurt</h3>
<p>Now look at the company. In the document of Asha stands: company, Lotus. In 199 other documents stands Lotus as well. One day the company calls itself Lotus Labs. In tables it is one row. With documents, a job must find and change 200 of them, and while it is running, some pages show the old name and some the new one. We met this trap in the last chapter. A fact that is stored many times can contradict itself.</p>
<p>You could store the number of the company in the document instead of the name. Then the name exists once, and the page has to fetch each company in a second step. That is a join, only that now your program does it, over the network. So the honest question is not whether documents are modern. It is this. Do the things inside the document belong to it alone, like the visits of a patient, or do they have a life of their own, like a company.</p>
{viz('sddocrel')}
<p>Compare the first two runs. The profile of Asha needed five stops in the tables and one stop as a document. In the third run the picture turned around. The rename was one change in the tables, and with documents all four folders were opened and three were rewritten. In the last run every document was opened to find two people. Nobody has cheated here. The same facts, the same questions, and the winner changes with the question.</p>
<h3>Counting it on a real server</h3>
<p>The next program stores 20,000 people in both ways, in the same Postgres. The tables are filled in the order of time, first everybody's first job, then everybody's second one, as it happens in real life. Then it reads one profile in both ways and counts the pages. At the end a company is renamed.</p>
{pg('one_document', ONE_DOC, {15: 'Five jobs, two schools and three links for each person.', 19: 'The foreign keys have an index, so the comparison is fair.', 20: 'The same facts, put together into one JSON document for each person.', 27: 'We count the pages that the query touched, as in the last chapter.', 42: 'With a table of companies the name stands in one row.', 43: 'In the documents every copy has to be found and rewritten.'}, why='It creates 20,000 people in two shapes.')}
<p>The profile from the tables touched 22 pages and the document 3. The index accounts for part of the 22, two or three pages for each of the four lookups, and the rest are the scattered rows. The document needed two pages of its index and one page of the table. Seven times fewer pages for a question that comes 4,000 times per second is a good reason. The last line shows the bill. One row against 200 documents for a change of name. If you change the program so that companies have 5,000 people each, the first number stays 1 and the second one becomes 5,000.</p>
<h3>Having both</h3>
<p>You do not have to choose one religion for the whole system. Postgres has a type called jsonb that stores a JSON document in a column. It is kept in a binary form that has been taken apart already, so that single fields can be read and indexed. MongoDB on the other side can join collections with a step called lookup. The two worlds have moved towards each other, and the question is asked for each piece of data and no longer for each database.</p>
<p>A good use is the part that differs from row to row. A shop sells shirts with a size and lamps with a socket. The name and the price are common to all, so they are columns with rules. The rest goes into a document. The next listing does this, and it has a small accident built in.</p>
{pg('jsonb', JSONB, {5: 'Everything that only some products have goes in here.', 11: 'Look closely at the name of this field.', 14: 'Read one field out of the document.', 17: 'GIN is an index for values that contain many parts, such as documents and lists.', 21: 'The question mark asks whether a field with this name exists.'}, why='It is plain SQL and runs with psql.')}
<p>Two blue shirts came back, and the blue cap did not. Its document says color, in the American spelling, and all the others say colour. No error appeared when the cap was stored. The column price would have refused a wrong value at once, and the document accepted whatever it was given. The last query finds the cap, together with the lamp, which rightly has no colour. This is what schema on read means in daily work. The mistake is found months later, by a customer who misses a cap. If a field is used in a search or in a calculation, it has earned a column of its own, or at least a CHECK.</p>
<h3>Inside the document</h3>
<p>A document is usually written as a whole. If you change the telephone number in a profile of 200 KB, the database writes 200 KB, or at least a new version of the entire row. Two programs that change different fields of the same document at the same time are changing the same thing, and one of them may win over the other. And lists inside documents grow. The comments under a popular post, all in one document, make it larger with each comment, until reading the post means reading 10,000 comments. MongoDB has a hard limit of 16 megabytes for one document, and long before that it is slow.</p>
{field('documents', [
    ['A document grows with every event', 'Move the growing list into its own table or collection, one row for each entry'],
    ['A field has three spellings', 'Validate when writing, with a CHECK or a JSON schema, and clean up once'],
    ['A name must be changed in 40,000 documents', 'It is a fact of its own. Store its id, or accept a background job and old names for a while'],
    ['Two users overwrite each other', 'Update single fields, or use a version number in the document']])}
<h3>Documents are not the fast ones and tables the slow ones</h3>
<p>The belief comes from the profile page, where it is true. For a list of the names of 50 people the document store reads 50 complete profiles to pick out 50 names. The table reads one or two pages. Speed comes from storing together what is read together, and both models can do that well or badly.</p>
<p>To choose, look at the lines between the things. If your data is a set of trees, each one belonging to one owner and read as a whole, documents are natural. If the things point to each other in all directions, tables are. If you do not know yet, take tables, since they forgive you more, and put a jsonb column where the shape is truly open.</p>
''', kw=['document', 'JSON', 'jsonb', 'MongoDB', 'locality', 'impedance mismatch', 'embedding', 'GIN index', 'schema on read'])

K.lesson('kv', 'Key and value: the cloakroom', f'''
<h3>Ticket number 88</h3>
<p>At the theatre you hand your coat over the counter and receive a ticket, number 88. After the play you give the ticket back, and the coat is in your hands in five seconds. The woman at the counter does not know whether it is blue or whether there is a wallet in it. She does not need to. Hook 88, coat, good evening. That is why she can serve four hundred people in ten minutes.</p>
<p>Now a man comes without a ticket. It was a blue coat, he says. She has to walk along all four hundred hooks. The cloakroom is not badly organised. It is organised for one question and for nothing else.</p>
<p>A key and value store is this cloakroom. The ticket is the key, the hook is the place that the key leads to, and the coat is the value, which can be anything: a number, a text, a picture, a document. The store does not look inside. One thing is different. You choose the number on the ticket yourself, and choosing it well is the entire art of this model.</p>
<h3>Why anyone would give up so much</h3>
<p>A relational database can do everything that such a store can do. So why take something that can do less. Because promising less makes other things easy.</p>
<p>If every request names exactly one key, the store can put the key through a hash function, a small calculation that turns any text into a number, and go straight to the place. No tree, no planner, no join. If the data does not fit on one machine, the keys are divided among ten machines by the same calculation, and every request still goes to just one of them. No request ever needs two machines, so ten machines do ten times the work. This is the reason why the largest shops keep their baskets in such stores. In a relational database, a query may touch rows on any machine, and dividing it is hard, as the chapter on sharding shows.</p>
<h3>The key is the design</h3>
<p>Because the key is the only door, all the thinking goes into its name. Suppose you want to store sessions, baskets and daily counters. Then the keys could be session:ab12, basket:7 and sold:2026-12. The part before the colon says what kind of thing it is. The rest is exactly what the program will know when it comes back to ask.</p>
<p>That last sentence is the rule. When the browser returns, it brings a cookie with ab12 in it, so this must be in the key. When the basket page opens, the program knows the user number 7. If a page knows only the email address and the store is keyed by the user number, then you need a second entry: email:asha@shop.example, with the value 7. This is an index that you build and maintain by hand. If the email address changes, two entries must change, and if the program crashes in between, they contradict each other.</p>
<h3>Three jobs on a real Redis</h3>
<p>Redis is a key and value store that keeps its data in memory. It adds something useful to the plain model. The value can have a type, for example a hash, which is a small table of fields, or a sorted set, which is a list that stays in order of a score. The program uses it for a session, a basket and a list of best sellers. Then it asks a question for which the cloakroom has no hook.</p>
{redis('basket', BASKET, {11: 'px sets the time to live in milliseconds. After that Redis removes the key by itself.', 13: 'Wait until the time is over, then ask again.', 17: 'A hash holds several fields under one key.', 18: 'Only this field changes, and Redis does it in one step, so two clicks cannot get in each other\u2019s way.', 23: 'Add to the score of a member. The set stays sorted all the time.', 30: 'Walk through all keys that begin with basket, in portions.'}, why='It uses several data types of a real Redis server.')}
<p>The session was there, and after its 300 milliseconds it was gone without anybody deleting it. This is called a time to live, TTL, and it is one of the best reasons for such a store, since old sessions would pile up otherwise. The basket shows 2 copies of book 10. It began with 1, and the increment added one without reading the basket first. You remember the lost update of the last chapter. A store that can calculate by itself avoids it. The best sellers came back in order, with 63 and 46, where Dune was counted twice, 41 + 5.</p>
<p>The last line is the man without a ticket. To find out who has book 10 in the basket, the program looked into 1,001 baskets and found 26. With a million baskets it would look into a million. If the shop really needs this answer, it must keep a second entry for each book with all the users, and update it with each click. The question should have been on the list before the keys were chosen.</p>
<h3>How the value is found</h3>
<p>Inside Redis there is a hash table in memory. The key becomes a number, the number becomes a place in an array, and there is the address of the value. The number of steps does not depend on how many keys there are. Stores on disk use the structures of the next chapter, either a hash table in memory that points into a file, or a sorted tree of files. The sorted ones can do one more thing. They can walk through neighbouring keys. If the keys are order:7:2026-12-01 and order:7:2026-12-02, then all orders of user 7 lie side by side, and a range from order:7: onward returns them. This small extension leads directly to the wide column model of the next lesson.</p>
<h3>Where it goes wrong</h3>
<p>Three things go wrong often. The first is a hot key. A million people look at the same product, all of them ask for the same key, and the key lives on one machine. Dividing the data among more machines does not help. The second is a large value. If a basket is stored as one JSON text of 2 MB, then adding a book moves 2 MB twice. The third is a loss that nobody expected. A store in memory forgets everything in a power cut, unless it is told to write to disk. Redis can do so in two ways, and you must decide how much you may lose. A basket may be lost. An order may not.</p>
{field('key and value stores', [
    ['Memory fills up slowly over weeks', 'Keys without a time to live. Set one on everything that can be rebuilt'],
    ['One machine is at 100 percent, the others are idle', 'A hot key. Cache it in the app servers or split it into several keys'],
    ['Somebody runs KEYS * on the live system', 'It walks through all keys and blocks everyone else. Use SCAN, and forbid the command'],
    ['A new report needs all baskets with book 10', 'Do not scan. Keep a second key for each book, or send the events to a system for reports']])}
<h3>Simple is not the same as unimportant</h3>
<p>Because the model is so plain, some people treat it as a toy next to a real database, and others try to press everything into it because it is fast. Both miss the point. It is the right tool where you always know the key, and there are more such places than you would think: sessions, baskets, settings, limits, locks, prepared answers. As soon as you catch yourself writing a program that walks through all keys, you have left the cloakroom, and you need another model.</p>
<p>One question decides about this model. When the request arrives, does the program already hold the ticket in its hand.</p>
''', kw=['key value store', 'Redis', 'TTL', 'hash', 'sorted set', 'hot key', 'key design', 'DynamoDB', 'scan'])

K.lesson('wide', 'Wide column: one long sorted list for each key', f'''
<h3>A shelf of diaries</h3>
<p>A family of five has kept diaries for thirty years. On the shelf, each person has a section, and in each section the diaries stand in order of date. If you want to know what grandmother did in the last week of March, you walk to her section, go to the end of March and read seven pages. You do not touch the diaries of the others. You also do not search, because pages of the same week are neighbours.</p>
<p>Ask instead who has ever written about the red bicycle, and you will be reading for days. The shelf is arranged by person and then by date. Nothing else is easy.</p>
<p>This is the wide column model. The section of a person is a partition. The name of the person is the partition key, which says where to go. The date is the clustering key, which says in what order the pages stand inside. The word wide comes from the early descriptions, in which one row could have thousands of columns, one for each day. In reality the shelf is spread over many houses, and each section lives in one of them. That is what a family cannot do and what a database must do.</p>
<h3>The chat with a billion messages</h3>
<p>A chat program stores messages. Each one belongs to a channel and has a time. The question that comes most often is always the same. Give me the newest 50 messages of this channel. Then, when the user scrolls up, the 50 before them.</p>
<p>In a table with a B-tree index on (channel, time) this works well, as long as the index fits into memory. With a billion messages it no longer does. One machine cannot hold it all, nor can it take in the writing. We need many machines, and still each question should go to only one of them.</p>
<p>So we choose the channel as the partition key. A hash of the channel decides on which machine the partition lives, and all messages of the channel are there. Inside, they are sorted by time. The question for the newest 50 goes to one machine, to one place, and reads 50 neighbours. A new message is written at the end. No join, no search, no second machine.</p>
<h3>See the messages find their place</h3>
<p>In the animation a message is written like a1-09, which means channel a, day 1, nine o'clock. Follow message a1-11. It arrives after a1-12, and you can see where it is put. Afterwards look at how many machines take part in the final question.</p>
{viz('sdwide')}
<p>With the channel as the key, message a1-11 was put between a1-09 and a1-12, though it arrived last of the three. The clustering key orders by time and not by arrival. The read went to one partition. But all the messages of channel a are in one box, and the box grows for as long as the channel exists. In the second run the key was channel and day. The boxes stayed small, and reading the newest three needed two boxes, since day 2 had only two messages. The third run shows the danger that no key can remove by itself. When one channel is loud, one machine has nearly all of the work.</p>
<h3>Why the key needs a second part</h3>
<p>Do the sum for a busy channel. 100,000 messages a day of 500 bytes each are 50 MB per day. After a year the partition has 18 GB. Whenever the machine tidies up, copies or moves this partition, it must handle 18 GB as one piece. So one adds a piece of time to the partition key, for example ten days. This is called a bucket. Then each partition has at most 500 MB, and the newest messages are in the newest bucket.</p>
<p>The size of the bucket is a compromise. If it is too large, the partitions are clumsy. If it is too small, a quiet channel with one message a month is spread over many empty buckets, and the program must look into several before it has found 50 messages. Take the largest channel and the smallest one and calculate both.</p>
<h3>A model in thirty lines</h3>
<p>The program below is a wide column table without a network. A list of three dictionaries plays the three machines. The partition key is the channel with the day, and the function insort puts every row at its sorted place.</p>
{run('partitions')}
<p>The first line shows the newest two messages of the family on day 1, lunch at 12 and the late message at 11. The late one was inserted after lunch and still stands before it. The next three lines show which machine holds which partition. The first machine is still empty, because with three partitions the hash has not chosen it yet. The two days of the family landed where the hash sent them, which has nothing to do with their being neighbours in time. The last line is the red bicycle. The question gives no key, so nothing can be excluded, and all 5 rows on all 3 machines must be read. With a real cluster this would be billions of rows on a hundred machines. Cassandra refuses such a question, unless you add the words ALLOW FILTERING, which you should read as a warning.</p>
<h3>One table for each question</h3>
<p>In this world you do not add an index when a new question comes. You add a table. If you also need all messages of one author, you create a second table with the author as the partition key, and write every message twice. The documentation of Cassandra describes exactly this. There are no joins, each query is served by its own table, and data is duplicated on purpose. Disk space is exchanged for reading speed.</p>
{cfg('the chat in CQL, the language of Cassandra', """CREATE TABLE messages_by_channel (
    channel_id bigint,
    bucket     int,                 -- number of the ten day period
    message_id bigint,              -- grows with time
    author_id  bigint,
    body       text,
    PRIMARY KEY ((channel_id, bucket), message_id)
) WITH CLUSTERING ORDER BY (message_id DESC);

SELECT * FROM messages_by_channel
WHERE channel_id = 42 AND bucket = 731
LIMIT 50;""", {7: 'The inner brackets are the partition key, two columns together. What follows is the clustering key.', 8: 'Newest first, because that is how the messages are read.', 11: 'The query must name the whole partition key.'}, lang='sql')}
<h3>Discord, twice</h3>
{story('How Discord stored its messages', '13 January 2017 and 6 March 2023', '<p>Discord began with a single set of MongoDB servers. At about 100 million stored messages, the data and the index no longer fitted into memory, and the answering times became unpredictable. The team chose Cassandra, with the key ((channel_id, bucket), message_id). They picked about ten days for a bucket, so that a partition stays below 100 MB. Six years later they wrote again. The cluster had grown to 177 machines, and it was hard work. When a big announcement was made in a large channel, many people read the same partition at once, and the machine with that partition became slow, and with it all other requests that needed this machine. They call these hot partitions. They moved to ScyllaDB, a compatible system written in another language, with 72 machines, and put a layer in front that joins equal requests. If a thousand people ask for the same message at the same time, the database is asked once. The time for reading older messages, for the slowest one in a hundred requests, went from between 40 and 125 ms to 15 ms.</p>', 'https://discord.com/blog/how-discord-stores-trillions-of-messages')}
<p>Two things stand out. The data model of 2017 survived the change of the database. The questions had not changed, so the key was still right. And the hot partition was not cured by more machines. It was cured by asking less.</p>
<h3>What you give up</h3>
<p>There are usually no joins, no foreign keys and no transactions over several partitions. If you write the same message into two tables and one write fails, your program must notice it. Deleting is strange as well. The system writes a mark, called a tombstone, and removes the data much later. Discord tells of a channel in which a user had deleted millions of messages and only one was left. To show this one, the database had to walk over millions of tombstones.</p>
{versus('A table in Postgres or a wide column store', ['', 'Relational table with an index', 'Wide column store'], [
    ['A new question', 'Add an index, or a join', 'Add a table and fill it'],
    ['Size', 'One strong machine, copies for reading', 'Many machines from the start'],
    ['Writing', 'Up to what one machine can take', 'Grows with the number of machines'],
    ['Rules and transactions', 'Built in', 'Mostly your own work'],
    ['Good for', 'Nearly every product', 'Few known questions, huge and growing data']],
    'Stay with the table until its size or its write load really exceeds one machine.')}
<p>In words: this model is not a better table. It is a trade in which you give away flexibility and get growth. If your data fits on one machine, and several terabytes do, the trade is bad. If you store events, messages or measurements by the billion, and you can name your three questions today and next year, it is a very good one.</p>
<h3>It is not a table with many columns</h3>
<p>The name misleads. People hear column and think of the column stores that are used for reports, where each column is a file of its own. Those are something else, and the next chapter explains them. In a wide column store the rows of a partition lie together, sorted. Think of the diaries. The person, then the date, and read a few pages.</p>
''', kw=['wide column', 'partition key', 'clustering key', 'Cassandra', 'ScyllaDB', 'bucket', 'hot partition', 'tombstone', 'Discord', 'query driven modelling'])

K.lesson('graph', 'Graphs: when the connections are the data', f'''
<h3>Who knows a plumber</h3>
<p>Your kitchen tap leaks on a Sunday. You do not look into a directory. You ask your friends whether they know a plumber. None of them does, but each one asks his own friends. After an hour a message arrives. A cousin of a colleague of Meena is a plumber and he is at home. Nobody had a list of plumbers. The answer was found by walking along connections.</p>
<p>Some data is of this kind. What matters is not what a thing is, but what it is connected to, and over how many steps. Accounts that share a telephone with accounts that share an address. Roads between crossings. Parts that are built into parts that are built into a machine. In a graph the things are called nodes, or vertices, and the connections are called edges. People are nodes, knows is an edge. In the story, the walk ended when somebody had a plumber. A computer has to be told when to stop, because the friends of friends of friends are soon the whole town.</p>
<h3>Questions with an unknown number of joins</h3>
<p>A table of friendships has two columns, a and b, and each row says that a knows b. My friends are one lookup. The friends of my friends are a join of the table with itself. Three steps are two joins, four steps are three. You can still write that down. But is there any connection at all between these two accounts, over however many steps, cannot be written with a fixed number of joins.</p>
<p>The numbers grow fast. If each person has 20 friends, two steps lead to 20 × 20 = 400 people, three steps to 8,000 and four steps to 160,000. In a town of 100,000 people that is more than everybody. So a graph question has two costs that must not be mixed up. One is the cost of taking a step, and it depends on the store. The other is the number of steps, and it depends on the question. No database can make the second one disappear.</p>
{viz('sdgraph')}
<p>With each hop the border moved outward, and everybody on the border was asked for all friends. Some of them were already known. They were seen, looked at and left out, and this check is essential. Without it the walk would go from Asha to Bilal and back to Asha for ever. The count of edges is larger than the number of people found, because in a dense network most connections lead to somebody you have met already.</p>
<h3>By hand, with two hops</h3>
<p>Start with Asha. Her friends are Bilal, Chen and Dina. That is 3 edges and 3 new people. Now take each of the three. Bilal knows Asha, Emil, Farah and Chen. Asha and Chen are known, Emil and Farah are new. Chen knows Asha, Farah, Gita and Bilal. Only Gita is new now. Dina knows Asha, Gita and Hugo, and only Hugo is new. This second hop looked at 4 + 4 + 3 = 11 edges and found 4 people. After two hops we have reached 7 people and looked at 14 edges. You can compare this with the numbers in the animation.</p>
<h3>A graph in Postgres</h3>
<p>You do not need a special database to walk through a graph. SQL has a form of query that calls itself, WITH RECURSIVE. It begins with a first set of rows, and then it runs its second half again and again on the rows that were new in the last round, until nothing new comes. The program builds a network of 100,000 people with 20 friends each and walks one, two, three and four hops from person 1.</p>
{pg('friends', FRIENDS, {7: 'The key is an index at the same time. It is sorted by a, so all friends of one person are neighbours.', 11: 'If the formula produces the same friendship twice, the second one is ignored.', 16: 'The first round: person 1 with zero hops.', 17: 'UNION, and not UNION ALL, removes repeated rows.', 18: 'One hop: the friends of everybody who was found in the round before.'}, why='It builds a network of two million friendships.')}
<p>One hop found 20 people with 4 page reads. That is as fast as anybody could wish. Two hops reached 420 with 64 pages. Then it grows as we calculated, by a factor of nearly 20 each time: 7,804 people and about 1,260 pages, then 74,656 people and more than 23,000 pages. The last step did not reach 160,000, since there are only 100,000 people, and many paths met the same person. The program shows both costs at once. A single hop costs about three pages, whatever the size of the table. The number of hops makes the question expensive, and a special graph database would also have to visit these 74,656 people.</p>
<h3>What a graph database does differently</h3>
<p>In a store like Neo4j, a node contains direct pointers to its edges, and each edge points to its nodes. To take a step, the database follows a pointer and does not search in an index. This is called index free adjacency. It saves the two or three pages of the tree for each step, and that is worth it when a question takes hundreds of thousands of steps. The second gain is the language. In Cypher, the language of Neo4j, a pattern is drawn with characters. Two people who know the same third person look like this.</p>
{cfg('the same question in two languages', """-- Cypher: people whom my friends know and I do not
MATCH (me:Person {id: 1})-[:KNOWS]->()-[:KNOWS]->(other)
WHERE NOT (me)-[:KNOWS]->(other) AND other <> me
RETURN other.name, count(*) AS common ORDER BY common DESC LIMIT 10

-- SQL with the table knows (a, b)
SELECT k2.b, count(*) AS common
FROM knows k1 JOIN knows k2 ON k2.a = k1.b
WHERE k1.a = 1 AND k2.b <> 1
  AND NOT EXISTS (SELECT 1 FROM knows k WHERE k.a = 1 AND k.b = k2.b)
GROUP BY k2.b ORDER BY common DESC LIMIT 10""", {2: 'Round brackets are nodes, square brackets are edges, and the arrow gives the direction.', 8: 'In SQL each hop is one more join of the same table.'}, lang='text')}
<p>For two hops the SQL is still readable. For a question such as all routes of money between two accounts over at most six transfers, the graph language is much shorter, and the planner of a graph database knows how to walk from both ends at the same time.</p>
<h3>The famous person</h3>
<p>Real networks are not as even as our formula. Most people have a few hundred connections, and a famous singer can have fifty million followers. Such a node is called a supernode. As soon as a walk passes through it, it explodes. This is the most common way in which graph questions fail in production. The query is quick for a year, and then one path goes through the singer. The cures are plain ones: a limit for the number of hops, a limit for the edges that are followed from one node, and the rule that certain nodes are not walked through at all.</p>
<p>It is also hard to divide a graph among machines. Wherever you cut, some edges cross the border, and each crossing is a trip over the network instead of a look into memory. That is why many large companies keep the edges in simple tables, divided by the starting person, and allow only one or two hops while the user is waiting. Longer walks, for suggestions, are calculated at night.</p>
{field('graph questions', [
    ['A path query sometimes takes minutes', 'It passes a supernode. Limit hops and the edges for each node'],
    ['The recursion never ends', 'There is a circle and no check for known nodes. Use UNION, or carry the path along'],
    ['Suggestions slow the whole site down', 'Calculate them at night and store the ten best for each person'],
    ['All questions are about direct neighbours', 'You do not need a graph database. A table with two columns and an index is enough']])}
<h3>Everything is a graph, and that is no argument</h3>
<p>Every schema with foreign keys can be drawn as nodes and edges, so it is easy to believe that a graph database is the most natural choice for everything. Look at the questions. If they go over one or two fixed steps, from the order to the customer, that is a join, and relational databases have been excellent at it for decades. A graph store earns its place when the length of the path is part of the question.</p>
<p>So count the steps in your question. Fixed and few means tables. Unknown or many means a graph, and always with a limit.</p>
''', kw=['graph', 'node', 'edge', 'recursive query', 'WITH RECURSIVE', 'Neo4j', 'Cypher', 'supernode', 'friends of friends', 'breadth first'])

K.lesson('time', 'Time series: points that never stop', f'''
<h3>The nurse and the chart</h3>
<p>At the foot of a hospital bed hangs a chart. Every hour the nurse adds a dot for the temperature. She never goes back to change yesterday's dot. The doctor who comes by does not ask for the dot at 14:00. He looks at the line of the last day. Is it rising or falling. When the patient goes home, the doctor writes one sentence into the file, fever for three days, highest 39.4, and the chart is thrown away.</p>
<p>That is a time series with everything that belongs to it. Points arrive in order of time and are almost never changed. They are asked for in ranges and not one by one. New points interest everybody, and old ones interest hardly anybody, except as a summary. The chart is one series, the dots are its points, and the sentence in the file is called a rollup. What the picture lacks is the amount. A hospital has 300 beds. A company with 10,000 servers, each measuring 100 things every ten seconds, gets 100,000 points per second and never has a quiet night.</p>
<h3>How a normal table suffers</h3>
<p>A table with the columns time, sensor and value works at first. Then the amount begins to hurt in three places. The first is size. A row in Postgres has a header of 23 bytes and some further bytes for alignment, and our point has 16 bytes of content. So most of the disk holds packaging. The second is the index. Each point adds an entry to a tree which soon no longer fits into memory. The third is removing. After a year somebody says that points older than 90 days can go. A DELETE of a billion rows marks each single row, fills the log and leaves the clearing up for later. The database is busy for hours with throwing things away.</p>
<h3>Three ideas that belong together</h3>
<p>The first idea is to cut by time. We do not keep one large table but one for each hour or day, and the database treats them as one. In Postgres this is called partitioning, and a system made for time series calls the pieces chunks or blocks. A question about the last hour opens one piece and ignores the rest. And removing old data becomes trivial, because a whole piece is a file. The database deletes the file and is done.</p>
<p>The second idea is to summarise. For the last hour you want every point. For last month a value for each minute is enough, and for last year one for each hour. So a job calculates, for each minute, the number of points, the smallest, the largest and the sum. Not the average. An average of averages is wrong when the minutes have different numbers of points. From sum and count you can always calculate the right average for any longer period.</p>
<p>The third idea is to write the points themselves more tightly. The times come at regular steps, and the values change slowly. So one stores the difference to what was expected, and that is nearly always zero. Let us look at this closely, because it is one of the prettiest tricks in the field.</p>
{viz('sdtsdelta')}
<p>The first time took 64 bits, and the second one 14. From the third point on, only the change of the step was stored. When the sensor was punctual, this change was 0 and cost one bit. One point came a second late, and the three entries from there on cost 9 bits each. The step went from 60 to 61, then to 59, because the next point was punctual again, and then back to 60. Each of these is a change. In the regular example, eight times shrank from 512 bits to 84. Then you saw random events, where the trick is worth much less. Compression lives from regularity, and it cannot create it.</p>
{story('Gorilla, a store for the measurements of Facebook', 'published in 2015', '<p>Facebook had a system that collected measurements from all its machines, and it was too slow for people who were searching for a fault. The engineers looked at how it was used and found that at least 85 percent of the questions were about the last 26 hours. So they built a store that keeps the last 26 hours in memory. To make them fit, they used the difference of differences for the times and compared each value with the one before. About 96 percent of the times shrank to a single bit, and about half of the values were the same as the previous one and also took one bit. On average a point of 16 bytes needed only 1.37 bytes, which is 12 times less.</p>', 'https://www.vldb.org/pvldb/vol8/p1816-teller.pdf')}
<p>Notice the order of the work. They did not begin with a format. They began with the questions, found the 26 hours, and derived everything else from them. It is the method of the first lesson of this chapter.</p>
<h3>One day of measurements in Postgres</h3>
<p>The program stores the points of 100 sensors for one day, one every ten seconds, in a table that is cut into 24 pieces. It measures the size, asks for one hour of one sensor, builds the rollup for each minute and finally throws the oldest hour away.</p>
{pg('metrics', METRICS, {9: 'The table itself is empty. Its rows live in the pieces that follow.', 11: 'One piece for each hour, 24 in all.', 14: 'One point every 10 seconds for each of the 100 sensors.', 23: 'A range of time and one sensor. The planner needs only one of the pieces.', 26: 'The rollup keeps count, lowest, highest and sum, so later averages stay correct.', 35: 'Throwing away an hour is throwing away a table.'}, why='It creates a table with 864,000 rows in 24 pieces.')}
<p>A day of 100 sensors makes 100 × 8,640 = 864,000 points, and they take 38 MB, 44 bytes for each one, though its content has only 16. The question for one hour read 195 of 4,680 pages, which is one twenty fourth. The planner knew from the borders of the pieces that the other 23 cannot contain anything. Inside this hour all sensors are mixed, so it still read the points of 99 others. An index on (sensor, at) in each piece would help. The rollup has six times fewer rows, because six points make a minute, and the average for sensor 7 is the same from both tables, 29.8750. After the DROP, 36,000 rows were gone at once, without touching any of the others.</p>
<p>If you change the interval from 10 seconds to 1 second, the raw table grows ten times and the rollup stays the same. That is the main reason to have it. The size of the summary depends on the number of series and not on how often they are measured.</p>
<h3>The number of series is the real danger</h3>
<p>You can add points for a long time. What breaks these systems is another number. Every different combination of labels is its own series: the server, the page, the status code. 100 servers × 50 pages × 5 codes = 25,000 series, which is fine. Now somebody adds the user id as a label, and there are 200,000 users. This is 5 billion possible series, each with its own entry in the index and its own piece of memory, even if it receives one point. This number is called cardinality. A label must have few possible values. A user id belongs into a log and not into a metric.</p>
{field('time series', [
    ['The memory of the metrics store jumps after a release', 'Somebody added a label with many values. Find it and remove it'],
    ['Old data is removed with DELETE every night', 'Cut the table by time and drop whole pieces'],
    ['The average of a month differs from the average of its days', 'Averages were averaged. Store sum and count'],
    ['Points arrive an hour late', 'Decide how late a point may be, and keep the last pieces open for that long']])}
<h3>Not everything with a date is a time series</h3>
<p>An order has a date, and still it is not a point in a series. It is changed, it is paid, it is sent, it belongs to a customer, and somebody will look for this one order in three years. A time series is a stream of small facts that nobody ever looks up individually. If you would be sad about the loss of a single row, use a normal table.</p>
<p>And you do not need a special system on the first day. A partitioned table and a rollup carry you to many millions of points per day. A special store becomes worthwhile when the size on disk hurts, or when the questions are all about ranges and rates, as in monitoring, where Prometheus is the usual choice.</p>
<p>Keep three habits from this lesson: cut by time, summarise with sum and count, and be careful with labels.</p>
''', kw=['time series', 'partitioning', 'rollup', 'downsampling', 'retention', 'cardinality', 'Gorilla', 'delta of delta', 'Prometheus', 'chunk'])

K.lesson('choose', 'Choosing, and living with the choice', f'''
<h3>The toolbox on the wall</h3>
<p>A joiner has forty tools on the wall, and on most days he uses six of them. The others hang there for good reasons. Once a month he needs the long thin saw, and then nothing else will do. A beginner who comes into the workshop is impressed by the wall and buys all forty. Now he owns forty tools that he must sharpen, and he is good with none of them.</p>
<p>The six daily tools are your relational database. The long saw is a graph store, a wide column store or a search engine. The sharpening is what people forget: updates, backups, monitoring, access rights, and somebody who knows at three in the morning how to bring it back to life. The comparison is too kind in one way. Two saws do not need to agree with each other. Two databases that hold the same facts do.</p>
<h3>Every store holds a copy of the truth</h3>
<p>Suppose our shop has its orders in Postgres. The search page gets a search engine, the start page gets Redis, and the reports get a store of their own. Each addition was reasonable. Now a product changes its price. It has to change in four places. The program writes to Postgres, then to the search engine, and crashes before Redis. From now on the start page shows an old price. No transaction reaches over all four, as you learned in the last chapter.</p>
<p>The way out is a clear order of rank. One store is the source of truth, the place where a fact is written first and which is believed in case of doubt. All other stores are derived from it. They can be thrown away and built again. A derived store may be wrong for a moment, and it must be possible to repair it by reading the source once more. As soon as two stores both believe that they are the source for the same fact, you will spend your evenings comparing them. How changes travel reliably from the source to the others is the subject of the chapter on the outbox and change data capture.</p>
<h3>A way to decide</h3>
<p>Take the list of questions from the first lesson and go through a few simple steps.</p>
<p>First, assume that Postgres or a similar relational database is enough. Check each question of the list. Is there a key or an index for what is given. How many pages would it read. You can now estimate this yourself.</p>
<p>Second, check the size and the writing. Rows × bytes per row, and that three years from now. Up to some terabytes and some thousand writes per second one good machine is usually enough. If you are far below, stop here. You are finished, and you have saved a lot of money.</p>
<p>Third, if one question does not fit, look at which one it is, and take the smallest step that helps. A page that is read too often gets a cache. A nested, changing shape gets a jsonb column. A growing stream of points gets a partitioned table. Text search can begin with the search functions of Postgres. All of these stay inside one system or can be thrown away without harm.</p>
<p>Only when that is not enough does a second kind of database come into question, for this one pattern, as a derived store or as the home of data that belongs only there.</p>
{table(['What hurts', 'Smallest step', 'If that is not enough'], [
    ['The same page is read thousands of times per second', 'A cache with a time to live', 'A key and value store as the home of this data'],
    ['Objects are nested and differ from each other', 'A jsonb column', 'A document database'],
    ['Billions of events by key and time', 'A table partitioned by time', 'A wide column store'],
    ['Paths of unknown length', 'WITH RECURSIVE and a limit', 'A graph database'],
    ['Measurements from many machines', 'Partitions and rollups', 'A time series store'],
    ['Reports over hundreds of millions of rows', 'Rollup tables, a replica for reports', 'A column store, as in the next chapter'],
    ['Search in text with typing errors and ranking', 'The text search of Postgres', 'A search engine, filled from the source']])}
<p>Read the table from left to right and stop as early as you can. The middle column costs an afternoon. The right column costs a new system, a new way for data to get out of step, and a new thing to learn for everybody on the team. Sometimes it is right. It should never be the first idea.</p>
<h3>The ticket shop again</h3>
<p>In the chapter on requirements we wrote one page for a ticket shop. Let us choose for it. The questions are these. Show the free seats of a concert, up to 50,000 times per second when a sale opens. Hold a seat. Pay. Show my tickets. Which concerts are there in my town.</p>
<p>Holding and paying must be exact, and one seat may never be sold twice. That needs rules, transactions and a unique key on (concert, seat), so the source of truth is relational. A hall has 10,000 seats. The number of writes is small, however large the crowd is. The seat map may be a few seconds old, and it is always asked for by the number of the concert. That is the cloakroom. So a prepared map for each concert goes into Redis with a time to live of two seconds. It can be lost at any time, because it is derived. My tickets is an index on the buyer. The concerts of a town are an index on (town, date).</p>
<p>Two stores, and the second one only as a cache. The crowd of 50,000 per second sounded like a case for something exotic. The list of questions showed that the exotic part is one single question with a simple key.</p>
<h3>When the model has to change after all</h3>
<p>Nobody guesses right every time. A model can be changed in a running system, and the pattern is always the same. Write into the old and the new shape, fill the new one with the old data in the background, compare them, let the reading move over step by step, and only then switch the old one off. It takes weeks. Discord needed a program of its own to move trillions of messages, and it copied up to 3.2 million of them per second. The chapter on changing data without downtime goes through each step.</p>
<p>You can make this easier from the beginning. Keep the code that talks to the database in one place, and give the rest of the program functions with the names of your questions, such as newest_messages(channel). Then a change of the model touches one file and not two hundred.</p>
{field('living with several stores', [
    ['Two systems show different numbers for the same thing', 'Name the source of truth for this fact and rebuild the other one from it'],
    ['Nobody dares to update the graph database', 'It has no owner. Give it one or remove it'],
    ['A new store was chosen because a famous company uses it', 'Ask for the list of questions and the amount of data that led them there'],
    ['A derived store was lost in a crash', 'That should be a boring event. Practise the rebuild before it happens']])}
<h3>The boring choice is often the bold one</h3>
<p>It is easy to believe that a serious system needs many databases, since the drawings of large companies are full of them. Those drawings show the end of a long road. Every box in them was added because something hurt and was measured. A young team with one database that it understands well will be faster than its neighbour with five. In an interview, too, the good answer is not the most colourful one. It is the sentence: I start with Postgres, this one question will break it at about this load, and then I would add that.</p>
<p>The rule of this chapter in one breath: one source of truth, the smallest step that serves the question, and a reason with a number for every further store.</p>
{ladder(
    '<p>The same facts can be arranged in different ways, like a kitchen. Arrange them so that the things you need most often are close at hand.</p>',
    '<p>Tables store each fact once and join. Documents keep together what is read together. Key and value stores need the exact key. Wide column stores keep sorted lists for each key, graphs keep connections, time series keep points in order of time.</p>',
    '<p>Choose from access patterns with rates. Partition and clustering keys decide which machine and how many neighbouring rows a query touches. Duplicated data needs one source of truth and a way to rebuild the copies.</p>',
    '<p>Each model fixes a trade between locality, flexibility and distribution. Restricting queries to one partition gives linear scale out and gives up joins and cross partition transactions, and much of modern database research tries to win these back.</p>')}
{grow('Write the list of questions for an app you know, with a rate for each.', 'Take one slow page of a real system and show whether an index, a document or a cache fits its question.', 'Review a design that uses three databases and argue for each of them, or against it, with numbers.')}
{setup('Postgres and Redis for this chapter', [
    ('Windows', 'Install Ubuntu in WSL with <code>wsl --install</code>, then follow the Linux line inside it.'),
    ('macOS', '<code>brew install postgresql@16 redis</code>, then <code>brew services start postgresql@16</code> and <code>brew services start redis</code>.'),
    ('Linux', '<code>sudo apt install postgresql redis-server</code> on Debian or Ubuntu. Check with <code>redis-cli ping</code>, which answers PONG.'),
    ('Python clients', '<code>python3 -m venv sd</code>, activate it, then <code>pip install "psycopg[binary]" redis</code>. The programs read <code>SD_PG_DSN</code> and <code>SD_REDIS_URL</code>.')])}
{lab('One chat, three models', 'Store 100,000 made up chat messages in 200 channels three times in Postgres: as rows with an index on (channel, time), as one JSON document for each channel with a list of messages, and as a table that is partitioned by day. Ask each of them for the newest 50 messages of one channel and count the pages with EXPLAIN (ANALYZE, BUFFERS). Then add one message to each version and count again. Write down which model you would choose, and which question would change your mind.')}
''', kw=['source of truth', 'derived data', 'polyglot persistence', 'decision', 'ticket shop', 'migration', 'Postgres first'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Questions first</b>: who asks, what is given, what is wanted, how often. The shape of the data follows from this list.',
    '<b>Documents</b>: good for data that belongs to one owner and is read as a whole. Facts with a life of their own are stored once.',
    '<b>Key and value</b>: one door, the exact key. Fast and easy to divide, blind for every other question.',
    '<b>Wide column</b>: the partition key picks the machine, the clustering key sorts inside. One table for each question, and buckets against endless partitions.',
    '<b>Graphs</b>: for paths of unknown length. Every hop multiplies, so set a limit.',
    '<b>Time series</b>: cut by time, summarise with sum and count, watch the number of series.',
    '<b>Choosing</b>: one source of truth, everything else can be rebuilt. Take the smallest step that serves the question.'],
    'Next: Logs, LSM trees and B-trees, what a database really does on the disk when you store a row and when you ask for it.')}
{files('Two tasks: a small wide column table with buckets, and rollups that give correct averages.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What should you write down before you choose a database?', ['The names of all columns', 'The questions the system will be asked, with their rates', 'The brand of the servers', 'The colours of the pages'], 1, 'The kitchen is arranged around what happens in it.', 'The questions decide which paths the store must offer. A list of columns describes the facts, and the same facts fit into every model. That is why starting with columns feels productive and decides nothing.')
K.quiz('e', 'What must a program know to get a value out of a key and value store?', ['Part of the value', 'The exact key', 'The type of the value', 'The size of the store'], 1, 'The ticket at the cloakroom.', 'The key is the only door. The store does not look into the values, so a part of the value does not help, although a search engine could use it.')
K.quiz('e', 'Which data fits best into one document?', ['All friendships of a network', 'A recipe with its own steps and ingredients', 'Bank accounts and transfers between them', 'Measurements of 10,000 machines'], 1, 'It belongs to one owner and is read as a whole.', 'The steps have no life outside the recipe. Friendships and transfers connect many things with each other, and measurements would let the document grow without end.')
K.quiz('m', 'In a wide column table with PRIMARY KEY ((channel, day), time), what decides on which machine a row lives?', ['time', 'channel and day together', 'channel alone', 'The size of the row'], 1, 'Look at the inner brackets.', 'The inner brackets are the partition key, and its hash picks the machine. time only sorts inside. channel alone would be right without the inner brackets around both, which is the usual slip.')
K.quiz('m', 'A company name is copied into 5,000 profile documents. The company changes its name. What is true?', ['One change is enough', 'All 5,000 documents must be found and changed', 'The database updates the copies by itself', 'Nothing has to change'], 1, 'A fact that is stored many times.', 'The store does not know that the texts mean the same company. One change would be enough if the documents held only the id. Leaving the old name may be acceptable as a decision of the product, but then somebody must have decided it.')
K.quiz('m', 'A metrics system runs well until a release adds the label user_id. Why does it break?', ['Numbers are not allowed in labels', 'Every user creates new series, so their number explodes', 'The points arrive too late', 'user_id is private'], 1, 'Every combination of labels is a series of its own.', 'The number of series is multiplied by the number of users. Each needs memory and an index entry. Privacy is a good reason against it as well, but it does not make a server run out of memory.')
K.quiz('m', 'Why does a rollup store sum and count and not only the average?', ['The average takes more space', 'Averages of parts with different sizes cannot be averaged correctly', 'Databases cannot calculate averages', 'To hide the values'], 1, 'One minute with 6 points and one with 1 point.', 'From sums and counts you get the exact average of any longer period. Averaging the averages gives the lonely point as much weight as the six others. An average alone would even take less space, which is why people are tempted.')
K.quiz('m', 'What does WITH RECURSIVE do when it has found nothing new in a round?', ['It starts again', 'It ends', 'It reports an error', 'It doubles the number of hops'], 1, 'It runs on the rows of the last round.', 'Each round works on the new rows of the round before. No new rows, no work, so it ends. Without removing duplicates, a circle would always deliver new rows, and then it would never stop.')
K.quiz('h', 'All messages of one very loud channel are in one partition, and its machine is overloaded with reads. What helps most?', ['Twice as many machines', 'Joining equal requests or caching the newest messages', 'A larger bucket', 'A graph database'], 1, 'Where does the load go when you add machines.', 'The partition stays on one machine and its copies, however many machines there are. Asking less is the cure that Discord used. A larger bucket puts even more into the same place.')
K.quiz('h', 'A page needs the newest 20 orders of a customer from 50 million rows on one machine. What is the best first step?', ['Move the orders to Cassandra', 'An index on (customer_id, placed_at)', 'Store all orders of a customer in one document', 'A cache in front of the table'], 1, 'The smallest step that gives a path.', 'With this index the 20 rows are neighbours, and a few pages are enough. Cassandra would arrange the data in the same way at a much higher price. The document grows for ever, and a cache only hides the missing path for repeated visitors.')
K.quiz('h', 'Two stores hold the price of a product and they differ. What should the design have said?', ['Which store is the source of truth for the price', 'That both are always right', 'That the higher price wins', 'That prices never change'], 0, 'Who is believed in case of doubt.', 'One store is written first and believed, and the other one is rebuilt from it. A rule such as the higher price wins ends the quarrel without finding the truth.')
K.quiz('x', 'A bucket of one day is used as part of the partition key. Most channels get one message a week. What goes wrong?', ['The partitions become too large', 'Reading the newest 50 messages has to look into hundreds of mostly empty buckets', 'The hash gives the same machine every time', 'Messages get lost'], 1, 'Calculate the smallest channel as well as the largest.', 'Fifty messages at one per week are spread over 350 days, so up to 350 partitions are asked. Too large partitions are the opposite problem, the one that buckets were made for. A mixed system can choose the size of the bucket by the traffic of the channel.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A channel gets 20,000 messages a day of 400 bytes each. How many megabytes does a bucket of 10 days hold? Use 1 MB = 1,000,000 bytes.', '80', 'Per day first.', ['20,000 × 400 = 8,000,000 bytes, 8 MB per day.', '8 × 10 days.', eq('80 MB')], check=80)
K.calc('e', 'Each person has 30 friends, and nobody is counted twice. How many people are exactly two hops away?', '900', 'Every friend has 30 friends too.', ['One hop: 30 people.', 'Each of them leads to 30 others.', eq('30 × 30 = 900')], check=900)
K.calc('m', '250 sensors report every 5 seconds. How many points arrive in one day?', '4320000', 'Points of one sensor per day first.', ['86,400 ÷ 5 = 17,280 points for each sensor.', '17,280 × 250.', eq('4,320,000 points')], check=4320000)
K.calc('m', 'A metric has the labels server (200 values), route (40 values) and status (5 values). How many series are possible at most?', '40000', 'Every combination counts.', ['200 × 40 = 8,000.', '8,000 × 5.', eq('40,000 series')], check=40000)
K.calc('m', 'Two minutes are averaged. The first has 6 points with a sum of 120, the second has 2 points with a sum of 80. What is the correct average of all points?', '25', 'Do not average 20 and 40.', ['Sum: 120 + 80 = 200.', 'Count: 6 + 2 = 8.', eq('200 ÷ 8 = 25')], check=25)
K.calc('h', 'Partitions should stay below 100 MB. A channel gets 50,000 messages a day of 250 bytes. What is the largest bucket in whole days?', '8', 'Megabytes per day, then divide.', ['50,000 × 250 = 12,500,000 bytes = 12.5 MB per day.', '100 ÷ 12.5 = 8.', eq('8 days')], check=8)
K.calc('h', 'A profile is read 4,000 times per second. From tables it costs 22 pages, as a document 3 pages. How many page reads per second does the document save?', '76000', 'The difference for one read.', ['22 − 3 = 19 pages for each read.', '19 × 4,000.', eq('76,000 page reads per second')], check=76000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('newest', 'm', 'The newest messages across buckets',
         '<p>Write <code>newest(partitions, channel, bucket, n)</code>. partitions is a dictionary from <code>(channel, bucket)</code> to a list of message numbers in rising order. Start with the given bucket and go back, bucket by bucket, down to bucket 0, until n messages are found. Return a pair: the message numbers, newest first, and the number of partitions that were asked. A bucket that does not exist also counts as asked. Stop as soon as you have n messages.</p>',
         '''
def newest(partitions, channel, bucket, n):
    # your code here
    return [], 0
''', [('newest({("a", 2): [21, 22], ("a", 1): [11, 12, 13]}, "a", 2, 3)', ([22, 21, 13], 2)), ('newest({("a", 2): [21, 22, 23]}, "a", 2, 2)', ([23, 22], 1)), ('newest({("a", 0): [1]}, "a", 3, 5)', ([1], 4)), ('newest({("b", 1): [5]}, "a", 1, 1)', ([], 2))],
         '''
def newest(partitions, channel, bucket, n):
    found, asked = [], 0
    while bucket >= 0 and len(found) < n:
        rows = partitions.get((channel, bucket), [])
        asked += 1
        for message in reversed(rows):
            if len(found) == n:
                break
            found.append(message)
        bucket -= 1
    return found, asked
''', 'Walk backwards through the bucket numbers, and backwards through each list.', '<p>The third test is the quiet channel. One message was found, and four partitions were asked for it. This is why the size of a bucket has to suit the small channels too. A frequent mistake is to collect all buckets first and to cut the list at the end, which gives the right messages and asks every partition.</p>')
K.assign('rollupfn', 'm', 'A rollup that can be summed again',
         '<p>Write <code>rollup(points, seconds)</code>. points is a list of <code>(time, value)</code> with whole numbers. Return a dictionary from the start of each window to a tuple <code>(count, low, high, total)</code>. A window starts at a multiple of seconds, so with seconds = 60 the time 75 belongs to the window 60. Then write <code>average(windows)</code>, which returns the average of all points in such a dictionary, rounded to 2 decimals, or <code>None</code> if it is empty.</p>',
         '''
def rollup(points, seconds):
    # your code here
    return {}


def average(windows):
    # your code here
    return None
''', [('rollup([(0, 10), (30, 20), (75, 60)], 60)', {0: (2, 10, 20, 30), 60: (1, 60, 60, 60)}), ('average(rollup([(0, 10), (30, 20), (75, 60)], 60))', 30.0), ('average(rollup([(5, 1), (6, 2), (7, 3), (100, 10)], 10))', 4.0), ('average({})', None)],
         '''
def rollup(points, seconds):
    windows = {}
    for time, value in points:
        start = time // seconds * seconds
        if start not in windows:
            windows[start] = (1, value, value, value)
        else:
            count, low, high, total = windows[start]
            windows[start] = (count + 1, min(low, value), max(high, value), total + value)
    return windows


def average(windows):
    if not windows:
        return None
    total = sum(w[3] for w in windows.values())
    count = sum(w[0] for w in windows.values())
    return round(total / count, 2)
''', 'Whole number division gives the start of the window.', '<p>In the second test the two windows have the averages 15 and 60. Their average would be 37.5, and the right answer is 30, because the first window has two points. This is the whole reason for storing total and count.</p>')

K.must('Access patterns', 'List who asks, what is given, what is wanted and how often. What is given must be the beginning of a path in the store.')
K.must('Document or tables', 'Keep together what is read together and belongs to one owner. Keep once what has a life of its own.')
K.must('Partition and clustering key', 'The first picks the machine, the second the order inside. A bucket of time keeps partitions from growing for ever.')
K.must('Graph', 'Only for paths of unknown length. Hops multiply, known nodes must be skipped, and supernodes need a limit.')
K.must('Source of truth', 'One store is believed for each fact. Every other store is derived and can be rebuilt.')

T = K.topic(
    slug='sd-data-models', topic='sd-data-models', step=(1, 'How data is kept', 'sd-d1', 'Databases from the first table on: keys, joins, indexes and transactions, the different shapes of data, how engines store it and how it is written as bytes.', 'Beginner'),
    title='Choosing a data model', short='Data models', badge='3.2', minutes=130,
    lead='Relational, document, key and value, wide column, graph and time series: what each shape is good at, what it cannot do, and how to choose from the questions your system is asked. With real runs on Postgres and Redis that count pages, copies and hops.',
    desc='data model, access patterns, relational, document database, JSON, jsonb, key value store, Redis, wide column, Cassandra, partition key, clustering key, bucket, graph database, recursive query, time series, rollup, cardinality, source of truth, polyglot persistence',
    summary='Six shapes for the same facts, chosen by the questions that are asked, with real page counts from Postgres and Redis and the story of Discord.',
    keywords=['data model', 'document', 'key value', 'wide column', 'graph', 'time series', 'access pattern'],
    recap='<p>Write the questions down first, keep one source of truth, and take the smallest step that serves the question.</p>',
    added='2026-12-25')
