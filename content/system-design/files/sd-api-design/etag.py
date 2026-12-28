# 6.1 API design: REST, GraphQL, gRPC and webhooks
# Program "etag.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Version tags over real HTTP: they save bytes when we read, and they save work when two people write.
import hashlib
import http.client
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
page = {"title": "Opening hours", "text": "Open from 9 to 5. " * 40}
lock = threading.Lock()


def tag():                                                          # a fingerprint of the content, in quotes
    return '"' + hashlib.sha256(json.dumps(page, sort_keys=True).encode()).hexdigest()[:10] + '"'


class Api(BaseHTTPRequestHandler):
    wbufsize = -1

    def answer(self, status, body=b"", **headers):
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("If-None-Match") == tag():              # you have this version already
            return self.answer(304, ETag=tag())
        self.answer(200, json.dumps(page).encode(), ETag=tag())

    def do_PUT(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        want = self.headers.get("If-Match")
        if want is None:
            return self.answer(428)                                 # say which version you have changed
        with lock:                                                  # compare and write as one step
            if want != tag():
                return self.answer(412, ETag=tag())
            page.update(body)
            self.answer(200, ETag=tag())

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", PORT), Api)
threading.Thread(target=server.serve_forever, daemon=True).start()


def call(who, method, body=None, **headers):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    c.request(method, "/pages/hours", json.dumps(body) if body else None, {k.replace("_", "-"): v for k, v in headers.items()})
    r = c.getresponse()
    raw = r.read()
    note = " ".join(f"{k} {v}" for k, v in headers.items()).replace("_", "-")
    print(f"{who:6s} {method} {note:28s} -> {r.status} {r.reason}, {len(raw)} bytes, ETag {r.getheader('ETag')}")
    return r.getheader("ETag"), raw


old, _ = call("phone", "GET")
call("phone", "GET", If_None_Match=old)
print()
tag_a, _ = call("Asha", "GET")
tag_b, _ = call("Ben", "GET")
call("Asha", "PUT", {"text": "Open from 8 to 5."}, If_Match=tag_a)
call("Ben", "PUT", {"title": "Hours"}, If_Match=tag_b)
new, raw = call("Ben", "GET")
print("Ben now sees:", json.loads(raw)["text"])
call("Ben", "PUT", {"title": "Hours"}, If_Match=new)
call("Carl", "PUT", {"text": "Closed."})
print("at the end:", page)
server.shutdown()
