# Interviews 8.1: URL shortener and pastebin. Checked against "Google URL Shortener links will no longer be available" (Google
# for Developers blog, 18 July 2024, updated 1 August 2025) and "An update on goo.gl links" (blog.google, 1 August 2025: only links
# without activity in late 2024 were switched off), Georgiev and Shmatikov, "Gone in Six Characters: Short URLs Considered
# Harmful for Cloud Services" (arXiv 1604.02734, April 2016: 100 million random six character bit.ly tokens gave 42,229,055
# addresses, five character Google Maps tokens, 11 or 12 characters since 21 September 2015, about 7 percent of the found OneDrive
# accounts had folders that anybody could write to), MDN on 301, 302, 307 and 308 and on cacheable status codes (301 is in the
# list, 302 is not), and the Safe Browsing v5 reference (prefixes of 4 bytes of a SHA256 hash, non commercial use only, Web Risk for
# companies). The load numbers are assumptions of our design. The programs ran on Postgres 16 and Redis 7. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-case-shortener')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


def answer(q, weak, good, why):
    return (f'<h4>{q}</h4><p><b>A weak answer.</b> &ldquo;{weak}&rdquo;</p><p><b>A good answer.</b> &ldquo;{good}&rdquo;</p><p>{why}</p>')


K.code('estimate', r'''
# The shortener in numbers. Everything in the first block is an assumption that you should say aloud.
new_links_a_month = 100_000_000
clicks_per_link = 100
bytes_per_link = 500
years = 5

DAY = 86_400
writes = new_links_a_month / (30 * DAY)
reads = writes * clicks_per_link
links = new_links_a_month * 12 * years
print(f"new links   {writes:8,.0f} per second")
print(f"clicks      {reads:8,.0f} per second, {reads * 5:,.0f} in the busy hour")
print(f"links kept  {links / 1e9:8,.0f} billion after {years} years, {links * bytes_per_link / 1e12:.0f} TB")
print()
print("length   possible codes   used after five years   one guess in ... is right")
for length in (5, 6, 7, 8, 11):
    codes = 62 ** length
    used = links / codes
    print(f"{length:6d}   {codes:14.2e}   {min(used, 1):21.4%}   {'every one' if used >= 1 else format(1 / used, ',.0f')}")
''')

K.code('names', r'''
# From a counter to codes that show no order: write the number in base 62, after shuffling it with a secret.
import hashlib

LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
SPACE = 62 ** 7                                   # all codes with seven characters


def base62(number, length=7):
    out = ""
    for _ in range(length):
        number, rest = divmod(number, 62)
        out = LETTERS[rest] + out
    return out


def mix(step, half, secret):
    text = f"{secret}/{step}/{half}".encode()
    return int.from_bytes(hashlib.sha256(text).digest()[:4], "big") % 2 ** 21


def shuffle(number, secret, rounds=(0, 1, 2, 3)):
    """A Feistel network: every number below 2**42 gets a different number below 2**42."""
    left, right = divmod(number, 2 ** 21)
    for step in rounds:
        left, right = right, left ^ mix(step, right, secret)
    return right * 2 ** 21 + left                 # the halves change places once more


def code(number, secret="keep me in the vault"):
    number = shuffle(number, secret)
    while number >= SPACE:                        # 2**42 is a little larger than 62**7
        number = shuffle(number, secret)
    return number


print("125 in base 62:", base62(125, 2), "because 125 = 2 x 62 + 1")
print("number        plain     shuffled")
for n in (1_000_001, 1_000_002, 1_000_003):
    print(f"{n:9d}   {base62(n)}      {base62(code(n))}")
back = shuffle(code(1_000_003), "keep me in the vault", (3, 2, 1, 0))      # the rounds in the other order
while back >= SPACE:
    back = shuffle(back, "keep me in the vault", (3, 2, 1, 0))
print("with the secret we get back:", back)
''')

K.code('paste', r'''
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
''')

RACE = r'''
# Two servers throw the same code at the same moment. First without a rule in the database, then with one.
import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres")
one, two = (psycopg.connect(DSN, autocommit=True) for _ in range(2))


def is_free(db, code):
    return db.execute("SELECT count(*) FROM link WHERE code = %s", (code,)).fetchone()[0] == 0


one.execute("CREATE TABLE link (code text NOT NULL, target text NOT NULL, owner text NOT NULL)")
print("look first, then write")
free_one, free_two = is_free(one, "aZ3kQ7x"), is_free(two, "aZ3kQ7x")
print("  server 1 sees it free:", free_one, "  server 2 sees it free:", free_two)
one.execute("INSERT INTO link VALUES ('aZ3kQ7x', 'https://cats.example', 'asha')")
two.execute("INSERT INTO link VALUES ('aZ3kQ7x', 'https://dogs.example', 'ben')")
print("  rows with this code:", one.execute("SELECT count(*) FROM link").fetchone()[0])

one.execute("TRUNCATE link")
one.execute("ALTER TABLE link ADD PRIMARY KEY (code)")
CLAIM = "INSERT INTO link VALUES (%s, %s, %s) ON CONFLICT (code) DO NOTHING RETURNING code"


def shorten(db, codes, target, owner):
    for tries, code in enumerate(codes, 1):
        if db.execute(CLAIM, (code, target, owner)).fetchone():
            return code, tries


print("write, and let the key decide")
print("  asha gets", *shorten(one, ["aZ3kQ7x"], "https://cats.example", "asha"), "try")
print("  ben gets ", *shorten(two, ["aZ3kQ7x", "m08TfWc"], "https://dogs.example", "ben"), "tries")
for row in one.execute("SELECT code, target, owner FROM link ORDER BY owner"):
    print("  row:", *row)
'''

REDIR = r'''
# A real little server that answers with 301 or 302, and a browser that remembers what it is allowed to remember.
import http.client
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
target, seen = {"now": "/old"}, []
ANSWERS = {"/a": (301, None), "/b": (302, None), "/c": (302, "private, max-age=90")}


class Shortener(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):
        status, cache = ANSWERS[self.path]
        seen.append(self.path)
        self.send_response(status)
        self.send_header("Location", target["now"])
        if cache:
            self.send_header("Cache-Control", cache)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


class Browser:
    def __init__(self):
        self.memory = {}

    def click(self, path, second):
        if path in self.memory and second < self.memory[path][1]:
            return self.memory[path][0], "from memory"
        line = http.client.HTTPConnection("127.0.0.1", PORT)
        line.request("GET", path)
        answer = line.getresponse()
        place, cache = answer.getheader("Location"), answer.getheader("Cache-Control") or ""
        line.close()
        if "max-age=" in cache:
            self.memory[path] = place, second + int(cache.split("max-age=")[1])
        elif answer.status == 301:                 # 301 may be kept without being asked to, 302 may not
            self.memory[path] = place, float("inf")
        return place, f"asked, {answer.status}"


server = ThreadingHTTPServer(("127.0.0.1", PORT), Shortener)
threading.Thread(target=server.serve_forever, daemon=True).start()
for path in ANSWERS:
    browser, target["now"], wrong = Browser(), "/old", 0
    seen.clear()
    print(path, ANSWERS[path])
    for n in range(6):                             # one click each minute, the link is changed after the third
        if n == 3:
            target["now"] = "/new"
        place, how = browser.click(path, n * 60)
        bad = place != target["now"]
        wrong += bad
        print(f"   {n * 60:3d} s  {how:12s} goes to {place}{'   WRONG PAGE' if bad else ''}")
    print(f"   the server counted {len(seen)} of 6 clicks, {wrong} went to the wrong page")
server.shutdown()
'''

