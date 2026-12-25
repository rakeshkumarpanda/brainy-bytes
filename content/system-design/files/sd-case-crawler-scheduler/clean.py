# 8.9 Design a web crawler and a job scheduler
# Example "clean" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Six spellings, and how many pages are really behind them.
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode

NOISE = {"utm_source", "utm_medium", "sessionid", "ref"}        # parts that never change the page


def clean(link, page="https://shop.example/tea/"):
    p = urlsplit(urljoin(page, link))                           # a relative link becomes a full address
    host = p.hostname + (f":{p.port}" if p.port and p.port != {"http": 80, "https": 443}[p.scheme] else "")
    query = sorted((k, v) for k, v in parse_qsl(p.query) if k not in NOISE)
    return urlunsplit((p.scheme, host, p.path or "/", urlencode(query), ""))      # the part after # is dropped


links = ["green?size=2&colour=red", "https://SHOP.example/tea/green?colour=red&size=2",
         "https://shop.example:443/tea/green?size=2&colour=red&utm_source=mail", "green?size=2&colour=red#price",
         "../coffee", "http://shop.example/coffee"]
seen = set()
for link in links:
    c = clean(link)
    print("seen" if c in seen else "new ", c)
    seen.add(c)
print(len(links), "links,", len(seen), "addresses")
