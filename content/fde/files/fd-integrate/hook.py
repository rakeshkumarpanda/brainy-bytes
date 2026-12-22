# 4.6 Enterprise integrations: APIs, webhooks, files and legacy
# Example "hook" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A webhook receiver: check the signature, the age, the event id and the order version, then process or park it
import hmac, hashlib, json, sqlite3

SECRET = b"whsec_made_up_for_this_page"     # shared with the sender, stored in a secrets manager
TOLERANCE = 300                             # seconds, the same default the Stripe libraries use
VALID = {"created", "paid", "shipped"}
db = sqlite3.connect(":memory:")
db.executescript("""CREATE TABLE seen (event_id TEXT PRIMARY KEY);
CREATE TABLE orders (id TEXT PRIMARY KEY, status TEXT, version INTEGER);""")
dead_letters = []

def sign(t, body):
    return hmac.new(SECRET, f"{t}.{body}".encode(), hashlib.sha256).hexdigest()

def receive(t, sig, body, now):
    if not hmac.compare_digest(sign(t, body), sig):
        return 401, "bad signature, rejected"
    if abs(now - t) > TOLERANCE:
        return 400, "too old, a possible replay"
    ev = json.loads(body)
    try:
        db.execute("INSERT INTO seen VALUES (?)", (ev["id"],))
    except sqlite3.IntegrityError:
        return 200, "duplicate, already handled"
    if ev["status"] not in VALID:
        dead_letters.append(ev)
        return 200, "unknown status, parked in the dead letter queue"
    row = db.execute("SELECT version FROM orders WHERE id = ?", (ev["order"],)).fetchone()
    if row and row[0] >= ev["version"]:
        return 200, "older than what we hold, ignored"
    db.execute("INSERT INTO orders VALUES (?, ?, ?) ON CONFLICT(id) DO UPDATE SET status = excluded.status, "
               "version = excluded.version", (ev["order"], ev["status"], ev["version"]))
    return 200, f"processed: order {ev['order']} is now {ev['status']}"

def event(eid, status, version):
    return json.dumps({"id": eid, "order": "A1", "status": status, "version": version})

NOW = 1_800_000_000
deliveries = [
    ("paid",          NOW, event("evt_1", "paid", 2)),
    ("same again",    NOW, event("evt_1", "paid", 2)),
    ("shipped",       NOW, event("evt_3", "shipped", 3)),
    ("late created",  NOW, event("evt_0", "created", 1)),
    ("tampered",      NOW, None),
    ("ten min old",   NOW - 600, event("evt_4", "shipped", 4)),
    ("odd status",    NOW, event("evt_5", "refunded", 5)),
]
for label, t, body in deliveries:
    if body is None:     # signed for 2, then the amount was changed on the way
        body, sig = event("evt_6", "paid", 9), sign(t, event("evt_6", "paid", 2))
    else:
        sig = sign(t, body)
    code, what = receive(t, sig, body, NOW)
    print(f"{label:13s} {code}  {what}")
print("final:", db.execute("SELECT * FROM orders").fetchall(), "dead letters:", len(dead_letters))
