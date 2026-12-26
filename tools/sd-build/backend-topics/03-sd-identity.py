# Backend engineering 6.3: login and identity, taught defensively. Checked against the OWASP cheat sheets on password storage,
# authentication, forgotten passwords and session management, NIST SP 800-63B-4 (length, blocklist, no periodic change), MDN
# on Set-Cookie, RFC 6238 (TOTP and its test vectors), RFC 7519 through RFC 8725 (JWT best current practice), RFC 6749 (OAuth
# 2.0), RFC 7636 (PKCE and its example), RFC 9700 (best current practice, January 2025), OpenID Connect Core 1.0, and the
# reports of LinkedIn (6 June 2012 and 18 May 2016), Okta (November 2023), GitHub (April 2022) and Facebook (September 2018).
# The programs ran on redis-server 7.0.15, argon2-cffi 25.1.0 and cryptography 51.0.1. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-identity')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('salt', r'''
# Three users, two of them with the same password. What does somebody see who gets hold of the table?
import hashlib

people = {"asha": "tea-and-rain-7", "ben": "sunshine", "carl": "sunshine"}
salts = {"asha": "9f31", "ben": "c07a", "carl": "51de"}      # random in real life, and much longer

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]    # shortened, so that it fits on the page

print("without a salt")
for name, password in people.items():
    print(f"  {name:5s} {digest(password)}")

ready = {digest(p): p for p in ("123456", "password", "sunshine")}      # computed once, years ago
print("  one ready list opens:", [n for n, p in people.items() if digest(p) in ready])

print("with a salt")
for name, password in people.items():
    print(f"  {name:5s} {salts[name]} {digest(salts[name] + password)}")
print("  the ready list opens:", [n for n, p in people.items() if digest(salts[n] + p) in ready])

print("one letter changed:", digest("sunshine"), "and", digest("sunshinf"))
''')

PW = r'''
# Passwords in Argon2id: store, check, and move an old account to the stronger form when its owner logs in.
import hashlib
import hmac
import time

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerifyMismatchError

hasher = PasswordHasher(memory_cost=19 * 1024, time_cost=2, parallelism=1, type=Type.ID)   # 19 MiB, two rounds, one lane

old = "sha1$" + hashlib.sha1(b"tea-and-rain-7").hexdigest()                 # how this company stored it in 2009
weak = PasswordHasher(memory_cost=8 * 1024, time_cost=1, parallelism=1).hash("river-stone-42")
users = {"asha": old, "ben": weak}


def check(name, password):
    stored = users[name]
    if stored.startswith("sha1$"):
        good = hmac.compare_digest(stored[5:], hashlib.sha1(password.encode()).hexdigest())
    else:
        try:
            good = hasher.verify(stored, password)                          # salt and costs stand inside the stored text
        except (VerifyMismatchError, InvalidHashError):
            good = False
    if good and (stored.startswith("sha1$") or hasher.check_needs_rehash(stored)):
        users[name] = hasher.hash(password)                                 # now we know the password, so use the moment
        print(f"   {name}: moved to the new form")
    return good


print("the parts of a stored password:", hasher.hash("anything").split("$")[1:4])
a, b = hasher.hash("same"), hasher.hash("same")
print("the same password twice gives the same text:", a == b, "| both can be checked:", hasher.verify(a, "same"), hasher.verify(b, "same"))
for name, password in (("asha", "wrong"), ("asha", "tea-and-rain-7"), ("asha", "tea-and-rain-7"), ("ben", "river-stone-42")):
    print(name, "->", check(name, password), "| stored as", users[name].split("$")[0] or users[name].split("$")[1])

start = time.perf_counter()
for i in range(200_000):
    hashlib.sha1(b"guess%d" % i).digest()
fast = (time.perf_counter() - start) / 200_000
start = time.perf_counter()
for i in range(10):
    hasher.hash("guess")
slow = (time.perf_counter() - start) / 10
print("Argon2id costs at least 10,000 times as much as SHA-1 here:", slow / fast > 10_000)
print("and one login still takes less than half a second:", slow < 0.5)
'''

LOGIN = r'''
# A login that does not talk too much. Unknown names cost the same time, and guesses are counted for each account and address.
import os
import time

import redis
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
hasher = PasswordHasher(memory_cost=19 * 1024, time_cost=2, parallelism=1)
users = {"asha": hasher.hash("tea-and-rain-7")}
NOBODY = hasher.hash("a password that belongs to nobody")
SAME = "Name or password is wrong."


def failures(key, seconds):
    n = r.incr(key)
    if n == 1:
        r.expire(key, seconds)                                  # the count forgets itself
    return n


def login(name, password, address):
    if int(r.get(f"fail:{name}:{address}") or 0) >= 5 or int(r.get(f"fail:from:{address}") or 0) >= 20:
        return 429, "Too many tries. Please wait a few minutes."
    stored = users.get(name, NOBODY)                            # unknown names are checked against nobody's password
    try:
        good = hasher.verify(stored, password) and name in users
    except VerifyMismatchError:
        good = False
    if not good:
        failures(f"fail:{name}:{address}", 900)
        failures(f"fail:from:{address}", 900)
        return 401, SAME
    r.delete(f"fail:{name}:{address}")
    return 200, "Welcome."


def seconds(name):
    start = time.perf_counter()
    for i in range(5):
        login(name, "wrong", f"test-{name}-{i}")
    return time.perf_counter() - start


print("right password:   ", *login("asha", "tea-and-rain-7", "203.0.113.5"))
print("wrong password:   ", *login("asha", "nope", "203.0.113.5"))
print("unknown name:     ", *login("zoe", "nope", "203.0.113.5"))
known, unknown = seconds("asha"), seconds("zoe")
print("the times differ by less than half:", 0.5 < known / unknown < 2)
answers = [login("asha", f"guess {i}", "198.51.100.9")[0] for i in range(7)]
print("seven guesses from one address:", answers)
print("Asha herself, from her own home:", *login("asha", "tea-and-rain-7", "203.0.113.5"))
answers = [login(f"user{i}", "sunshine", "198.51.100.77")[0] for i in range(22)]
print("one password, 22 names, one address:", answers.count(401), "refused,", answers.count(429), "stopped")
'''

SESS = r'''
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
'''

K.code('jwt', r'''
# A signed token by hand. Anybody can read it, but nobody without the key can change it.
import base64
import hashlib
import hmac
import json

KEY = b"a long random secret that only the server knows"

def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))

def seal(text):
    return b64(hmac.new(KEY, text.encode(), hashlib.sha256).digest())

def sign(claims):
    body = b64(b'{"alg":"HS256","typ":"JWT"}') + "." + b64(json.dumps(claims).encode())
    return body + "." + seal(body)

def check(token, now, issuer, audience):
    body, _, sig = token.rpartition(".")
    head, payload = body.split(".")
    if json.loads(unb64(head)).get("alg") != "HS256":        # we decide the method, not the token
        return "refused: method"
    if not hmac.compare_digest(sig, seal(body)):
        return "refused: seal"
    c = json.loads(unb64(payload))                           # only now do we believe the content
    if c["iss"] != issuer or c["aud"] != audience:
        return "refused: not from there or not for us"
    if now >= c["exp"]:
        return "refused: too old"
    return f"welcome {c['sub']}"

token = sign({"iss": "login.shop", "aud": "orders", "sub": "asha", "exp": 1600})
head, payload, sig = token.split(".")
print("three parts of", len(head), len(payload), len(sig), "characters")
print("anybody can read:", unb64(payload).decode())

changed = b64(unb64(payload).replace(b"asha", b"root"))
unsigned = b64(b'{"alg":"none"}') + "." + changed + "."
for what, t, now, aud in (("as it is", token, 1000, "orders"), ("changed name", f"{head}.{changed}.{sig}", 1000, "orders"),
                          ("without a seal", unsigned, 1000, "orders"), ("at another service", token, 1000, "payments"),
                          ("later", token, 1700, "orders")):
    print(f"{what:18s} {check(t, now, 'login.shop', aud)}")
''')

K.code('totp', r'''
# The six digits in an authenticator app: a shared secret, the clock and one HMAC (RFC 6238).
import hashlib
import hmac
import struct

SECRET = b"12345678901234567890"                             # the test secret of the RFC, never use it

def code(secret, step, digits=6):
    h = hmac.new(secret, struct.pack(">Q", step), hashlib.sha1).digest()
    start = h[-1] & 15                                       # the last half byte says where to look
    number = struct.unpack(">I", h[start:start + 4])[0] & 0x7FFFFFFF
    return str(number % 10 ** digits).zfill(digits)

