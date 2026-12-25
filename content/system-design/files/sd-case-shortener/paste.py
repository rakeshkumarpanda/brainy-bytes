# 8.1 URL shortener and pastebin
# Example "paste" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A tiny pastebin. The text lies under the hash of its content, and the small row holds the rest.
import hashlib

texts, rows = {}, {}                              # stand for the object store and for the database


def save(code, text, now, days=None):
    name = hashlib.sha256(text.encode()).hexdigest()[:12]
    new = name not in texts
    texts[name] = text                            # the same text twice is stored once
    rows[code] = {"text": name, "until": now + days if days else None}
    return "stored" if new else "known already"


def read(code, now):
    row = rows.get(code)
    if row is None:
        return "404 never existed"
    if row["until"] is not None and now >= row["until"]:
        return "410 has expired"
    return "200 " + texts[row["text"]]


def clean(now):
    for code in [c for c, r in rows.items() if r["until"] is not None and now >= r["until"]]:
        del rows[code]
    used = {r["text"] for r in rows.values()}
    for name in [n for n in texts if n not in used]:
        del texts[name]


print("aB3:", save("aB3", "print('hello')", now=0, days=1))
print("kP9:", save("kP9", "print('hello')", now=0))
print("day 0:", read("aB3", 0), "|", read("kP9", 0), "| texts:", len(texts))
print("day 1:", read("aB3", 1), "| rows:", len(rows))
clean(1)
print("after cleaning:", read("aB3", 1), "|", read("kP9", 1), "| rows:", len(rows), "texts:", len(texts))
