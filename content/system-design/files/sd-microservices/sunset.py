# 6.8 Monolith to microservices and back
# Program "sunset.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# An old path of an API says goodbye in its headers, and a client that listens tells its owner.
import http.client
import os
import threading
from datetime import datetime, timezone
from email.utils import format_datetime, parsedate_to_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
OLD_SINCE = datetime(2027, 1, 1, tzinfo=timezone.utc)
GONE_ON = datetime(2027, 7, 1, tzinfo=timezone.utc)
TODAY = datetime(2027, 6, 1, tzinfo=timezone.utc)        # we pretend, so that the output is always the same


class Api(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):
        self.send_response(200)
        if self.path.startswith("/v1/"):
            self.send_header("Deprecation", f"@{int(OLD_SINCE.timestamp())}")
            self.send_header("Sunset", format_datetime(GONE_ON, usegmt=True))
            self.send_header("Link", '</docs/move-to-v2>; rel="deprecation"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


def call(path):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    c.request("GET", path)
    r = c.getresponse()
    r.read()
    print(path, r.status)
    for name in ("Deprecation", "Sunset", "Link"):
        if r.getheader(name):
            print(f"   {name}: {r.getheader(name)}")
    if r.getheader("Sunset"):
        left = parsedate_to_datetime(r.getheader("Sunset")) - TODAY
        print(f"   note to the owner: this path is gone in {left.days} days")


server = ThreadingHTTPServer(("127.0.0.1", PORT), Api)
threading.Thread(target=server.serve_forever, daemon=True).start()
call("/v2/orders")
call("/v1/orders")
server.shutdown()
