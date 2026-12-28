# 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
# Program "session.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Sessions with a cookie: a random number in the browser, everything else on the server.
import hashlib
import http.client
import json
import os
import secrets
import threading
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer

import redis

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
IDLE = 1800                                                     # half an hour without a request ends the session


def key(sid):                                                   # the store holds only a fingerprint of the number
    return "sess:" + hashlib.sha256(sid.encode()).hexdigest()


def open_session(user):
    sid = secrets.token_urlsafe(32)                             # 256 random bits
    r.hset(key(sid), mapping={"user": user})
    r.expire(key(sid), IDLE)
    r.sadd(f"sessions:{user}", key(sid))
    return sid


class Shop(BaseHTTPRequestHandler):
    def do_GET(self):
        self.act()

    def do_POST(self):
        self.act()

    def act(self):
        jar = SimpleCookie(self.headers.get("Cookie", ""))
        sid = jar["__Host-sid"].value if "__Host-sid" in jar else ""
        user = r.hget(key(sid), "user") if sid else None
        if user:
            r.expire(key(sid), IDLE)                            # still in use, so the half hour starts again
        if self.command == "POST" and self.headers.get("Origin") != "https://shop.example":
            return self.say(403, {"error": "foreign page"})
        if self.path == "/login":                               # the password was checked before, see login.py
            new = open_session("asha")                          # always a new number, never the one the browser came with
            return self.say(200, {"hello": "asha"}, f"__Host-sid={new}; Path=/; Secure; HttpOnly; SameSite=Lax")
        if not user:
            return self.say(401, {"error": "please log in"})
        if self.path == "/logout-everywhere":
            r.delete(*r.smembers(f"sessions:{user}"), f"sessions:{user}")
            return self.say(200, {"bye": user}, "__Host-sid=; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=0")
        self.say(200, {"orders of": user})

    def say(self, status, body, cookie=None):
        self.send_response(status)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


class Browser:
    def __init__(self, sid=""):
        self.sid = sid

    def go(self, method, path, origin="https://shop.example"):
        c = http.client.HTTPConnection("127.0.0.1", PORT)
        c.request(method, path, headers={"Cookie": f"__Host-sid={self.sid}", "Origin": origin})
        a = c.getresponse()
        cookie = a.getheader("Set-Cookie")
        if cookie:
            self.sid, self.flags = cookie.split("=", 1)[1].split(";", 1)
        return a.status, json.loads(a.read())


server = HTTPServer(("127.0.0.1", PORT), Shop)
threading.Thread(target=server.serve_forever, daemon=True).start()
laptop, phone = Browser(sid="a-number-somebody-else-chose"), Browser()
print("before the login: ", *laptop.go("GET", "/orders"))
print("login:            ", *laptop.go("POST", "/login"), "| the old number was kept:", laptop.sid == "a-number-somebody-else-chose")
print("the cookie:       ", len(laptop.sid), "characters |" + laptop.flags)
print("orders:           ", *laptop.go("GET", "/orders"))
print("a foreign page:   ", *laptop.go("POST", "/pay", origin="https://evil.example"))
phone.go("POST", "/login")
stored = r.smembers("sessions:asha")
print("sessions of asha: ", len(stored), "| the store knows the number itself:", any(laptop.sid in s for s in stored))
print("logout everywhere:", *phone.go("POST", "/logout-everywhere"))
print("the laptop now:   ", *laptop.go("GET", "/orders"))
server.shutdown()
