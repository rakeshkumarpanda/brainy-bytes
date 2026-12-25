# Interviews 8.9: web crawler and job scheduler. Checked against Heydon and Najork, "Mercator: A Scalable, Extensible Web
# Crawler" (1999: one queue for each worker chosen by host, at most one worker for a server, 77.4 million requests in 8 days,
# 112 documents a second, 8.5 percent duplicates, DNS 87 percent of the time of a thread before their own resolver), Manning
# and others, "Introduction to Information Retrieval", chapter "The URL frontier" (front and back queues, heap, wait ten times
# the last fetch), RFC 9309 (September 2022, robots.txt), "AI crawlers need to be more respectful" (Read the Docs, 25 July
# 2024), Site Reliability Engineering chapter 24 "Distributed Periodic Scheduling with Cron", the Kubernetes documentation of
# CronJob, the manual of isolate and Mares and Blackham, "A New Contest Sandbox" (2012). All loads of the design are ours.
# The programs ran on Postgres 16 and Python 3.14. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-case-crawler-scheduler')
K = Kit()

K.code('polite', r'''
# Twelve pages on four sites. One fetch takes 1 second, and a site may be asked again only after 10 seconds.
import heapq

pages = {"big": 6, "news": 3, "blog": 2, "shop": 1}
FETCH, GAP = 1, 10

# One line for all: take the next address, and wait if its site needs a rest.
now, rested = 0, {}
for site in [s for s, n in pages.items() for _ in range(n)]:
    now = max(now, rested.get(site, 0))
    rested[site] = now + GAP
    now += FETCH
print("one line for all:     ", now, "seconds")

# One line for each site, and a heap that knows which site may be asked first.
left = dict(pages)
heap = [(0, site) for site in pages]
now, order = 0, []
while heap:
    ready, site = heapq.heappop(heap)
    now = max(now, ready)
    order.append(site)
    left[site] -= 1
    if left[site]:
        heapq.heappush(heap, (now + GAP, site))
    now += FETCH
print("one line for each site:", now, "seconds")
print("order:", " ".join(order))
''')

K.code('clean', r'''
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
''')

CRAWL = r'''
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
'''

JOBS = r'''
# An alarm clock for many machines: two schedulers, workers that borrow a job, and one worker that wakes up too late.
import os
import threading

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("""CREATE TABLE run (id bigserial PRIMARY KEY, job text NOT NULL, planned int NOT NULL,
                                state text NOT NULL DEFAULT 'waiting', until int NOT NULL DEFAULT 0,
                                token int NOT NULL DEFAULT 0, result text, UNIQUE (job, planned))""")


def plan(con, job, planned):
    """A scheduler writes down that this job is due. The key is the job and the planned time."""
    return con.execute("INSERT INTO run (job, planned) VALUES (%s, %s) ON CONFLICT DO NOTHING", (job, planned)).rowcount


def take(con, now, lease=60):
    """A worker borrows the oldest run that is due and that nobody holds. Rows locked by others are skipped."""
    return con.execute("""
        UPDATE run SET state = 'running', until = %(end)s, token = token + 1 WHERE id = (
            SELECT id FROM run WHERE planned <= %(now)s AND (state = 'waiting' OR (state = 'running' AND until <= %(now)s))
            ORDER BY planned, id LIMIT 1 FOR UPDATE SKIP LOCKED)
        RETURNING id, job, token""", {"now": now, "end": now + lease}).fetchone()


def finish(con, run, token, result):
    """The result counts only if the run still carries the number that this worker got."""
    return con.execute("UPDATE run SET state = 'done', result = %s WHERE id = %s AND token = %s AND state = 'running'",
                       (result, run, token)).rowcount


print("two schedulers plan the invoice run of minute 0:", plan(db, "invoices", 0), "and", plan(db, "invoices", 0), "row")
a = take(db, now=5)
print("  5 s  worker A borrows", a[1], "with number", a[2], "until second 65, and then stands still")
print(" 30 s  worker B looks for work:", take(db, now=30))
b = take(db, now=70)
print(" 70 s  worker B borrows", b[1], "with number", b[2])
print(" 90 s  worker B finishes: ", finish(db, b[0], b[2], "sent by B"), "row changed")
print(" 95 s  worker A wakes up: ", finish(db, a[0], a[2], "sent by A"), "rows changed")
print("       the run says:", db.execute("SELECT state, result FROM run").fetchone())

for n in range(400):
    plan(db, f"report {n}", 100)
got, guard = [], threading.Lock()


def worker():
    with psycopg.connect(DSN, autocommit=True) as con:
        while (r := take(con, now=100)):
            assert finish(con, r[0], r[2], "ok") == 1
            with guard:
                got.append(r[0])


crew = [threading.Thread(target=worker) for _ in range(8)]
for w in crew:
    w.start()
for w in crew:
    w.join()
print("eight workers, 400 runs due at once: done", len(got), "  done twice", len(got) - len(set(got)),
      "  still waiting", db.execute("SELECT count(*) FROM run WHERE state <> 'done'").fetchone()[0])
'''

JUDGE = r'''
# A tiny judge: run small programs of strangers with limits and compare their output. Linux or macOS, for learning only.
import resource
import subprocess
import sys
import tempfile
import time

CPU, WALL, MEMORY = 1, 3, 512 * 1024 * 1024                     # seconds of work, seconds on the clock, bytes

SENT = {
    "right": "n = int(input())\nprint(n * (n + 1) // 2)",
    "wrong": "n = int(input())\nprint(n * n // 2)",
    "never ends": "while True: pass",
    "sleeps": "import time\ntime.sleep(60)",
    "too hungry": "x = bytearray(2 * 1024 ** 3)\nprint(len(x))",
    "crashes": "print(1 // 0)",
    "talks too much": "while True: print('la' * 1000)",
}
TESTS = [("10", "55"), ("1", "1")]


def limits():                                                   # runs in the new process, before the strange program begins
    resource.setrlimit(resource.RLIMIT_CPU, (CPU, CPU))
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
    resource.setrlimit(resource.RLIMIT_FSIZE, (100_000, 100_000))


def judge(program):
    for given, wanted in TESTS:
        with tempfile.TemporaryDirectory() as room, open(room + "/out", "w+") as out:
            try:
                p = subprocess.run([sys.executable, "-I", "-c", program], input=given, stdout=out, stderr=subprocess.PIPE,
                                   text=True, cwd=room, env={}, timeout=WALL, preexec_fn=limits)
            except subprocess.TimeoutExpired:
                return "time on the clock is over"
            out.seek(0)
            said = out.read(100_001)
        if p.returncode in (-9, -24):
            return "time of the processor is over"
        if len(said) >= 100_000:
            return "too much output"
        if "MemoryError" in p.stderr:
            return "memory is over"
        if p.returncode:
            return "stopped with an error"
        if said.strip() != wanted:
            return f"wrong answer for {given}"
    return "accepted"


start = time.monotonic()
for name, program in SENT.items():
    print(f"{name:15s} {judge(program)}")
print("the judge itself is still alive:", time.monotonic() - start < 30)
'''

