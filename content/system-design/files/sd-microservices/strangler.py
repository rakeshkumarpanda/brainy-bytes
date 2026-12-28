# 6.8 Monolith to microservices and back
# Program "strangler.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A door in front of an old and a new program. First the new one only gets copies, then real customers.
import http.client
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))
OLD, NEW, DOOR = BASE, BASE + 1, BASE + 2


def old_price(user, amount):
    return amount * 0.9 if user % 50 == 0 else amount       # every 50th is a student. It is written nowhere


def new_price(user, amount):
    return amount * 0.9 if repaired and user % 50 == 0 else amount


class Quiet(BaseHTTPRequestHandler):
    wbufsize = -1

    def log_message(self, *args):
        pass

    def reply(self, body, by):
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Answered-By", by)
        self.end_headers()
        self.wfile.write(body)


def program(name, rule):
    class Program(Quiet):
        def do_GET(self):
            _, _, user, amount = self.path.split("/")
            self.reply(f"{rule(int(user), int(amount)):.2f}".encode(), name)
    return Program


def fetch(port, path):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request("GET", path)
    r = c.getresponse()
    body = r.read()
    c.close()
    return body, r.getheader("X-Answered-By")


class Door(Quiet):
    shadow, percent, differ = False, 0, []

    def do_GET(self):
        user = int(self.path.split("/")[2])
        if user % 100 < Door.percent:                       # the same customer always meets the same program
            body, by = fetch(NEW, self.path)
        else:
            body, by = fetch(OLD, self.path)
            if Door.shadow:
                copy, _ = fetch(NEW, self.path)             # compared and thrown away
                if copy != body:
                    Door.differ.append((user, body.decode(), copy.decode()))
        self.reply(body, by)


for port, handler in ((OLD, program("old", old_price)), (NEW, program("new", new_price)), (DOOR, Door)):
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever, daemon=True).start()


def customers(what):
    Door.differ = []
    by = [fetch(DOOR, f"/price/{user}/200")[1] for user in range(1, 201)]
    print(f"{what:32s} old: {by.count('old'):3d}  new: {by.count('new'):3d}  differences: {len(Door.differ)}")


repaired = False
customers("1. the door only passes on")
Door.shadow = True
customers("2. copies for the new program")
print("   customer, old, new:", Door.differ[:2])
repaired = True
customers("3. copies after the repair")
Door.percent = 10
customers("4. a tenth of the customers")
Door.percent = 100
customers("5. everybody")
