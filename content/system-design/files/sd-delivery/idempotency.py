# 5.2 Idempotency, the outbox, CDC and exactly once
# Program "idempotency.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A payment server that can be asked twice. The client loses an answer, clicks twice and makes mistakes.
import hashlib
import http.client
import json
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE payment (id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, rupees int)")
db.execute("CREATE TABLE idempotency (key text PRIMARY KEY, fingerprint text, status int, body text)")


def pay(key, raw):
    fingerprint = hashlib.sha256(raw).hexdigest()
    with psycopg.connect(DSN) as conn:                      # one transaction for everything below
        new = conn.execute("INSERT INTO idempotency VALUES (%s, %s) ON CONFLICT DO NOTHING", (key, fingerprint)).rowcount
        if not new:
            old, status, body = conn.execute("SELECT fingerprint, status, body FROM idempotency WHERE key = %s", (key,)).fetchone()
            return (status, body) if old == fingerprint else (422, '{"error": "key was used for another request"}')
        number = conn.execute("INSERT INTO payment (rupees) VALUES (%s) RETURNING id", (json.loads(raw)["rupees"],)).fetchone()[0]
        status, body = 201, json.dumps({"payment": number})
        conn.execute("UPDATE idempotency SET status = %s, body = %s WHERE key = %s", (status, body, key))
    return status, body


class Shop(BaseHTTPRequestHandler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        key = self.headers.get("Idempotency-Key")
        status, body = pay(key, raw) if key else (400, '{"error": "Idempotency-Key is missing"}')
        if self.headers.get("X-Lose-Answer"):
            return self.connection.close()                  # the work is done, the answer never leaves
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


def ask(rupees, key=None, lose=False):
    headers = {"Idempotency-Key": key} if key else {}
    if lose:
        headers["X-Lose-Answer"] = "yes"
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    try:
        c.request("POST", "/payments", json.dumps({"rupees": rupees}), headers)
        r = c.getresponse()
        return f"{r.status} {r.read().decode()}"
    except (http.client.HTTPException, OSError):
        return "no answer"


server = ThreadingHTTPServer(("127.0.0.1", PORT), Shop)
threading.Thread(target=server.serve_forever, daemon=True).start()
count = lambda: db.execute("SELECT count(*) FROM payment").fetchone()[0]

key = str(uuid.uuid4())                                     # made once, before the first try
print("first try:        ", ask(500, key, lose=True))
print("second try:       ", ask(500, key), " payments:", count())

key, answers = str(uuid.uuid4()), []
clicks = [threading.Thread(target=lambda: answers.append(ask(800, key))) for _ in range(5)]
for c in clicks:
    c.start()
for c in clicks:
    c.join()
print("five at once:     ", set(answers), " payments:", count())
print("same key, 900:    ", ask(900, key))
print("no key:           ", ask(100))
print("a new key, again 800:", ask(800, str(uuid.uuid4())), " payments:", count())
server.shutdown()
