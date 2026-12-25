# 2.3 CDNs and the edge
# Program "cdn.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A small edge server with a cache, in front of an origin. It obeys the Cache-Control header of the origin.
import http.client
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))
EDGE, ORIGIN = BASE, BASE + 100
menu = {"text": "soup 90, tea 20", "version": 1}
asked = 0                                                   # requests that reached the origin


class Quiet(BaseHTTPRequestHandler):
    wbufsize = -1

    def reply(self, status, body=b"", **headers):
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), str(value))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Origin(Quiet):
    def do_GET(self):
        global asked
        asked += 1
        if self.path == "/account":
            return self.reply(200, b"Asha, 3 orders", Cache_Control="private, no-store")
        tag = f'"v{menu["version"]}"'
        rules = "max-age=1, stale-if-error=60"
        if self.headers.get("If-None-Match") == tag:         # the edge already has this version
            return self.reply(304, ETag=tag, Cache_Control=rules)
        self.reply(200, menu["text"].encode(), ETag=tag, Cache_Control=rules)


class Edge(Quiet):
    store = {}                                              # url -> [body, tag, max age, time]

    def do_GET(self):
        copy = Edge.store.get(self.path)
        if copy and time.time() - copy[3] < copy[2]:
            return self.reply(200, copy[0], X_Cache="HIT", Age=int(time.time() - copy[3]))
        try:
            c = http.client.HTTPConnection("127.0.0.1", ORIGIN, timeout=2)
            c.request("GET", self.path, headers={"If-None-Match": copy[1]} if copy else {})
            r = c.getresponse()
            body = r.read()
        except OSError:                                     # the origin is down
            if copy:
                return self.reply(200, copy[0], X_Cache="STALE")
            return self.reply(502, b"no answer from the origin", X_Cache="ERROR")
        rules = r.getheader("Cache-Control", "")
        if r.status == 304:                                 # not modified: the copy is good again
            copy[3] = time.time()
            return self.reply(200, copy[0], X_Cache="REVALIDATED")
        age = re.search(r"max-age=(\d+)", rules)
        if age and "private" not in rules and "no-store" not in rules:
            Edge.store[self.path] = [body, r.getheader("ETag"), int(age[1]), time.time()]
        self.reply(200, body, X_Cache="MISS")


def get(path):
    before = asked
    c = http.client.HTTPConnection("127.0.0.1", EDGE, timeout=5)
    c.request("GET", path)
    r = c.getresponse()
    text = r.read().decode()
    print(f"  GET {path:9s} {r.status} {r.getheader('X-Cache'):12s} origin asked: {'yes' if asked > before else 'no '}  {text}")


servers = [ThreadingHTTPServer(("127.0.0.1", ORIGIN), Origin), ThreadingHTTPServer(("127.0.0.1", EDGE), Edge)]
for s in servers:
    threading.Thread(target=s.serve_forever, daemon=True).start()
print("the first two visitors")
get("/menu"), get("/menu")
time.sleep(1.1)
print("after the copy is too old")
get("/menu"), get("/menu")
menu.update(text="soup 95, tea 20", version=2)
print("the menu has changed at the origin")
get("/menu")
time.sleep(1.1)
print("a second later")
get("/menu")
print("a private page, twice")
get("/account"), get("/account")
servers[0].shutdown()
servers[0].server_close()
time.sleep(1.1)
print("the origin is down")
get("/menu"), get("/account")
