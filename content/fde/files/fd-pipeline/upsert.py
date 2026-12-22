# 4.7 Data pipelines for FDEs
# Example "upsert" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Incremental loads: a watermark picks the new rows, an upsert makes a rerun harmless. INSERT alone duplicates.
import sqlite3

src = sqlite3.connect(":memory:")
src.executescript("""
CREATE TABLE claims (id INTEGER PRIMARY KEY, status TEXT, amount REAL, updated_at TEXT);
INSERT INTO claims VALUES (1, 'pending', 120, '2026-03-16 09:00'), (2, 'paid', 80, '2026-03-16 09:30'),
                          (3, 'pending', 45, '2026-03-16 10:15');
""")
dwh = sqlite3.connect(":memory:")
dwh.executescript("""
CREATE TABLE plain (id INTEGER, status TEXT, amount REAL, updated_at TEXT);
CREATE TABLE claims (id INTEGER PRIMARY KEY, status TEXT, amount REAL, updated_at TEXT);
CREATE TABLE watermark (name TEXT PRIMARY KEY, value TEXT);
INSERT INTO watermark VALUES ('claims', '1970-01-01 00:00');
""")

def load(rerun=False):
    mark = dwh.execute("SELECT value FROM watermark WHERE name = 'claims'").fetchone()[0]
    if rerun:
        mark = "1970-01-01 00:00"                      # a rerun or backfill reads the same rows again
    rows = src.execute("SELECT * FROM claims WHERE updated_at > ? ORDER BY updated_at", (mark,)).fetchall()
    dwh.executemany("INSERT INTO plain VALUES (?, ?, ?, ?)", rows)
    dwh.executemany("""INSERT INTO claims VALUES (?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET status = excluded.status, amount = excluded.amount,
        updated_at = excluded.updated_at""", rows)
    if rows:
        dwh.execute("UPDATE watermark SET value = ? WHERE name = 'claims'", (max(r[3] for r in rows),))
    return len(rows)

def counts(when):
    plain = dwh.execute("SELECT COUNT(*) FROM plain").fetchone()[0]
    up = dwh.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
    mark = dwh.execute("SELECT value FROM watermark").fetchone()[0]
    print(f"{when:28s} INSERT table {plain} rows, UPSERT table {up} rows, watermark {mark}")

print("loaded", load()); counts("first run")
src.execute("UPDATE claims SET status = 'paid', updated_at = '2026-03-16 11:00' WHERE id = 1")
src.execute("INSERT INTO claims VALUES (4, 'pending', 60, '2026-03-16 11:05')")
print("loaded", load()); counts("second run, 1 change 1 new")
print("loaded", load(rerun=True)); counts("rerun of everything")
print(dwh.execute("SELECT * FROM claims ORDER BY id").fetchall())
