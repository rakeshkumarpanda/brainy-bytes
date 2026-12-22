# 3.2 Demos that land
# Example "demoseed" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Seed and reset a demo database, and prove it is back in the known good state before every run
import sqlite3, hashlib

GOLDEN = [(1, "motor", 12, "open"), (2, "home", 40, "open"), (3, "motor", 3, "closed"), (4, "travel", 25, "open")]

def reset(db):
    db.execute("DROP TABLE IF EXISTS claims")
    db.execute("CREATE TABLE claims (id INTEGER PRIMARY KEY, team TEXT, days_open INTEGER, status TEXT)")
    db.executemany("INSERT INTO claims VALUES (?, ?, ?, ?)", GOLDEN)
    db.commit()

def fingerprint(db):
    rows = db.execute("SELECT * FROM claims ORDER BY id").fetchall()
    return hashlib.sha256(repr(rows).encode()).hexdigest()[:12]

db = sqlite3.connect(":memory:")
reset(db)
known = fingerprint(db)
print("known good state:", known)

# a rehearsal closes a claim, which changes the data the next run will show
db.execute("UPDATE claims SET status = 'closed' WHERE id = 2")
print("after rehearsal: ", fingerprint(db), "-> differs:", fingerprint(db) != known)

reset(db)
print("after reset:     ", fingerprint(db), "-> ready:", fingerprint(db) == known)
