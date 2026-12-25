# 3.1 Database basics for design
# Program "shared_file.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Two shop assistants sell the same book at the same moment, five times. First the stock is a number in a file,
# then it is a row in Postgres.
import json
import os
import tempfile
import threading

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
path = os.path.join(tempfile.mkdtemp(), "stock.json")
both_have_read = threading.Barrier(2)          # makes the two assistants act at the same moment


def sell_from_file():
    for _ in range(5):
        both_have_read.wait()
        stock = json.load(open(path))["stock"]          # read the file
        both_have_read.wait()
        with open(path + str(threading.get_ident()), "w") as f:
            json.dump({"stock": stock - 1}, f)
        os.replace(f.name, path)                        # write the new number back


def sell_from_database():
    with psycopg.connect(DSN, autocommit=True) as db:
        for _ in range(5):
            both_have_read.wait()
            db.execute("UPDATE book SET stock = stock - 1 WHERE title = 'Dune'")


def two_assistants(job):
    people = [threading.Thread(target=job) for _ in range(2)]
    for p in people:
        p.start()
    for p in people:
        p.join()


json.dump({"stock": 100}, open(path, "w"))
two_assistants(sell_from_file)
print("file:     10 books sold, stock went from 100 to", json.load(open(path))["stock"])

with psycopg.connect(DSN, autocommit=True) as db:
    db.execute("CREATE TABLE book (title text, stock integer)")
    db.execute("INSERT INTO book VALUES ('Dune', 100)")
    two_assistants(sell_from_database)
    print("Postgres: 10 books sold, stock went from 100 to", db.execute("SELECT stock FROM book").fetchone()[0])
