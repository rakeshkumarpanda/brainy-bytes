# 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
# Program "oidc.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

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
