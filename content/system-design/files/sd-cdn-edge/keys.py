# 2.3 CDNs and the edge
# Example "keys" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The same picture under five addresses. A good cache key treats them as one.
from urllib.parse import parse_qsl, urlencode, urlsplit

IGNORE = {"utm_source", "utm_medium", "fbclid", "session"}

def key(url):
    parts = urlsplit(url)
    kept = sorted((k, v) for k, v in parse_qsl(parts.query) if k not in IGNORE)
    return parts.netloc.lower() + parts.path + ("?" + urlencode(kept) if kept else "")

requests = [
    "https://Shop.example/shoes?size=42&color=red",
    "https://shop.example/shoes?color=red&size=42",
    "https://shop.example/shoes?color=red&size=42&utm_source=mail",
    "https://shop.example/shoes?color=red&size=42&fbclid=x81",
    "https://shop.example/shoes?color=red&size=43",
]
plain, clean = set(), set()
for url in requests:
    a = "hit " if url in plain else "miss"
    b = "hit " if key(url) in clean else "miss"
    plain.add(url)
    clean.add(key(url))
    print(f"whole address: {a}   clean key: {b}   {key(url)}")
print("copies stored:", len(plain), "against", len(clean))
