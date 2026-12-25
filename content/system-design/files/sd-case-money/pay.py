# 8.7 Design payments, a wallet and a stock exchange
# Program "pay.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# One payment, a server that dies at the worst moment, and a customer who presses again. Real HTTP, real Postgres.
import hashlib
import json
import os
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE payment (key text PRIMARY KEY, body text NOT NULL, state text NOT NULL, bank_ref text)")
db.execute("CREATE TABLE entry (key text NOT NULL, account text NOT NULL, amount bigint NOT NULL)")


class Bank(BaseHTTPRequestHandler):                            # another company. It remembers keys too
    done, wbufsize = {}, -1

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        key = self.headers.get("Idempotency-Key") or f"no key {len(self.done)}"
        ref = self.done.setdefault(key, (f"ref-{len(self.done) + 1}", body["amount"]))[0]
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"ref": ref}).encode())

    def log_message(self, *a):
        pass


def bank(amount, key=None):
    headers = {"Idempotency-Key": key} if key else {}
    q = urllib.request.Request(f"http://127.0.0.1:{PORT}/charge", json.dumps({"amount": amount}).encode(), headers)
    return json.load(urllib.request.urlopen(q))["ref"]


class Crash(Exception):
    pass


def careless(amount, crash=False):
    ref = bank(amount)
    if crash:
        raise Crash("the server died after the bank had said yes")
    return 200, ref


def careful(key, amount, crash=False):
    body = hashlib.sha256(str(amount).encode()).hexdigest()[:12]
    db.execute("INSERT INTO payment VALUES (%s, %s, 'started') ON CONFLICT DO NOTHING", (key, body))      # 1. write the intention
    old, state, ref = db.execute("SELECT body, state, bank_ref FROM payment WHERE key = %s", (key,)).fetchone()
    if old != body:
        return 422, "this key belongs to another request"
    if state == "done":
        return 200, ref + " (the stored answer)"
    ref = bank(amount, key)                                    # 2. ask the bank, with the same key every time
    if crash:
        raise Crash("the server died after the bank had said yes")
    with db.transaction():                                     # 3. result and entries together
        won = db.execute("UPDATE payment SET state = 'done', bank_ref = %s WHERE key = %s AND state = 'started'", (ref, key)).rowcount
        if won:
            db.execute("INSERT INTO entry VALUES (%s, 'customer', %s), (%s, 'shop', %s)", (key, -amount, key, amount))
    return 200, ref


def press(times, way, *args):
    for n in range(1, times + 1):
        try:
            print(f"  press {n}:", *way(*args, crash=n == 1))
        except Crash as e:
            print(f"  press {n}: no answer,", e)


server = ThreadingHTTPServer(("127.0.0.1", PORT), Bank)
threading.Thread(target=server.serve_forever, daemon=True).start()

print("without a key")
press(2, careless, 45_000)
print("  the bank took", sum(a for _, a in Bank.done.values()) / 100)

Bank.done.clear()
print("with a key")
press(3, careful, "k-5f0c", 45_000)
print("  the bank took", sum(a for _, a in Bank.done.values()) / 100, "  entries in our ledger:", db.execute("SELECT count(*) FROM entry").fetchone()[0])
print("  same key, other amount:", *careful("k-5f0c", 99_000))
server.shutdown()
