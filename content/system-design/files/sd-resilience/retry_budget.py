# 6.7 Resilience: when the neighbours are in trouble
# Program "retry_budget.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A client with a retry budget against a real server that counts what it receives.
import http.client
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
received = 0
broken = lambda n: False                                    # decides whether request number n fails


class Shop(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    wbufsize = -1

    def do_GET(self):
        global received
        received += 1
        self.send_response(503 if broken(received) else 200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


class Client:
    def __init__(self, most=None, ratio=0.1):
        self.conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
        self.most, self.ratio, self.tokens = most, ratio, most

    def once(self):
        self.conn.request("GET", "/")
        r = self.conn.getresponse()
        r.read()
        return r.status == 200

    def get(self, tries=4):
        for attempt in range(tries):
            ok = self.once()
            if self.most is None:                           # no budget: repeat whatever happens
                if ok:
                    return True
                continue
            if ok:
                self.tokens = min(self.most, self.tokens + self.ratio)
                return True
            self.tokens = max(0, self.tokens - 1)
            if self.tokens <= self.most / 2:                # the purse is half empty
                return False
        return False


server = ThreadingHTTPServer(("127.0.0.1", PORT), Shop)
threading.Thread(target=server.serve_forever, daemon=True).start()
for day, rule in (("one failure in 20", lambda n: n % 20 == 0), ("everything fails", lambda n: True)):
    broken = rule
    print(day)
    for name, client in (("no retries at all", None), ("up to 4 tries", Client()), ("4 tries with a budget", Client(most=10))):
        received = 0
        if client is None:
            single = Client()
            good = sum(single.get(tries=1) for _ in range(200))
        else:
            good = sum(client.get() for _ in range(200))
        print(f"  {name:22s} 200 clicks, {good:3d} succeeded, the server received {received}")
server.shutdown()
