# 5.4 Infrastructure as code, pipelines and safe releases
# Example "expandcontract" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Expand and contract on SQLite: old and new code run against the same table during the release, so either can roll back
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE tickets (id INTEGER PRIMARY KEY, title TEXT, priority TEXT)")
db.executemany("INSERT INTO tickets (title, priority) VALUES (?, ?)",
               [("Printer jam", "low"), ("Payroll export fails", "high"), ("VPN slow", "medium")])

def old_code_reads():
    return db.execute("SELECT title, priority FROM tickets ORDER BY id").fetchall()

# Release 1, expand: add the new column. Old code does not know it exists and keeps working.
db.execute("ALTER TABLE tickets ADD COLUMN priority_level INTEGER")
db.execute("UPDATE tickets SET priority_level = CASE priority WHEN 'high' THEN 3 WHEN 'medium' THEN 2 ELSE 1 END")
print("old code after expand:", old_code_reads())

# Release 2: new code writes both columns, and reads the new one. Rolling back to old code is still safe.
def new_code_insert(title, level):
    word = {3: "high", 2: "medium", 1: "low"}[level]
    db.execute("INSERT INTO tickets (title, priority, priority_level) VALUES (?, ?, ?)", (title, word, level))
new_code_insert("Model answers in the wrong language", 3)
print("old code still reads the new row:", old_code_reads()[-1])

# Release 3, contract: only after every server runs new code and a backup exists.
db.execute("ALTER TABLE tickets DROP COLUMN priority")
print("columns now:", [r[1] for r in db.execute("PRAGMA table_info(tickets)")])
