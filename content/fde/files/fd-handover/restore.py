# 6.1 Handover, training and hypercare
# Example "restore" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A restore drill on SQLite: back up, lose the table, restore, and prove the data is the same
import sqlite3

live = sqlite3.connect(":memory:")
live.execute("CREATE TABLE claims (id INTEGER PRIMARY KEY, amount INTEGER, status TEXT)")
live.executemany("INSERT INTO claims (amount, status) VALUES (?, ?)",
                 [(100 + (i * 37) % 900, "paid" if i % 3 else "open") for i in range(40)])
live.commit()

def fingerprint(db):
    n, total = db.execute("SELECT COUNT(*), SUM(amount) FROM claims").fetchone()
    return n, total

before = fingerprint(live)
print("Before the drill:     rows, total amount =", before)

backup = sqlite3.connect(":memory:")
live.backup(backup)                       # step 1: take the backup
print("Backup taken")

live.execute("DROP TABLE claims")         # step 2: simulate the loss
print("Table dropped, the live database is now empty")

backup.backup(live)                       # step 3: restore from the backup
after = fingerprint(live)
print("After the restore:    rows, total amount =", after)

print("Drill passed" if after == before else "Drill FAILED, the backup does not match")
