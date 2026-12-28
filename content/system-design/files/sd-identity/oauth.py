# 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
# Program "oauth.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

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
