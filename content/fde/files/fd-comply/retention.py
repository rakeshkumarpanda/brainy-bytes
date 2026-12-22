# 4.4 Privacy and compliance for vendor engineers
# Example "retention" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Nightly retention: delete old chat transcripts, but never ones under legal hold. Dry run, then delete.
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE transcripts (id INTEGER, age_days INTEGER, legal_hold INTEGER)")
db.executemany("INSERT INTO transcripts VALUES (?, ?, ?)",
               [(1, 5, 0), (2, 40, 0), (3, 45, 1), (4, 90, 0), (5, 31, 0)])
KEEP_DAYS = 30

due = db.execute("SELECT id FROM transcripts WHERE age_days > ? AND legal_hold = 0", (KEEP_DAYS,)).fetchall()
held = db.execute("SELECT id FROM transcripts WHERE age_days > ? AND legal_hold = 1", (KEEP_DAYS,)).fetchall()
print("Dry run, would delete:", [r[0] for r in due])
print("Past retention but on legal hold, kept:", [r[0] for r in held])
deleted = db.execute("DELETE FROM transcripts WHERE age_days > ? AND legal_hold = 0", (KEEP_DAYS,)).rowcount
left = db.execute("SELECT COUNT(*) FROM transcripts").fetchone()[0]
print(f"Deleted {deleted}, {left} left. Write both numbers to the audit log.")