PATH = r'''
# The read path on a real Postgres and a real Redis: how many questions reach the database?
import hashlib
import os
import random

import psycopg
import redis

db = psycopg.connect(os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres"), autocommit=True)
cache = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
random.seed(4)
LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
codes = list({"".join(random.choices(LETTERS, k=7)) for _ in range(5000)})
codes.sort()
db.execute("CREATE TABLE link (code text PRIMARY KEY, target text NOT NULL)")
with db.cursor() as cur, cur.copy("COPY link FROM STDIN") as copy:
    for code in codes:
        copy.write_row((code, f"https://example.com/{code}"))

BITS = 10 * len(codes)                             # a Bloom filter: ten bits for each link, seven marks
bloom = bytearray(BITS // 8 + 1)


def places(code):
    h = hashlib.sha256(code.encode()).digest()
    return [int.from_bytes(h[i * 4:i * 4 + 4], "big") % BITS for i in range(7)]


for code in codes:
    for p in places(code):
        bloom[p // 8] |= 1 << p % 8

asked = 0


def find(code):
    global asked
    asked += 1
    row = db.execute("SELECT target FROM link WHERE code = %s", (code,)).fetchone()
    return row[0] if row else None


def resolve(code, use_bloom):
    if use_bloom and not all(bloom[p // 8] >> p % 8 & 1 for p in places(code)):
        return None                                # surely never given out
    known = cache.get("l:" + code)
    if known is not None:
        return known or None                       # an empty text means: we know that it does not exist
    target = find(code)
    cache.set("l:" + code, target or "", ex=3600 if target else 30)
    return target


def play(name, clicks, use_bloom=False):
    global asked
    asked = 0
    for code in clicks:
        resolve(code, use_bloom)
    print(f"{name:44s} {len(clicks):6,} clicks, {asked:5,} questions to Postgres")


people = random.choices(codes, weights=[1 / rank for rank in range(1, len(codes) + 1)], k=30000)
top = set(codes[:50])
print(f"the 50 most popular of 5,000 links get {sum(c in top for c in people) / len(people):.0%} of the clicks")
play("people, cache empty at the start", people)
play("the same people again, cache warm", people)
same = ["AAAAAAA"] * 3000
play("a robot repeats one code that does not exist", same)
robot = ["".join(random.choices(LETTERS, k=7)) for _ in range(3000)]
play("a robot tries 3,000 different codes", robot)
cache.flushdb()
play("the same robot, with a Bloom filter in front", robot, use_bloom=True)
'''

K.lesson('feel', 'A short name for a long address', f'''
<h3>The cloakroom of a theatre</h3>
<p>You arrive at a theatre in winter with a heavy coat, an umbrella and a bag. The woman at the cloakroom takes all of it and gives you a small token with the number 217. The token fits into any pocket. After the play you hand it over, she walks to hook 217 and comes back with exactly your things. Nobody ever carries the coat through the foyer, and the token says nothing about what hangs behind it.</p>
<p>A URL shortener is this cloakroom. The coat is a long web address, perhaps 180 characters with many strange signs. The token is a short address such as <code>sho.rt/aZ3kQ7x</code>. Handing in the coat is one kind of request, and we call it shortening. Showing the token is the other kind, and it is called redirecting, because our server answers with the long address and the browser goes there. The comparison ends in two places. You show your token once, while a short link may be opened by a million people at the same time. And a token goes back on its hook after the evening, while a short link printed on a poster is expected to work for years.</p>
<h3>What the user feels</h3>
<p>Asha runs a small bakery. She wants her order form on a paper flyer, and the address of the form is far too long to type. She pastes it into our page, gets a short link and prints 5,000 flyers. A customer types seven characters and sees the form. He does not notice us at all. If we are slow, the bakery feels slow. If we are down, 5,000 flyers are waste paper. And if we give the same seven characters to somebody else, her customers land on a stranger&rsquo;s page. So we have three promises to keep: it is quick, it is always there, and a link never changes its meaning by accident.</p>
<h3>Why one server and one table is a good start, and why it ends</h3>
<p>The simplest version is one program and one table with two columns, the code and the long address. You could write it in an evening, and for the bakery and its street it would be perfect. A database finds a row by its key in about a millisecond or less, as we measured in the chapter on numbers. So let us be honest before we draw anything bigger, and ask when this simple version stops working.</p>
<p>It stops in three ways. The first is a plain accident. If the one machine dies on a Saturday, every flyer in town is dead until somebody repairs it. The second is load. A link that a television show puts on the screen can bring 50,000 people within ten seconds, which is 5,000 requests per second on top of everything else, and we work in this course with 3,000 per second for one app server. The third is slow and easy to overlook. Every link must be kept, so the table only ever grows. With 100 million new links per month it has 6 billion rows after five years.</p>
<h3>Five minutes of questions</h3>
<p>In the chapter on the interview method we learned to ask before we draw, and to offer an answer with each question. Here is how it might go for this system. You ask how many links are made, and propose 100 million per month. The interviewer agrees. You ask how often a link is opened, and propose 100 times in its life. You ask whether a link may be changed after it was made. Yes, the owner may point it to a new page. That small yes will decide a whole lesson. You ask whether owners want to see how often their link was clicked. They do, and a number that is a minute old is good enough.</p>
<p>Then you draw the border. We leave out the web page of the shortener, the accounts and the payments. We include texts as well as links, because a pastebin, where people share a piece of text under a short address, is the same machine with a larger coat. And you say what must never happen: two owners must never share a code, and a link that works today must not lead elsewhere tomorrow unless its owner wants it.</p>
{cfg('what we agreed on', """Functions      shorten an address     open a short link     change the target     count clicks
Not now        accounts, payment, the web page around it
Load (a)       100 million new links a month, each opened 100 times
Speed          opening a link: 95 of 100 within 50 ms of work on our side
Availability   opening must nearly always work, shortening may pause for some minutes
Never          two owners with one code, a link that changes without its owner""", None, 'text')}
<p>Look at the line about availability, because it is the most useful one. We were allowed to treat the two actions differently. If shortening is down for five minutes, Asha tries again after her coffee. If opening is down, all flyers in all towns are dead at once. So we will spend our effort on the path of the click, and we will take care that this path does not need the machines that make new links.</p>
<p>It is worth saying the reason aloud when you propose this difference. An interviewer hears many candidates promise that everything is always available. That costs a great deal and nobody has asked for it. A sentence such as &ldquo;opening is worth more to our users than shortening, so I would rather lose the second one for a few minutes&rdquo; shows that you have thought about people and not only about machines. It also gives you a rule for every later decision: whatever we add must not stand in the way of a click.</p>
<h3>The belief that this one is easy</h3>
<p>People like to say that a shortener is a toy, a dictionary with a web page. The dictionary is indeed easy. What makes the task worth an hour is what surrounds it: how a thousand servers give out names without talking to each other, what the word permanent does to a link that may change, and what strangers do with a service that hides where a link goes. We take these one after the other, and we begin with the numbers.</p>
{see('system-design', 'sd-interview-method', 'The design interview method', 'The seven steps that all twelve case chapters follow, shown slowly on a parcel service.')}
''', kw=['URL shortener', 'pastebin', 'redirect', 'requirements', 'case study', 'tinyurl'])