NOTES = '''Web crawler, agreed in the first five minutes

Users          our own search and research teams, and without being asked, every owner of a website
Functions      1. find pages by following links   2. fetch and store them   3. come back when they may have changed
Not now        ranking, search itself, pages behind a login, pages that need a browser to appear
Load           1 billion pages a month
Speed          a page of an important newspaper within an hour, most others within a month
May be old     nearly everything, and we know how old each copy is
Never          bring down a site, enter where robots.txt says no, fetch the same page in circles
Also wanted    jobs that start at a planned time, once, on any of our machines'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('clarify', 'A reader who never sleeps', f'''
<h3>The page that was found</h3>
<p>You write a small page about your grandmother&rsquo;s lentil soup and put it on the web. You tell nobody except a cousin, who links to it from her own page. Two weeks later a stranger in another country searches for lentils with lemon, and your page is on the screen. You never registered it anywhere. Somebody must have come by, read it and carried a copy home. That somebody was a program. It had read the page of your cousin, found a link it did not know, and followed it.</p>
<p>Such a program is called a crawler. For the person who searches, it is invisible. For the person who owns a website, it is a visitor who comes at three in the morning, opens many doors in a row and never buys anything. Both sides matter in this case, and most weak designs forget the second one.</p>
<h3>The postman in a town without a map</h3>
<p>Imagine a postman who shall draw a map of a town that has none. He starts at the station. At each house he asks who the neighbours are, writes the names on a list, and goes to the next name on it. After a while three things happen. The list grows faster than he can walk. The same names are told to him again and again. And in one street the people get angry, because he has rung forty bells there within a minute.</p>
<p>The houses are pages, the neighbours are links, and the list is what crawlers call the frontier, the border between the known and the unknown. The names that he has heard before are the memory of seen addresses. The angry street is a single web server that gets all his questions at once. In one respect the postman has it easier. A town is finite. On the web there are streets in which somebody builds a new house each time you knock.</p>
<h3>The simple version, and the wall it hits</h3>
<p>The first program of everybody looks like this. Take an address from a list. Fetch the page. Find the links, and add those that are new. Repeat. It has fifteen lines, and for the 500 pages of your own school it is perfect.</p>
<p>Now let it loose on the web. Fetching a page takes about a second, because the other server may be far away and slow. A billion pages take a billion seconds, which is almost 32 years. So you start a thousand copies of the program. Now the second wall comes. Links are not spread evenly. A page of a forum has two hundred links, and all of them lead to the same forum. Your thousand copies take these links from the list and fall upon one small server together. Its owner sees an attack, and he is right.</p>
{story('One crawler, 73 terabytes', 'May 2024, told on 25 July 2024, Read the Docs', '<p>Read the Docs hosts the manuals of many open source projects. In May 2024 one crawler downloaded 73 terabytes of packed HTML files, almost 10 terabytes of it on a single day. The bandwidth cost more than 5,000 dollars. The post explains that a bug made the crawler fetch the same files again and again. It had no limit for its speed, and it did not use the headers ETag and Last-Modified, with which a server can say that a file has not changed. After the team had blocked such crawlers, the traffic for downloads fell from about 800 to about 200 gigabytes per day.</p>', 'https://read-the-docs-website.readthedocs-hosted.com/blog/2024/07/ai-crawlers-abuse/')}
<p>Nothing in this story needed a clever idea to be prevented. The crawler had to remember what it had fetched, wait between two visits, and ask whether a file had changed. These three habits are the core of this chapter.</p>
<h3>Clarify</h3>
<p>Follow the method. Ask what the pages are for, since a search engine wants many different pages, and a price comparison wants the same few pages every hour. Here it is a search engine. Ask how many. One billion pages per month. Ask how fresh they must be. A newspaper should be read again within an hour, and most pages within a month. Ask whether pages behind a login or pages that only appear in a browser belong to it. Not today. Then name what must never happen, and name it from the side of the stranger. We must not bring down a site, and we do not enter where its rules forbid it.</p>
<p>And then the interviewer adds a second wish, which sounds like a small one. The team also needs a place where jobs can be planned: read this site again at four, send the report each night at midnight. That is a job scheduler. We take both into one chapter, because they are the same machine seen from two sides. A crawler is a scheduler whose jobs are pages. In both, something becomes due, one of many workers takes it, the worker may die, and nobody wants the work done twice.</p>
{tmpl('notes after five minutes', NOTES)}
<h3>The first wrong thought</h3>
<p>Nearly everyone begins with the fetching: how many threads, which language, how to be fast. Speed is the part that you can buy. A thousand fetchers are cheap. The difficult questions are what to fetch next, what to leave alone and how not to go in circles. You will see that the program that fetches has a few dozen lines in the end, and the program that decides is the design.</p>
{see('system-design', 'sd-queues', 'Queues and async work', 'Work that waits, workers that take it, and what happens when one of them dies.')}
''', kw=['web crawler', 'requirements', 'politeness', 'frontier', 'job scheduler', 'search engine', 'ETag'])

K.lesson('numbers', 'A billion pages on paper', f'''
<h3>A month has two and a half million seconds</h3>
<p>One billion sounds like a number for a company with its own power station. Divide it before you are afraid of it. A month has 30 × 86,400 = 2,592,000 seconds. 1,000,000,000 ÷ 2,592,000 = 386 pages per second. We plan for twice that, because no system runs evenly, so about 800 at the best times.</p>
<p>A page is about 100 kilobytes of text and markup. This is our assumption, and pictures are left out. 386 × 100 kilobytes = 38.6 megabytes per second, which is about 310 megabits. One good network card carries it. In a month 1,000,000,000 × 100 kilobytes = 100 terabytes arrive. Packed, text shrinks to perhaps a fifth, so 20 terabytes per month are stored.</p>
<p>How many fetches are open at the same time follows from Little&rsquo;s law, which you know from the chapter on numbers: things inside equal arrivals per second times the time that each one stays. With one second for each fetch, 386 × 1 = 386 requests are open on average, and 800 in the peak. A single machine can hold 800 open connections with ease. So the fetching needs three or four machines, mostly for safety and for the reading of the pages.</p>
<h3>The number that is really large</h3>
<p>Each page has perhaps 50 links, and most are known already. Say we know 10 billion addresses after some months. An address has about 80 bytes, so the plain list has 800 gigabytes. It must be asked 386 × 50 = 19,300 times per second whether a link is new. This is the only place in the whole estimate where one machine becomes uncomfortable, and it is a place that hardly anybody thinks of first.</p>
<p>A Bloom filter helps. It is a field of bits that answers &ldquo;surely new&rdquo; or &ldquo;probably seen&rdquo;. In the chapter on sketches we calculated that an error of one percent costs 9.6 bits for each entry. 10 billion × 9.6 ÷ 8 = 12 gigabytes, which fits into memory. We come back to what the one percent means.</p>
{table(['What', 'Number', 'So'], [
    ['Pages', '386 per second, 800 in the peak', 'A few machines for fetching'],
    ['Bytes in', '39 MB per second, 100 TB a month', 'An ordinary network card, an object store'],
    ['Open requests', 'about 400', 'Waiting is cheap if one thread can hold many connections'],
    ['Links to look up', '19,300 per second', 'A filter in memory, and the exact list behind it'],
    ['Known addresses', '10 billion, 800 GB', 'Divide the list by site over several machines']])}
