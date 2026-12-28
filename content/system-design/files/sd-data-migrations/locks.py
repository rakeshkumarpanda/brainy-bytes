# 7.4 Changing data while the system runs
# Program "locks.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A change that takes a millisecond, a slow report, and everybody who comes after them.
import os
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
main = psycopg.connect(DSN, autocommit=True)
main.execute("CREATE TABLE account (id int PRIMARY KEY, rupees int)")
main.execute("INSERT INTO account SELECT n, 100 FROM generate_series(1, 1000) n")


def report(seconds):                                   # somebody reads the table in a long transaction
    with psycopg.connect(DSN) as db:
        db.execute("SELECT sum(rupees) FROM account")
        time.sleep(seconds)                            # and still holds its harmless lock


def customers(stop, waits):                            # one short question every 20 ms, each on its own connection
    def ask():
        with psycopg.connect(DSN, autocommit=True) as db:
            t = time.time()
            db.execute("SELECT rupees FROM account WHERE id = 7")
            waits.append(time.time() - t)
    crowd = []
    while not stop.is_set():
        crowd.append(threading.Thread(target=ask))
        crowd[-1].start()
        time.sleep(0.02)
    for c in crowd:
        c.join()


def change(column, patience):
    """returns the number of tries. patience is the longest time in ms that we stand in the queue"""
    main.execute(f"SET lock_timeout = {patience}")
    for tries in range(1, 100):
        try:
            main.execute(f"ALTER TABLE account ADD COLUMN {column} text")
            return tries
        except psycopg.errors.LockNotAvailable:
            time.sleep(0.3)                            # step out of the queue and let the others pass


def scene(title, column, busy, patience, look=False):
    stop, waits = threading.Event(), []
    people = [threading.Thread(target=customers, args=(stop, waits))]
    if busy:
        people.append(threading.Thread(target=report, args=(busy,)))
    for p in people:
        p.start()
    time.sleep(0.4)
    if look:
        threading.Timer(0.8, queue).start()
    t = time.time()
    tries = change(column, patience)
    took = time.time() - t
    time.sleep(0.2)
    stop.set()
    for p in people:
        p.join()
    slow = sum(w > 0.1 for w in waits)
    print(f"{title}: change took {took:4.1f} s in {tries} tries, longest customer {max(waits) * 1000:5,.0f} ms, waited over 0.1 s: {slow}")


def queue():
    with psycopg.connect(DSN) as db:
        rows = db.execute("""SELECT mode, granted, count(*) FROM pg_locks
                             WHERE relation = 'account'::regclass GROUP BY 1, 2 ORDER BY 2 DESC, 1""").fetchall()
    for mode, granted, n in rows:
        print(f"      {mode:20s} {'holds it' if granted else 'waits   '} {'1' if n == 1 else 'many'}")


scene("quiet table           ", "a", 0, 0)
scene("behind a report of 2 s", "b", 2, 0, look=True)
scene("patience of 50 ms     ", "c", 2, 50)