K.lesson('numbers', 'The numbers, the calls and the row', f'''
<h3>How long must the token be</h3>
<p>A cloakroom with 300 hooks needs numbers with three digits. If the theatre grows to 2,000 seats, somebody has to order new tokens. The owner would like to order them once, so before he does it he estimates how many coats there will ever be. Our token is the code, our hooks are all the codes that can exist, and ordering new tokens is much more annoying for us, because the old ones are printed on flyers all over the world.</p>
<h3>By hand</h3>
<p>We need the writes, the reads and the size. 100 million new links per month are about 3.3 million per day. A day has 86,400 seconds, so that is about 39 new links per second. This is almost nothing. One database does a hundred times as much without effort.</p>
<p>Each link is opened 100 times in its life, so on average there are 100 times as many clicks as new links, about 3,900 per second. The busy hour is higher. We take five times the average, as in the earlier chapters, and get about 19,300 per second. This is a number to stop at. In this course we count with 20,000 simple reads per second for one database, so at the busiest time one machine would be at its limit. We write down: reads are the problem, writes are not.</p>
<p>Now the size. A row holds the code, the long address, the owner and some times, together perhaps 500 bytes. Five years with 100 million links per month make 6 billion links, and 6 billion × 500 bytes are 3 terabytes. That is large, but it fits on the disks of one strong machine. So we will not split the data because of its size. If somebody splits it, there must be another reason.</p>
<p>At last the length of the code. We may use the digits, the small letters and the capital letters, 10 + 26 + 26 = 62 signs. With one sign there are 62 codes, with two there are 62 × 62 = 3,844, and with seven there are 62<sup>7</sup>, about 3.5 million million. The program compares some lengths with our 6 billion links.</p>
{run('estimate')}
<p>Read the table from the last column. With five characters there are only 916 million codes, fewer than our links, so five is impossible. Six would be enough to give every link a name, because 6 billion of 56.8 billion codes are about 10.6 percent. But then every ninth or tenth random guess of a stranger opens a link that belongs to somebody. With seven it is one guess in 587, and with eleven one in 8.7 billion. So the length is not only a question of room. It also decides how hard it is to find the links of other people, and we come back to this in the last lesson. We take seven characters for ordinary links. If you set clicks_per_link to 1,000, the clicks in the busy hour grow to about 193,000 per second, and the storage does not change at all.</p>
<h3>Two calls</h3>
<p>From the functions we get the calls. Only two of them matter for the design.</p>
{cfg('the calls of the shortener', """POST /v1/links
Idempotency-Key: 5f0c...
{"target": "https://forms.example.com/bakery/orders?id=8841&lang=en", "alias": null, "days": null}
201 Created
{"code": "aZ3kQ7x", "url": "https://sho.rt/aZ3kQ7x"}

GET /aZ3kQ7x
302 Found
Location: https://forms.example.com/bakery/orders?id=8841&lang=en

GET /nothere
404 Not Found""", None, 'text')}
<p>The first call makes a link. The alias is a name that the owner wishes for, such as <code>bakery</code>. The idempotency key is a number that the app makes up for each wish. If the answer gets lost and the app sends the same wish again, we recognise the key and return the code from the first time, so Asha does not end up with two links and flyers for only one of them. The chapter on delivery guarantees showed how to store such keys.</p>
<p>The second call is the click. It has no <code>/v1/</code> in it and no other word, because every character in this address is printed on paper. It has no login either. Whoever holds the token gets the coat. And it does not answer with a page but with a status and the header <code>Location</code>, which tells the browser where to go next. Why the status is 302 and not 301 is worth a lesson of its own.</p>
<h3>One row and one question</h3>
<p>Which questions will be asked of the data? One of them comes 19,300 times per second: which address belongs to this code. The other is rare: which links belong to Asha. As always, the key follows the question. So the code itself is the primary key, and the database finds a row through one walk down its index. For the rare question we add an index on the owner.</p>
{table(['Column', 'Example', 'Why it is there'], [
    ['code, the primary key', 'aZ3kQ7x', 'The question of every click, and the guard against giving a code away twice'],
    ['target', 'https://forms.example.com/...', 'Where the browser is sent'],
    ['owner', '4711', 'Who may change the link, and the list of my links'],
    ['created_at, expires_at', '2026-12-01, none', 'Cleaning up, and links for a limited time'],
    ['state', 'active, blocked', 'A harmful link is switched off without deleting the proof']])}
<p>There is no transaction over several rows here and no join, and each click needs one row by its key. So nearly every kind of database could do it. A key value store such as DynamoDB fits well, and so does Postgres. We begin with Postgres, because 39 writes per second and 3 terabytes give us no reason to leave it, and we name the point at which we would think again: when the owner of the service wants to write in several parts of the world at the same time.</p>
<p>What we do not put into this row is the number of clicks. That looks harmless and is a trap. Each click would then turn a read into a write, and a famous link would become a single row that thousands of people want to change in the same second. The clicks go another way, and we will see it soon.</p>
<h3>The wrong idea about size</h3>
<p>Six billion rows sound like something that needs a hundred machines, and many people reach for sharding at this point. Compare it with the two real limits, the disk and the reads. The disk holds 3 terabytes, and the reads are the kind of load that copies and caches take away. So the honest sentence is that the data is large and the design can stay small. In the next lesson we look at the one thing that is truly difficult about 6 billion rows, which is to find a different name for each.</p>
''', kw=['estimate', 'base62', 'code length', 'API', 'primary key', 'data model', 'read heavy'])

K.lesson('code', 'Six billion names without a queue', f'''
<h3>Names for the boats</h3>
<p>In a harbour every boat needs a name that no other boat has. There are three ways to do it. The harbour master keeps a list and gives numbers in order, 1, 2, 3. Nobody can get the same number, but everybody has to visit him, and whoever sees boat 212 knows that there are at least 212 boats. Or each captain throws dice and calls the boat whatever comes out. Nobody has to visit anybody, but sometimes two captains arrive with the same name, and one has to throw again. Or the name is made from the boat itself, for example from its length, its colour and its year. The same boat always gets the same name, and once in a while two different boats do too.</p>
<p>These are the three families of short codes: a counter, a random number and a hash. A hash is a calculation that turns a text of any length into a number that looks random and is always the same for the same text. The harbour is our database, and the captains are our app servers. What the harbour does not show is how full it gets. With dice, the danger of a double name grows with every boat that is already there.</p>
<h3>Try the four ways</h3>
<p>In the animation the codes are made of digits only, so that you can check every step in your head. Begin with dice and one digit. There are ten possible codes and six addresses. Watch the fifth step, where the dice show a code that is already taken, and what would happen to the first owner if we did not look. Then try the hash, the mixed counter and the plain counter.</p>
{viz('sdianame')}
<p>With the dice, two of the eight looks were in vain, although only half of the codes were in use. This is the general rule: if a share of the codes is taken, a new throw collides with exactly this chance. With the hash, the word cats came twice and got the same code both times, which saves a row. It also means that two strangers share one link, so neither of them may change it, and the click counts of both are mixed. That does not suit us, because our owners may change the target. The counter never collided. Its weakness shows in the last step, since anybody who sees 06 can try 05. The mixed counter multiplies the number by 37 and keeps the last two digits. The numbers 1 to 100 then give 100 different results, and no visitor sees an order.</p>
<h3>Dice, calculated for real</h3>
<p>For our real code with seven characters there are 3.52 million million possibilities. After five years 6 billion of them are taken, which is 0.17 percent. So in the worst year about 1 of 587 new links needs a second throw. That costs nothing worth speaking of. With six characters it would be every ninth or tenth link, still bearable. So dice are a good answer for this system, on one condition: somebody has to notice the collision.</p>
<h3>Looking first is not enough</h3>
<p>The obvious program looks whether the code is free and then saves it. Between the looking and the saving there is a gap, and with many servers somebody else will sooner or later step into it. We play this accident on a real Postgres, with two connections that stand for two app servers. First the table has no rule. Then the code is the primary key, and we let the database decide.</p>
{real('race', RACE, at(RACE, ('def is_free', 'The look that seems so careful.'), ('free_one, free_two', 'Both servers look before either of them writes.'), ('ADD PRIMARY KEY', 'From now on the table itself refuses a second row with the same code.'), ('ON CONFLICT', 'If the code is taken, do nothing. RETURNING gives a row only to the winner.'), ('for tries, code', 'Whoever got no row takes the next code and tries again.')),
       needs=('pg',), why='It plays the accident of two servers with one code, step by step, on two real connections.')}
<p>In the first part both servers saw that the code was free, and both were right at that moment. The table then held two rows with one code, and which of the two pages a visitor sees would depend on chance. In the second part there is no looking. Both servers simply write, and the primary key lets one of them in. Asha got the code with her first try. For Ben the statement returned no row, so he took the next code and had it with his second try. The lesson is larger than this case. A check in the program is a hope, and a rule in the database is a promise, because there all writers meet at one place.</p>
<h3>The counter, made fit for many servers</h3>
<p>The counter has a charm that dice do not have. It never collides, so it needs no second try, however full the table is. Its two weaknesses can be repaired. The first is the visit to the harbour master for each boat. A server can fetch a whole block of numbers instead, say 1,000 at once, and give them out from its own memory. If the server dies, up to 1,000 numbers are lost. That does not matter, since we have three million million of them. With 39 new links per second the counter is then asked about once in 26 seconds.</p>
<p>The second weakness is the visible order. We need a way to mix the numbers so that no two become equal and nobody can undo it without a secret. The multiplication by 37 does the first and not the second, because a patient person with a few codes finds out the 37. The proper tool is a <b>Feistel network</b>. It cuts the number into two halves. Then it calculates something from the right half and a secret, and mixes the result into the left half. Then the halves change places, and the same happens again, four times. Each round can be undone by somebody who knows the secret, and because it can be undone, two different numbers can never end at the same place.</p>
{run('names')}
<p>The first line shows how writing in base 62 works. We divide by 62 again and again and keep the rests, as we do with tens in everyday numbers. 125 is 2 × 62 + 1, so the two signs are 2 and 1. Then look at the three rows. The plain codes of three neighbours differ only in their last sign, and a stranger who has one has them all. The shuffled ones have nothing in common that you could see. The last line undoes the mixing. It takes the shuffled code of the third number, runs the four rounds in the opposite order with the same secret, and gets 1,000,003 back. Because every code leads back to one number only, no two numbers can share a code, and we need not test it for all of them. If you change the secret, all codes change, so the secret must never change while the service lives. And if it leaks, the order is visible again, but no link breaks.</p>
{versus('Three ways to get a code', ['Way', 'Collisions', 'Same address twice', 'Can a stranger guess the neighbour', 'Needs'], [
    ['Random', 'Rare, and grow with the table', 'Two codes', 'No', 'A unique key and a second try'],
    ['Hash of the address', 'As with random', 'One code', 'No, but he can test a known address', 'A rule for collisions, and owners who may not change the target'],
    ['Counter, shuffled', 'Never', 'Two codes', 'No, as long as the secret is safe', 'A counter that gives out blocks']], 'Take random codes with a unique key unless you have a reason not to. It is the least machinery, and the database checks it for you.')}
<p>To put the choice in words: random codes need only what the table has anyway, so they are the first choice for our size. The shuffled counter earns its place when codes should be as short as possible, because it can fill the space to the last code without a single collision. A hash is right when the same content should have the same name, and we will use exactly this for the texts of the pastebin.</p>
<h3>Names that people wish for</h3>
<p>Asha would like <code>sho.rt/bakery</code>. The same table and the same rule serve her. We try to insert the word, and if the row is taken, she must choose another one. Two details matter. A wish must not look like one of our own codes, or a random throw may hit it later, so we ask for wishes that do not have exactly seven characters. And some words must never be given away, such as <code>login</code>, <code>help</code> and the names of well known companies, because people would trust them.</p>
<p>A widespread belief is that a unique name needs a central place that hands it out. As you have seen, it needs a central place only for the check, and the primary key of a table is one. Let everybody propose, and let one place decide.</p>
{see('system-design', 'sd-clocks-ids', 'Time, order and unique ids', 'Counters, UUID version 7 and Snowflake numbers, for things that need a name but not a short one.')}
''', kw=['unique id', 'random code', 'collision', 'Feistel', 'base62', 'primary key', 'ON CONFLICT', 'race condition', 'custom alias'])