<p>In words: the network, the disks and the fetchers are harmless. The memory of what was seen and the list of what comes next decide the design.</p>
<h3>Calls and data</h3>
<p>A crawler has no public API, since nobody clicks on it. But its parts talk to each other, and an interviewer will like to see that you name these calls. The scheduler of the second half does have users, our own colleagues.</p>
{cfg('the calls inside the crawler, and the calls of the scheduler', """next(worker)                     -> {"url": "https://tea.example/green", "number": 7, "until": 1800000060}
done(url, number, status, hash)  -> the page was fetched, or the reason why not
add(links)                       -> only new ones go into the frontier

PUT  /v1/jobs/nightly-report     {"when": "every day at 00:00", "zone": "Asia/Kolkata", "run": "report.py", "limit": "10 min"}
GET  /v1/jobs/nightly-report/runs?limit=20
200 OK   [{"planned": "2026-12-25T00:00", "state": "done", "began": "00:03:12", "tries": 1}, ...]""", None, 'text')}
<p>Look at the first call. The answer contains a number and an end. The address is lent to the worker and not given. The whole fifth lesson is about these two fields. In the second group, note that the name of the job is chosen by the user and stands in the path. Sending the same PUT twice changes nothing, because it says what shall be true and not what shall be added.</p>
<p>For the data we need one row for each known address: the address in its standard form, the site, when it was fetched last, the check number of its content and the time when it is due again. The question that is asked all day is &ldquo;what is due now for this site&rdquo;. So the key begins with the site. All pages of a site then live on the same machine, and that machine alone can decide when the site is visited next. No two machines ever need to agree about one site. This single choice removes most of the difficulty.</p>
<h3>Grow the drawing</h3>
<p>Now play the growth. It begins with one program. Each new box answers a pain that we have already met. Watch the arrow with the links: at first it leads straight back to the fetchers, later through the filter. At the end switch off one box and read what still works.</p>
{viz('sdi3growcrawl')}
<p>You saw a circle. The frontier feeds the fetchers, these fill the store, the parsers read the store, and what they find goes back to the frontier. A circle without a brake runs faster and faster, and the brakes are the filter, the rules and the pauses. When you switched off the parsers, the fetchers went on for a while, because the store lies between them. When the rules were gone, new sites had to wait. This is on purpose. A crawler that does not know the rules behaves as if everything were forbidden.</p>
<h3>One page on its way</h3>
<p>Walk with one address, https://tea.example/green. A parser found it on another page, brought it into its standard form and asked the filter, which had never seen it. It went into the line of the site tea.example. 40 seconds later it was the turn of this site. A fetcher got the address with the number 7. It looked up the rules of the site, which had been read this morning. It fetched the page in 700 milliseconds, stored it packed, and reported done with the check number of the content. The line of tea.example now rests. A parser took the page from the store, found 31 links, and 29 of them were known.</p>
<p>People like to skip this walk, because it seems too simple. It is the fastest test of a drawing. If you cannot say which box does the next step, then a box is missing, or there is one too many.</p>
<p>A common mistake at this point is to put all addresses into one large message queue, since a queue is the tool for work that waits. A queue gives out the oldest entry. We need the oldest entry whose site is not resting, and that is another question. The next lesson builds the thing that can answer it.</p>
''', kw=['estimation', 'Bloom filter size', 'URL set', 'crawler architecture', 'Little law', 'partition by host'])

K.lesson('front', 'A line for every site', f'''
<h3>The doctor with many patients and one rule</h3>
<p>A doctor visits patients at home. After each injection a patient must rest for an hour before the next one. The doctor has twelve injections to give, six of them to the same old gentleman. If she takes the notes in the order in which they arrived, she gives him one, sits in his kitchen for an hour, gives him the next one, and in the evening she has seen one patient. A better doctor keeps one pile of notes for each patient and a small list with the time at which each may be visited again. She always goes to whoever is ready first. The old gentleman still needs his six hours, but everybody else is served in between.</p>
<p>The patients are websites, the notes are pages, and the rest is what we call politeness: only one request at a time for each site, and a pause between two. The piles are queues, and the small list sorted by time is a heap, a structure that always has its smallest entry on top. The doctor can see when a patient is tired. We cannot look into a foreign server, so we have to choose the pause with care.</p>
<h3>How long is polite</h3>
<p>There is no law for the pause, but there is a good habit. The textbook on information retrieval by Manning and others describes it: wait ten times as long as the last fetch took. If a page came after 200 milliseconds, wait two seconds. If it took three seconds, wait half a minute. The idea is simple and fair. A server that answers slowly is weak or busy, and it gets more rest without anybody having to tell us. We add a smallest pause of one second and a largest one of a minute.</p>
<p>Work it out for a site with 100,000 pages that answers in 300 milliseconds. The pause is 3 seconds, so a day with 86,400 seconds allows 28,800 pages. The site needs about three and a half days. More machines cannot change this. Say it in the interview, because it surprises many people: the time for one large site is decided by politeness and not by our power. What our power decides is how many different sites we can read at the same time. For 386 pages per second with one page every 3 seconds from each site, more than 1,158 sites must always be ready.</p>
<h3>Watch the kitchen</h3>
<p>In the animation each letter is a page, and equal letters live on the same site. Play the first example with one line for all, and look at the light bars, in which a site rests. Then play the second one and see what fills the gaps.</p>
{viz('sdi3front')}
<p>With one line, the fetcher stood before site a three times and waited, although b, c and d had been free all along. It needed 24 seconds. With one line for each site it needed 16, and that is the smallest possible time, since site a has four pages with a pause of five seconds between them. In the third example four fetchers work on eight pages, and they are hardly faster. They spend nearly all the time waiting for the one large site. This is the moment to look for more sites, not for more fetchers.</p>
<h3>The same in fifteen lines</h3>
<p>The program compares both ways for twelve pages on four sites. The pause is ten seconds. The interesting line is the one with the heap: it asks for the site with the smallest time, not for the oldest page.</p>
{run('polite')}
<p>One line for all needs 84 seconds. With one line for each site it takes 51. The order in the last line shows how the small sites slip into the pauses of the big one. At the end only big is left, and nothing can fill its pauses. The 51 are 5 pauses of 10 seconds and one last fetch, which is exactly the rest that the largest site needs. If you give big twelve pages, the time grows to 111 seconds, and the other sites are finished as early as before.</p>
<h3>Two floors of queues</h3>
<p>One thing is still missing. The front page of a newspaper is more important than page 312 of an old forum. The crawler Mercator, described by Heydon and Najork in 1999, put politeness into the frontier by giving each worker its own queue and choosing the queue by the name of the site. Later descriptions, such as the one in the textbook, have two floors. On the upper floor stand queues by importance, perhaps ten of them. On the lower floor stand queues by site. Whenever a lower queue runs empty, it is filled from above, and the important queues are asked more often. So the upper floor answers what is worth it, and the lower floor answers what is allowed now.</p>
<p>The lower floor need not hold all sites. A good rule from the same source is three times as many lower queues as fetchers, so that there is always one that is ready. The millions of other sites wait on disk. In our design each machine of the frontier looks after its own part of the sites, chosen by a hash of the name, and keeps for each site only the next hundred pages in memory.</p>
<h3>The house rules</h3>
<p>Many sites put a file at the address /robots.txt. It says which parts robots shall leave alone. Since September 2022 there is an official text for it, RFC 9309. Read it before an interview about crawlers, as it is short and full of decisions. If several rules fit an address, the longest one wins. If the file does not exist, everything may be read. But if the server answers with an error of its own, such as 503, we must act as if everything were forbidden. The copy should not be used for more than 24 hours. The text also says openly that these rules are not a protection. They are a sign on the garden gate, and a polite visitor obeys it.</p>
<p>The difference between &ldquo;does not exist&rdquo; and &ldquo;is broken&rdquo; is a fine piece of thinking. A missing sign means that the owner has no wishes. A broken server means that he may have wishes that we cannot read at the moment, and that he already has enough trouble.</p>
<h3>A real crawler against a real server</h3>
<p>Now everything together. The program starts a web server that plays four sites. One has a private basket, one has a calendar with endless next pages, one is broken. Then our crawler begins with two addresses. The best part is the diary: the server writes down each visit, so we need not believe the crawler when it says that it was polite.</p>
{real('crawl', CRAWL, {20: 'The broken site cannot even tell us its rules.', 32: 'A trap: each page has a link to the next day, for ever.', 59: 'A limit for each site, the only thing that helps against traps.', 83: 'The heap gives the site that may be asked first.', 89: 'A server error means that everything is forbidden.', 107: 'The check number of the content finds copies under other addresses.', 116: 'The pause begins again after each fetch.'},
       why='It opens a web server and a crawler in the same program.', needs=('http',))}
<p>13 different pages were found. One page had the same content as another, because /print/green is a copy of /green. Two addresses were forbidden, the basket and the page of the broken site. From the calendar we took 8 pages and then stopped at our limit, and one more address was refused there. The last two lines come from the diary of the server. Between two visits to one site there were always at least 0.1 seconds, nobody came to the basket, and the broken site was only asked for its rules. If you remove the limit, the program never ends. If you set GAP to 0, everything is done in a moment, and the owner of the forum writes you an angry letter.</p>
{field('politeness', [
    ['The owner of a site complains about load', 'A name with a contact address belongs in the User-Agent of each request. Have a list with which one person can stop a site within a minute'],
    ['A site answers 429 or 503', 'Obey Retry-After. Without it, double the pause for this site and forget nothing'],
    ['A thousand sites live on one server', 'Count the pause for each address of a machine too, not only for each name'],
    ['Pages come back as copies with status 200 and the text not found', 'The check number shows many equal pages for one site. Treat them as errors']])}
