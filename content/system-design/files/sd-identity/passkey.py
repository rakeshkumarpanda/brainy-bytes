# 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
# Program "passkey.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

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