K.lesson('redirect', 'Permanent or temporary: one digit with large effects', f'''
<h3>The note on the old door</h3>
<p>A shop moves to another street. The owner can hang one of two notes on the old door. The first says: we have moved to 12 Mill Road for good. A regular customer reads it once, remembers it and never passes by the old door again. The second says: today you find us at 12 Mill Road. The customer cannot be sure about tomorrow, so he comes to the old door each time and reads the note again.</p>
<p>The notes are two answers of a web server. Status <b>301</b>, Moved Permanently, is the first, and status <b>302</b>, Found, is the second and means a temporary move. The customer is the browser, and its memory is the browser cache. With the first note the owner saves himself visitors at the old door. With the second he can change his mind every day, and he can count how many people come. The picture hides one thing. A person who finds an empty shop at the wrong address will use his head. A browser goes to the wrong page without a word.</p>
<h3>Why the difference exists</h3>
<p>HTTP has rules about what may be remembered. Some answers may be kept even if the server says nothing about it, and 301 belongs to these. 302 does not, so a browser asks again unless a <code>Cache-Control</code> header allows it to remember. That is all. But follow it through for our three wishes: owners may change the target, owners want to know their clicks, and opening must be quick.</p>
<p>Play the first setting. Asha, Ben and Carl click the same link, and the owner moves the page after the third click. Watch the box that lists what the browsers remember, and the number of clicks seen by our server.</p>
{viz('sdiaredir')}
<p>With 301 our server saw 3 of 7 clicks. That is wonderful for the server, and the statistics of the owner are worthless. Worse, after the change Asha twice and Ben once went to the old page, and there is nothing we can do about it, because their browsers do not talk to us any more. With 302 we saw all seven, and all four clicks after the change were right. The third setting lies between the two. The browser may remember for a short time, so a change arrives late, but it does arrive.</p>
<h3>The same with real sockets</h3>
<p>Now we do it with a real server on a real port. It has three links: <code>/a</code> answers with 301, <code>/b</code> with 302, and <code>/c</code> with 302 and the permission to remember for 90 seconds. The small browser class keeps to the rules above. It clicks once each minute, and after three clicks the target moves from the old page to the new one.</p>
{real('redirect', REDIR, at(REDIR, ('ANSWERS = ', 'Three links with three kinds of answer.'), ('send_header("Location"', 'The browser goes where this header says.'), ('elif answer.status == 301', 'No header is needed. This is the rule that surprises people.'), ('if n == 3', 'The owner changes the target in our table.')),
       needs=('http',), why='It starts a real HTTP server and clicks its links over real connections.')}
<p>Under <code>/a</code> only the click at second 0 reached the server. All others came from memory, and the last three were wrong. Under <code>/b</code> the server counted all six, and none was wrong. Under <code>/c</code> the answer from second 120 was still in memory at second 180, so this click went to the old page, and at 240 the browser asked again and got the new one. The server counted 3 of 6. If you raise max-age to 600, the first answer lasts until the end, and the link behaves like the permanent one for ten minutes.</p>
<h3>Our choice</h3>
<p>Since owners may change the target and want to see their clicks, we answer with 302 and the header <code>Cache-Control: private, no-store</code> or a very short time. The word private says that only the browser of this one person may keep it, and not a shared cache on the way. The price is that every click comes to us, 19,300 per second at the busy time. We accept this and build the read path for it, which is the subject of the next lesson. If the task had been to move an old web site for good, 301 would have been right, for exactly the reasons that make it wrong here.</p>
<p>There are two more numbers that you may hear. A browser that gets a 301 or 302 after sending a form with POST may turn the next request into a GET. 307 and 308 are the temporary and the permanent answer that forbid this change. A click on a link is always a GET, so for us it makes no difference. It is enough to know why they exist.</p>
{table(['Status', 'Meaning', 'May be remembered without a header', 'Method after a POST'], [
    ['301', 'moved for good', 'yes', 'may become GET'], ['302', 'moved for now', 'no', 'may become GET'],
    ['307', 'moved for now', 'no', 'stays POST'], ['308', 'moved for good', 'yes', 'stays POST']])}
<h3>Counting without a brake</h3>
<p>Since every click passes us, we can count it. The careful way would be to add 1 in the database before we answer. Then each click waits for a write, and a famous link has one row that everybody wants to change, one after the other. So we turn it round. The server answers at once and puts a small note into a queue: code, time, country, kind of device. A worker takes the notes in groups of thousands and adds up. The owner sees a number that is some seconds old, which we agreed on.</p>
<p>What happens if a server dies with some notes that it had not sent yet? Those clicks are missing. For a statistic this is fine, and we say so. If people were paid for clicks, it would not be fine, and we would need the methods of the chapters on delivery and on ad clicks. Here a loss of some seconds is the right price for a click that never waits.</p>
<h3>What can surprise you later</h3>
<p>The status is easy to change in the code and impossible to change in the world. If a service starts with 301 and notices after a year that owners want to change their links, the browsers of all visitors still hold the old answers. There is no way to call them back. So when you are not sure, begin with the temporary answer. You can go from 302 to 301 on any day. The way back is closed.</p>
<p>In interviews one often hears that 301 is better because it is faster. It is faster for the second visit of the same person. For the first visit, and most clicks on a flyer are first visits, both take exactly the same time. Decide by the question who should have the last word on where a link goes, and in our case that is the owner.</p>
{see('system-design', 'sd-cdn-edge', 'CDNs and the edge', 'All the words of the Cache-Control header, and what shared caches do with them.')}
''', kw=['301', '302', '307', '308', 'redirect', 'Cache-Control', 'browser cache', 'click analytics', 'Location header'])

