# 3.3 System design for FDEs
# Example "outbox" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The transactional outbox: save the change and the event in ONE database transaction,
# then a relay publishes events. A consumer keyed on event id ignores duplicates.
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE claims (id INTEGER PRIMARY KEY, status TEXT)")
db.execute("CREATE TABLE outbox (event_id TEXT PRIMARY KEY, body TEXT, sent INTEGER DEFAULT 0)")
db.execute("INSERT INTO claims VALUES (7, 'open')")
db.commit()

def close_claim(claim_id):
    with db:   # one transaction: both rows are saved, or neither is
        db.execute("UPDATE claims SET status = 'closed' WHERE id = ?", (claim_id,))
        db.execute("INSERT INTO outbox (event_id, body) VALUES (?, ?)",
                   (f"claim-{claim_id}-closed", f"claim {claim_id} closed"))

bus = []
def relay(crash_before_mark=False):
    for event_id, body in db.execute("SELECT event_id, body FROM outbox WHERE sent = 0").fetchall():
        bus.append((event_id, body))                 # publish
        if crash_before_mark:
            print("relay crashed after publishing, before marking sent")
            return
        with db:
            db.execute("UPDATE outbox SET sent = 1 WHERE event_id = ?", (event_id,))

seen = set()
def consumer():
    for event_id, body in bus:
        if event_id in seen:
            print("duplicate ignored:", event_id)
            continue
        seen.add(event_id)
        print("handled:", body)

close_claim(7)
relay(crash_before_mark=True)
relay()                       # the restarted relay sends the same event again
consumer()
print("claim status:", db.execute("SELECT status FROM claims WHERE id = 7").fetchone()[0])
print("events on the bus:", len(bus), "handled once:", len(seen))
