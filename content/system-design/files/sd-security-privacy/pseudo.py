# 7.8 Security and privacy architecture
# Program "pseudo.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Is a hashed phone number still a phone number? And what does a secret key change?
import hashlib, hmac, os, re, time

def plain_hash(phone):
    return hashlib.sha256(phone.encode()).hexdigest()[:16]

KEY = os.urandom(32)                                       # kept in the key service, not beside the data
def token(phone, purpose):
    return hmac.new(KEY, f"{purpose}:{phone}".encode(), hashlib.sha256).hexdigest()[:16]

customer = "+91 98765 43210"
leaked = plain_hash(customer)
start = time.perf_counter()
found = next(n for n in (f"+91 98765 {i:05d}" for i in range(100_000)) if plain_hash(n) == leaked)
print("plain hash, last five digits unknown: found again:", found == customer, "| under one second:", time.perf_counter() - start < 1)
print("with a secret key, the same search finds it:", any(plain_hash(f"+91 98765 {i:05d}") == token(customer, "stats") for i in range(100_000)))
print("same person, same purpose, same token:", token(customer, "stats") == token(customer, "stats"))
print("same person, two purposes, same token:", token(customer, "stats") == token(customer, "support"))

RULES = [(re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "<email>"), (re.compile(r"\+\d[\d ]{8,}\d"), "<phone>")]
def clean(line):
    for pattern, name in RULES:
        line = pattern.sub(name, line)
    return line
for line in ("order 17 paid by asha@mail.example", "call +91 98765 43210 about order 17", "note: Asha lives above the bakery"):
    print("log:", clean(line))