K.lesson('grow', 'Growing the design, one pain at a time', f'''
<h3>The kiosk that became a station</h3>
<p>A man sells newspapers from a small kiosk. When the queue gets long, he does not build a railway station. He puts the ten most wanted papers on the front shelf, where he can reach them without turning round. Later he hires a second seller. Later still he opens a second kiosk across the street, so that one broken shutter does not end the business. Each step answers a pain that he really felt.</p>
<p>We build in the same way. The front shelf is a cache, the second seller is another app server, and the kiosk across the street is a copy of everything in another building. The comparison fails in one point that will matter: when the front shelf falls over, the seller is slow for a minute. When a cache falls over, the machine behind it can be crushed by the crowd.</p>
<h3>Box by box</h3>
<p>We start with one app server and one database. The first pain is the crash of the app server, so we take several and put a load balancer in front, a machine that shares the requests among them. The servers keep nothing of their own, so any of them can answer any click. At 19,300 clicks per second and 3,000 per server we need 6.4, so 7 of them, and we take 8 so that one may fail.</p>
<p>The second pain is the database. All 19,300 reads arrive there, 97 percent of the 20,000 with which we count. One sunny Saturday would be too much. Now a fact about people helps us. They do not click all links equally often. A few links are on every screen this week, and millions of others are opened once in a year. So a small memory with the links of this week can answer most clicks. This is the cache from the chapter on caching. The server first asks the cache for the code. If it finds nothing, it asks the database and leaves a copy in the cache for the next visitor. A short link is a wonderful thing to cache, because it is tiny, everybody gets the same answer, and it hardly ever changes.</p>
{cfg('the design so far', """browser --GET /aZ3kQ7x--> load balancer --> app servers (8, keep nothing)
                                              |      |      \\
                                     1. look  |      |       \\  after the answer
                                              v      |        v
                                            cache    |       queue --> workers --> click counts
                                                     | 2. only if the cache has nothing
                                                     v
                                               database replica  <--copies--  database  <-- new links""", None, 'text')}
<p>Walk along the click with your finger. The browser sends the code. The load balancer picks a server. The server looks into the cache and mostly finds the address after about a millisecond. It answers 302, and only then does it drop the note about the click into the queue. If the cache has nothing, it asks a replica, a copy of the database that is only read. The main database is not needed for a click at all. So if it is down for some minutes, no flyer notices. Only new links must wait. This is the promise from the first lesson, and now you can see it in the drawing.</p>
<h3>Now break it</h3>
<p>The next animation builds the same design with your numbers and then lets an accident happen. Look for the bar that goes above 100 percent. Begin with our estimate, in which the cache restarts empty. Then play three times the load.</p>
{viz('sdiagrow')}
<p>With 19,300 reads the cache holds back 90 percent, and only 1,930 per second reach the database. Then the cache restarts. For a while nothing is in it, all 19,300 go through, and the database stands at 97 percent. It holds, but only just. With 60,000 reads the normal day looks just as calm, 6,000 at the database. The same accident now brings 60,000 to a machine that can do 20,000, and everything stops. Remember this well. A cache does not only make things faster. It hides how much load is really there, and on the day it fails you meet all of it at once. So the database side must be able to bear a cold cache, or the cache must be spread over several machines that do not fail together, or the servers must let only a few questions through to the database until the cache is warm again.</p>
<h3>The robot and the Bloom filter</h3>
<p>The last setting is nastier. Somebody lets a robot try codes. Nearly all of them do not exist, so the cache cannot know them, and every single guess goes to the database. The first repair that people name is to store the answer &ldquo;does not exist&rdquo; as well. That is called negative caching. Whether it helps depends on something that is easy to miss, so we test it on a real Postgres and a real Redis with 5,000 links.</p>
{real('readpath', PATH, at(PATH, ('BITS = 10', 'Ten bits for each link, as in the chapter on counting and checking at scale.'), ('return known or None', 'We stored an empty text for a code that does not exist.'), ('ex=3600 if target else 30', 'Real links stay for an hour, the answer no only for 30 seconds, because the code may be given out soon.'), ('weights=[1 / rank', 'The link on place 1 is clicked twice as often as place 2 and ten times as often as place 10.')),
       needs=('pg', 'redis'), why='It counts the questions that a real Postgres gets behind a real Redis.')}
<p>First the people. 49 percent of all clicks went to 50 of the 5,000 links, which is one percent of them. On the first day 3,767 of 30,000 clicks reached Postgres, one for each link that was opened at all. On the second round it was none. Now the robot. When it repeated one wrong code 3,000 times, a single question went through, so here the stored no was perfect. When it tried 3,000 different codes, all 3,000 went through. A stored answer helps only if the same question comes again, and a guessing robot never asks twice. Then we put a Bloom filter in front. This is a small table of bits that can say with certainty that something was never added, and that is wrong now and then in the other direction. It needs 10 bits for each link. Now only 24 of the 3,000 guesses reached the database. For 6 billion links the filter would need about 7.5 gigabytes, which fits into the memory of a server.</p>
<p>And still the better answer is at the door. A normal person does not open 50 unknown links in a minute. The rate limiter from the chapter on rate limiting counts the 404 answers of each address and closes the door after 20 of them. It protects the database, and it also protects the links that a robot would find.</p>
<h3>One famous link, and two continents</h3>
<p>A link on television gets half of all clicks. For the database this is no problem, because one copy in the cache answers them all. But this copy lies on one machine of the cache. If 80,000 requests per second hit it, it gets close to its limit while the others are bored. The remedy is the one for hot keys: each app server keeps the few hottest links in its own memory for a second or two.</p>
<p>And if visitors live far away, the distance itself is the pain. From Sydney to a server in Frankfurt it is about 16,500 kilometres. Light in glass fibre covers 200 kilometres in a millisecond, so the way there and back takes at least 165 ms, before we have done any work. Then we put app servers, a cache and a replica into a second region and send each visitor to the nearest one. This is easy for clicks, since they only read. New links still go to the one main database, and they reach the far copy a moment later. If Asha makes a link and opens it at once in the other region, the copy may not have it yet. So on a miss in the replica we ask the main database once before we say 404. A small rule, and without it every new user would begin with an error.</p>
<h3>What we did not build</h3>
<p>We did not shard. 3 terabytes and 39 writes per second do not ask for it. If the data grew ten times, we would divide it by a hash of the code, and it would be one of the easiest cases there is, since every question names the code. Say this in the interview. It shows that you know the next step and also why it is not today&rsquo;s.</p>
<p>The belief that belongs to this lesson is that a large number of users asks for a large design. What you see here is a cache, some servers without memory and copies for reading, and it carries billions of clicks per week. The skill lies in finding out which box is over 100 percent, and in leaving all others alone.</p>
{see('system-design', 'sd-caching', 'Caching patterns and failures', 'Expiry, the stampede, hot keys and the day on which the cache is gone.')}
''', kw=['cache', 'read replica', 'negative caching', 'Bloom filter', 'cold cache', 'hot key', 'load balancer', 'multi region', 'capacity'])

