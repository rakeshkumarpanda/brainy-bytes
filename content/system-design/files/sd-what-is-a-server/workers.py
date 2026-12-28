# 1.1 What happens when you open a link
# Program "workers.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Five requests at once against a server that handles one at a time, then against one that
# starts a thread per request. Each request waits 0.2 s, as if it were waiting for a database.
import http.client
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))


class Slow(BaseHTTPRequestHandler):
    def do_GET(self):
        time.sleep(0.2)                      # the database is thinking
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


def one_request():
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=10)
    c.request("GET", "/")
    c.getresponse().read()
    c.close()


def five_at_once():
    start = time.perf_counter()
    threads = [threading.Thread(target=one_request) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return time.perf_counter() - start


for name, kind in (("one request at a time", HTTPServer), ("a thread per request", ThreadingHTTPServer)):
    server = kind(("127.0.0.1", PORT), Slow)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    took = five_at_once()
    server.shutdown()
    server.server_close()
    print(f"{name:24s} 5 requests took {took:.1f} s")