<p>Someone may tell you that a polite crawler is a slow one. It is slow for a single site and quick for the web. As long as enough different sites are ready, politeness costs nothing at all.</p>
''', kw=['URL frontier', 'politeness', 'robots.txt', 'RFC 9309', 'front queues', 'back queues', 'heap', 'Mercator', 'crawl delay', 'spider trap'])

K.lesson('seen', 'Never read the same page twice', f'''
<h3>The stamp collector&rsquo;s list</h3>
<p>A man collects stamps and buys them at markets. He keeps a list in his pocket. At a stall he sees a blue stamp with a ship. He looks into the list and finds &ldquo;ship, blue&rdquo;, so he leaves it. At the next stall the same stamp is described as &ldquo;blue sailing boat, 1931&rdquo;. He does not find that in his list and buys it for the second time. At home he lays the two side by side and is annoyed. His list was right, but his words were not always the same.</p>
<p>The stamps are pages, the words are their addresses, and the list is our memory. He has two ways to help himself. He can agree with himself on one way to describe a stamp, before he looks it up. And he can compare the stamps themselves, which works always but costs money, since he must buy them first. A crawler does both, in that order. The comparison fails in one point. A collector would never meet a stall that prints new stamps while he is looking.</p>
<h3>One page, many spellings</h3>
<p>The same page of a shop can be reached under many addresses. Upper and lower case in the name of the host mean the same. The port 443 is the normal one for https and can be left out. The part after the sign # never leaves the browser. The order of the parameters after the question mark mostly does not matter. And advertisers add parts such as utm_source that tell where a visitor came from. Each such variant is new for a program that compares letters.</p>
<p>The cure is called normalisation. Every address is brought into one standard form before anything else happens. It costs a few microseconds and no request. Try your own links in the animation. Then switch the cleaning off and count again.</p>
{viz('sdi3clean')}
<p>With cleaning, five links became two visits. Without it, five visits, and three of them would have brought home the same page. In the third example the links look like next/next/next. This happens when a site has a wrong relative link, and every page then links to a longer version of itself. All these addresses are really different, so no memory helps. A limit for the length of the path does.</p>
<p>The program does the same with the standard library. Note the last link, which begins with http and not with https.</p>
{run('clean')}
<p>Six links are three addresses. The last two differ only in the scheme. Probably they show the same page, but nobody promises it, so the program leaves them apart. Be careful with every rule that you add here. If you decide that a trailing slash never matters, you will be right for a thousand sites and lose half of the thousand and first. Dropping too little costs a few visits. Dropping too much makes pages disappear, and nobody will notice.</p>
<h3>The memory for ten billion names</h3>
<p>Now the lookup itself. Between the parser and the frontier stands the question whether an address is new, 19,300 times per second. In the chapter on sketches we built the Bloom filter. An address is turned into some positions in a large field of bits, and these are set to one. If one of them is still zero for a new address, it was certainly never here. If all are one, it was probably here.</p>
<p>Think about which way it errs. With one percent of error, one new page in a hundred is taken for a known one. We never fetch it, and we never learn that it exists. For a search engine this may be fine. For a crawl that shall archive the pages of a government, it is not. The clean solution is to use the filter as a doorman. It answers &ldquo;surely new&rdquo; at once and without a look at the disk. Only when it says &ldquo;probably seen&rdquo; do we ask the exact list. Since 29 of 31 links are known ones, this alone would still mean many questions to the disk, so the addresses of popular pages, such as the start page that every page links to, are kept in a small cache before it. Mercator reported a hit rate of 75.7 percent for its memory of this kind.</p>
{fx('Memory of a Bloom filter', '<p>bits for each entry = 1.44 × log<sub>2</sub>(1 ÷ error)</p>', 'One percent of error costs 9.6 bits, one in a thousand 14.4. It does not matter how long the addresses are.', key=True)}
<p>And because the frontier is divided by site, the memory is divided in the same way. The machine that keeps the line of tea.example also knows all addresses of tea.example. A link to another site is sent to the machine of that site. We collect such links for a second and send them in groups, so that 19,300 single messages become a few dozen parcels.</p>
<h3>The same words under another roof</h3>
<p>Some copies have really different addresses: the version for printing, a mirror on another server, the same text with and without www. They can only be recognised by their content. After the fetch we calculate a check number over the text and look whether we know it. Mercator found that 8.5 percent of its successful fetches were such duplicates. The visit is wasted, but we save the storage, and above all we do not follow the links of the copy.</p>
<p>A strict check number has a weakness. If a page shows the time of day, two copies are never equal. Then one compares small groups of words, for example all sequences of four words, and calls two pages equal if they share nearly all of them. The method is called shingling. In an interview it is enough to say that exact copies are found with a hash and near copies with groups of words, and that you would add the second one only when you have measured that it is needed.</p>
<h3>Coming back at the right time</h3>
<p>A crawl is never finished. A page that was read in January may be wrong in March. The crude way is to read everything again each month. The better way watches each page. If it had changed when we came back, we halve the time until the next visit. If it had not, we double it, within limits of one hour and half a year. A newspaper soon arrives at one hour, and the soup of your grandmother at six months. Nobody had to classify them.</p>
<p>And when we come back, we ask politely whether anything is new. The server gave us a tag with the page last time, the header ETag. We send it along in the header If-None-Match. If the page is the same, the server answers with 304 and no content at all. For a page of 100 kilobytes that is a few hundred bytes. This was the habit that was missing in the story of the 73 terabytes.</p>
{versus('Three nets against reading twice', ['', 'Standard form', 'Seen filter', 'Check number of the content'], [
    ['Asks', 'Is it the same address in other words', 'Was this address here before', 'Is it the same text'],
    ['Costs', 'nothing', 'a look into memory', 'a whole visit'],
    ['Errs', 'if a rule is too bold', 'one percent says seen by mistake', 'if the page contains the time or an advertisement']],
    'Use all three, from the cheapest to the dearest.')}