K.lesson('paste', 'When there is a whole text behind the code', f'''
<h3>From the coat to the piano</h3>
<p>One evening a guest arrives at the cloakroom with a piano. The token would work just as well, but the piano does not fit on a hook, and while two men carry it in, the queue behind them stands still. The clever thing to do is to send the piano to a storehouse round the corner through its own gate, and to hang only a card on the hook: piano, storehouse, room 14.</p>
<p>A pastebin is a shortener for pianos. People paste a log file or a program and share the short address. The hook is the row in the database, the storehouse is an object store, and the gate is an upload that does not pass our servers. The picture is wrong in one respect, and we will use it. A storehouse needs a room for each piano, while a store for data can keep two equal texts as one.</p>
<h3>What changes in the numbers</h3>
<p>Suppose people save 1 million texts per day, and an average text has 10 kilobytes. That is 10 gigabytes per day and 18 terabytes in five years, six times as much as all our links. Now look at a single read. The row of a link was 500 bytes, and 19,300 of them per second are about 10 megabytes per second. If each answer were a text of 10 kilobytes, it would be 193 megabytes per second, and one text of 5 megabytes that becomes popular would fill the network cable of a server alone. The questions have stayed the same, and the bytes have become the problem.</p>
<p>You could put the texts into the table anyway. Postgres stores long values in pieces in a side table, and up to some kilobytes this works well. But the cache memory of the database is then filled with texts instead of rows, every backup carries them along, and each replica copies them. So the design follows the piano. The row stays small and holds the code, the owner, the end date and the name of the object. The text goes into an object store, which we met in the chapter on blob storage as a cheap and very safe place for data that is written once and then only read.</p>
<h3>The path of a paste</h3>
<p>Ben pastes a log file of 3 megabytes. His browser asks our server for a new paste. The server makes a code and a <b>signed address</b>, which is a permission to upload one file of at most 10 megabytes within 15 minutes, straight to the store. The browser uploads. Then it tells our server that it is finished. The server checks in the store that the object is really there and has the promised size, and only now it writes the row and shows the short link. If Ben closes his laptop in the middle, there is an object without a row. Nobody can see it, and a rule of the store deletes such orphans after a day. The other order would be worse. A row without an object is a link that is broken from the beginning.</p>
<p>For reading, the text can go out through a CDN, copies in many cities close to the readers. A paste does not change, so a copy may be kept for a long time. If the owner may edit, we store a new object with a new name and point the row to it. Then no old copy can ever be wrong, because the name of the text has changed with the text.</p>
<h3>A name made from the content</h3>
<p>Here the hash from the lesson about names finds its place. If the object is named by the hash of its content, the same text always lands under the same name. Ten people who paste the same error message use the space of one. This is called storing by content. The next program is a complete little pastebin with this idea and with end dates.</p>
{run('paste')}
<p>Two pastes with the same text were made, and the second time the store said that it knew the text already. So on day 0 there are two rows and one text. On day 1 the paste aB3 has expired. Look closely: the reader gets 410, which means gone, although the row is still there. The check happens while reading, and so the end is exact to the second. The cleaning comes later, when there is time. After it the row is gone and the answer has become 404. The text is still there, because kP9 needs it. If the program did not look at the end date while reading and trusted the cleaner alone, an expired paste stays visible until the cleaner comes by, perhaps for a night.</p>
<p>The cleaner contains the danger of this method. It deletes a text that no row uses. Between its look and its deleting, somebody might paste exactly this text again and get told that it is known. Then the row points to nothing. So real systems wait. They delete only objects that have been without a row for some days, and an upload renews the date of the object. It is once more the gap between looking and acting that you saw with the two servers and one code.</p>
<h3>What the comfort of sharing gives away</h3>
<p>Storing by content has another price. If our upload page said &ldquo;known already&rdquo;, a curious person could test whether a certain letter exists somewhere in our system. So we never tell the user that a text was known. And for private pastes we do not merge between owners at all. The space saved is not worth the hint.</p>
<h3>Texts that end</h3>
<p>Many pastes are needed for a day only. With an end date the total size can stop growing. If 1 million texts per day live 30 days on average, there are 30 million of them at any time, 300 gigabytes, however many years the service runs. Compare this with 18 terabytes. A sensible default for the end date is the cheapest storage optimisation there is, and it is a kindness to the users too, because a forgotten log file with a password in it disappears by itself.</p>
{field('texts behind short codes', [
    ['A paste of 200 megabytes arrives', 'The signed address carries the largest allowed size, so the store refuses it before our servers are involved'],
    ['Somebody pastes a web page with a program inside', 'Always deliver as plain text from a separate domain, so that the browser never runs it with our cookies'],
    ['Expired pastes are still readable', 'Check the end date while reading. The cleaner only gives the space back'],
    ['The bill for the storage grows although the number of rows does not', 'Look for objects without a row, and for a cleaner that has stopped']])}
<h3>One machine or two</h3>
<p>People ask whether a pastebin and a shortener should be two systems. The naming, the redirect or lookup, the cache, the limits and the abuse are the same, and only the coat differs. So build one service with a small row that says what kind of thing hangs behind it, and one store beside it for whatever is large. Keep the small and hot things in the database and the cache, send the large and quiet things to the store, and let the code connect the two.</p>
{see('system-design', 'sd-blob-storage', 'Object and blob storage', 'Signed uploads, uploads in parts, and how a store survives broken disks.')}
''', kw=['pastebin', 'object storage', 'content addressed', 'signed URL', 'expiry', 'garbage collection', 'CDN', 'deduplication'])

