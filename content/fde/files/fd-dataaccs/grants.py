# 4.5 Getting safe access to customer data
# Example "grants" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Least privilege in SQLite: an authorizer plays the database role, and a view plays row level security
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE patients (id INTEGER PRIMARY KEY, name TEXT, nhs_no TEXT, region TEXT, age INTEGER);
CREATE TABLE billing (patient_id INTEGER, amount INTEGER);
INSERT INTO patients VALUES (1, 'Ana', '900 000 0001', 'north', 34), (2, 'Ben', '900 000 0002', 'south', 58),
                            (3, 'Cleo', '900 000 0003', 'north', 71), (4, 'Dev', '900 000 0004', 'south', 45);
INSERT INTO billing VALUES (1, 120), (2, 80);
CREATE VIEW north_patients AS SELECT id, name, nhs_no, region, age FROM patients WHERE region = 'north';
""")

ROLE = {"views": {"north_patients"}, "hide": {"nhs_no"}, "write": False}   # the grant for the FDE role

def authorizer(action, arg1, arg2, dbname, source):
    if action in (sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE):
        return sqlite3.SQLITE_OK if ROLE["write"] else sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_READ:
        if arg2 in ROLE["hide"]:
            return sqlite3.SQLITE_IGNORE          # the column reads as NULL, like a masking policy
        if arg1 in ROLE["views"] or source in ROLE["views"]:
            return sqlite3.SQLITE_OK              # an approved view, or the table read through it
        return sqlite3.SQLITE_DENY                # any other table, or the table directly
    return sqlite3.SQLITE_OK

db.set_authorizer(authorizer)
queries = [
    "SELECT name, age FROM north_patients",
    "SELECT name, nhs_no FROM north_patients",
    "SELECT name FROM patients WHERE region = 'south'",
    "SELECT SUM(amount) FROM billing",
    "UPDATE patients SET region = 'east' WHERE id = 1",
]
for q in queries:
    try:
        rows = db.execute(q).fetchall()
        print("ALLOWED", q, "->", rows)
    except sqlite3.DatabaseError as e:
        print("DENIED ", q, "->", e)