<p>In words: clean first, since it is free. Ask the filter next. Compare the content last, because by then you have already paid for the visit.</p>
<h3>Traps are not solved by memory</h3>
<p>It is tempting to think that a good memory protects against going in circles. It protects against circles, and not against spirals. The calendar of the last lesson has a new address for every day until the end of time. The authors of Mercator wrote that they knew no automatic way to avoid such traps and that people looked at sites with suspiciously many pages. We help ourselves with dull limits: a number of pages for each site that grows with its reputation, a longest path, a longest address. And a list for a human being, with the ten sites that grew the most this week.</p>
''', kw=['URL normalization', 'canonical URL', 'Bloom filter', 'duplicate content', 'shingling', 'ETag', 'recrawl', 'freshness', 'spider trap'])

K.lesson('cron', 'An alarm clock for a thousand machines', f'''
<h3>The key to the washing room</h3>
<p>In a house with twenty flats there is one washing machine. On the door hangs a book. Whoever wants to wash writes a name and a time: Kaya, until eleven. If Kaya has a stroke of bad luck and is taken to hospital, nobody has to break the door. At eleven her time is over, and the next one writes his name. If instead the book said only &ldquo;Kaya has the key&rdquo;, the whole house would be without clean shirts until she came back.</p>
<p>A job is the washing machine, a worker is a person in the house, and the entry with an end is called a lease, a loan that ends by itself. You met leases in the chapter on consensus. Now we use them for planned work. The picture has a hole, and it is the most interesting part. Kaya might return at half past eleven, not look at the book, and open the machine in which the shirts of the next one are turning.</p>
<h3>From one alarm clock to many</h3>
<p>Every Unix machine has a program called cron. In a small table it says: at midnight, run the report. It is fifty years old and works well, as long as the machine works. When it is switched off at midnight, there is no report, and nobody says a word. So people put the same table onto two machines. Now there are two reports, and two invoices for each customer.</p>
<p>So we take the work apart into two questions. Who notices that something is due, and who does it. Noticing is easy to repeat safely. We give each run a name made of the job and its planned time, such as invoices at 00:00 on 25 December, and make this name the key of a table. Ten schedulers may notice the same moment and write the same row. Nine of them hear that it exists already. The time at which the scheduler looked at its clock plays no role, only the planned time does.</p>
<p>Doing is harder, since a worker can die in the middle. A worker therefore borrows a run. It writes into the row that it is running, until when the loan lasts, and it counts a number up by one. While it works, it renews the loan every few seconds. If it dies, the renewing stops, the loan ends, and another worker borrows the run.</p>
<h3>The sleeper</h3>
<p>Dying is the simple case. The nasty one is the worker that stands still for a while and then goes on. The memory of its machine was cleaned up, or the whole virtual machine was moved. For the worker no time has passed. It wakes up in the middle of a line of code and continues, though the loan ended long ago. Watch it in the animation. Play the first two examples, and then try a loan that is shorter than the work.</p>
{viz('sdi3lease')}
<p>In the first example B did everything right. The loan was over, so it took the job and finished. Five seconds later A finished too, and the result was written twice. In the second example the row carries the number 2, and A still holds number 1, so its write changes nothing. The work was done twice all the same. This is an important difference. The number protects the record, and it cannot undo a mail that A has already sent.</p>
<p>The third example shows a loan that is too short and never renewed. Four workers did the same job, one after the other, and the first three were refused at the end. The fourth example shows the other side. With a loan of 90 seconds, nobody touched the job for 90 seconds after A had frozen. So the length of a loan is a bargain. A short one finds dead workers quickly and wrongly suspects slow ones. Renewing frees you from the bargain: take 60 seconds, renew every 20, and the work may take an hour.</p>
<h3>The whole thing in Postgres</h3>
<p>For our numbers we need no special product. One table in Postgres is the alarm clock, the queue and the diary in one. In the chapter on queues you saw the words FOR UPDATE SKIP LOCKED: take a row, and if somebody else is just holding it, do not wait but take the next one. The program plays the story of the sleeper with a clock of its own, and after that eight real threads fall upon 400 runs.</p>
{real('jobs', JOBS, {11: 'One row for each run. The job and the planned time together are unique.', 16: 'Ten schedulers can call this. One row is the result.', 22: 'Borrow: set the end and count the number up.', 23: 'Due and waiting, or running with a loan that is over.', 24: 'Rows that others are just taking are skipped, so eight workers do not queue behind each other.', 30: 'The number decides whether this worker still has a say.'},
       why='Its first part moves a clock of its own, the second part uses eight connections.', needs=('pg',))}
<p>Two schedulers planned the same run, and one row came out of it. At second 30 the worker B got nothing, since the loan of A lasted until 65. At second 70 it got the job with number 2 and finished. When A woke up at second 95, its write changed 0 rows. The record says that B sent the invoices. In the second part 400 runs were done by eight workers, none twice and none forgotten. Take the words SKIP LOCKED away, and it is still right but slower, as the workers then wait for each other. Take away the check of the number, and A overwrites the result of B.</p>
<h3>Twice, or not at all</h3>
<p>Between &ldquo;the job has run&rdquo; and &ldquo;the job is written down as done&rdquo; lies a moment in which a worker can die. Then nobody knows. The next one has to choose: run it again and perhaps do it twice, or leave it and perhaps never do it. No product removes this choice. Kubernetes says it openly in the manual of its CronJob: a job is created about once for each planned time, there are circumstances in which two are created or none, and therefore jobs should be idempotent, which means that a second run does no harm.</p>
{story('Rather once too few', 'Site Reliability Engineering, chapter 24, Google', '<p>The chapter describes how Google built cron for a whole data centre. Three copies of the service agree through Paxos, a consensus method like the Raft that you know. Only the leader starts jobs, and it does not start one before a majority has written down that the start is about to happen. The end is recorded in the same way. If a new leader takes over between the two, it must find out what really happened. For this reason the names of the started jobs are fixed in advance, so that it can look them up. The authors say that they prefer to skip a run over running it twice, since a skipped run is usually easier to repair. They also added a question mark to the table of times. It means that the system may choose the minute, so that not everything starts at midnight.</p>', 'https://sre.google/sre-book/distributed-periodic-scheduling/')}
<p>Ask of each job what the worse mistake would be. A newsletter that comes twice is worse than one that comes a day late. A backup that is made twice is fine, and one that is missing is not. So the choice belongs to the job and not to the scheduler. Offer two settings, and make the owner decide when he creates the job.</p>
<h3>Midnight</h3>
<p>People love round times. In our design a million jobs exist, and 100,000 of them say midnight. Each runs for 30 seconds, and we have 1,000 places. Play it, and then spread the same jobs over an hour.</p>
{viz('sdi3herd')}
<p>All at midnight means a line of 100,000, and the last job is ready after 50 minutes. Spread over an hour, nobody waits at all, and the calculation at the end says that 834 places are enough. The total work is the same. Nearly nobody who writes midnight means midnight. He means sometime in the night. So let people say this: every night, between 0 and 4. The system then takes a hash of the name of the job and gets a minute that is always the same for this job and different for others.</p>
<p>Some more questions decide whether people trust a scheduler. If a run takes longer than the time until the next one, shall both run, shall the new one be skipped, or shall it replace the old one. Kubernetes calls these three Allow, Forbid and Replace. If the scheduler was down for three hours, shall it make up for three hourly runs or only for the last. And in which time zone is midnight. On the day when the clocks go back, half past two happens twice. The planned time in the key must be stored in UTC, or the second one is refused as a copy.</p>
<p>A widespread belief says that a lock is enough: whoever has the lock is the only one who works. The sleeper shows the gap. A lock with an end is a hint about who should work. Only the number, checked at the place where the result is written, is a proof.</p>
{see('system-design', 'sd-consensus', 'Consensus, leases and coordination', 'Why a loan needs an end, and why the storage must check the number.')}
''', kw=['distributed cron', 'lease', 'fencing token', 'SKIP LOCKED', 'heartbeat', 'thundering herd', 'idempotent job', 'missed run', 'time zone', 'concurrency policy'])

K.lesson('judge', 'Running the programs of strangers', f'''
<h3>A guest in the kitchen</h3>
<p>A cooking school holds an exam. Each candidate gets the same small kitchen, the same pots and thirty minutes. The door is closed. If someone sets fire to the stove, one small kitchen is black, and the school goes on. If someone falls asleep, a bell rings and the next one comes in. Afterwards the kitchen is not cleaned by looking for dirt. It is torn down and built anew.</p>
<p>A website for programming exercises needs the same. You send a program, and after two seconds it says accepted or wrong answer. The candidate is a program that we have never seen, the kitchen is called a sandbox, the bell is a limit, and the examiner is called a judge. This is a third face of our scheduler, with a new difficulty: the job itself may be hostile. A real cook would at least not try to dig a tunnel to the office of the school.</p>
<h3>What the simple version risks</h3>
<p>The simple version is an app server that starts the program of the visitor and reads what it prints. Count what can happen. An endless loop takes one processor core for ever, and after eight such visits a machine with eight cores is dead. A program that asks for 50 gigabytes of memory makes the system kill something, perhaps our own service. A program that prints without end fills the disk. And a program that is able to read files will read our passwords.</p>
<p>So first we separate. The app server takes the program, writes a row and puts a run into the queue, exactly as in the last lesson. It answers with 202, which means taken and not yet done. Machines of another kind do the judging. They have no passwords, no way to the database and no way to the internet. If the worst happens, somebody has captured an empty room.</p>
<h3>Two clocks</h3>
<p>The limit for the time needs a second look. A program that calculates uses the processor. A program that sleeps does not, and it can sleep for ever. So there are two clocks. The first one counts the seconds in which the processor really worked for this program, and it is the fair one. If the machine is busy, the program should not be punished. The second clock is the one on the wall, and it protects us from sleepers. The manual of isolate, a sandbox made for programming contests, recommends just this: use the time of the processor as the main limit, and set the one on the wall much higher.</p>
<p>The next program is a tiny judge. It uses the oldest tool that Unix offers for this, limits for a process, which are set in the new process just before the strange program begins. We send it seven programs, one honest and six with different vices.</p>
{real('judge', JUDGE, {8: 'One second of work, three seconds on the clock.', 22: 'Set in the new process, so the limits hold for the stranger and not for us.', 25: 'The largest file that it may write. Its output is a file.', 33: 'The clock on the wall is watched from outside.', 38: 'The system ended the process because the work took too long.', 46: 'Compare only after all limits are checked.'},
       why='It starts seven small programs with limits, which needs a real Unix system. On Windows use WSL.')}