K.lesson('abuse', 'Strangers, dead links and the questions that follow', f'''
<h3>The locker keys that could be guessed</h3>
<p>A swimming pool has lockers, and the key to each is a code of three digits. The code is on a wristband, so it feels private. One bored afternoon a boy walks along the lockers and tries 000, 001, 002. After an hour he has found forty open doors. He has broken nothing. The lock simply had too few numbers for the number of lockers.</p>
<p>People use short links as if they were such wristbands. They put a private document behind one and send it to a friend, and think that nobody else can know it. The code is the number on the band, and the boy is a program that can try thousands of codes per second and never gets bored. That speed is the only thing the picture gets wrong, and it makes the matter much more serious.</p>
{story('Gone in six characters', 'April 2016', '<p>Martin Georgiev and Vitaly Shmatikov tried 100 million random codes with six characters at a large shortening service. 42 million of them led somewhere. Among them were thousands of links to private cloud folders, and about 7 percent of the accounts found in this way had folders in which anybody could also write. Short links of a map service at that time had only five characters. Out of about 64 million tries, almost 24 million were real, and many showed the way from a home to a hospital. After the authors reported it, the map service moved to codes with 11 or 12 characters in September 2015.</p>', 'https://arxiv.org/abs/1604.02734')}
<p>Put your own numbers next to it. In our design a guess is right once in 587 tries. A robot with 1,000 guesses per second would find about 1.7 links in every second. So we do three things. A link that its owner marks as private gets a code of 16 characters. 62<sup>16</sup> is about 4.8 × 10<sup>28</sup>, and nobody will ever find one by trying. Whoever collects many 404 answers is slowed down, as in the last lesson. And we say clearly in the product that a link is not a lock. A document that must stay private needs a login behind the link, whatever the code looks like.</p>
<h3>A friendly name for an evil place</h3>
<p>The second kind of stranger does not search for links, he makes them. A short link hides where it goes, which is just what somebody needs who wants to lead people to a false bank page. If our domain becomes known for that, mail programs will block it, and Asha&rsquo;s flyers are dead because of somebody else.</p>
<p>So a new target is checked before the link works, and again later, because an evil page often looks harmless on its first day. For the check there are lists of known harmful addresses. Google&rsquo;s Safe Browsing is one, free for uses that do not earn money, with a paid sister for companies. It is built in a thoughtful way. A client can send only the first 4 bytes of the hash of an address and gets back all full hashes that begin like this, so the service does not learn which page was meant. When a link turns out to be harmful, we set its state to blocked and show a warning page in place of the redirect. We do not delete the row, because we need it as proof, and because the code must never be given to somebody else.</p>
<h3>When the service itself ends</h3>
<p>Every short link is a promise by a company that may one day lose interest.</p>
{story('The end of goo.gl, and a change of plan', '18 July 2024, updated 1 August 2025', '<p>Google had stopped taking new addresses for its shortener goo.gl in 2018 and had kept the old links alive. In July 2024 it announced that all of them would answer with 404 after 25 August 2025, and that some would show a notice page before that. On 1 August 2025 it changed the plan. Only links that had shown no activity in late 2024 were switched off, and all others keep working.</p>', 'https://developers.googleblog.com/en/google-url-shortener-links-will-no-longer-be-available/')}
<p>Think about what such a decision touches: documents, printed books, scientific papers, machines with a link in their code. For our design it means two things. The path of the click must be so small and cheap that it can be kept alive for decades, even when nobody works on the rest any more. It needs one table and one tiny program. And owners must be able to export their list of codes and targets, because a promise that can be carried elsewhere is worth more.</p>
<h3>What fails, in one view</h3>
{table(['What fails', 'What the visitor notices', 'What we have prepared', 'The signal to watch'], [
    ['One app server', 'Nothing', 'The load balancer leaves it out', 'Servers in service'],
    ['The cache restarts empty', 'Clicks a little slower', 'Replicas that can bear it, few questions at a time', 'Hit rate, load of the replicas'],
    ['The main database', 'New links fail for some minutes, clicks work', 'Clicks read only cache and replicas', 'Error rate of shortening'],
    ['The queue of clicks', 'Statistics stand still', 'Servers drop notes after a limit instead of waiting', 'Age of the newest count'],
    ['The whole region', 'Clicks go to the next region', 'Cache and replica there', 'Errors by region']])}
<p>In words: no single failure stops the click, and that was the one thing that must nearly always work. The row that would worry a careful colleague is the second, since we know from the animation how thin the margin is. So this is what we would test on purpose, on a quiet morning, before chance does it for us.</p>
<h3>What an interviewer asks next</h3>
{answer('Why not take the first seven characters of an MD5 hash?', 'It is standard and gives unique codes.', 'Cut to seven characters it is no more unique than dice, so I need the unique key and a second try in any case. And the same address would always get the same code, so two owners would share a link that either may change. I use a random code.', 'The weak answer mixes up a full hash of 128 bits with a piece of it. The good one names the collision, and it connects the choice to a requirement that was agreed at the start, namely that owners may change the target.')}
{answer('What if one link gets 200,000 clicks per second?', 'I would add more database shards.', 'All these clicks want one row, so shards do not help, because the row lies on one of them. The cache answers it, and I let each app server keep the hottest links in memory for a second. With 70 servers the shared cache then sees at most about 70 questions per second for it.', 'The weak answer is a reflex: more load, more shards. Dividing helps against many keys and never against one. The good answer sees this and ends with a number that shows the effect.')}
{answer('Can you make the codes shorter?', 'Yes, with four characters, and we try again when there is a collision.', 'With 62 to the power of 4 there are 14.8 million codes, and we make 100 million links per month, so four is impossible. Six would be enough for five years with a shuffled counter, but then every tenth guess of a stranger is right. I would offer short names as a paid wish and keep seven for the rest.', 'The first answer has not calculated. The second one calculates, sees that the length is also a protection, and turns the wish into a product idea.')}
<h3>Closing the round</h3>
<p>In the last minutes you would say this. New links get a random code, and the primary key of one table guarantees that it is unique. Clicks are answered with a temporary redirect from a cache, behind it are replicas, and they do not need the main database. Click counts travel through a queue. The weakest moment is a cold cache under full load. We watch the hit rate, the share of clicks answered within 50 ms, and the number of 404 answers for each visitor. And we would go live with our own marketing links first, since we will notice at once if they break.</p>
<p>It is tempting to believe that the design is finished when the boxes are drawn. For this product the harder half began after that, with people who guess, people who cheat and links that must outlive their makers. When you design something small that others build upon, ask what they will do with it in ten years.</p>
{ladder(
    '<p>A short link is a token from a cloakroom. We give out a number, remember what hangs on the hook, and bring it back when somebody shows the token.</p>',
    '<p>The code is the primary key of one table. A random code with a unique key needs no central counter. 302 keeps control and statistics with us, 301 gives them to the browser. A cache answers most clicks.</p>',
    '<p>Let the database decide about uniqueness, never a look before the write. Plan for the cold cache. Negative caching stops repeated questions, a Bloom filter or a rate limit stops guessing. Large texts go to an object store under the hash of their content.</p>',
    '<p>The code space is a security parameter: the density of used codes is the success rate of a scan. A keyed permutation gives unique codes at any density. Beyond the mechanism, plan for abuse, export and the end of the service, since links outlive products.</p>')}
{grow('Build the shortener with one table and one small program, and open your first own short link.', 'Add the cache, count the questions to the database, and restart the cache while a load test is running.', 'Write the page about the end of the service: which parts must live for ten years, what they cost per month and how owners take their links with them.')}
{setup('Tools for this chapter', [
    ('Postgres and Redis', '<code>brew install postgresql@16 redis</code> on macOS, <code>sudo apt install postgresql redis-server</code> on Debian, Ubuntu and Ubuntu in WSL on Windows.'),
    ('Python packages', '<code>pip install "psycopg[binary]" redis</code> in a virtual environment.'),
    ('Look at a redirect', '<code>curl -sI https://example.com/some/short/link</code> shows only the headers. Look at the first line, at <code>Location</code> and at <code>Cache-Control</code>.')])}
{lab('Watch a browser remember', 'Download redirect.py and let the server run on its own, without the browser class. Open the link /a in your real browser twice while the network tab of the developer tools is open, and look for the note that the second answer came from the cache. Then change the target in the program, restart it and open /a and /b again. Write down which of them brings you to the new page. At last find out how to make your browser forget the answer for /a, and imagine explaining these steps to a million visitors.')}
''', kw=['enumeration', 'phishing', 'Safe Browsing', 'link rot', 'goo.gl', 'private links', 'interview questions', 'failure modes'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The task</b>: opening a link must nearly always work, making one may pause. So the path of the click gets the care.',
    '<b>The numbers</b>: about 39 new links and 19,300 clicks per second at the peak, 6 billion links and 3 terabytes in five years, seven characters.',
    '<b>The name</b>: propose a random code and let the primary key decide. A shuffled counter never collides and shows no order.',
    '<b>The redirect</b>: 302 keeps changes and counts possible. A 301 is remembered by browsers and cannot be called back.',
    '<b>The growth</b>: app servers that keep nothing, a cache, replicas, a queue for counts. The cold cache is the dangerous hour.',
    '<b>The rest</b>: large texts go to an object store. Strangers guess codes and hide bad pages, and links outlive their makers.'],
    'Next: the news feed, where one post must reach a million people and one person follows a thousand others.')}
{files('Two tasks: turn numbers into base 62 and back, and decide what a cache may remember about a redirect.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does the server of a short link answer to a click?', ['The whole target page', 'A redirect status with the long address in the Location header', 'A mail to the owner', 'The number of clicks'], 1, 'The browser does the walking.', 'The browser gets the address and goes there itself, so our answer is tiny. If we fetched the whole page and passed it on, all the bytes of the web would run through us. The click count is written down on the side and is not part of the answer.')
K.quiz('e', 'Why does the code have seven characters and not five?', ['Seven looks nicer', 'With 62 signs, five characters give fewer codes than the 6 billion links we expect', 'Browsers need seven', 'Five characters are slower to find'], 1, '62 to the power of 5.', '62<sup>5</sup> is about 916 million, and we need 6 billion. The index finds a code of five or seven characters equally fast, and no browser cares about the length.')
K.quiz('e', 'Which of the two actions must be available nearly always?', ['Making a link', 'Opening a link', 'Both exactly the same', 'Showing the statistics'], 1, 'The printed flyers.', 'A person who makes a link can try again in five minutes. Thousands of printed links cannot. Treating both the same sounds fair, and it would spend effort where nobody needs it.')
K.quiz('e', 'What does a browser do with a 301 that has no Cache-Control header?', ['It must ask again each time', 'It may remember it and skip our server from then on', 'It shows an error', 'It asks the user'], 1, 'The note that says for good.', '301 is one of the answers that may be stored without permission in a header. That is why changing the target later does not reach people who have clicked before. A 302 without such a header is asked for again.')
K.quiz('m', 'Two servers check that a code is free and then both insert it. What prevents two rows?', ['Checking twice', 'A primary key on the code', 'A faster network', 'A longer timeout'], 1, 'Where do all writers meet?', 'Only the table sees both writes, so only a rule there can refuse the second. Checking twice makes the gap smaller and does not close it. Speed only changes how often the accident happens.')
K.quiz('m', 'Owners may change the target of their link. Why is a hash of the address a poor code?', ['Hashes are slow', 'Two owners with the same address would share one code, and a change by one would change the link of the other', 'Hashes have no letters', 'It would be too long'], 1, 'The same coat, the same token.', 'Same input, same code, so the link belongs to two people at once. Hashes are quick, and they can be written with any letters and cut to any length, although cutting brings back collisions.')
K.quiz('m', 'A shuffled counter is used in place of random codes. What does it make better?', ['It hides the target address', 'Codes never collide, even when nearly all are used', 'It needs no secret', 'It makes redirects faster'], 1, 'It can be undone.', 'Because the shuffling can be undone, two numbers never give the same code. The secret is needed, since otherwise the order could be found out. The target is not hidden by any code, and the redirect does not care how the code was made.')
K.quiz('m', 'Why are clicks not added to a counter in the row of the link before the answer is sent?', ['Databases cannot add', 'Each click would wait for a write, and a famous link would be one row that everyone wants to change', 'The number would be too large', 'It is forbidden'], 1, 'A read would become a write.', 'We would turn the cheapest request into an expensive one and create a hot row. A note in a queue costs the visitor nothing, and the owner agreed to a number that is some seconds old.')
K.quiz('h', 'A robot asks for millions of different codes that do not exist. The cache stores each no for 30 seconds. What happens to the database?', ['It is protected', 'It still gets nearly every question, because no code is asked for twice', 'It gets none', 'The cache answers with the wrong page'], 1, 'Look at the fourth line of readpath.py.', 'A stored answer helps only if the same question returns. Against guesses you need something that knows all real codes, such as a Bloom filter, or a limit on how many wrong codes a visitor may try.')
K.quiz('h', 'A cache answers 90 percent of 60,000 reads, and the database can do 20,000. Is the design safe?', ['Yes, the database gets only 6,000', 'No, when the cache restarts empty the database gets 60,000', 'Yes, if there are enough app servers', 'No, 90 percent is too low for a cache'], 1, 'Think of the worst minute.', 'The calm of a normal day comes from the cache alone. Without it the load is three times the limit. More app servers would only send the questions faster, and the hit rate itself is good.')
K.quiz('h', 'In a pastebin the text is uploaded first and the row is written after it. Why this order?', ['It is faster', 'If it stops in the middle, there is an unused object, and never a link that leads to nothing', 'The row needs the size in bytes', 'The store demands it'], 1, 'Which leftover is harmless?', 'An object without a row can be cleaned up quietly after a day. A row without an object is an error that the user sees. Knowing the size is useful too, but it could be sent by the browser, so it is not the reason.')
K.quiz('x', 'Your service has answered with 301 for a year. Now owners shall be able to change their links. What is the honest answer?', ['Switch to 302 and all is well', 'Switch to 302 for new visitors, and tell owners that browsers which hold the old answer cannot be reached', 'Delete the old rows', 'Send every browser a message'], 1, 'The way back is closed.', 'New visitors get the new status, so the harm shrinks with time. But nobody can empty the cache of a stranger. Deleting rows changes nothing for a browser that does not ask, and there is no channel to send it a message. Offering new codes for links that must change is a fair way out.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Codes have three characters from an alphabet of 62 signs. How many codes are there?', '238328', '62 × 62 × 62.', ['62 × 62 = 3,844.', '3,844 × 62.', eq('238,328 codes')], check=62 ** 3)
K.calc('e', 'A service gets 259.2 million new links per month of 30 days. How many is that per second?', '100', 'A month of 30 days has 2,592,000 seconds.', ['30 × 86,400 = 2,592,000 seconds.', '259,200,000 ÷ 2,592,000.', eq('100 per second')], check=100)
K.calc('m', '7 billion codes are taken out of 56 billion. What is the chance in percent that a new random code collides?', '12.5', 'The share of used codes.', ['Every code is equally likely.', '7 ÷ 56 = 0.125.', eq('12.5 percent')], check=12.5)
K.calc('m', '24,000 reads per second arrive, and the cache answers 85 percent. How many reach the database per second?', '3600', 'The part that is missed.', ['100 − 85 = 15 percent are missed.', '24,000 × 0.15.', eq('3,600 per second')], check=3600)
K.calc('m', '2 million texts of 15 kilobytes are saved per day, and each lives 20 days. How many gigabytes lie in the store at any time?', '600', 'First the bytes per day.', ['2,000,000 × 15 KB = 30 GB per day.', 'Twenty days are kept at any time.', eq('30 × 20 = 600 GB')], check=600)
K.calc('h', 'Codes come from 40 million possible ones, and 250,000 are in use. A robot tries 800 random codes per second. How many real links does it find per minute?', '300', 'The share, then the tries.', ['Share of used codes: 250,000 ÷ 40,000,000 = 1 ÷ 160.', 'Per second 800 ÷ 160 = 5.', eq('5 × 60 = 300 links per minute')], check=300)
K.calc('h', 'A Bloom filter takes 10 bits for each link. How many gigabytes does it need for 6 billion links (1 GB = 1,000,000,000 bytes)?', '7.5', '8 bits are a byte.', ['6,000,000,000 × 10 = 60,000,000,000 bits.', '÷ 8 = 7,500,000,000 bytes.', eq('7.5 GB')], check=7.5)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('base62', 'e', 'Numbers to codes and back',
         '<p>Write <code>encode(n)</code> and <code>decode(code)</code>. The signs are the digits, then the small letters, then the capital letters, in this order, so <code>LETTERS</code> is given. <code>encode(0)</code> is <code>"0"</code>, and there are no other leading zeros. <code>decode</code> returns the number, or <code>None</code> if the text is empty or contains a sign that is not in LETTERS.</p>',
         '''
LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def encode(n):
    # your code here
    return ""

def decode(code):
    # your code here
    return None
''', [('encode(125)', '21'), ('encode(0)', '0'), ('decode("21")', 125), ('decode(encode(6000000000)) == 6000000000', True), ('decode("a-b")', None), ('decode("")', None)],
         '''
LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def encode(n):
    out = ""
    while True:
        n, rest = divmod(n, 62)
        out = LETTERS[rest] + out
        if n == 0:
            return out

def decode(code):
    if not code or any(c not in LETTERS for c in code):
        return None
    n = 0
    for c in code:
        n = n * 62 + LETTERS.index(c)
    return n
''', 'Divide by 62 and keep the rests. The last rest is the first sign.', '<p>The loop runs at least once, so that 0 becomes the text 0 and not an empty text, which is the usual mistake. In decode the check comes first. Without it a strange sign from a visitor would end in an exception, and your server would answer 500 where 404 is right.</p>')
K.assign('remember', 'm', 'May the browser remember it?',
         '<p>Write <code>keep(status, cache_control)</code>. Return for how many seconds a browser may reuse a redirect without asking: 0 if it may not, a number if there is a <code>max-age</code>, and <code>None</code> for no limit. Rules, in this order: a header that contains <code>no-store</code> or <code>no-cache</code> means 0. A <code>max-age=N</code> means N. Without either, 301 and 308 have no limit, and all others give 0. <code>cache_control</code> is a text and may be empty.</p>',
         '''
def keep(status, cache_control):
    # your code here
    return 0
''', [('keep(301, "")', None), ('keep(302, "")', 0), ('keep(302, "private, max-age=90")', 90), ('keep(301, "no-store")', 0), ('keep(308, "max-age=0")', 0), ('keep(301, "Public, Max-Age=60")', 60)],
         '''
def keep(status, cache_control):
    parts = [p.strip().lower() for p in cache_control.split(",")]
    if "no-store" in parts or "no-cache" in parts:
        return 0
    for p in parts:
        if p.startswith("max-age="):
            return int(p[len("max-age="):])
    return None if status in (301, 308) else 0
''', 'Split the header at the commas and compare in small letters.', '<p>The header has the last word, and the status counts only when the header is silent. Many solutions look at the status first and return no limit for every 301, which fails in the fourth and the sixth test. The names in this header may be written with capital letters, so compare them in one form. For real, no limit is a simplification: a browser chooses a time of its own and may drop the entry earlier.</p>')

K.must('The click comes first', 'Opening a link uses cache and replicas only. The main database is needed for new links and nothing else.')
K.must('Unique names', 'Propose a random code, insert it, and let the primary key decide. Looking first leaves a gap.')
K.must('301 or 302', '301 is remembered by browsers and cannot be called back. 302 lets you change the target and count clicks.')
K.must('The cold cache', 'Calculate the load for the minute in which the cache is empty. That is the load the database must bear or be protected from.')
K.must('The length is a lock', 'The share of used codes is the chance of a stranger with each guess. Private links need long codes and a login.')

T = K.topic(
    slug='sd-case-shortener', topic='sd-case-shortener', step=(1, 'Case studies: products people use', 'sd-i1', 'Eight products designed from the first question to the last failure.', 'Advanced to staff'),
    title='URL shortener and pastebin', short='URL shortener', badge='8.1', minutes=120,
    lead='A short code in place of a long address looks like an evening of work. We design it with the full method: requirements, numbers, unique names without a queue, 301 against 302 with real sockets, a read path that we grow box by box and then break, texts in an object store, and the strangers who guess codes. Programs run on a real Postgres and a real Redis.',
    desc='design a URL shortener, tinyurl, pastebin, base62, unique code, collision, Feistel, 301 vs 302 redirect, browser cache, click analytics, cache aside, cold cache, negative caching, Bloom filter, hot key, object storage, content addressed, expiry, enumeration, phishing, link rot, interview',
    summary='A complete design of a URL shortener and pastebin: numbers, unique codes, redirects, the read path under failure, texts in object storage, abuse, and the follow-up questions of an interviewer.',
    keywords=['URL shortener', 'pastebin', 'redirect', 'base62', 'cache', 'case study', 'interview'],
    recap='<p>Let the primary key decide about names, answer with 302, keep the click independent of the main database, plan for the cold cache, and remember that strangers guess.</p>',
    added='2026-12-25')
