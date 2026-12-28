# 6.8 Monolith to microservices and back
# Program "distance.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The same question three times: to a function, to a program on the same computer, and to one that is sometimes away.
import http.client
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
PRICES = {"book": 20, "pen": 2}


def price(item):
    return PRICES[item]


class PriceService(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    wbufsize = -1
    asked = 0

    def do_GET(self):
        PriceService.asked += 1
        body = json.dumps({"price": price(self.path.strip("/"))}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def ask(conn, item):
    conn.request("GET", "/" + item)
    return json.loads(conn.getresponse().read())["price"]


server = ThreadingHTTPServer(("127.0.0.1", PORT), PriceService)
threading.Thread(target=server.serve_forever, daemon=True).start()

N = 2000
start = time.perf_counter()
total = sum(price("book") for _ in range(N))
near = time.perf_counter() - start

conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=2)
ask(conn, "book")                                      # open the connection before the clock starts
start = time.perf_counter()
total_far = sum(ask(conn, "book") for _ in range(N))
far = time.perf_counter() - start

print("same answer:", total == total_far)
print(f"function call: {near / N * 1e6:8.2f} microseconds")
print(f"HTTP call:     {far / N * 1e6:8.0f} microseconds, over a network add the travel time")
print(f"factor: more than {10 ** (len(str(int(far / near))) - 1):,}")

conn.close()
server.shutdown()
server.server_close()                                  # the price service is gone
print("function:", price("pen"))
try:
    print("service:", ask(http.client.HTTPConnection("127.0.0.1", PORT, timeout=2), "pen"))
except OSError as e:
    print("service:", type(e).__name__)
