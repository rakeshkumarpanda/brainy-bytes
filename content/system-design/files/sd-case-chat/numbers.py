# 8.3 Chat and presence
# Program "numbers.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Numbers for messages on a real Postgres: a global counter that hides a message, and a counter for each chat.
import os
import random
import threading

import psycopg

DSN = os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE simple (id bigserial PRIMARY KEY, body text)")
db.execute("CREATE TABLE chat (id int PRIMARY KEY, last int NOT NULL DEFAULT 0)")
db.execute("""CREATE TABLE message (chat int, n int, client_id text, body text,
              PRIMARY KEY (chat, n), UNIQUE (chat, client_id))""")
db.execute("INSERT INTO chat VALUES (1), (2)")

print("one counter for everything")
a, b = psycopg.connect(DSN), psycopg.connect(DSN)
print("  A takes number", a.execute("INSERT INTO simple (body) VALUES ('from A') RETURNING id").fetchone()[0], "and is slow")
print("  B takes number", b.execute("INSERT INTO simple (body) VALUES ('from B') RETURNING id").fetchone()[0], "and is fast")
b.commit()
seen = db.execute("SELECT max(id) FROM simple").fetchone()[0]
print("  the phone loads everything and remembers", seen)
a.commit()
news = db.execute("SELECT id, body FROM simple WHERE id > %s", (seen,)).fetchall()
print("  A is done. News after", seen, "for the phone:", news, "but the table holds", db.execute("SELECT count(*) FROM simple").fetchone()[0])


def send(con, chat, client_id, body):
    with con.transaction():
        last = con.execute("SELECT last FROM chat WHERE id = %s FOR UPDATE", (chat,)).fetchone()[0]    # wait for your turn
        old = con.execute("SELECT n FROM message WHERE chat = %s AND client_id = %s", (chat, client_id)).fetchone()
        if old:
            return old[0], False
        con.execute("INSERT INTO message VALUES (%s, %s, %s, %s)", (chat, last + 1, client_id, body))
        con.execute("UPDATE chat SET last = last + 1 WHERE id = %s", (chat,))
        return last + 1, True


def phone(name, results):
    rng = random.Random(name)
    with psycopg.connect(DSN, autocommit=True) as con:
        for i in range(100):
            key = f"{name}-{i}"
            n, new = send(con, 1, key, "hello")
            again = [send(con, 1, key, "hello") for _ in range(rng.random() < 0.3)]      # no answer, so once more
            results.append(all(m == n and not fresh for m, fresh in again))
            repeats.append(len(again))


print("\na counter for each chat, 8 phones write 100 messages each into chat 1")
results, repeats = [], []
threads = [threading.Thread(target=phone, args=(f"p{i}", results)) for i in range(8)]
[t.start() for t in threads]
[t.join() for t in threads]
count, low, high = db.execute("SELECT count(*), min(n), max(n) FROM message WHERE chat = 1").fetchone()
print(f"  {len(results)} messages, {sum(repeats)} of them sent twice")
print(f"  stored: {count}, numbers from {low} to {high}, so there is no hole and no double")
print("  every repetition got the old number back:", all(results))
print("  chat 2 was not touched, its last number is", db.execute("SELECT last FROM chat WHERE id = 2").fetchone()[0])
