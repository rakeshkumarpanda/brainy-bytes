# 6.9 Testing distributed systems
# Program "faults.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A small saboteur between a shop and its stock service. It can delay, answer with an error, or cut in the middle.
import http.client
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))
STOCK, BETWEEN = BASE, BASE + 1
mood = "calm"                                               # what the saboteur does right now


class Stock(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):
        body = json.dumps({"left": 3}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Saboteur(Stock):
    def do_GET(self):
        if mood == "slow":
            time.sleep(1.0)
        if mood == "error":
            return self.send_error(500)
        c = http.client.HTTPConnection("127.0.0.1", STOCK, timeout=5)
        c.request("GET", self.path)
        body = c.getresponse().read()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body[:4] if mood == "cut" else body)
        self.close_connection = True


def ask():
    c = http.client.HTTPConnection("127.0.0.1", BETWEEN, timeout=0.3)
    c.request("GET", "/stock/7")
    r = c.getresponse()
    return r.status, r.read()


def careless():
    try:
        status, body = ask()
        return f"only {json.loads(body)['left']} left"
    except Exception:
        return "sold out"                                   # it will hardly ever happen


def careful():
    try:
        status, body = ask()
        if status != 200:
            return "available, ask us"
        return f"only {json.loads(body)['left']} left"
    except (OSError, http.client.HTTPException):
        return "available, ask us"


for port, handler in ((STOCK, Stock), (BETWEEN, Saboteur)):
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever, daemon=True).start()

print("mood     careless page       careful page")
for mood in ("calm", "slow", "error", "cut", "calm"):
    print(f"{mood:8s} {careless():19s} {careful()}")
