# 1.3 Latency numbers, percentiles and estimation
# Program "percentiles.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# 1,000 real requests to a local server. Most answer at once, a few hit a slow path, as real services do.
import http.client
import math
import os
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
random.seed(7)
slow_paths = set(random.sample(range(1000), 15))     # 1.5 percent of requests take a slow path


class Service(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"                    # keep the connection open between requests
    wbufsize = -1                                    # send headers and body together

    def do_GET(self):
        n = int(self.path.strip("/"))
        time.sleep(0.05 if n in slow_paths else 0.001)   # 50 ms for a cache miss, 1 ms for a hit
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", PORT), Service)
threading.Thread(target=server.serve_forever, daemon=True).start()

conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
times = []
for n in range(1000):
    t0 = time.perf_counter()
    conn.request("GET", f"/{n}")
    conn.getresponse().read()
    times.append((time.perf_counter() - t0) * 1000)
conn.close()
server.shutdown()

times.sort()
def pct(p):
    return times[max(0, math.ceil(p * len(times) / 100) - 1)]

print(f"requests {len(times)}, mean {sum(times) / len(times):.1f} ms")
for p in (50, 90, 99, 99.9):
    print(f"p{p:<5} {pct(p):6.1f} ms")
print(f"max    {times[-1]:6.1f} ms")
print(f"slow requests: {sum(t > 25 for t in times)}")
