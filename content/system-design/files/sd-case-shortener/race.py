# 8.1 URL shortener and pastebin
# Program "race.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Two servers throw the same code at the same moment. First without a rule in the database, then with one.
import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres")
one, two = (psycopg.connect(DSN, autocommit=True) for _ in range(2))


def is_free(db, code):
    return db.execute("SELECT count(*) FROM link WHERE code = %s", (code,)).fetchone()[0] == 0


one.execute("CREATE TABLE link (code text NOT NULL, target text NOT NULL, owner text NOT NULL)")
print("look first, then write")
free_one, free_two = is_free(one, "aZ3kQ7x"), is_free(two, "aZ3kQ7x")
print("  server 1 sees it free:", free_one, "  server 2 sees it free:", free_two)
one.execute("INSERT INTO link VALUES ('aZ3kQ7x', 'https://cats.example', 'asha')")
two.execute("INSERT INTO link VALUES ('aZ3kQ7x', 'https://dogs.example', 'ben')")
print("  rows with this code:", one.execute("SELECT count(*) FROM link").fetchone()[0])

one.execute("TRUNCATE link")
one.execute("ALTER TABLE link ADD PRIMARY KEY (code)")
CLAIM = "INSERT INTO link VALUES (%s, %s, %s) ON CONFLICT (code) DO NOTHING RETURNING code"


def shorten(db, codes, target, owner):
    for tries, code in enumerate(codes, 1):
        if db.execute(CLAIM, (code, target, owner)).fetchone():
            return code, tries


print("write, and let the key decide")
print("  asha gets", *shorten(one, ["aZ3kQ7x"], "https://cats.example", "asha"), "try")
print("  ben gets ", *shorten(two, ["aZ3kQ7x", "m08TfWc"], "https://dogs.example", "ben"), "tries")
for row in one.execute("SELECT code, target, owner FROM link ORDER BY owner"):
    print("  row:", *row)
