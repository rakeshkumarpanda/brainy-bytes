# 6.7 Resilience: when the neighbours are in trouble
# Program "bulkheads.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# One service, two neighbours on a real server. The reviews hang, the stock is healthy.
import http.client
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))


class Neighbours(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):
        time.sleep(2.0 if self.path == "/reviews" else 0.02)
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


class Crowded(ThreadingHTTPServer):
    request_queue_size = 100
    daemon_threads = True


def fetch(path):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    c.request("GET", path)
    c.getresponse().read()
    c.close()


def minute(pool_for):
    """20 customers want reviews and 20 want to buy. Who has waited less than half a second?"""
    quick = []

    def visit(path, came):
        fetch(path)
        if path == "/stock" and time.perf_counter() - came < 0.5:
            quick.append(1)

    jobs = [pool_for(p).submit(visit, p, time.perf_counter()) for _ in range(20) for p in ("/reviews", "/stock")]
    for j in jobs:
        j.result()
    return len(quick)


server = Crowded(("127.0.0.1", PORT), Neighbours)
threading.Thread(target=server.serve_forever, daemon=True).start()

one = ThreadPoolExecutor(10)
print("one pool of 10 workers:     buyers served quickly:", minute(lambda path: one), "of 20")
shares = {"/reviews": ThreadPoolExecutor(4), "/stock": ThreadPoolExecutor(6)}
print("4 for reviews, 6 for stock: buyers served quickly:", minute(lambda path: shares[path]), "of 20")
server.shutdown()
