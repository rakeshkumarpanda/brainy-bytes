# 8.1 URL shortener and pastebin
# Program "redirect.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A real little server that answers with 301 or 302, and a browser that remembers what it is allowed to remember.
import http.client
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
target, seen = {"now": "/old"}, []
ANSWERS = {"/a": (301, None), "/b": (302, None), "/c": (302, "private, max-age=90")}


class Shortener(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):
        status, cache = ANSWERS[self.path]
        seen.append(self.path)
        self.send_response(status)
        self.send_header("Location", target["now"])
        if cache:
            self.send_header("Cache-Control", cache)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


class Browser:
    def __init__(self):
        self.memory = {}

    def click(self, path, second):
        if path in self.memory and second < self.memory[path][1]:
            return self.memory[path][0], "from memory"
        line = http.client.HTTPConnection("127.0.0.1", PORT)
        line.request("GET", path)
        answer = line.getresponse()
        place, cache = answer.getheader("Location"), answer.getheader("Cache-Control") or ""
        line.close()
        if "max-age=" in cache:
            self.memory[path] = place, second + int(cache.split("max-age=")[1])
        elif answer.status == 301:                 # 301 may be kept without being asked to, 302 may not
            self.memory[path] = place, float("inf")
        return place, f"asked, {answer.status}"


server = ThreadingHTTPServer(("127.0.0.1", PORT), Shortener)
threading.Thread(target=server.serve_forever, daemon=True).start()
for path in ANSWERS:
    browser, target["now"], wrong = Browser(), "/old", 0
    seen.clear()
    print(path, ANSWERS[path])
    for n in range(6):                             # one click each minute, the link is changed after the third
        if n == 3:
            target["now"] = "/new"
        place, how = browser.click(path, n * 60)
        bad = place != target["now"]
        wrong += bad
        print(f"   {n * 60:3d} s  {how:12s} goes to {place}{'   WRONG PAGE' if bad else ''}")
    print(f"   the server counted {len(seen)} of 6 clicks, {wrong} went to the wrong page")
server.shutdown()