print("test vector of the RFC at 59 s:", code(SECRET, 59 // 30, 8))

used = -1

def check(typed, now):
    global used
    for step in (now // 30, now // 30 - 1):                  # now, or one step late
        if step > used and hmac.compare_digest(typed, code(SECRET, step)):
            used = step                                      # each code opens the door once
            return True
    return False

phone = code(SECRET, 1000 // 30)
print("the app shows", phone, "at second 1000")
print("typed at 1010:", check(phone, 1010))
print("the same code again at 1012:", check(phone, 1012))
late = code(SECRET, 1030 // 30)
print("a code from 1030, typed at 1055:", check(late, 1055))
print("a code from 1000, typed at 1100:", check(phone, 1100))
''')

PASSKEY = r'''
# A passkey in small: the device signs a random challenge together with the address of the page. The server keeps no secret.
import json
import secrets

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

ES256 = ec.ECDSA(hashes.SHA256())


class Device:                                                   # the phone and its browser
    def __init__(self):
        self.keys = {}

    def register(self, site):
        self.keys[site] = ec.generate_private_key(ec.SECP256R1())
        return self.keys[site].public_key()                     # only the public half leaves the device

    def sign(self, page, challenge):
        site = page.removeprefix("https://")
        if site not in self.keys:
            return None                                         # there is no key for this address
        said = json.dumps({"challenge": challenge, "origin": page}).encode()
        return said, self.keys[site].sign(said, ES256)


class Server:
    page = "https://shop.example"

    def __init__(self):
        self.public, self.open = {}, set()

    def challenge(self):
        c = secrets.token_hex(16)
        self.open.add(c)
        return c

    def login(self, name, answer):
        if answer is None:
            return "no key for this page"
        said, signature = answer
        try:
            self.public[name].verify(signature, said, ES256)
        except InvalidSignature:
            return "refused: signature"
        said = json.loads(said)
        if said["origin"] != self.page:
            return "refused: signed for " + said["origin"]
        if said["challenge"] not in self.open:
            return "refused: challenge unknown or used"
        self.open.discard(said["challenge"])
        return "welcome " + name


shop, phone, other = Server(), Device(), Device()
shop.public["asha"] = phone.register("shop.example")
other.register("shop.example")
answer = phone.sign("https://shop.example", shop.challenge())
print("her phone:                 ", shop.login("asha", answer))
print("the same answer once more: ", shop.login("asha", answer))
print("another phone:             ", shop.login("asha", other.sign("https://shop.example", shop.challenge())))
print("on a page that looks alike:", shop.login("asha", phone.sign("https://sh0p.example", shop.challenge())))
'''

OAUTH = r'''
# OAuth 2.0 with PKCE. A print shop wants to read Asha's photos, and it never sees her password.
import base64
import hashlib
import http.client
import json
import os
import secrets
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
BACK = "https://print.example/back"
clients = {"print-shop": {"redirect_uris": [BACK], "scopes": {"photos.read"}}}
codes, access, refresh = {}, {}, {}                             # what the login server remembers


def s256(text):
    return base64.urlsafe_b64encode(hashlib.sha256(text.encode()).digest()).rstrip(b"=").decode()


def new_tokens(grant):
    a, f = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    access[a], refresh[f] = grant, {"grant": grant, "used": False}
    return {"access_token": a, "token_type": "Bearer", "expires_in": 600, "refresh_token": f, "scope": grant["scope"]}


class Servers(BaseHTTPRequestHandler):
    def do_GET(self):
        path, q = urlparse(self.path).path, {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        if path == "/authorize":                                # the browser of Asha comes here, she is logged in and says yes
            client = clients.get(q["client_id"])
            if not client or q["redirect_uri"] not in client["redirect_uris"]:
                return self.say(400, {"error": "unknown address, no redirect"})
            code = secrets.token_urlsafe(24)
            codes[code] = {"client": q["client_id"], "uri": q["redirect_uri"], "challenge": q["code_challenge"], "used": False,
                           "grant": {"user": "asha", "scope": q["scope"], "alive": True}}
            self.send_response(302)
            self.send_header("Location", q["redirect_uri"] + "?" + urlencode({"code": code, "state": q["state"]}))
            return self.end_headers()
        grant = access.get(self.headers.get("Authorization", "").removeprefix("Bearer "))
        if not grant or not grant["alive"]:                     # the photo server
            return self.say(401, {"error": "invalid_token"})
        if path == "/photos" and "photos.read" in grant["scope"].split():
            return self.say(200, {"photos of": grant["user"], "files": 3})
        self.say(403, {"error": "insufficient_scope"})

    def do_POST(self):                                          # /token, called by the server of the print shop
        q = {k: v[0] for k, v in parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode()).items()}
        if q["grant_type"] == "authorization_code":
            c = codes.get(q["code"])
            if c and c["used"]:
                c["grant"]["alive"] = False                     # a code came twice: somebody has a copy, so end everything
                return self.say(400, {"error": "invalid_grant", "why": "code used twice"})
            if not c or c["client"] != q["client_id"] or c["uri"] != q["redirect_uri"] or s256(q["code_verifier"]) != c["challenge"]:
                return self.say(400, {"error": "invalid_grant", "why": "wrong verifier"})
            c["used"] = True
            return self.say(200, new_tokens(c["grant"]))
        f = refresh.get(q["refresh_token"])
        if not f or f["used"] or not f["grant"]["alive"]:
            if f:
                f["grant"]["alive"] = False
            return self.say(400, {"error": "invalid_grant", "why": "refresh token used twice"})
        f["used"] = True
        self.say(200, new_tokens(f["grant"]))

    def say(self, status, body):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


def call(method, path, form=None, token=None):
    c = http.client.HTTPConnection("127.0.0.1", PORT)
    c.request(method, path, urlencode(form) if form else None, {"Authorization": f"Bearer {token}"} if token else {})
    a = c.getresponse()
    text = a.read()
    return a.status, json.loads(text) if text else a.getheader("Location")


def begin(uri=BACK):                                            # the print shop sends the browser away
    verifier, state = secrets.token_urlsafe(32), secrets.token_urlsafe(16)
    status, to = call("GET", "/authorize?" + urlencode({"response_type": "code", "client_id": "print-shop", "redirect_uri": uri,
                      "scope": "photos.read", "state": state, "code_challenge": s256(verifier), "code_challenge_method": "S256"}))
    if status != 302:
        return status, to, None
    back = {k: v[0] for k, v in parse_qs(urlparse(to).query).items()}
    assert back["state"] == state                               # this answer belongs to the question of this browser
    return status, back["code"], verifier


def swap(code, verifier):
    return call("POST", "/token", {"grant_type": "authorization_code", "code": code, "code_verifier": verifier,
                                   "client_id": "print-shop", "redirect_uri": BACK})


server = HTTPServer(("127.0.0.1", PORT), Servers)
threading.Thread(target=server.serve_forever, daemon=True).start()
print("the example of RFC 7636:", s256("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"))
status, code, verifier = begin()
print("1 back in the browser:  ", status, "with a code of", len(code), "characters")
status, t = swap(code, verifier)
print("2 code for tokens:      ", status, sorted(t))
print("3 the photos:           ", *call("GET", "/photos", token=t["access_token"]))
print("  the mails:            ", *call("GET", "/mails", token=t["access_token"]))
status, t2 = call("POST", "/token", {"grant_type": "refresh_token", "refresh_token": t["refresh_token"]})
print("4 a fresh pair:         ", status, "| new refresh token:", t2["refresh_token"] != t["refresh_token"])
print("  the old one again:    ", *call("POST", "/token", {"grant_type": "refresh_token", "refresh_token": t["refresh_token"]}))
print("  the photos now:       ", *call("GET", "/photos", token=t2["access_token"]))
_, code, verifier = begin()
print("stolen code, no verifier:", *swap(code, secrets.token_urlsafe(32)))
print("a foreign address:       ", *begin("https://evil.example/back")[:2])
server.shutdown()
'''

OIDC = r'''
# OpenID Connect: the login server signs an ID token, and the shop checks every part of it before it believes a word.
import base64
import json
import secrets

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

ISSUER, CLIENT, NOW = "https://login.example", "tea-shop", 1_000_000


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class LoginServer:
    def __init__(self):
        self.keys, self.current = {}, None
        self.rotate("2026-11")

    def rotate(self, kid):
        self.keys[kid], self.current = rsa.generate_private_key(public_exponent=65537, key_size=2048), kid

    def jwks(self):                                             # a public address, everybody may read it
        return {kid: k.public_key() for kid, k in self.keys.items()}

    def id_token(self, **changes):
        claims = {"iss": ISSUER, "aud": CLIENT, "sub": "u-81723", "email": "asha@mail.example", "email_verified": True, "iat": NOW, "exp": NOW + 300, **changes}
        body = b64(json.dumps({"alg": "RS256", "kid": self.current}).encode()) + "." + b64(json.dumps(claims).encode())
        return body + "." + b64(self.keys[self.current].sign(body.encode(), padding.PKCS1v15(), hashes.SHA256()))


class Shop:
    def __init__(self, login):
        self.login, self.known, self.fetched, self.accounts = login, {}, 0, {}

    def key(self, kid):
        if kid not in self.known:                               # an unknown key: look once at the address of the issuer
            self.known, self.fetched = self.login.jwks(), self.fetched + 1
        return self.known.get(kid)

    def enter(self, token, nonce):
        body, _, sig = token.rpartition(".")
        head, payload = (json.loads(unb64(x)) for x in body.split("."))
        key = self.key(head.get("kid"))
        if head.get("alg") != "RS256" or key is None:
            return "refused: method or key"
        try:
            key.verify(unb64(sig), body.encode(), padding.PKCS1v15(), hashes.SHA256())
        except InvalidSignature:
            return "refused: signature"
        if payload["iss"] != ISSUER:
            return "refused: issuer"
        if payload["aud"] != CLIENT:
            return "refused: made for " + payload["aud"]
        if NOW >= payload["exp"]:
            return "refused: too old"
        if payload.get("nonce") != nonce:
            return "refused: belongs to another login"
        who = (payload["iss"], payload["sub"])                  # this pair is the person, not the mail address
        new = who not in self.accounts
        number = self.accounts.setdefault(who, len(self.accounts) + 1)
        return f"account {number}" + (" (new)" if new else "")


login = LoginServer()
shop = Shop(login)
n = secrets.token_urlsafe(16)
print("first visit:           ", shop.enter(login.id_token(nonce=n), n))
print("new mail address:      ", shop.enter(login.id_token(nonce=n, email="asha.new@mail.example"), n))
print("same mail, other person:", shop.enter(login.id_token(nonce=n, sub="u-99001"), n))
print("made for another shop: ", shop.enter(login.id_token(nonce=n, aud="photo-app"), n))
print("another login attempt: ", shop.enter(login.id_token(nonce="somebody-elses"), n))
print("yesterday:             ", shop.enter(login.id_token(nonce=n, exp=NOW - 86400), n))
login.rotate("2026-12")
print("after a key change:    ", shop.enter(login.id_token(nonce=n), n), "| keys fetched", shop.fetched, "times")
fake = LoginServer()
print("signed by somebody else:", shop.enter(fake.id_token(nonce=n), n))
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('storing', 'Storing a password so that even you cannot read it', f'''
<h3>The guard with a bad memory</h3>
<p>A club has a guard who must recognise 500 members by a secret word. He could write all words on a list. The day somebody steals the list, every word is known. So he does something else. Each member whispers the word, and he throws it into a strange mill that turns every word into a little heap of coloured sand. He keeps only a photo of the sand. When the member comes back and whispers a word, he mills it again and compares the heap with the photo. If they are the same, it was the right word. Nobody can turn the sand back into a word, and this includes the guard.</p>
<p>The guard is your login service, the list is the table of users, and the mill is a <b>hash function</b>, a calculation that turns any text into a fingerprint of fixed length and cannot be run backwards. The picture is right about the main idea, and it hides one danger. A thief with a mill of his own can take the photo home and try words, one after another, until a heap looks the same. Nobody counts his attempts there. The whole art of storing passwords is to make this work at home as slow and as expensive as possible.</p>
<h3>Why you must plan for the theft</h3>
<p>A database gets out in many ways. A backup lies in an open folder, a query in some report has a hole, a laptop is stolen, an employee is angry. You try to prevent all of it, and you still ask: if the table is outside tomorrow, what have we done to our users? It is more than your own service, because many people use the same password in several places. A small forum that loses its passwords also opens the mailboxes of its members.</p>
<p>If passwords are stored as they were typed, all is lost in one second. If they are encrypted, they can be decrypted with a key, and the key usually lies on the same servers. A login does not need the password back. It only needs to compare. So a one way function is enough, and there is nothing that could be decrypted.</p>
<h3>The first try: a fast hash</h3>
<p>SHA-256 is a good hash function, for example for checking a download. The same input always gives the same output, and one changed letter gives something completely different. Exactly this sameness hurts here. If Ben and Carl have the same password, their fingerprints are the same, and everybody who sees the table knows it. Worse, somebody can compute the fingerprints of a million common passwords once and then look them up in every stolen table of the world.</p>
<p>The answer is a <b>salt</b>, a random text for each user that is mixed into the password before the hash. It is stored openly beside the result, as it is not a secret. Its work is to make every user a separate case. The program shows a table before and after.</p>
{run('salt')}
<p>Without a salt the lines of Ben and Carl are equal, and one ready made list opens both accounts. With a salt all three lines are different, although two passwords are still the same, and the list finds nothing. The last line changes one letter, and nothing in the result reminds you of the old one. If you change Carl's password in the program, only his own line changes. A salt does not make a weak password strong. Whoever wants Ben's account can still try the words with his salt. But he has to start from the beginning for each user.</p>
<h3>The second step: slow on purpose</h3>
<p>Fast hashes are made to be fast. A graphics card computes billions of them in a second, so a list of a hundred million common passwords is done before you have read this sentence, even with a salt. That is why there are functions made for passwords. They repeat their work many times, and the newer ones also fill a piece of memory, because memory is what a graphics card has too little of when it wants to do thousands of jobs at once. Today the first choice is <b>Argon2id</b>. OWASP, a group that publishes security guides, recommends at least 19 MiB of memory, two rounds and one lane. If you cannot use it, take scrypt, or bcrypt in older systems, which cuts passwords after 72 bytes.</p>
<p>Look at the difference in the player. Choose the way of storing, change the passwords of the four, and watch how many hashes the finder needs and whom he gets.</p>
{viz('sdisalt')}
<p>With the fast hash three calculations served for all users, and two accounts fell together. With the salt the list had to be worked through again for each person. The slow hash needs as many tries as the salted one, but each try costs a real piece of time. And in the last setting, where nobody uses a common word, the list finds nothing at all. This shows how the work is shared: you make each try expensive, and the user should choose something that needs many tries.</p>
{steps('What slowness buys, by hand', [
    'Assume a machine that computes 10 billion fast hashes in a second. This is an example, not a measurement.',
    'A list of 1 billion guesses for one user takes 0.1 seconds. For 1 million users with salts it is 100,000 seconds, a bit more than a day.',
    'Now a slow hash, of which the same machine manages 1,000 in a second.',
    'The same list takes 1,000,000 seconds for one user, which is 11.6 days.',
    'For 1 million users it is more than 30,000 years, so the finder has to choose a few of them and short lists.'])}
<h3>What a real library does</h3>
<p>Never build this yourself. A library picks the salt, runs the function, and packs everything into one text that also names the method and its costs. This last part matters more than it seems. Machines get faster, so you will want to raise the costs some day. But you cannot convert the old entries, because you do not know the passwords. There is only one moment in which you hold one in your hand, and that is a successful login. The program uses this moment. Asha's entry is from 2009, Ben's has costs that are too low today.</p>
{real('passwords', PW, at(PW, ('hasher = PasswordHasher', 'The smallest costs that OWASP recommends. Raise them until a login takes as long as you can afford.'), ('hmac.compare_digest', 'Compares without stopping at the first difference, so the time tells nothing.'), ('hasher.verify(stored', 'Reads salt and costs from the stored text, hashes again and compares.'), ('users[name] = hasher.hash', 'The only moment in which an old entry can be made stronger.')), why='It needs the package argon2-cffi.')}
<p>The stored text begins with the name of the method, its version and its costs: 19,456 KiB of memory, 2 rounds, 1 lane. After them come the salt and the result. The same password hashed twice gives two different texts, and both can be checked. Asha's wrong password changes nothing. With the right one her old entry is replaced at once, and Ben's as well. The last lines compare the costs. One try with Argon2id is more than 10,000 times as expensive as one with SHA-1 on this machine, and a login still takes less than half a second. If you raise <code>memory_cost</code> to 64 MiB, the login becomes slower, and one server can handle fewer logins at the same time.</p>
<p>For the accounts of people who never come back, do not wait for ever. Either wrap the old fingerprint into the new function, or delete the old entry after some months and let these people set a new password by mail.</p>
{story('Six and a half million, and then more than a hundred', '6 June 2012 and 18 May 2016', '<p>In June 2012 about 6.5 million hashed passwords of LinkedIn members appeared in public. They had been stored with a hash but without a salt. The company had more than 175 million members then, closed the accounts it knew to be affected and added salts. Four years later it became known that the theft had been larger: mail addresses and password hashes of more than 100 million members were offered. The company then ended the passwords of all accounts that had not changed theirs since 2012. So a theft can be older and bigger than you know, and old entries are a danger as long as they exist.</p>', 'https://news.linkedin.com/2012/06/linkedin-summarizes-password-theft-and-member-security-efforts')}
<h3>Which passwords to accept</h3>
<p>Rules such as one capital letter, one digit and one special sign lead to Sunshine1! on every second desk. The American institute for standards, NIST, now says the opposite of what many of us learned. Ask for length, at least 15 signs where the password is the only proof, and at least 8 where a second one follows. Allow at least 64. Allow every sign and also spaces, and let password managers paste. Do not ask for special signs, and do not force a change every 90 days. Compare each new password with a list of common and stolen ones and refuse it if it stands there. And force a change if you have a sign that it was stolen.</p>
<h3>The price, and the limits</h3>
<p>A slow hash is work for your server as well. If 200 people log in within a second and each check needs 20 MiB, this is 4 GB of memory for a moment. After an outage, when everybody logs in again, this can be the narrowest place of the whole system, so the number of checks at the same time needs a limit. This is another reason to spread returns, as the last chapter showed. You can also add a <b>pepper</b>, a secret that is the same for all users and is kept outside the database, so that the table alone is useless.</p>
<p>People often say that their passwords are safe because they are encrypted. If they really are, then somebody can decrypt them, and that somebody can be robbed. The right sentence is: we do not know your password, and we never did. Take Argon2id from a good library, let it choose the salts, raise the costs over the years, and accept long passwords without strange rules.</p>
''', kw=['password', 'hash', 'salt', 'pepper', 'Argon2id', 'scrypt', 'bcrypt', 'SHA-256', 'rehash', 'NIST', 'OWASP', 'blocklist'])

K.lesson('login', 'The door itself: a login that does not talk too much', f'''
<h3>The receptionist who says nothing useful</h3>
<p>Somebody calls a hotel and asks to be connected to Mr Rao in room 12. A friendly receptionist says: he is in room 14, I will connect you. She has just told a stranger that Mr Rao stays here and where. A trained one says: if there is a guest of this name, I will pass on your message. She says the same for guests and for people she has never heard of. And if the same voice calls for the thirtieth time with another name, she stops answering.</p>
<p>A login page has the same three duties. It lets the right people in, it tells strangers nothing, and it notices when somebody tries too much. The receptionist recognises a voice, though, and your server sees only network addresses, which can belong to a whole university or change with every request. So counting is harder than in the hotel.</p>
<h3>Three attacks that need no stolen table</h3>
<p>Let us look at the door from the side of the defender. In the first case somebody tries many passwords for one name. In the second he tries one common password for very many names, so that no single account sees more than one failure. In the third he has a list of names and passwords that were stolen somewhere else and tries each pair once, hoping that people use the same password twice. This third one is called credential stuffing, and it works because a part of these pairs is still right. In all three cases it helps him to know which names exist, because then he does not waste his tries.</p>
<h3>Say the same, and take the same time</h3>
<p>So the first rule is that every failure looks alike. Do not write that the name is unknown in one case and that the password is wrong in the other. Write one sentence for both. The same goes for the page for a forgotten password, which always says that a mail is on its way if there is such an account, and for the page on which new people register.</p>
<p>The words are not enough, because time talks as well. If the name is unknown, a simple program answers at once. If the name exists, it first computes the slow hash of the last lesson, which takes perhaps 40 ms. Anybody with a stop watch can tell the two apart. The repair is to compute a hash in any case. For unknown names the server checks the password against a stored hash that belongs to nobody, and then refuses.</p>
<h3>Count, and choose carefully what you count</h3>
<p>You know counters with an end from the chapter on rate limiting. Here the question is the key. If you count only for each address, a network of a thousand machines gets a thousand times as many tries. If you count only for each account and lock it after five failures, anybody can lock out Asha by typing nonsense five times, and she cannot do anything about it. So count more than one thing. Count failures for the pair of account and address, with a low limit. Count failures for the address over all accounts, with a higher one. And count failures for the account over all addresses. When this last number becomes unusual, do not lock the account but ask for more: a second factor, or a confirmation by mail.</p>
{steps('One night at the door, by hand', [
    'A program at one address tries 5 passwords for Asha. Its counter for this pair is 5, and the door closes for 15 minutes.',
    'It turns to other names, one try each. After 15 more failures the counter of the address is 20, and this door closes, too.',
    'It moves to 1,000 other addresses and gets 5 tries for Asha from each of them, 5,000 in all.',
    'Each address looks harmless now, but the counter of the account says 5,000 failures in one night.',
    'From the hundredth failure on, the login of Asha also asks for a code from her phone. The 5,000 tries become useless, and Asha can still get in.'])}
<h3>The door in code</h3>
<p>This login uses the real Argon2id and a real Redis for the counters. We try the right password, a wrong one and an unknown name, and we compare the times. Then a program guesses from one address, and Asha logs in from her own at the same moment. At last somebody tries one password with 22 names.</p>
{real('login', LOGIN, at(LOGIN, ('NOBODY = hasher.hash', 'A hash for all names that do not exist. It costs as much as a real check.'), ('r.expire(key, seconds)', 'The first failure starts a clock of 15 minutes. After that, the counter is gone.'), ('>= 5 or', 'Look at both counters before the expensive hash, so that guessing does not cost you computing time.'), ('and name in users', 'Even if somebody finds the password of nobody, nobody has no account.')), needs=('redis',), why='It counts failures in Redis.')}
<p>The wrong password and the unknown name give the same status and the same words, and their times are close together. Without <code>NOBODY</code> the unknown name would answer many times faster. The guesser gets five refusals and then 429, which means too many requests. Asha is not disturbed, since the pair of her name and her own address has a counter of its own. The last line shows the one password with many names: 20 were refused, and 2 were stopped by the counter of the address. If you raise the limit of 20 to 100, all 22 come through to the check. In a university with one public address for 10,000 students you may have to do that, and rely on the other counters.</p>
<h3>The side door: a forgotten password</h3>
<p>Resetting a password is a second login, and often a much weaker one. Do it like this. Create a random token that nobody can guess, send it as a link by mail, and store only its hash, because a token opens an account just like a password does. Let it work once, and let it end after perhaps half an hour. Build the link from an address in your configuration and never from the Host header of the request, because the sender of a request can write there what he likes. After the change, end all sessions of the account, send a message to the owner, and ask for a normal login. Never lock or change anything before the token has been shown, since anybody can type any mail address into that form.</p>
<p>Questions such as the name of your first pet belong into a museum. The answers can be found or guessed. The strength of an account is the strength of its weakest door, so a perfect login with a careless help desk is a careless login.</p>
{field('a login page', [
    ['The number of failures rises tenfold at night', 'Somebody tries stolen pairs. Watch the share of failures and the number of different names for each address, and ask for a second factor.'],
    ['Users complain that they are locked out', 'Your lock can be triggered by strangers. Count pairs, and ask for more proof instead of locking.'],
    ['The CPU of the login service is at 100 percent', 'Slow hashes add up. Check the counters first, and limit how many hashes run at the same time.'],
    ['Passwords in the log', 'People type them into the field for the name. Never log what was typed there, and never log request bodies of this page.']])}
<h3>What you should not build at all</h3>
<p>A login is a small page with a long tail: resets, second factors, stolen lists, devices, support cases, laws. If your product is not about identity, take a ready identity server, open source or rented, and connect to it as the lessons on OAuth and OpenID Connect show. You keep the understanding, which you need to configure it, and give away the night shifts. Build it yourself if you have people who will look after it for years.</p>
<p>Many people think that a picture puzzle at the login solves the problem of the guessing programs. It annoys all honest visitors, and there are services that solve such puzzles for little money. Show it, if at all, only after a counter has become suspicious. A good door gives the same answer to every stranger, needs the same time for it, and counts in more than one way.</p>
''', kw=['login', 'enumeration', 'credential stuffing', 'throttling', 'lockout', 'generic error', 'timing', 'password reset', '429', 'dummy hash'])

K.lesson('factors', 'More than a password: codes from the phone, and passkeys', f'''
<h3>The bank vault with two keys</h3>
<p>In an old bank the vault needs two keys, and two different people carry them. A thief who picks one pocket gets nothing. Nobody claims that either key is perfect. The strength comes from the fact that two separate accidents must happen. If both keys hung on the same ring, the second one would be decoration.</p>
<p>For a login the keys are different kinds of proof, called <b>factors</b>: something you know, such as a password, something you have, such as your phone, and something you are, such as a fingerprint. Using two different kinds is multi-factor authentication, or MFA. Two passwords do not count, because one bad moment gives away both. The picture of the vault leaves out one thing. A key does not care who asks for it, while people type their codes into any page that looks right. This difference decides which second factor is good and which one is only better than nothing.</p>
<h3>Why one factor is not enough</h3>
<p>All the care of the last two lessons ends where the user has the same password on a careless website, or tells it to a friendly caller. You cannot prevent this from your side. But you can arrange things so that the password alone opens nothing. OWASP calls a second factor by far the best defence against most attacks on passwords, and quotes an analysis by Microsoft according to which it would have stopped 99.9 percent of the taken over accounts.</p>
<h3>Six digits from a clock</h3>
<p>The codes in an authenticator app look like magic, since the phone needs no network for them. The idea is small. When you set it up, the server creates a random secret and shows it as a square code, which the phone reads. From then on both know the same secret. Both also know the time. They divide the seconds since 1970 by 30, which gives a counter that rises by one every half minute, and they mix this number with the secret in an HMAC, the keyed fingerprint you know from the webhooks. From the result they take a few bits and turn them into six digits. This is called <b>TOTP</b>, a one time password based on time, and it is written down in RFC 6238.</p>
{steps('A code, step by step', [
    'The clock says 1,000 seconds. 1,000 ÷ 30 = 33.3, so the counter is 33.',
    'HMAC of the secret and the number 33 gives 20 bytes.',
    'The last half byte is a number from 0 to 15. It says at which byte to begin.',
    'Four bytes from there make a large number. Its first bit is set to zero.',
    'The last six digits of this number are the code. With a counter of 34 everything is different.'])}
<p>The program computes such codes. The RFC contains examples for testing, so we can see at once whether we have understood it. Then we play a login, a repetition and two late ones.</p>
{run('totp')}
<p>The first line is the value printed in the RFC for second 59, so the calculation is right. The code from second 1000 is accepted at 1010. At 1012 the same code is refused, because the server remembers the last counter it has accepted. Without this memory, somebody who looks over your shoulder could use the same digits for another half minute. The code from second 1030 belongs to counter 34 and is typed at 1055, when the counter is 35. The server allows one step of delay, because people type slowly. A code that is 100 seconds old is refused. If you accept five steps instead, slow typers are happy, and a stolen code lives longer.</p>
<p>Six digits are only a million possibilities, so the counters of the last lesson are needed here, too. The server must also store the secret in a readable form, since it has to compute the code. Encrypt it with a key from outside the database. And give the user some long recovery codes for the day on which the phone falls into the sea.</p>
<h3>The weak spot of every code</h3>
<p>Imagine a page that looks exactly like your login, with an address that differs in one letter. The user types name, password and code. The page passes all three on to the real login within the same second and is inside. The code was right, it was fresh, and it did not help. This is called phishing. Codes by text message have this weakness and one more, because a phone number can be moved to another card by a persuasive call to the phone company. Such codes are still far better than nothing, but people should not have to be the ones who compare addresses.</p>
<h3>Passkeys: a proof that knows the address</h3>
<p>A <b>passkey</b> turns this round. When you register, your device creates two keys that belong together. With the private one it can sign, and it never gives this key to the website. The public one goes to the server, and with it anybody can check a signature but nobody can make one. At the login the server sends a <b>challenge</b>, a random text that is used only once. The device asks for your finger or your face, signs the challenge together with the address of the page, and sends the signature. The finger never leaves the device either. It only unlocks the key.</p>
<p>The decisive part is the address. The browser writes it into the signed text itself, and it looks for a key that belongs to exactly this address. On the page with the wrong letter there is no key, so there is nothing the user could give away, even if he wanted to. The next program plays the scene with real signatures. The formats are simpler than in reality, but the checks are the same.</p>
{real('passkey', PASSKEY, at(PASSKEY, ('return self.keys[site].public_key()', 'The server gets only the public half. A stolen table of public keys opens nothing.'), ('if site not in self.keys', 'The browser compares the address, not the tired human.'), ('self.open.discard', 'A challenge is good for one login.')), why='It needs the package cryptography.')}
<p>Asha's phone gets in. The same answer sent again is refused, because its challenge has been used. A phone without her key can sign as much as it likes, and the public key of Asha does not fit. On the page <code>sh0p.example</code>, with a zero in place of the letter, her device finds no key and gives nothing. If you remove the check of the origin from the server, this program still works, since the device behaves well. Keep the check anyway, because not every device in the world does.</p>
<h3>What to offer, and what it costs</h3>
{versus('Second factors', ['', 'Text message', 'Code from an app', 'Passkey'], [
    ['Works without network on the phone', 'No', 'Yes', 'Yes'],
    ['A false page can pass it on', 'Yes', 'Yes', 'No'],
    ['What the server stores', 'A phone number', 'A secret', 'A public key'],
    ['When the device is lost', 'New card, same number', 'Recovery codes', 'Synced copy or a second key']],
    'Offer passkeys first, codes from an app second, and text messages only where nothing else works.')}
<p>In words: a passkey is stronger and also easier, since nobody has to type anything. It can even replace the password, because the device is something you have, and the finger that unlocks it is something you are. The hard part is the way back. If a lost device can be replaced by a mail with a link, then the mail is the real key of the account. Let people register two devices, and make the recovery slow and visible, with a message to all known addresses. For staff who can see customer data, ask for passkeys or hardware keys without exception.</p>
<p>It is a common error to believe that once a second factor exists, passwords and logins need no further care. Attackers then simply go one step later and take the session that exists after the login, which is the topic of the next lesson. Use two proofs of different kinds, prefer the one that knows the address of the page, and look after the way back as carefully as after the front door.</p>
''', kw=['MFA', 'second factor', 'TOTP', 'RFC 6238', 'authenticator app', 'passkey', 'WebAuthn', 'challenge', 'phishing', 'recovery code', 'public key'])

K.lesson('session', 'After the login: sessions and cookies', f'''
<h3>The wristband at the festival</h3>
<p>At the gate of a festival they look at your ticket and your passport, and this takes a minute. Then you get a wristband. For the rest of the day nobody asks for your passport again. At each stage a glance at the wrist is enough. The band has a number, and at the gate there is a book that says what belongs to it. If you lose the band and report it, they cross out the number in the book, and whoever wears it is stopped at the next stage.</p>
<p>HTTP has no memory. Each request arrives as if you had never been there. After the login the server therefore gives the browser a wristband, a long random number called the <b>session ID</b>, and keeps the book, a store in which it finds the user for each number. The browser shows the number with every request. The picture breaks where it becomes dangerous. A wristband sits on one arm, while a number can be copied, and two people with the same number look the same to the server.</p>
<h3>Cookies, the pocket of the browser</h3>
<p>The number needs a place in the browser. A <b>cookie</b> is a small text that the server sends in the header <code>Set-Cookie</code>, and that the browser sends back with every later request to this server, without any code in the page. Behind the text stand a few words that decide who may see it. They look like small print, and each of them closes a door.</p>
{cfg('A session cookie with all its flags', """
HTTP/1.1 200 OK
Set-Cookie: __Host-sid=Qk3v...43 signs...; Path=/; Secure; HttpOnly; SameSite=Lax
Cache-Control: no-store
""", {2: 'Secure: only over an encrypted line. HttpOnly: scripts in the page cannot read it. SameSite=Lax: not sent along when a foreign page posts a form to us. __Host-: the browser accepts it only for this one host, with Secure and Path=/.', 3: 'No cache may keep an answer that carries a session.'}, lang='http')}
<p>Think about each one. Without Secure, one request over plain HTTP in a cafe is enough to give the number away. Without HttpOnly, one foreign script in your page, perhaps from an advertisement, can read it. SameSite is about a different trick. A foreign page contains a form that posts to your bank, and your browser would send your cookie along, so that the bank believes that you wanted this. This is called cross site request forgery, or <b>CSRF</b>. With Lax the browser leaves the cookie at home when a foreign page posts something, and still sends it when you simply follow a link. Do not rely on it alone. Compare the header Origin for every request that changes something, and never change anything on a GET.</p>
<h3>How long the number must be, and when it changes</h3>
<p>Nobody may guess it, so it comes from the random generator of the operating system. OWASP asks for at least 64 bits of real randomness, and with 256 bits you never have to think about it again. It should mean nothing, neither the user number nor the time, because everything with a meaning can be guessed.</p>
<p>The server must also give a new number at the moment of login. Suppose somebody could plant a number of his choice in your browser before you log in. If the server simply kept it and wrote your name beside it, he would know the number of your session. This is session fixation, and it disappears when every login creates a fresh number. Do the same when rights rise, for example when somebody enters the area for administrators.</p>
{steps('Two clocks for one session, by hand', [
    'Idle limit 30 minutes, absolute limit 12 hours. Login at 08:00.',
    'Requests at 08:10 and 08:35. The idle clock ends at 08:40 and then at 09:05.',
    'No request until 09:10. The session ended at 09:05, and the user logs in again.',
    'A busy colleague sends a request every minute, so his idle clock never ends.',
    'For him the absolute clock ends the session at 20:00, in the middle of his work. A stolen copy would end there as well.'])}
<h3>A small shop with sessions</h3>
<p>Here is a server with real cookies and a Redis as its book. The browser in the program arrives with a number that somebody else chose. After the login we look at the cookie, then a foreign page tries to pay, and at last Asha uses a second device to log out everywhere.</p>
{real('session', SESS, at(SESS, ('return "sess:" + hashlib', 'If the store is stolen, the thief gets fingerprints and no usable numbers. A fast hash is fine here, since the number is random and cannot be guessed.'), ('secrets.token_urlsafe(32)', '32 random bytes. The module random would be wrong here, because its numbers can be predicted.'), ('r.expire(key(sid), IDLE)                            # still', 'The idle clock starts again with each request.'), ('!= "https://shop.example"', 'A second lock beside SameSite for everything that changes something.'), ('always a new number', 'The number the browser came with is ignored.')), needs=('http', 'redis'), why='It starts a web server and keeps the sessions in Redis.')}
<p>Before the login the planted number leads to 401. The login gives a new one of 43 characters with all flags, and the old one is gone. The request from the foreign page is refused with 403 although the cookie was right. After two logins the store holds two sessions of Asha, and it does not contain the numbers themselves. When she logs out everywhere on the phone, the very next request of the laptop gets 401. If you delete only the cookie and forget the store, the last line would still show the orders. That is the most common mistake in a logout.</p>
<h3>The price of the book</h3>
<p>Every request now asks the book, and the book must be shared by all your servers. In Redis this costs well under a millisecond in the same data centre, and 200 bytes for each session, so a million sessions fit into some hundred megabytes. If Redis stops, everybody is logged out, or rather nobody can be recognised, so run it with a replica. The great advantage is the red pen: you can end one session, all sessions of a user, or all sessions of the world, and it works with the next request.</p>
{story('A support file with wristbands inside', '28 September to 17 October 2023', '<p>Okta, a company that runs logins for others, reported that somebody had entered its system for support cases and seen files of 134 customers. Some of these files were recordings of browser traffic, which customers had uploaded so that support could find a fault. Such a recording contains the cookies. With them the sessions of five customers were taken over. No password and no second factor was needed, because all that had already happened. Since then recordings are cleaned before they are stored, and sessions of administrators are tied to their network.</p>', 'https://sec.okta.com/articles/2023/11/unauthorized-access-oktas-support-case-management-system-root-cause/')}
<h3>Making a stolen number less useful</h3>
<p>From this story follow a few habits. Never write cookies or tokens into logs. If you need to find a session again, log a fingerprint. Show each user a list of his devices with the option to end each of them. Ask for a new proof before dangerous steps, such as changing the mail address or paying to a new account, even in the middle of a session. And keep the sessions of administrators short.</p>
<p>Many people think that a session cookie is old fashioned, and that modern pages keep a token in the storage of the browser. That storage can be read by every script in the page, so one bad script takes everything. A cookie with HttpOnly cannot be read by any of them. For a website with its own server, this old wristband is still the best thing we have: a random number with strict flags in the browser, and the truth in a book that you can correct at any time.</p>
''', kw=['session', 'cookie', 'Secure', 'HttpOnly', 'SameSite', '__Host-', 'CSRF', 'session fixation', 'idle timeout', 'absolute timeout', 'logout', 'Redis'])

K.lesson('jwt', 'A letter with a seal: signed tokens', f'''
<h3>The king's messenger</h3>
<p>A messenger rides from the king to a castle far away. He carries a letter that says: the bearer is Lord Ravi, he may enter the stables, valid until the new moon. Below it is the king's seal in wax. The guard at the castle cannot ask the king, who is ten days away. He does not need to. He knows the seal, sees that the wax is not broken, checks the date, and lets the man into the stables. If the king changes his mind on the second day, nobody at the castle knows about it until the new moon.</p>
<p>The letter is a signed token, and the most common format for it is the <b>JWT</b>, the JSON Web Token. The castle is any service that receives a request, and the seal is a signature. The picture is very close to the truth, including the last sentence, which is the great weakness of this method. Only one thing is different. A wax seal can be broken, and then everybody sees it, while a token can be copied a thousand times and each copy is as good as the first.</p>
<h3>Which problem it solves</h3>
<p>With the book of sessions from the last lesson, every service has to ask the book about every request. With thirty services that call each other, one click can cause fifty questions, and if the book is slow, everything is slow. With a token the information travels along. Each service checks the seal by itself with a calculation of well under a millisecond, and asks nobody. This is useful between many services, between companies, and wherever the one who checks has no access to your store.</p>
<h3>Three parts and two points</h3>
<p>A JWT is one long text with two points in it. The first part, the head, says how it was signed. The second, the content, is a JSON object with statements that are called <b>claims</b>. The third is the signature over the first two. The parts are written in Base64url, which is only another way to write bytes with letters and digits. It is no encryption. Everybody who holds the token can read it, so no secret belongs inside.</p>
<p>Some claims have fixed short names. <code>iss</code> is the issuer, who made the token. <code>sub</code> is the subject, about whom it speaks. <code>aud</code> is the audience, for whom it was made. <code>exp</code> is the second at which it ends. The next program builds a token from nothing but a hash function, reads it, and then tries five things with it.</p>
{run('jwt')}
<p>The second line shows the content, and we needed no key to read it. The honest token is accepted. When asha is replaced by root, the seal no longer fits, since it was computed over the old text. The token that says it needs no seal is refused because we decide the method and not the letter. The token for the orders service is refused by the payments service, and after second 1600 it is refused everywhere. If you remove the line that compares <code>aud</code>, the fourth test welcomes asha at the payments service. Nothing would look wrong in any log.</p>
<h3>Two kinds of seal</h3>
<p>In this program the same key makes and checks the seal, a method called HMAC or HS256. It is simple and quick, but every service that can check can also forge. With one service that talks to itself this is fine. For several services use a pair of keys, as with passkeys. The login server signs with the private key, and everybody else has only the public one. The names of these methods are RS256, ES256 and EdDSA. The login server publishes its public keys at an address, each with a number called <code>kid</code>, and the head of the token says which one was used. So a key can be changed without a pause: publish the new key first, sign with it a little later, and remove the old one when its last token has ended.</p>
<h3>The five questions</h3>
<p>Most accidents with tokens do not come from weak mathematics. They come from a question that nobody asked. In the player you choose a token with a fault and a question that the service forgets. Start with the token for the photo app.</p>
{viz('sdijwt')}
<p>The token for the photo app has a perfect seal from the right login server. Only the fourth question stops it. If the service forgets this question, the photo app, or somebody who has broken into it, can use the tokens of all its users at your service. The first question sounds strange, because it is hard to believe that a letter may decide how it is checked. But early libraries did just that and accepted the method none. Others could be fooled into using a public key, which everybody knows, as the secret of an HMAC. So write down in your code one method and the matching key for each issuer. RFC 8725, a collection of advice about JWT, says the same.</p>
{steps('Reading a token like a detective, by hand', [
    'Head: alg RS256, kid 2026-12. Our list for login.example allows RS256 only. Good.',
    'Fetch the key 2026-12 from our copy of the published keys. The seal fits.',
    'iss is https://login.example, exactly as written in our configuration.',
    'aud is orders, and that is us. exp is 1,600 and our clock says 1,540, so 60 seconds are left.',
    'Only now read sub: u-81723. This is our user, and what he may do is the next question.'])}
<h3>The letter that cannot be called back</h3>
<p>Now to the new moon. Asha logs out, or she is dismissed, or her phone is stolen. The token knows nothing of it. In the player you see the same afternoon twice, once with a session number and once with a token. Somebody has a copy and goes on trying after the logout.</p>
{viz('sdisess')}
<p>The token of 40 minutes was accepted twice after the logout in minute 15. The session number was refused at the first try, but the store had been asked seven times. With a token of 5 minutes the copy was dead immediately, and the app had to fetch new ones again and again. This is the exchange you make. Tokens save questions and pay with the time during which nobody can take them back.</p>
<p>The usual middle way uses two tokens. The <b>access token</b> goes to the services and lives for 5 to 15 minutes. The <b>refresh token</b> goes only to the login server, lives for days, is stored there like a session, and can be deleted. Every few minutes the app shows it and gets a fresh access token. So the services stay independent, and a logout works after some minutes at the latest. For the rare case in which minutes are too long, the next chapter shows deny lists.</p>
<h3>When not to use one</h3>
{versus('Session number or signed token', ['', 'Session number', 'Signed token'], [
    ['The truth is', 'In your store', 'In the text itself'],
    ['Each check', 'One question to the store', 'A calculation'],
    ['Ending it early', 'At once', 'Only with extra work'],
    ['Size in each request', 'About 50 bytes', 'Often 500 to 1,500 bytes'],
    ['Good for', 'Your website and its server', 'Many services, other companies']],
    'Browser to your server: a session. Service to service: short lived tokens.')}
<p>In words: if one server or one group of servers shares a store anyway, a session is simpler and safer. Take tokens where the one who checks should not have to ask. A very common design uses both. The browser has a session cookie, and the first server of your system turns it into a short lived token for the services behind it.</p>
<p>In operation watch for clocks that differ, and allow perhaps 30 seconds of difference. Watch also for tokens that grow, because someone puts a list of 200 rights into them, until a proxy refuses the request with a header that is too large. Put into a token who somebody is, and look up what changes often.</p>
<p>The belief that does the most damage is that a JWT is safe because it is encrypted. It is signed. Everybody can read it, and nobody can change it, and these are two different things. Fix the method yourself, check the seal, the sender, the receiver and the time, and let it live only for minutes.</p>
''', kw=['JWT', 'token', 'claim', 'signature', 'HS256', 'RS256', 'ES256', 'alg none', 'aud', 'iss', 'exp', 'kid', 'JWKS', 'access token', 'refresh token', 'RFC 8725'])

K.lesson('oauth', 'Letting one app into another: OAuth 2.0 with PKCE', f'''
<h3>The key for the car park attendant</h3>
<p>You drive to a restaurant, and an attendant offers to park your car. You do not want to give him the key with which he can also open the boot, read your letters in the glove box and drive to the sea. Some cars come with a second key for this case. It starts the engine and opens the door, it does nothing else, and it works only for a short distance. You give it to him, and you still have your own.</p>
<p>In our story you are Asha, the car is your account at a photo service, and the attendant is a print shop on the internet that shall print three pictures. The second key is an <b>access token</b> with a limited permission. The way in which such a key is handed over is called <b>OAuth 2.0</b>. The car needs no help to make this key, but on the internet three parties must talk through your browser, which can lose things on the way. Most of what follows is about handing over the key without anybody else catching it.</p>
<h3>How it was before</h3>
<p>There was a time when such a print shop simply asked: please type in the name and the password of your photo account. People did it. The shop then had everything, for ever: all photos, the right to delete them, the mails behind the same password. If you wanted to take the permission back, you had to change the password, and then all other shops stopped working as well. And if the shop was robbed, the passwords of all its customers were gone. RFC 9700, the present advice of the internet engineers, says about this way in OAuth that it must not be used.</p>
<h3>The four roles</h3>
<p>The standard gives names to the parties. The <b>resource owner</b> is Asha. The <b>client</b> is the print shop, which is an unusual word for a server but means the one that wants access. The <b>authorization server</b> is the login server of the photo service, which knows Asha and issues tokens. The <b>resource server</b> keeps the photos and accepts tokens. The permission has a name, the <b>scope</b>, for example <code>photos.read</code>. Before all this, the print shop has registered at the login server and has said to which address the browser shall be sent back. This address is the <b>redirect URI</b>.</p>
<h3>Why there is a code in the middle</h3>
<p>Asha must type her password only at the login server. So the print shop sends her browser there, and after her yes the browser must come back with something. If the login server put the token itself into the address, it would appear in the history of the browser, in logs, and in front of every extension that can read addresses. So the browser carries only a <b>code</b>, a slip of paper that works once and for a very short time. The standard recommends 10 minutes at most, and one is plenty. The server of the print shop then brings this slip to the login server on a direct line and gets the token. The token never passes through the browser.</p>
<p>One hole remains. If somebody copies the slip and is quicker, he gets the token. This is closed by <b>PKCE</b>, which people pronounce like pixy. Before the journey the print shop invents a random secret, the verifier. It sends only the fingerprint of it along, the challenge. The login server writes the fingerprint beside the code. When somebody comes with the code, he must show the secret, and the login server computes the fingerprint and compares. The thief has seen the code and the fingerprint, and he cannot compute the secret from them.</p>
<p>Walk through the journey in the player. Look at the three boxes on the right, which show who knows what. Then let somebody copy the code, once with PKCE and once without.</p>
{viz('sdioauth')}
<p>In the honest run the box of the browser never contains a token. In the second run the copied code reaches the login server first, but the secret is missing, so the answer is <code>invalid_grant</code>, and Asha has to click once more. That is a small annoyance and no damage. In the third run nothing is compared and the wrong one gets the token. RFC 9700 of January 2025 therefore demands PKCE for all apps that cannot keep a secret, such as those on phones and in browsers, and recommends it for all others.</p>
<h3>The journey in requests</h3>
{cfg('What really travels', """
GET https://login.example/authorize?response_type=code&client_id=print-shop
    &redirect_uri=https://print.example/back&scope=photos.read
    &state=af0ifjsldkj&code_challenge=E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM
    &code_challenge_method=S256

HTTP/1.1 302 Found
Location: https://print.example/back?code=SplxlOBeZQQYbYS6WxSbIA&state=af0ifjsldkj

POST https://login.example/token
grant_type=authorization_code&code=SplxlOBeZQQYbYS6WxSbIA&client_id=print-shop
&redirect_uri=https://print.example/back&code_verifier=dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk
""", {1: 'The browser of Asha goes to the login server.', 2: 'This address must be equal to the registered one, sign by sign.', 3: 'state is a random text that the shop also stores in the session of this browser. The challenge is the fingerprint of the verifier.', 7: 'After her yes, the browser comes back with the code. The shop first compares state.', 9: 'Now server to server.', 11: 'The secret itself, for the first and only time.'}, lang='http')}
<p>The parameter <code>state</code> answers the question whether this return belongs to a journey that this browser has begun. Without it, somebody could send you a link that ends with his own code, and your print shop would connect your account with his photos. The strict comparison of the redirect URI is as important. If the login server accepted every address that begins with <code>https://print.example</code>, somebody might find a page there that passes the code on to him.</p>
<h3>All three servers in one program</h3>
<p>The program contains the login server, the photo server and the print shop. The first part is the honest way. Then we use a refresh token twice, bring a code without its secret, and ask for a foreign address.</p>
{real('oauth', OAUTH, at(OAUTH, ('not in client["redirect_uris"]', 'Compare the whole text. When it is wrong, do not redirect at all, but show an error.'), ('"challenge": q["code_challenge"]', 'The fingerprint is stored beside the code.'), ('if c and c["used"]', 'Two people have the same code. We do not know which one is honest, so both lose.'), ('s256(q["code_verifier"]) != c["challenge"]', 'This is all of PKCE.'), ('f["used"] = True', 'A refresh token works once and is replaced by a new one. This is called rotation.'), ('assert back["state"] == state', 'The return belongs to our journey.')), needs=('http',), why='It starts the login server and the photo server.')}
<p>The first line repeats the example from RFC 7636, so our fingerprint is computed correctly. The browser returns with a code, the shop swaps it for a pair of tokens, and the photos open. The mails do not open, because the scope covers only photos, and 403 says that the token is fine but not good for this. Then the shop gets a fresh pair with its refresh token. When the old refresh token appears a second time, the login server concludes that there are two owners, ends the whole grant, and in the next line even the new access token is refused. A code with a wrong verifier is refused, and for a foreign address there is no redirect. Our server refuses a dead access token at once, because it asks its own memory. With signed tokens this would take until their end, as in the last lesson.</p>
{story('Tokens that lay somewhere else', 'April 2022', '<p>GitHub reported that somebody had used stolen OAuth tokens to download private data of dozens of organisations. The tokens had not been taken from GitHub, which does not keep them in a usable form. They belonged to two services that customers had connected to their accounts, Heroku and Travis CI. Each connection was a legal second key, and the services had stored many of them. The affected tokens were ended, and customers were advised to look at the list of connected apps. So the holder of tokens for others has to protect them like passwords, and scopes should be as small as possible.</p>', 'https://github.blog/news-insights/company-news/security-alert-stolen-oauth-user-tokens/')}
<h3>The other flows, and which one to take</h3>
<p>If no person is involved, for example when a nightly job reads from an API, the client shows its own proof and gets a token directly. This is the flow called client credentials. A television without a keyboard shows a short code, which you type in on your phone, and this is the device flow. For everything with a person and a browser, take the code flow with PKCE. Two older ways still appear in articles: the implicit flow, which puts the token into the address, and the one that asks for the password. Do not build either of them. The coming version, OAuth 2.1, mostly gathers this advice in one document. In December 2026 it was still a draft.</p>
<p>For a page that runs entirely in the browser, keep the tokens out of it. Let a small server of your own do the journey, keep the tokens there, and give the browser a normal session cookie. In the lists of connected apps, let users see what each app may do and when it was last used, with a button to end it.</p>
<p>The most common misunderstanding is that OAuth logs people in. An access token says that somebody may read photos. It does not say who is sitting in front of the screen, and it may have been made for a different app. Apps that treated it as a proof of identity could be entered with tokens from other apps. For logging in there is a small addition on top, and that is the next lesson. Until then keep the second key in mind: small rights, a short life, handed over by a slip of paper that only the right one can cash in.</p>
''', kw=['OAuth 2.0', 'PKCE', 'authorization code', 'scope', 'redirect URI', 'state', 'client', 'access token', 'refresh token rotation', 'client credentials', 'RFC 6749', 'RFC 7636', 'RFC 9700'])

K.lesson('oidc', 'Log in with another company: OpenID Connect', f'''
<h3>The letter of introduction</h3>
<p>A traveller comes to a small hotel in the mountains. The owner has never seen him. The traveller gives him a letter from a large bank in the city: we have checked the passport of this man, he is customer 81723 with us, this letter was written today, for your hotel, in answer to your question number 55. The owner knows the seal of the bank. He does not have to look at passports himself, and he can recognise the traveller next year by the same customer number.</p>
<p><b>OpenID Connect</b>, short OIDC, is this letter. The large bank is an identity provider, for example Google, Microsoft, or the login server of your own company. The hotel is your shop, and the letter is the <b>ID token</b>, a signed JWT. The comparison has a weak side that you should know. The hotel owner sees the traveller, while your shop sees only a browser, so the letter alone must prove that it was written for this very visit.</p>
<h3>What was missing in OAuth</h3>
<p>Suppose your shop used the access token from the last lesson as a login. It would call the photo service, ask whose token this is, get the answer asha, and let her in. But the owner of any other app, say a quiz game, also holds an access token of Asha, because she plays there. He could bring it to your shop and be Asha. The token was never a letter to your shop. It was a key for the photos, and keys do not say who carries them.</p>
<p>OIDC changes little. The journey is the code flow with PKCE that you know. The shop adds the scope <code>openid</code> to its request, and besides the access token it gets an ID token. This one is addressed to the shop, in the claim <code>aud</code>, and speaks about the login: who, by whom, for whom, when, until when.</p>
<h3>The checks, and the question number</h3>
<p>The ID token must contain <code>iss</code>, <code>sub</code>, <code>aud</code>, <code>exp</code> and <code>iat</code>, the time at which it was issued. You check it with the five questions from the lesson on tokens. A sixth one is new. Before the journey the shop thinks of a random number, stores it in the session of this browser and sends it along. The provider writes it into the ID token. This number is the <b>nonce</b>, a number used once, and it is the question number 55 of the hotel. A token that was stolen from another login has a different one.</p>
<p>The provider publishes its addresses and its public keys in a fixed place, so that your library needs only the address of the issuer. Keep the keys in memory. When a token names a <code>kid</code> that you do not know, fetch the list once again, but at most every few minutes, or strangers can make you fetch it with every invented number.</p>
<h3>Who is this person? Ask for the pair, not for the mail</h3>
<p>After all checks you have to find the account that belongs to this visitor. The obvious key is the mail address, because it stands in the token and also in your table. It is the wrong key. People change their address. Companies give the address of a colleague who has left to a new one. And a provider may let people enter any address without checking it, so that somebody writes yours there and lands in your account. The standard promises stability only for <code>sub</code>, a name that the provider never gives to anybody else. So the key is the pair of <code>iss</code> and <code>sub</code>.</p>
{steps('The first and the second visit, by hand', [
    'Asha arrives with iss login.example and sub u-81723. The table of links has no such pair.',
    'There is an account with her mail address, made with a password last year. Do not join them silently.',
    'Ask her to log in once with the old password. Now she has proved both, and the link is saved: login.example, u-81723, account 1.',
    'Next month her mail address at the provider is a new one, and sub is the same.',
    'The pair is found, and she is in account 1. The new address is only an offer to update the profile.'])}
<h3>A shop that believes nothing</h3>
<p>The program signs real ID tokens with RSA keys and lets the shop check them. Eight visitors come. Some are honest, some bring a letter that was meant for somebody else, and in between the provider changes its key.</p>
{real('oidc', OIDC, at(OIDC, ('def jwks', 'Public keys at a public address. In real life this is a JSON document.'), ('an unknown key: look once', 'This is how a change of keys arrives at the shop without anybody typing anything.'), ('payload["aud"] != CLIENT', 'The question that access tokens could not answer.'), ('payload.get("nonce") != nonce', 'The token must belong to the journey that this browser has begun.'), ('who = (payload["iss"], payload["sub"])', 'The one key that stays the same.')), why='It needs the package cryptography.')}
<p>The first visit creates account 1. With a new mail address Asha still lands in account 1, because only the pair counts. The third visitor has the same mail address and another <code>sub</code>, so he is another person and gets account 2. If you had looked for the mail, he would now be reading Asha's orders. The letter for the photo app is refused, and so are the one from another login attempt and the one from yesterday. After the key change the shop meets an unknown number, fetches the list a second time and goes on. The last visitor signs with a key of his own under the same number, and the signature does not fit.</p>
<h3>What you win and what you give away</h3>
<p>For the user this is one login less, and for you there is no password to store. In companies it is even more. An employee has one account for thirty programs, which is called single sign-on, and when she leaves, one switch closes the front doors of all of them. But only the front doors. The sessions in the thirty programs live on until they end or until you tell them. So keep them short for such customers, and offer an interface through which the company can remove people. Older company systems speak SAML, which has the same idea with XML and which you should leave entirely to a library.</p>
<p>The price is dependence. If the provider has a bad hour, nobody can log in at your place, although those with a session go on working. If a provider closes Asha's account there, she also loses yours, so let people connect a second way in. And the provider learns when she visits you, which some people do not want. That is why a second way, best a passkey, belongs beside the button.</p>
{story('View as, and fifty million keys', '25 to 28 September 2018', '<p>Facebook found that attackers had taken access tokens of almost 50 million accounts. Three faults had worked together. A page that shows how a profile looks to somebody else contained, by mistake, a place for uploading a video. That tool created an access token, and the token belonged not to the viewer but to the person whose view was shown. Facebook ended the tokens of these accounts and of 40 million more as a precaution, so about 90 million people had to log in again. Such a token also opens other apps that rely on the login with Facebook. A single mistake at an identity provider reaches far beyond its own pages.</p>', 'https://about.fb.com/news/2018/09/security-update')}
<h3>Build, take or rent</h3>
<p>On the side of the shop, use a library that is certified for OIDC, and use your knowledge to configure it: one issuer, one method, your own client number as the audience, exact redirect addresses. On the side of the provider, do not write your own unless identity is your business. There are good open source servers and many rented ones. In both cases test the refusals and not only the success. A login that works says little about a login that is safe, so keep a test with a token for another audience, an old one, one with a wrong nonce and one with a foreign key, just as in this program.</p>
<p>Often one hears that a login with a large company is safer in any case. The password part is indeed in good hands. But the link between their person and your account, the sessions after the login, and the rights inside remain your work, and this is where the accidents of the last years happened. Read the whole letter: the seal, the sender, the address, the date and the number of your question. Then look up the pair, and only then say welcome.</p>
''', kw=['OpenID Connect', 'OIDC', 'ID token', 'nonce', 'sub', 'identity provider', 'single sign-on', 'SAML', 'account linking', 'JWKS', 'openid scope'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Storing</b>: Argon2id with a salt from a library. Make old entries stronger when their owners log in.',
    '<b>Login</b>: the same words and the same time for every failure. Count pairs, addresses and accounts.',
    '<b>Factors</b>: two proofs of different kinds. A passkey signs the address of the page, so a false page gets nothing.',
    '<b>Session</b>: a random number in a cookie with Secure, HttpOnly and SameSite, a new one at each login, and a store that can delete it.',
    '<b>JWT</b>: signed and readable. Fix the method, then check seal, issuer, audience and time. Minutes, not days.',
    '<b>OAuth 2.0</b>: limited access for another app. The browser carries a code, and PKCE makes a copied code worthless.',
    '<b>OpenID Connect</b>: an ID token addressed to you says who logged in. The person is the pair of issuer and subject.'],
    'Next: the visitor is known, and now many services have to agree on what this visitor may do.')}
{ladder('Prove once who you are, then carry a wristband that nobody can guess. Never give one shop the key to everything.',
        'Password hashing with salts, cookies with flags, signed tokens with claims, the authorization code flow, and the difference between access and identity.',
        'Rotation of keys and refresh tokens, detection of reuse, throttling on several keys, strict audience checks, recovery paths and account linking as the real attack surface.',
        'Open questions concern the recovery of synced passkeys, tokens that are bound to a device so that a copy is useless, and how software agents should act for a person with limited rights.')}
{setup('the tools of this chapter', [
    ('Python packages', 'All systems: <code>python -m pip install argon2-cffi cryptography redis</code>, best in a virtual environment.'),
    ('Redis', 'macOS: <code>brew install redis</code>. Linux: <code>sudo apt install redis-server</code>. Windows: inside WSL, or with Docker: <code>docker run -p 6379:6379 redis</code>.'),
    ('An identity server to play with', 'Keycloak is open source and runs in Docker on all systems. It shows every setting of this chapter in a web page.'),
    ('Browser tools', 'Press F12 and open the storage or application tab. There you see your own cookies with all their flags.')])}
{lab('look at a real login', '<p>Log in to a website that you use, with the developer tools open. Find the session cookie. Does it have Secure, HttpOnly and SameSite? Then use a page that offers a login with another company, and follow the redirects in the network tab. Find <code>client_id</code>, <code>scope</code>, <code>state</code> and <code>code_challenge</code> in the address. Do this only with your own account, and never send such a recording to anybody, because it contains your wristband.</p>')}
{files('Two tasks: check the claims of a token in the right order, and find the refresh tokens that two people hold.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a salt achieve?', ['It hides the password from the administrator', 'Equal passwords get different stored texts', 'It makes the hash slower', 'It lets you decrypt the password'], 1, 'Ben and Carl.', 'Each user becomes a separate case, and ready made lists are useless. Slowness comes from the function and its costs, and nothing here can be decrypted.')
K.quiz('e', 'Which function should store passwords?', ['SHA-256', 'Base64', 'Argon2id', 'AES with a secret key'], 2, 'Slow, and hungry for memory.', 'SHA-256 is a good hash and far too fast for this. Base64 is only another way of writing. AES can be decrypted by everybody who has the key.')
K.quiz('e', 'What does HttpOnly do for a cookie?', ['It allows plain HTTP', 'Scripts in the page cannot read it', 'It is sent only once', 'It encrypts the content'], 1, 'Who is kept away?', 'The browser still sends it with each request, but a foreign script cannot take it. The name suggests plain HTTP, and the flag for encrypted lines is Secure.')
K.quiz('e', 'A JWT is signed. Who can read its content?', ['Only the login server', 'Only services with the key', 'Nobody', 'Everybody who holds it'], 3, 'Base64url is not encryption.', 'The key is needed to make or check the seal and not to read. So never put a secret into the content.')
K.quiz('m', 'Why does the login compute a slow hash even for an unknown name?', ['To warm up the processor', 'So that the time does not tell which names exist', 'Because the library demands it', 'To create the account'], 1, 'The stop watch.', 'Without it, unknown names are answered much faster. The same words in the answer are not enough.')
K.quiz('m', 'What exactly does PKCE stop?', ['Somebody who copied the code from swapping it for a token', 'Guessing of passwords', 'A wrong scope', 'Theft of the database'], 0, 'What does the copier not have?', 'The code must be shown together with the secret whose fingerprint was sent at the start. Passwords and scopes are other questions.')
K.quiz('m', 'A code from an authenticator app was accepted. Ten seconds later the same code arrives again. What is right?', ['Accept it, the 30 seconds are not over', 'Accept it from the same address only', 'Refuse it, each code opens once', 'Lock the account for ever'], 2, 'Somebody may have looked over the shoulder.', 'The RFC says that a verifier must not accept it a second time. The remaining seconds are tempting, but the honest user needs it only once.')
K.quiz('m', 'By which key do you find the account of somebody who logs in with OpenID Connect?', ['The mail address', 'The name', 'The nonce', 'The pair of iss and sub'], 3, 'Which one is never given to another person?', 'Mail addresses change and are sometimes given to somebody else. The nonce is different for each login.')
K.quiz('h', 'Your API receives a JWT with a right signature from your login server and aud "photo-app". Your API is "orders". What do you do?', ['Accept, the signature is right', 'Refuse, it was made for somebody else', 'Accept, if the user exists', 'Ask the photo app'], 1, 'The fourth question.', 'If you accept it, everybody who holds tokens for the photo app can act at your service. A right seal says who wrote the letter and not to whom.')
K.quiz('h', 'A refresh token that has already been replaced arrives again. What is the safest reaction?', ['Send the newest token', 'Ignore it', 'End the whole grant and ask for a new login', 'Wait and see whether it comes a third time'], 2, 'How many people have it?', 'Either the thief or the owner is second, and you cannot tell which. Ending everything costs the owner one login and the thief everything.')
K.quiz('h', 'After five wrong passwords your system locks the account for a day. What is the problem?', ['Anybody can lock out any user', 'The hash becomes weaker', 'The counter needs too much memory', 'Users choose longer passwords'], 0, 'Who can type five wrong passwords?', 'The lock is a tool for people who want to annoy somebody. Count the pair of account and address, and ask for a second proof when the account looks attacked.')
K.quiz('x', 'A website keeps its access token in the storage of the browser, valid for 8 hours. A bad script runs in the page for one minute. Compare this with a session cookie that has HttpOnly. What is the difference?', ['None, both are lost', 'The token can be taken away and used elsewhere for hours, while the cookie can be used only from inside the page and for as long as the script runs', 'The cookie is also taken, but it is encrypted', 'The token is safe, because it is signed'], 1, 'Read it, or only use it?', 'With HttpOnly the script can still send requests from the page, so the fault is serious in both cases. But it cannot carry the number away. The signature protects against changes, not against copying.')

# ------------------------------------------------------------------------------------------------ calc
K.calc('e', 'An authenticator app uses steps of 30 seconds. What is the counter at second 1,234,567,890?', '41152263', 'Divide and drop the rest.', ['1,234,567,890 ÷ 30 = 41,152,263.', 'There is no rest here.', eq('41,152,263, in hexadecimal 273ef07, as in the table of the RFC')], check=41152263)
K.calc('e', 'A login service has 8 GB of memory for password checks, and each check uses 20 MB for a moment. How many checks can run at the same time (1 GB = 1,000 MB)?', '400', 'Divide.', ['8 GB = 8,000 MB.', '8,000 ÷ 20.', eq('400 checks')], check=400)
K.calc('m', 'A token lives 15 minutes. Asha logs out at a random moment of its life. For how many minutes does a copy still work on average?', '7.5', 'The moment can lie anywhere between 0 and 15.', ['If she logs out right after it was made, 15 minutes remain.', 'If she logs out at the very end, 0 remain.', eq('(15 + 0) ÷ 2 = 7.5 minutes')], check=7.5)
K.calc('m', '2 million users are active, and their apps renew an access token every 10 minutes. How many requests arrive at the login server in each second? (whole number)', '3333', 'Ten minutes are 600 seconds.', ['Each app sends 1 request in 600 s.', '2,000,000 ÷ 600 = 3,333.3.', eq('about 3,333 requests in each second')], check=3333, tol=1)
K.calc('m', 'A machine tries 1,000 slow hashes in a second. A password consists of 4 random words from a list of 2,000. How many years does it take to try half of all possibilities? (whole number, a year = 31,536,000 s)', '254', 'First count the possibilities.', ['2,000<sup>4</sup> = 16,000,000,000,000 possibilities, half are 8 × 10<sup>12</sup>.', '8 × 10<sup>12</sup> ÷ 1,000 = 8 × 10<sup>9</sup> seconds.', eq('8 × 10⁹ ÷ 31,536,000 = 254 years')], check=254, tol=1)
K.calc('m', 'Six digits, and the server allows 5 wrong tries before it waits 15 minutes. How many percent chance does somebody have in one day of guessing, if at each moment one code is right? (two digits after the point)', '0.05', 'How many tries fit into a day?', ['A day has 96 quarters of an hour, so 96 × 5 = 480 tries.', 'Each try hits with a chance of 1 ÷ 1,000,000.', eq('480 ÷ 1,000,000 = 0.048 percent, about 0.05')], check=0.05, tol=0.003)
K.calc('h', 'A session cookie adds 60 bytes to each request, a signed token 1,200 bytes. A page causes 80 requests. How many KB more does the token send for one page (1 KB = 1,000 bytes)?', '91.2', 'Difference times number.', ['1,200 − 60 = 1,140 bytes more for each request.', '1,140 × 80 = 91,200 bytes.', eq('91.2 KB')], check=91.2)
K.calc('h', 'You sign tokens that live 15 minutes. Services keep the list of public keys for 60 minutes. You publish the new key at 12:00 and sign with it from 13:00 on. How many minutes after 12:00 may the old key disappear from the list at the earliest?', '75', 'When was the last token signed with the old key?', ['The new key is published at minute 0, so all services know it by minute 60.', 'The last token with the old key is signed at minute 60.', 'It ends 15 minutes later.', eq('60 + 15 = 75 minutes')], check=75)

# ------------------------------------------------------------------------------------------------ tasks
K.assign('claims', 'm', 'Ask the questions in the right order',
         '<p>Write <code>decide(token, rules, now)</code>. <code>token</code> is a dictionary with <code>alg</code>, <code>seal_ok</code>, <code>iss</code>, <code>aud</code>, <code>exp</code> and <code>sub</code>, and any of them can be missing. <code>aud</code> is a text or a list of texts. <code>rules</code> maps each allowed issuer to its one allowed method and has the key <code>"me"</code> with your own name. Return the first failing word out of <code>"issuer"</code>, <code>"method"</code>, <code>"seal"</code>, <code>"audience"</code>, <code>"expired"</code>, in this order, or <code>"ok " + sub</code>. A token without <code>exp</code> counts as expired, and the clocks may differ by 30 seconds, so a token is refused only when <code>now</code> is at least <code>exp + 30</code>.</p>',
         """
def decide(token, rules, now):
    # your code here
    return ""
""", [('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": "orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'ok asha'),
      ('decide({"alg": "none", "seal_ok": False, "iss": "L", "aud": "orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'method'),
      ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": ["photos", "mail"], "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'audience'),
      ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": "my-orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'audience'),
      ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": ["orders"], "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 129)', 'ok asha'),
      ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": ["orders"], "sub": "asha"}, {"L": "RS256", "me": "orders"}, 5)', 'expired'),
      ('decide({"alg": "orders", "seal_ok": True, "iss": "me", "aud": "orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'issuer')],
         """
def decide(token, rules, now):
    issuer = token.get("iss")
    if issuer == "me" or issuer not in rules:
        return "issuer"
    if token.get("alg") != rules[issuer]:
        return "method"
    if token.get("seal_ok") is not True:
        return "seal"
    aud = token.get("aud")
    if rules["me"] not in ([aud] if isinstance(aud, str) else aud or []):
        return "audience"
    if "exp" not in token or now >= token["exp"] + 30:
        return "expired"
    return "ok " + str(token.get("sub"))
""", 'Turn aud into a list first. And look closely at the keys of rules.', '<p>The issuer comes first here, because it decides which method and which key are used. The fourth test is a classic trap: in Python <code>"orders" in "my-orders"</code> is true for two texts, so a careless check lets the token in. The last test uses the word me as an issuer, which is a key of the rules but not an issuer. Mixing settings and data in one dictionary invites such mistakes. In this order an attacker also learns nothing useful, because you answer 401 to all of them and write the word only into your own log.</p>')
K.assign('reuse', 'm', 'Who holds the same refresh token?',
         '<p>Write <code>replay(events)</code>. <code>events</code> is a list in order of time. An event is <code>("login", token)</code>, which begins a new family with this refresh token, or <code>("refresh", old, new)</code>, which means that somebody shows <code>old</code> and would get <code>new</code>. A token works once. When a used token is shown again, its whole family ends, and all of its tokens are refused from then on. Unknown tokens are refused as well. Return a list with one word for each refresh event: <code>"ok"</code>, <code>"reuse"</code> for a used token of a living family, <code>"dead"</code> for any token of a family that has ended, or <code>"unknown"</code>. A refused refresh does not create the new token.</p>',
         """
def replay(events):
    # your code here
    return []
""", [('replay([("login", "a"), ("refresh", "a", "b"), ("refresh", "b", "c")])', ['ok', 'ok']), ('replay([("login", "a"), ("refresh", "a", "b"), ("refresh", "a", "x"), ("refresh", "b", "c")])', ['ok', 'reuse', 'dead']),
      ('replay([("login", "a"), ("login", "k"), ("refresh", "a", "b"), ("refresh", "a", "x"), ("refresh", "k", "l"), ("refresh", "x", "y")])', ['ok', 'reuse', 'ok', 'unknown']), ('replay([("refresh", "z", "q")])', ['unknown']), ('replay([])', [])],
         """
def replay(events):
    family, used, dead, out = {}, set(), set(), []
    for event in events:
        if event[0] == "login":
            family[event[1]] = event[1]
            continue
        _, old, new = event
        if old not in family:
            out.append("unknown")
        elif family[old] in dead:
            out.append("dead")
        elif old in used:
            dead.add(family[old])
            out.append("reuse")
        else:
            used.add(old)
            family[new] = family[old]
            out.append("ok")
    return out
""", 'Remember for each token to which login it goes back.', '<p>In the second test the thief comes second, and the honest owner, who holds b, is thrown out, too. This looks unfair and is right, because the server cannot see who is who, and the owner simply logs in again. The third test shows that a second device with a family of its own is not touched. Real apps sometimes send the same refresh twice because an answer was lost, so many servers forgive a repetition within a few seconds.</p>')

K.must('Passwords', 'Argon2id with at least 19 MiB, 2 rounds, 1 lane. Salt from the library. Rehash at a successful login. Length instead of rules.')
K.must('Failed login', 'Same words, same time, same status for all reasons. Count (account, address), address, and account.')
K.must('Second factor', 'Passkeys resist false pages, codes do not. Each code opens once. The recovery path is as strong as the account.')
K.must('Session cookie', '__Host- prefix, Secure, HttpOnly, SameSite=Lax. New number at login. Delete it in the store at logout.')
K.must('JWT', 'Signed, not encrypted. Fixed alg for each issuer, then signature, iss, aud, exp. Minutes of life.')
K.must('OAuth code flow', 'Exact redirect URI, state, code once, PKCE with S256, token from server to server, small scopes.')
K.must('OpenID Connect', 'ID token for you: iss, aud, exp, nonce, signature. The account key is (iss, sub), never the mail address.')
K.must('Refresh tokens', 'Rotate at every use. A used one that returns ends the whole family.')

T = K.topic(
    slug='sd-identity', topic='sd-identity', step=(1, 'Talking to clients and knowing them', 'sd-e1', 'The interfaces a backend offers, news that is pushed to clients, logins, rights between services, and many customers on one system.', 'Advanced'),
    title='Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect', short='Login and identity', badge='6.3', minutes=170,
    lead='Everybody uses logins, and few people have built one from the ground up. You store passwords that not even you can read, write a login that tells strangers nothing, compute the six digits of an authenticator app, sign with a passkey, end a session on every device, check a signed token claim by claim, and send a browser through the whole OAuth journey with PKCE.',
    desc='login, authentication, password hashing, salt, Argon2id, session, cookie, HttpOnly, SameSite, CSRF, session fixation, MFA, TOTP, passkey, WebAuthn, JWT, claims, RS256, JWKS, OAuth 2.0, PKCE, scope, refresh token rotation, OpenID Connect, ID token, nonce, single sign-on',
    summary='Password hashing, a careful login, second factors and passkeys, sessions, JWT, OAuth 2.0 with PKCE and OpenID Connect, from zero and defensively.',
    keywords=['authentication', 'password hashing', 'Argon2id', 'session', 'cookie', 'JWT', 'OAuth 2.0', 'PKCE', 'OpenID Connect', 'passkey', 'TOTP', 'MFA', 'CSRF'],
    recap='<p>Store what you cannot read, say the same to every stranger, carry a number that can be deleted, and read the whole letter before you believe the name.</p>',
    added='2026-12-25')
