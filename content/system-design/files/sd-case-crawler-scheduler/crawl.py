# 8.9 Design a web crawler and a job scheduler
# Program "crawl.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A small but complete crawler. The four sites are served by a real web server in this program, which keeps its own diary.
import hashlib
import heapq
import os
import threading
import time
import urllib.error
import urllib.request
import urllib.robotparser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urljoin, urlsplit
import re

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
diary = []                                                     # (site, path, time) as the web server sees it
SITES = {
    "tea.example": {"/": "/green /black http://news.example/ /basket", "/green": "tea is green /", "/black": "tea is black /",
                    "/print/green": "tea is green /", "/basket": "private"},
    "news.example": {"/": "/today http://tea.example/print/green http://cal.example/2026", "/today": "rain /"},
    "down.example": {},
}
ROBOTS = {"tea.example": "User-agent: *\nDisallow: /basket\n"}


class Web(BaseHTTPRequestHandler):
    def do_GET(self):
        site = self.headers["Host"].split(":")[0]
        diary.append((site, self.path, time.monotonic()))
        code, text = 200, SITES.get(site, {}).get(self.path)
        if self.path == "/robots.txt":
            code, text = (503, "") if site == "down.example" else (200, ROBOTS.get(site, ""))
        elif site == "cal.example":                            # a calendar that always has a next page
            text = f"nothing on this day /{int(self.path[1:]) + 1}"
        elif text is None:
            code, text = 404, ""
        self.send_response(code)
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text.encode())

    def log_message(self, *a):
        pass


server = ThreadingHTTPServer(("127.0.0.1", PORT), Web)
threading.Thread(target=server.serve_forever, daemon=True).start()


def fetch(url):
    p = urlsplit(url)
    ask = urllib.request.Request(f"http://127.0.0.1:{PORT}{p.path or '/'}", headers={"Host": p.hostname, "User-Agent": "TeaBot"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(ask, timeout=5) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, ""


GAP, LIMIT = 0.1, 8                                            # seconds between two visits, pages for each site
queues, heap, rest, seen, prints, rules, count = {}, [], {}, set(), {}, {}, {}
notes = {"page": 0, "same content": 0, "forbidden": 0, "site limit": 0, "error": 0}


def add(url):
    if url in seen:
        return
    seen.add(url)
    site = urlsplit(url).hostname
    if site not in queues:
        queues[site] = []
        heapq.heappush(heap, (rest.get(site, 0), site))        # a site that rests keeps its rest
    queues[site].append(url)


def allowed(site, url):
    r = rules[site]
    return r is not None and r.can_fetch("TeaBot", url)


for start in ("http://tea.example/", "http://down.example/"):
    add(start)
while heap:
    ready, site = heapq.heappop(heap)                          # the site that may be asked first
    time.sleep(max(0, ready - time.monotonic()))
    if site not in rules:                                      # the first visit reads the house rules
        status, text = fetch(f"http://{site}/robots.txt")
        r = urllib.robotparser.RobotFileParser()
        r.parse(text.splitlines())
        rules[site] = None if status >= 500 else r             # server error: treat everything as forbidden
        rest[site] = time.monotonic() + GAP
        heapq.heappush(heap, (rest[site], site))
        continue
    asked = False
    while queues[site] and not asked:
        url = queues[site].pop(0)
        if not allowed(site, url):
            notes["forbidden"] += 1
        elif count.get(site, 0) >= LIMIT:
            notes["site limit"] += 1
        else:
            asked = True
            count[site] = count.get(site, 0) + 1
            status, text = fetch(url)
            mark = hashlib.sha256(text.encode()).hexdigest()
            if status != 200:
                notes["error"] += 1
            elif mark in prints:
                notes["same content"] += 1
            else:
                prints[mark] = url
                notes["page"] += 1
                for link in re.findall(r"(?:http:/)?/\S*", text):
                    add(urljoin(url, link))
    if asked:
        rest[site] = time.monotonic() + GAP
        heapq.heappush(heap, (rest[site], site))
    else:
        del queues[site]                                       # nothing is left, so the site leaves the heap

print("result:", notes)
print("pages fetched for each site:", count)
gaps = [b[2] - a[2] for s in queues.keys() | count.keys() for d in [[x for x in diary if x[0] == s]] for a, b in zip(d, d[1:])]
print("the web server says: shortest pause for one site at least 0.1 s:", min(gaps) >= GAP)
print("the web server says: visits to /basket:", sum(p == "/basket" for _, p, _ in diary),
      "  visits to down.example besides robots.txt:", sum(s == "down.example" and p != "/robots.txt" for s, p, _ in diary))
server.shutdown()
