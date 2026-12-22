# 4.4 Privacy and compliance for vendor engineers
# Example "dsr" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A data subject request runner: find one person in every store, plan an action per store, dry run first.
import json, sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE customers (id INTEGER PRIMARY KEY, email TEXT, name TEXT);
CREATE TABLE claims (id INTEGER PRIMARY KEY, customer_id INTEGER, amount INTEGER, legal_hold INTEGER);
INSERT INTO customers VALUES (1, 'ana@example.com', 'Ana Silva'), (2, 'ben@example.com', 'Ben Okafor');
INSERT INTO claims VALUES (10, 1, 4000, 0), (11, 1, 900, 1), (12, 2, 1200, 0);
""")
INDEX = ['{"id": "c1", "subject": "ana@example.com", "text": "Ana reports water damage"}',
         '{"id": "c2", "subject": "ben@example.com", "text": "Ben asks about cover"}']
LOGS = ["12-01 chat user=ana@example.com claim=10", "12-02 chat user=ben@example.com claim=12"]
EVALS = [{"case": 7, "subject": "ana@example.com"}]

def plan(email):
    acts = []
    row = db.execute("SELECT id FROM customers WHERE email = ?", (email,)).fetchone()
    if row:
        acts.append(("database", f"customer {row[0]}", "delete"))
        for cid, hold in db.execute("SELECT id, legal_hold FROM claims WHERE customer_id = ?", row):
            acts.append(("database", f"claim {cid}", "retain, legal hold" if hold else "delete"))
    acts += [("vector index", json.loads(d)["id"], "delete chunk") for d in INDEX if email in d]
    acts += [("logs", f"line {i}", "mask email") for i, l in enumerate(LOGS) if email in l]
    acts += [("eval set", f"case {e['case']}", "replace with a synthetic case") for e in EVALS if e["subject"] == email]
    acts.append(("backups", "nightly", "expire in 35 days, re-apply deletions on any restore"))
    return acts

for store, item, action in plan("ana@example.com"):
    print(f"DRY RUN  {store:13s} {item:12s} {action}")
