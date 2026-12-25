# 7.1 Observability: seeing inside a running system
# Program "tracing.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Three small services on real sockets. Each one passes on the header traceparent and reports its own span.
import http.client
import json
import os
import re
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
FORM = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")
spans = []                                              # stands for the store of the tracing system
PLAN = {"gateway": (0, 20, ["orders"]), "orders": (1, 30, ["stock", "payment"]), "stock": (2, 40, []), "payment": (3, 160, [])}


def serve(name):
    offset, work_ms, calls = PLAN[name]

    class Service(BaseHTTPRequestHandler):
        def do_GET(self):
            found = FORM.match(self.headers.get("traceparent", ""))
            trace, parent, flags = found.groups() if found else (secrets.token_hex(16), None, "01")
            me, start = secrets.token_hex(8), time.perf_counter()
            time.sleep(work_ms / 1000)
            for other in calls:                          # one after the other
                c = http.client.HTTPConnection("127.0.0.1", PORT + PLAN[other][0])
                c.request("GET", "/", headers={"traceparent": f"00-{trace}-{me}-{flags}"})
                c.getresponse().read()
                c.close()
            spans.append(dict(trace=trace, id=me, parent=parent, name=name, start=start, ms=(time.perf_counter() - start) * 1000))
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", PORT + offset), Service)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


servers = [serve(name) for name in PLAN]


def ask(header):
    spans.clear()
    c = http.client.HTTPConnection("127.0.0.1", PORT)
    c.request("GET", "/", headers=header)
    c.getresponse().read()
    time.sleep(0.05)


def show(parent, depth, zero):
    for s in sorted((s for s in spans if s["parent"] == parent), key=lambda s: s["start"]):
        begin = round((s["start"] - zero) * 1000, -1)
        print(f"{'  ' * depth + s['name']:16s} starts at {begin:3.0f} ms, takes about {round(s['ms'], -1):3.0f} ms")
        show(s["id"], depth + 1, zero)


ask({})
print("spans reported:", [s["name"] for s in spans])
print("different trace ids:", len({s["trace"] for s in spans}))
show(None, 0, min(s["start"] for s in spans))
ask({"traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"})
print("a caller with a trace of its own:", {s["trace"] for s in spans})
ask({"traceparent": "00-" + "Z" * 32 + "-00f067aa0ba902b7-01"})
print("a broken header: trace id starts anew:", len({s["trace"] for s in spans}) == 1 and "Z" not in spans[0]["trace"])
for s in servers:
    s.shutdown()
