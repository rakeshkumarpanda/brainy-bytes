# 8.2 News feed and notifications
# Program "notify.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Notifications on a real Postgres: a repeated event, a bundle of likes, and a worker that dies at the worst moment.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres"), autocommit=True)
db.execute("CREATE TABLE seen (event_id text PRIMARY KEY)")
db.execute("""
    CREATE TABLE notice (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        user_id text, topic text, people int, last_who text, state text DEFAULT 'waiting')""")
db.execute("CREATE UNIQUE INDEX one_open_bundle ON notice (user_id, topic) WHERE state = 'waiting'")


def event(event_id, user, topic, who):
    with db.transaction():                                   # both rows or none
        new = db.execute("INSERT INTO seen VALUES (%s) ON CONFLICT DO NOTHING RETURNING event_id", (event_id,)).fetchone()
        if not new:
            return print(f"  {event_id} known already, nothing to do")
        n = db.execute("""
            INSERT INTO notice (user_id, topic, people, last_who) VALUES (%s, %s, 1, %s)
            ON CONFLICT (user_id, topic) WHERE state = 'waiting'
            DO UPDATE SET people = notice.people + 1, last_who = excluded.last_who
            RETURNING people""", (user, topic, who)).fetchone()[0]
        print(f"  {event_id} {who} likes {topic}: the bundle holds {n}")


screen = {}                                                  # what the phone shows: one line for each collapse id
sounds = 0


def push_service(collapse_id, text):
    global sounds
    sounds += 1
    screen[collapse_id] = text


def worker(name, dies=False):
    row = db.execute("SELECT id, user_id, topic, people, last_who FROM notice WHERE state = 'waiting' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED").fetchone()
    if row is None:
        return print(f"  {name}: nothing waits")
    number, user, topic, people, who = row
    text = f"{who} likes {topic}" if people == 1 else f"{who} and {people - 1} others like {topic}"
    push_service(f"{user}/{topic}", text)
    print(f"  {name} sent: {text}")
    if dies:
        return print(f"  {name} dies before it can write that down")
    db.execute("UPDATE notice SET state = 'sent' WHERE id = %s", (number,))


print("events arrive")
for number, who in ((1, "asha"), (2, "carl"), (2, "carl"), (3, "dev")):
    event(f"e{number}", "ben", "your photo", who)
print("the workers")
worker("worker 1", dies=True)
worker("worker 2")
worker("worker 2")
print("the phone of Ben made", sounds, "sounds and shows", list(screen.values()))