<p>The honest one is accepted. The endless loop was stopped by the clock of the processor after one second, and the sleeper by the one on the wall after three. The hungry one could not get its two gigabytes. The one that talks too much was cut off at 100,000 bytes. After all of them the judge is still alive, which is the real result. If you raise WALL to 100, the sleeper gets the verdict wrong answer after a minute, and it would have kept a place busy all this time.</p>
<h3>Why this is not yet a sandbox</h3>
<p>Our tiny judge must never be put on the internet. The limits hold back greed, and they do not hold back curiosity. The strange program can still read every file that our user can read, see the other processes and use the network. A real sandbox adds walls. On Linux these are namespaces, which show the process a small world of its own with its own files, processes and network, and control groups, which count memory and time for a whole group of processes. You know both from the chapter on containers.</p>
<p>In 2012 Mareš and Blackham described why they built such a sandbox for contests. The older ones stopped the program at every call to the system and looked at it. This cost time, 160 percent more in their worst test, and it was not reliable for programs with several threads. With namespaces and control groups the extra cost in the same test was zero.</p>
<p>For strangers on the open internet even this is not enough, since all containers of a machine share one kernel, and a mistake in it opens all rooms at once. Then one puts a small virtual machine around each run, or a layer that catches the calls to the kernel. And the machine is thrown away after a while, as the school does with its kitchens.</p>
{versus('How thick should the wall be', ['', 'Limits for a process', 'Container with namespaces', 'Small virtual machine'], [
    ['Stops greed', 'yes', 'yes, for whole groups', 'yes'],
    ['Hides files and network', 'no', 'yes', 'yes'],
    ['Shares the kernel', 'yes', 'yes', 'no'],
    ['Good for', 'your own scripts', 'colleagues and a closed contest', 'strangers']],
    'The less you know the author, the thicker the wall.')}
<h3>The evening of the contest</h3>
<p>Work out the load. 20,000 people take part in a contest, and in the first ten minutes each sends one solution. That is 20,000 ÷ 600 = 33 per second. A solution has 20 tests of half a second, so 10 seconds of work. 33 × 10 = 330 places are needed, about 42 machines with 8 cores. On a normal Tuesday 10 places are enough. So the number of judges must follow the length of the line, and the contest is announced, so we can start the machines a quarter of an hour before it.</p>
<p>Three details make people happy. Stop at the first failing test, since most wrong programs fail early, and this alone may halve the work. Give each contest its own line, so that a school with 5,000 pupils does not stand in front of everybody else. And use the same kind of machine for all, with one run for each core, because a program that is accepted on Monday and too slow on Tuesday destroys trust faster than any outage.</p>
{field('judges', [
    ['A program is accepted at the second try without a change', 'Machines are overloaded or of different kinds. Measure the time of the processor, and send a known program through each machine every hour'],
    ['The line grows although judges are free', 'All free ones may be for another language. Give each judge all languages, or watch each line on its own'],
    ['One program brings down each judge that takes it', 'Count the tries. After the third one put it aside for a person, as with a poison message'],
    ['A judge begins to talk to an unknown address', 'It should have no way out at all. If it does, treat the machine as captured, delete it and look at the last programs']])}
<p>It would be wrong to believe that the queue is the hard part here, or the languages. The queue is the same as in the last lesson, line for line. What is new is a single sentence: the job is not on our side.</p>
<p>So this lesson leaves you with a habit. Before you run anything, ask what it may use, for how long, and what it could see.</p>
''', kw=['online judge', 'sandbox', 'CPU time', 'wall time', 'rlimit', 'namespaces', 'cgroups', 'isolate', 'LeetCode', 'untrusted code', 'autoscaling'])

K.lesson('fail', 'What breaks, and what you will be asked', f'''
<h3>Four nights</h3>
<p>The drawing is finished, and ten minutes are left. Use them to break it before the interviewer does. We walk through four nights. For each one say what people notice, why it happens, what the design does and which number would have told you.</p>
<h3>The night of the lost machine</h3>
<p>One of eight frontier machines dies. It held the lines of an eighth of all sites. The fetchers that ask it for work get nothing, and an eighth of the crawl stands still. Nobody outside notices, because a crawl may be some hours late. The lines were kept on disk and copied to a second machine, which opens them after 30 seconds. Addresses that had been lent out come back when their loans end. Some pages are fetched twice, and that is harmless.</p>
<p>What could do harm is the memory of the pauses. If the new machine believes that all sites are rested, it greets thousands of sites at once, and the largest ones twice within a second. So after a takeover every site starts with one full pause. This costs three seconds and saves many letters.</p>
<h3>The night of the slow names</h3>
<p>Before a page can be fetched, the name of its site must be turned into an address by DNS. We read many small sites, so the names are rarely in a cache. If one lookup takes a second and each fetcher waits for it, the crawl halves its speed, and no graph for web servers shows why. This is an old acquaintance. In Mercator the lookups took 87 percent of the time of each thread, until the authors wrote their own resolver that asks for many names at the same time. After that it was 25 percent. So we run our own cache of names, ask ahead for the sites whose turn comes next, and measure the time of the lookup separately from the time of the fetch.</p>
<h3>The night of the growing site</h3>
<p>On Tuesday the crawl is quick, and on Wednesday it has read 40 million new pages, of which 30 million belong to one unknown shop. It combines colour, size and order into endless addresses, and each page has slightly different text, so neither the filter nor the check number helps. The limit of the site stops it, but only after damage. The number to watch is the share of new pages that go to the top hundred sites, and the number of different texts for each thousand pages of a site. If a thousand addresses bring twenty different texts, then something is making them up.</p>
<h3>The night the clock was late</h3>
<p>The database of the scheduler was full, and from one to three o&rsquo;clock nothing was planned. At three it runs again. Now 120 runs are due for each job that runs every minute. If the scheduler makes up for all of them, it crushes the machines and sends 120 reports. The sensible default is to make up only for the last missed run and to record the others as missed. A run also has a last moment at which it is still useful, in Kubernetes startingDeadlineSeconds. A weather warning for one o&rsquo;clock is worth nothing at three.</p>
{field('the numbers to watch', [
    ['Pages per second and different sites in the last minute', 'If the pages fall and the sites fall with them, the frontier has too few sites that are ready'],
    ['Share of answers with 429 and 503', 'We are too fast for somebody. Look at it for each site, not only as a sum'],
    ['Age of the oldest due page, by importance', 'It says whether the crawl keeps its promise, better than any speed'],
    ['Seconds between the planned time and the start of a run', 'The number that users of a scheduler feel. Alarm at the 99th percentile'],
    ['Runs whose loan ended', 'A few are normal. Many mean dying workers, or a loan that is too short for the work'],
    ['Jobs that have not succeeded for twice their period', 'Silence is the usual failure of a scheduler. Somebody must be told that nothing happened']])}
