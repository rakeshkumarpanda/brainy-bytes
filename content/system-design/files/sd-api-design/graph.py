# 6.1 API design: REST, GraphQL, gRPC and webhooks
# Program "graph.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# One GraphQL query on a real Postgres, first with the naive way to load authors, then with a DataLoader.
import asyncio
import json
import os

import psycopg
from graphql import build_schema, graphql

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE author (id int PRIMARY KEY, name text)")
db.execute("CREATE TABLE book (id int PRIMARY KEY, title text, author_id int REFERENCES author)")
db.execute("INSERT INTO author SELECT g, 'Author ' || g FROM generate_series(1, 20) g")
db.execute("INSERT INTO book SELECT g, 'Book ' || g, g % 20 + 1 FROM generate_series(1, 100) g")
log = []


def ask(sql, *args):                                       # every query of this program goes through here
    log.append(sql)
    return db.execute(sql, args).fetchall()


schema = build_schema("""
    type Author { id: Int!  name: String! }
    type Book   { id: Int!  title: String!  author: Author  price: Int }
    type Query  { books(first: Int = 10): [Book!]! }
""")


class DataLoader:
    """Collects the keys of one moment and loads them all with one call."""
    def __init__(self, load_many):
        self.load_many, self.waiting, self.known = load_many, {}, {}

    def load(self, key):
        if key not in self.known:
            if not self.waiting:                           # the first key of this round: run when all others have asked
                asyncio.get_running_loop().call_soon(self.flush)
            self.known[key] = self.waiting[key] = asyncio.get_running_loop().create_future()
        return self.known[key]

    def flush(self):
        batch, self.waiting = self.waiting, {}
        for future, value in zip(batch.values(), self.load_many(list(batch))):
            future.set_result(value)


def authors_by_id(ids):                                    # as many answers as keys, in the same order
    rows = {r[0]: r for r in ask("SELECT id, name FROM author WHERE id = ANY(%s)", ids)}
    return [{"id": i, "name": rows[i][1]} if i in rows else None for i in ids]


class Root:
    def books(self, info, first):
        return [{"id": b[0], "title": b[1], "author": one_author(b[2]), "price": price(b[0])}
                for b in ask("SELECT id, title, author_id FROM book ORDER BY id LIMIT %s", first)]


def one_author(key):
    def resolve(info):                                     # runs only when the query asks for the author
        return info.context["authors"](key)
    return resolve


def price(book):
    def resolve(info):
        if book == 2:
            raise RuntimeError("the price service is down")
        return 100 + book
    return resolve


def show(name, query, context):
    log.clear()
    result = asyncio.run(graphql(schema, query, root_value=Root(), context_value=context))
    print(f"{name}: {len(log)} queries at the database")
    return result


LIST = "{ books(first: 50) { title author { name } } }"
show("one by one", LIST, {"authors": lambda key: authors_by_id([key])[0]})
show("DataLoader", LIST, {"authors": DataLoader(authors_by_id).load})
show("titles only", "{ books(first: 50) { title } }", {})
print(log[-1])
print()
r = show("small query", "{ books(first: 2) { title price author { name } } }", {"authors": DataLoader(authors_by_id).load})
print(json.dumps(r.data))
print("errors:", [(e.message, e.path) for e in r.errors])
r = show("wrong field", "{ books { colour } }", {})
print("errors:", r.errors[0].message, "| data:", r.data)