<h3>Three questions with weak and strong answers</h3>
<p><b>How would you make the crawl ten times faster.</b> A weak answer is ten times more fetchers. A strong one asks what the crawl is waiting for. If it waits for resting sites, more fetchers only wait together, and we need more different sites in the lower queues. If it waits for names, we need the resolver. If the parsers are behind, we need processors. I would look at how long each step takes for one page and enlarge only the longest one. And I would mention that at ten billion pages a month the memory of seen addresses must be divided over more machines, which is easy, since it is divided by site already.</p>
<p><b>Can you promise that a job runs exactly once.</b> A weak answer says yes, with a lock or with a famous product. A strong answer says no, and then says what can be promised. Each planned time makes one row. At any time one worker holds the loan. Only one result is accepted, because the number is checked. The work itself may happen twice, if a worker dies after the work and before the report. So the job must bear a second run, for example by using the name of the run as an idempotency key when it calls a payment service. This is honest, and the interviewer can feel that you have been called at night before.</p>
<p><b>How do you find pages that nobody links to.</b> A weak answer is to try all addresses. A strong answer names other doors: many sites publish a list of their pages, called a sitemap, and robots.txt may say where it is. Owners can report new pages through a form. And I would say plainly that a page without any link and without a sitemap has perhaps been hidden on purpose, so guessing addresses is not our business.</p>
<h3>What the levels add</h3>
<p>A beginner draws the circle of fetching and following and remembers what was seen. With experience comes the line for each site and the loan with an end. A senior engineer divides everything by site, so that no two machines must agree, finds the sleeper without help, and says which mistakes are harmless. A staff engineer looks outside: what the owners of sites will think of us, how a person can stop a crawl within a minute, what the law says about copies, and whether one scheduler for the whole company is a blessing or a single point at which everything can fail together.</p>
{ladder('The robot reads a page, writes down the links and goes to the next one. It never rings twice at the same door in a row, and it keeps a list of doors where it has already been.',
 'Keep one queue for each site and a heap of the times at which each site may be asked again. Normalise addresses before the lookup. Hand out work as a lease with a number, and accept a result only with the current number.',
 'Partition frontier, seen set and politeness state by host, so that every decision about a host is local. Throughput is the number of ready hosts divided by the pause. Separate planning, which is idempotent through a key of job and planned time, from execution, which is at least once with fencing at the sink.',
 'Freshness under a budget is an optimisation problem: with Poisson changes, visiting in proportion to the change rate is not optimal, and pages that change too quickly should be visited less. Exactly once execution of an external effect is impossible with crashes, unless the effect and its record commit together or the effect can be queried.', title='Fetching politely and once, at four depths')}
<h3>The last four minutes</h3>
<p>Say it calmly. Everything about a site lives on one machine: its line, its pause, its memory. Four hundred open requests bring a billion pages a month. An address is cleaned, looked up and only then fetched, and a page that has not changed costs a few hundred bytes. Work is lent with an end and a number, for pages, for reports and for the programs of strangers alike. The weak point is the site that invents pages, and against it I have limits and a list that a person reads. I would start with ten thousand sites and one machine, write to the owners who complain, and only then turn it up.</p>
{see('system-design', 'sd-sketches', 'Counting and checking at scale', 'How the Bloom filter works, and how its size follows from the error.')}
''', kw=['failure modes', 'DNS', 'missed runs', 'monitoring', 'interview questions', 'exactly once', 'sitemap', 'trap'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The other side</b>: a crawler is a guest. One request at a time for each site, a pause of about ten times the last fetch, and the rules of robots.txt.',
    '<b>Two floors</b>: queues by importance above, queues by site below, and a heap that knows which site may be asked first.',
    '<b>Three nets</b>: clean the address, ask the filter, compare the content. Against sites that invent pages only limits help.',
    '<b>Divide by site</b>: line, pause and memory of a site live on one machine, so nobody has to agree with anybody.',
    '<b>Lent, not given</b>: a run has an end and a number. The end frees the work of the dead, the number refuses the late.',
    '<b>Strangers</b>: a judge needs limits for two clocks, memory and output, and a wall whose thickness follows from the trust.'],
    'Next: Ad clicks, top lists, metrics and leaderboards, where counting itself is the product.')}
{files('Two tasks: plan the visits of a polite fetcher, and decide which result of which worker counts.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why does a crawler keep one queue for each site?', ['So that pages are sorted by name', 'So that it can fetch from other sites while one site rests', 'Because one queue would be too small', 'Because each site has another language'], 1, 'The doctor and the old gentleman.', 'With one line for all, the page at the front blocks everybody when its site needs a pause. The size of the queue is not the problem, and neither the name nor the language of a site plays a role for the order.')
K.quiz('e', 'The server of a site answers the request for robots.txt with 503. What does a crawler that follows RFC 9309 do?', ['It reads everything, because there are no rules', 'It treats everything on this site as forbidden for now', 'It guesses the rules', 'It fetches the page ten times faster'], 1, 'A broken sign is not a missing sign.', 'An error of the server means that rules may exist and cannot be read. If the file did not exist at all, with 404, the crawler could read everything. That is the tempting mix up.')
K.quiz('e', 'What is a lease on a job?', ['A lock without an end', 'A loan that ends by itself if the worker does not renew it', 'A copy of the job', 'The price for running it'], 1, 'The book on the door of the washing room.', 'The end is what helps when a worker dies. A lock without an end would block the job until a person comes. A copy of the job would be done twice.')
K.quiz('m', 'A site has 50,000 pages and may be asked once every 2 seconds. You double the number of fetchers. How much earlier is this site finished?', ['Twice as early', 'Not earlier at all', 'Four times as early', 'It becomes slower'], 1, 'Who sets the speed here.', 'The site needs 50,000 × 2 seconds, whoever asks. More fetchers help only if other sites are ready. Twice as early would mean one request each second, which is exactly what politeness forbids.')
K.quiz('m', 'A Bloom filter with one percent of error stands before the frontier without an exact list behind it. What is the effect?', ['One percent of the pages is fetched twice', 'About one percent of the new pages is never fetched', 'The filter forgets old pages', 'Nothing, as errors cancel out'], 1, 'It never says no to something seen, but sometimes yes to something new.', 'A new address that is taken for a known one is dropped silently. Fetching twice would need the opposite error, and a Bloom filter does not make it. It does not forget either.')
K.quiz('m', 'Two schedulers both notice that the report of midnight is due. How is a double run avoided?', ['Only one scheduler may exist', 'Both write a row with the key job and planned time, and the second one is refused', 'They compare their clocks', 'The second one waits a minute'], 1, 'Ten may notice, one row comes out.', 'With the planned time in the key, it does not matter who looks when. A single scheduler would be a single point of failure. Comparing clocks does not help, since both are right that the report is due.')
K.quiz('m', 'Worker A froze, its loan ended, and B took the job with number 2. A wakes up and wants to write its result with number 1. What stops it?', ['The loan', 'The check of the number at the place where the result is written', 'The clock of A', 'Nothing can'], 1, 'The loan is over, but A does not know it.', 'A believes that no time has passed, so neither its clock nor its loan holds it back. Only the row, which carries number 2, can refuse. What A did outside, such as a mail, is not stopped by it.')
K.quiz('m', 'Why does a judge need two clocks?', ['To be more exact', 'The processor time is fair to the program, and the clock on the wall stops programs that sleep', 'One for each test', 'Because computers have two processors'], 1, 'A sleeper uses no processor.', 'If only the wall counted, a busy machine would punish good programs. If only the processor counted, a sleeping program would keep its place for ever. The number of tests or processors has nothing to do with it.')
K.quiz('h', 'A shop makes endless addresses, and each page has slightly different text. Which protection works?', ['The seen filter', 'The check number of the content', 'A limit of pages for each site and an alarm on few different texts', 'A longer pause'], 2, 'A spiral is not a circle.', 'Every address is new, so the filter lets it through. Every text differs a little, so the exact check number does too. A longer pause slows the waste down and does not end it.')
K.quiz('h', '40,000 jobs of 60 seconds are planned for 2 o&rsquo;clock. Nobody needs them before 6. What is the cheapest change?', ['Rent 40,000 places for a minute', 'Let the system spread the starts by a hash of the name over the hours from 2 to 5', 'Use a faster queue', 'Run all of them on one machine'], 1, 'Places = starts per second × seconds.', 'Over three hours that is 40,000 ÷ 10,800 = 3.7 starts per second and about 222 places. 40,000 places would stand empty for the rest of the day. A faster queue only hands out the waiting earlier.')
K.quiz('h', 'A nightly payment run dies after the bank was called and before the row says done. What makes the second try safe?', ['A longer loan', 'The same idempotency key for the bank, made from job and planned time', 'SKIP LOCKED', 'A second scheduler'], 1, 'The effect is outside of our database.', 'The bank recognises the key and gives the first answer again. A longer loan makes the moment rarer and does not close it. SKIP LOCKED only helps workers not to wait for each other.')
K.quiz('x', 'Why does dividing the frontier by site make the system simpler than dividing it by address?', ['Because there are fewer sites than machines', 'Because all decisions about one site, its pause, its line and its memory, are made on one machine without asking others', 'Because sites are equally large', 'Because hashes of addresses are slow'], 1, 'Which machines would have to agree.', 'With addresses spread over all machines, the pause of one site would have to be shared by everybody for each request. Sites are far from equally large, which is the price of this division, and very large ones may need care of their own.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A crawl shall fetch 520 million pages in 30 days. A month of 30 days has 2.6 million seconds, rounded. How many pages per second is that?', '200', 'Divide pages by seconds.', ['520 million pages in 2.6 million seconds.', '520 ÷ 2.6.', eq('200 pages per second')], check=200)
K.calc('e', 'A site answered after 250 ms. The rule says to wait ten times as long. How many seconds is the pause?', '2.5', 'Ten times the last fetch.', ['The fetch took 0.25 seconds.', '0.25 × 10.', eq('2.5 seconds')], check=2.5)
K.calc('m', 'A crawl makes 600 fetches per second, and each takes 1.5 seconds. How many requests are open on average?', '900', 'Little&rsquo;s law.', ['Inside = arrivals per second × time inside.', '600 × 1.5.', eq('900 open requests')], check=900)
K.calc('m', 'Each site may be asked every 4 seconds. How many different sites must be ready, so that 500 pages per second are possible?', '2000', 'One site gives a quarter of a page per second.', ['One site gives 1 ÷ 4 = 0.25 pages per second.', '500 ÷ 0.25.', eq('2,000 sites')], check=2000)
K.calc('m', 'A Bloom filter uses 9.6 bits for each address. How many gigabytes do 5 billion addresses need?', '6', 'Eight bits are a byte.', ['5 billion × 9.6 = 48 billion bits.', '48 billion ÷ 8 = 6 billion bytes.', eq('6 GB')], check=6)
K.calc('h', '72,000 jobs of 40 seconds each are spread evenly over 2 hours. How many places are needed so that nobody waits?', '400', 'First the starts per second.', ['2 hours are 7,200 seconds.', '72,000 ÷ 7,200 = 10 starts per second.', eq('10 × 40 = 400 places')], check=400)
K.calc('h', 'In a contest 9,000 programs arrive within 5 minutes. Each has 15 tests of 0.4 seconds, one core runs one program. How many cores are needed to keep up?', '180', 'Arrivals per second times seconds of work.', ['9,000 ÷ 300 = 30 programs per second.', 'One program needs 15 × 0.4 = 6 seconds.', eq('30 × 6 = 180 cores')], check=180)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('visits', 'm', 'Plan the visits',
         '<p>Write <code>visits(pages, gap)</code>. pages is a list of site names in the order in which the pages were found. One fetcher works. A fetch takes 1 second, and between the starts of two fetches of the same site at least gap seconds must pass. Always choose the site that may be asked first. If several may be asked at the same moment, take the page that was found first. Return the list of <code>(second, site)</code> in the order of the visits.</p>',
         '''
def visits(pages, gap):
    # your code here
    return []
''', [('visits(["a", "a", "b"], 5)', [(0, 'a'), (1, 'b'), (5, 'a')]), ('visits(["a", "a", "b", "b", "c"], 3)', [(0, 'a'), (1, 'b'), (2, 'c'), (3, 'a'), (4, 'b')]), ('visits(["a", "a"], 1)', [(0, 'a'), (1, 'a')]), ('visits([], 5)', [])],
         '''
def visits(pages, gap):
    left, rested, now, out = list(pages), {}, 0, []
    while left:
        i = min(range(len(left)), key=lambda j: (max(now, rested.get(left[j], 0)), j))
        site = left.pop(i)
        at = max(now, rested.get(site, 0))
        out.append((at, site))
        rested[site] = at + gap
        now = at + 1
    return out
''', 'For each waiting page calculate the second at which it could begin. The smallest wins, and among equals the older page.', '<p>The small trick is max(now, rested). A site whose rest ended long ago is not better than one whose rest ends just now, since both can begin now. Without the max, the program prefers sites that have waited longest, and the order of the pages is lost. The search through all pages is slow for long lists. The heap of the lesson does the same with one look.</p>')
K.assign('ledger', 'm', 'Which result counts',
         '<p>Write <code>ledger(events, lease)</code> for one job. events is a list in the order of time. <code>(second, "take", worker)</code> means that a worker asks for the job. It gets it if the job is not done and nobody holds a valid loan. A loan taken at second s is valid until second s + lease, and at that second it has ended. <code>(second, "finish", worker)</code> means that a worker reports its result. It counts only if this worker was the last one who got the job and the job is not done. Return the pair <code>(who finished, number of loans)</code>, with None if nobody finished.</p>',
         '''
def ledger(events, lease):
    # your code here
    return (None, 0)
''', [('ledger([(0, "take", "A"), (70, "take", "B"), (90, "finish", "B"), (95, "finish", "A")], 60)', ('B', 2)), ('ledger([(0, "take", "A"), (30, "take", "B"), (50, "finish", "A")], 60)', ('A', 1)), ('ledger([(0, "take", "A"), (60, "take", "B"), (61, "finish", "A")], 60)', (None, 2)), ('ledger([(0, "take", "A"), (80, "finish", "A")], 60)', ('A', 1))],
         '''
def ledger(events, lease):
    holder, until, number, done = None, 0, 0, None
    for second, what, who in events:
        if what == "take" and done is None and (holder is None or second >= until):
            holder, until, number = who, second + lease, number + 1
        elif what == "finish" and done is None and who == holder:
            done = who
    return (done, number)
''', 'A finish does not look at the clock. It asks only who got the job last.', '<p>The last test is worth a thought. A comes back 20 seconds after its loan has ended, and nobody else has taken the job. Its result is good, and refusing it would only cause the work to be done again. So the end of the loan decides who may take the job, and the number decides whose result counts. In the third test B has already got number 2, so A is too late.</p>')

K.must('Politeness', 'One open request for each site, and a pause of about ten times the last fetch. The largest site sets its own end.')
K.must('robots.txt', '404 means everything is allowed, 5xx means everything is forbidden for now. Keep the copy for at most 24 hours.')
K.must('Seen', 'Clean the address, ask the filter, compare the content. Limits for sites that invent pages.')
K.must('Run key', 'Job and planned time are unique. Ten schedulers may notice, one row comes out.')
K.must('Loan and number', 'The end lets others take over. The number, checked where the result is written, refuses the sleeper.')
K.must('Places', 'Places needed = starts per second × seconds for each job. Spread midnight by a hash of the name.')

T = K.topic(
    slug='sd-case-crawler-scheduler', topic='sd-case-crawler-scheduler', step=(2, 'Case studies: systems behind the products', 'sd-i2', 'Four systems that other systems stand on.', 'Advanced to staff'),
    title='Design a web crawler and a job scheduler', short='Crawler and scheduler', badge='8.9', minutes=150,
    lead='A crawler is a guest on other people&rsquo;s servers. You build one that visits a small real web, keeps its pauses and obeys the house rules, and the web server confirms it from its own diary. Then the same idea, work that is lent and not given, becomes an alarm clock for a thousand machines on a real Postgres and a judge that runs the programs of strangers.',
    desc='design a web crawler, URL frontier, politeness, robots.txt, RFC 9309, Bloom filter, URL normalization, duplicate detection, distributed cron, job scheduler design, lease, fencing token, SKIP LOCKED, thundering herd, design LeetCode, online judge, sandbox, rlimit, cgroups',
    summary='Web crawler and job scheduler: a line for each site, three nets against reading twice, runs that are lent with an end and a number, and a judge for foreign programs.',
    keywords=['web crawler', 'URL frontier', 'robots.txt', 'job scheduler', 'distributed cron', 'lease', 'online judge', 'sandbox'],
    recap='<p>Wait for a site, never behind a site. Lend the work with an end and a number, and never trust the job itself.</p>',
    added='2026-12-25')
