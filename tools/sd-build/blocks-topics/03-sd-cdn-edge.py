# Building blocks 2.3: CDNs and the edge. Checked against RFC 9111 (HTTP caching: max-age, s-maxage, no-cache, no-store,
# private, Age, Vary, 304), RFC 9213 (CDN-Cache-Control), RFC 5861 (stale-while-revalidate, stale-if-error), web.dev on the
# HTTP cache (a year for versioned files, no-cache for the others), the Cloudflare docs on tiered cache and on how Workers
# works (isolates), "Instant Purge" (Cloudflare, under 150 ms at the median), "Details of the Cloudflare outage on July 2,
# 2019" (27 minutes, pattern .*(?:.*=.*), rules pushed worldwide in seconds, 80 percent of traffic lost), "Summary of June
# 8 outage" (Fastly 2021: bug shipped on 12 May, valid customer configuration, 85 percent of the network, found within a
# minute, 95 percent normal after 49 minutes) and the OWASP Web Cache Security Cheat Sheet. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-cdn-edge')
K = Kit()

K.code('distance', r'''
# The least time that light in a glass fibre needs, there and back. Nothing can beat these numbers.
km_per_ms = 200                         # light in glass travels about 200,000 km in a second
round_trips = 3                         # TCP, TLS 1.3 and the request itself

for place, km in (("same city", 50), ("next country", 800), ("across an ocean", 6000), ("other side of the world", 17000)):
    rtt = 2 * km / km_per_ms
    print(f"{place:24s} {km:6,d} km   round trip {rtt:6.1f} ms   first byte {rtt * round_trips:6.1f} ms")
''')

CDN = r'''
# A small edge server with a cache, in front of an origin. It obeys the Cache-Control header of the origin.
import http.client
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))
EDGE, ORIGIN = BASE, BASE + 100
menu = {"text": "soup 90, tea 20", "version": 1}
asked = 0                                                   # requests that reached the origin


class Quiet(BaseHTTPRequestHandler):
    wbufsize = -1

    def reply(self, status, body=b"", **headers):
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), str(value))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Origin(Quiet):
    def do_GET(self):
        global asked
        asked += 1
        if self.path == "/account":
            return self.reply(200, b"Asha, 3 orders", Cache_Control="private, no-store")
        tag = f'"v{menu["version"]}"'
        rules = "max-age=1, stale-if-error=60"
        if self.headers.get("If-None-Match") == tag:         # the edge already has this version
            return self.reply(304, ETag=tag, Cache_Control=rules)
        self.reply(200, menu["text"].encode(), ETag=tag, Cache_Control=rules)


class Edge(Quiet):
    store = {}                                              # url -> [body, tag, max age, time]

    def do_GET(self):
        copy = Edge.store.get(self.path)
        if copy and time.time() - copy[3] < copy[2]:
            return self.reply(200, copy[0], X_Cache="HIT", Age=int(time.time() - copy[3]))
        try:
            c = http.client.HTTPConnection("127.0.0.1", ORIGIN, timeout=2)
            c.request("GET", self.path, headers={"If-None-Match": copy[1]} if copy else {})
            r = c.getresponse()
            body = r.read()
        except OSError:                                     # the origin is down
            if copy:
                return self.reply(200, copy[0], X_Cache="STALE")
            return self.reply(502, b"no answer from the origin", X_Cache="ERROR")
        rules = r.getheader("Cache-Control", "")
        if r.status == 304:                                 # not modified: the copy is good again
            copy[3] = time.time()
            return self.reply(200, copy[0], X_Cache="REVALIDATED")
        age = re.search(r"max-age=(\d+)", rules)
        if age and "private" not in rules and "no-store" not in rules:
            Edge.store[self.path] = [body, r.getheader("ETag"), int(age[1]), time.time()]
        self.reply(200, body, X_Cache="MISS")


def get(path):
    before = asked
    c = http.client.HTTPConnection("127.0.0.1", EDGE, timeout=5)
    c.request("GET", path)
    r = c.getresponse()
    text = r.read().decode()
    print(f"  GET {path:9s} {r.status} {r.getheader('X-Cache'):12s} origin asked: {'yes' if asked > before else 'no '}  {text}")


servers = [ThreadingHTTPServer(("127.0.0.1", ORIGIN), Origin), ThreadingHTTPServer(("127.0.0.1", EDGE), Edge)]
for s in servers:
    threading.Thread(target=s.serve_forever, daemon=True).start()
print("the first two visitors")
get("/menu"), get("/menu")
time.sleep(1.1)
print("after the copy is too old")
get("/menu"), get("/menu")
menu.update(text="soup 95, tea 20", version=2)
print("the menu has changed at the origin")
get("/menu")
time.sleep(1.1)
print("a second later")
get("/menu")
print("a private page, twice")
get("/account"), get("/account")
servers[0].shutdown()
servers[0].server_close()
time.sleep(1.1)
print("the origin is down")
get("/menu"), get("/account")
'''

K.code('keys', r'''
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
''')

K.code('fingerprint', r'''
# A file name that contains a hash of the content. New content, new name.
import hashlib

def publish(name, content):
    digest = hashlib.sha256(content.encode()).hexdigest()[:8]
    stem, dot, ending = name.rpartition(".")
    return f"{stem}.{digest}.{ending}"

monday = publish("app.js", "show('hello')")
tuesday = publish("app.js", "show('hello again')")
wednesday = publish("app.js", "show('hello again')")          # released again without a change

for day, name in (("Monday", monday), ("Tuesday", tuesday), ("Wednesday", wednesday)):
    print(f"{day:10s} index.html says <script src=\"/{name}\">")
print("Tuesday needs a new download:", tuesday != monday)
print("Wednesday needs a new download:", wednesday != tuesday)
''')

TIERS = r'''
# 100 edge cities, one origin. A page lives 60 seconds at the edge. How often is the origin asked?
import random

random.seed(3)
CITIES, LIFE, HOUR = 100, 60, 3600

def one_hour(readers_per_second, shield):
    edge = [-LIFE] * CITIES                          # when each city got its copy
    middle = -LIFE                                   # when the shield got its copy
    origin = edge_hits = reads = 0
    for second in range(HOUR):
        for _ in range(readers_per_second):
            reads += 1
            city = random.randrange(CITIES)
            if second - edge[city] < LIFE:
                edge_hits += 1
                continue
            if shield and second - middle < LIFE:
                edge[city] = second                  # filled from the shield, the origin sleeps
                continue
            origin += 1
            middle = edge[city] = second
    return edge_hits / reads, origin

print("readers/s   edge hit rate   origin without shield   origin with shield")
for rate in (1, 10, 100):
    hit, alone = one_hour(rate, False)
    _, behind = one_hour(rate, True)
    print(f"{rate:9d}   {hit:12.0%}   {alone:21,d}   {behind:18d}")
'''

REGEX = r'''
# How much work a pattern with several stars can cause. We count the steps of a simple backtracking matcher.
def steps(pattern, text):
    count = 0

    def match(p, t):                                  # does the pattern from p on fit the text from t on
        nonlocal count
        count += 1
        if p == len(pattern):
            return True
        if pattern[p] == "*":                         # a star takes as much as it can, then gives back
            for end in range(len(text), t - 1, -1):
                if match(p + 1, end):
                    return True
            return False
        return t < len(text) and text[t] == pattern[p] and match(p + 1, t + 1)

    for start in range(len(text) + 1):                # try every place in the text
        if match(0, start):
            break
    return count

print("length   steps when = is there   steps when it is missing")
for n in (10, 20, 40, 80):
    print(f"{n:6d}   {steps('**=*', 'x=' + 'x' * (n - 2)):21,d}   {steps('**=*', 'x' * n):24,d}")
print("one star, 80 letters, no = in the text:", f"{steps('*=*', 'x' * 80):,d} steps")
print("'=' in text, 80 letters:", "=" in "x" * 80, "after at most 80 looks")
'''

HEADERS = '''# app.0fed5b73.js        the name contains a hash of the content, so it can never be old
Cache-Control: public, max-age=31536000, immutable

# index.html              the browser asks each time, the CDN keeps it for a minute
Cache-Control: no-cache
CDN-Cache-Control: max-age=60, stale-while-revalidate=30, stale-if-error=3600
ETag: "v42"

# /api/products           the same for everybody, may be a little old
Cache-Control: public, max-age=10, s-maxage=60, stale-while-revalidate=30
Vary: Accept-Encoding

# /account                belongs to one person
Cache-Control: private, no-store'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('near', 'Why distance cannot be repaired', f'''
<h3>The bakery with one oven</h3>
<p>A bakery in Mumbai makes a famous cake, and people all over the world order it. Every cake flies from Mumbai. The baker buys a second oven and a third, and the cakes are ready sooner. In Toronto nobody notices. The oven was never the problem. The plane was. So the baker does something else. She sends a batch each morning to small shops in a hundred cities, and people buy there.</p>
<p>Such a chain of small shops is a CDN, a content delivery network. It is a group of servers in many cities that keep copies of your pages, pictures and videos. The bakery is your own server, called the origin. Each small shop is called an edge location or a point of presence. A cake in the shop is a cached copy, and an empty shelf is a miss.</p>
<p>There is one difference that makes our life easier. A cake can be sold once. A copy of a picture can be handed out a million times. And one that makes it harder: a cake shows its age, and a copy of a price list does not.</p>
<h3>The speed limit</h3>
<p>Data travels through glass fibre as light, and light in glass covers about 200,000 kilometres in a second, or 200 in a millisecond. This is a law of nature. No money and no clever code will change it. A user on the other side of the world is about 17,000 km away. The way there and back is 34,000 km, and that takes 170 ms at least. Real cables do not run straight, and machines on the way add their part, so it is usually more.</p>
<p>And one trip is not enough. You remember from the first chapter that a new secure connection needs one round trip for TCP and one for TLS 1.3 before the request can leave, which is a third. The program calculates the best possible case for four distances.</p>
{run('distance')}
<p>For somebody in the same city, the first byte can be there after 1.5 ms. On the other side of the world it needs 510 ms, half a second, and in that time no server has done any work yet. If you set <code>round_trips</code> to 1, as if a connection were already open, the last line falls to 170. So there are two ways to help this user: fewer trips, or a shorter way. A CDN gives both.</p>
<h3>What the edge does for a request</h3>
<p>The user opens shop.example. The name now leads to the CDN. The browser must now reach the shop around the corner and not the one in Mumbai. There are two ways, and you have met both. Either DNS answers with the address of a near location, or all locations share one address and the network picks the nearest, which is anycast.</p>
<p>The browser shakes hands with a server 20 km away. That costs very little even with three trips. If the page is stored there, the answer goes out at once. If it is not, the edge asks the origin. This looks like the old long way, but it is better. The edge keeps a connection to the origin open all the time, so there are no handshakes on the long part. One long trip is left, 170 ms, in place of three. So a CDN speeds up even those pages that it may not store.</p>
<h3>The second gift: the origin gets to rest</h3>
<p>Say your site sends 5 TB of pictures a day. If the edge answers 95 percent of it, your own servers send 0.25 TB, twenty times less. You need fewer machines and a smaller line. When a video becomes famous overnight, the crowd is spread over a hundred cities, and your server sees almost nothing of it.</p>
<p>The same is true for attacks. If somebody sends a flood of useless requests to make your site fall over, they arrive at a network that was built for such amounts. This works only if the attacker cannot go around the CDN. If the address of your origin is known, the flood goes straight there. So the origin should accept connections only from the CDN.</p>
{wwh('A CDN is a network of servers in many cities that keeps copies of your content near the users and passes everything else on to your origin over open connections.',
     'Distance costs time that no faster server can win back. And one origin cannot carry the whole world, neither on a good day nor under attack.',
     'The name of your site leads to the nearest edge location. It ends the encrypted connection, looks for a copy, and answers. On a miss it asks the origin, stores the answer if the headers allow it, and then replies.')}
<h3>What belongs there, and what does not</h3>
<p>Files that are the same for everybody are perfect: pictures, fonts, scripts, videos, downloads. Pages that are the same for everybody and may be some seconds old are good, too, such as a news article or a product list. An answer that is made for one person must not be stored in a shared place. For that part the CDN is only a fast road.</p>
<p>Here is a useful trick. Many pages are the same for everybody except for one small corner that says hello to you and shows your basket. Send the large common part from the edge, and let the browser fetch the small personal part afterwards. A page that could never be cached now can be, to 95 percent.</p>
<h3>What it costs</h3>
<p>You pay for the bytes that the edge sends, and you save the bytes that your origin would have sent, which are often more expensive. You hand over your certificate, so the CDN can read everything that passes. You must trust it as much as your own data centre. You get one more place where an old copy can hide. And you depend on a company whose bad day becomes your bad day. The last lesson shows two such days.</p>
<p>If all your users sit in one city next to your server, a CDN brings you little speed, although the protection may still be worth it.</p>
<h3>A CDN is not a faster server</h3>
<p>When a page is slow because the database needs two seconds, a CDN that may not store the page will still deliver it after two seconds. Measure first. If the time until the first byte is long even for a user next to the origin, the work is slow and not the way. The edge shortens distance and avoids repeated work, and it does nothing for work that must be done anew each time.</p>
<p>To take with you: the round trip is the part of the wait that only a shorter way can remove, and the shortest way is a copy that is already there.</p>
''', kw=['CDN', 'edge', 'point of presence', 'origin', 'round trip', 'speed of light', 'latency', 'anycast', 'DDoS'])

K.lesson('headers', 'The label on the package: Cache-Control', f'''
<h3>Best before</h3>
<p>Every package in the small shop has a label. Best before 12 May. The shopkeeper does not taste the cake. He reads the label. Some labels say: ask the baker before you sell this. Some say: made for Mrs Rao only, do not put it on the shelf. The baker knows the cake, and the shopkeeper has the shelf, and the label is how one tells the other what to do.</p>
<p>In HTTP this label is a header that the origin writes into its answer. It is called Cache-Control. The shelf is every cache on the way, the CDN and also the browser. A cake becomes bad by itself. A copy does not. It becomes wrong at the moment when the original changes, and nobody knows that date in advance. So the number on the label is a guess about how long you can live with being wrong.</p>
<h3>Fresh and stale</h3>
<p>The most important word is <code>max-age</code>. <code>Cache-Control: max-age=60</code> says that this answer may be used for 60 seconds without asking. During that time it is fresh. After it, it is stale. Stale does not mean wrong, and it does not mean deleted. It means that the cache must ask before it uses the copy again.</p>
<p>A cache adds a header named Age, the number of seconds since the origin made or confirmed the answer. This is a gift for you. When you wonder whether you are looking at an old page, look at Age first.</p>
<h3>Asking is cheap</h3>
<p>When a copy is stale, the cache could simply fetch the page again. If the page has 2 MB and did not change, that is a waste. So the origin adds a tag, for example <code>ETag: "v1"</code>. It is a short name for this exact version, often a hash of the content. The cache keeps it. Later it asks: give me the page, if it is not v1 any more. If nothing changed, the origin answers with status 304, not modified, and no content at all. The copy is fresh again for another 60 seconds. A trip was needed, but only a few hundred bytes travelled.</p>
<h3>The other words</h3>
<p>The browser and the CDN are different kinds of shelves. The browser belongs to one person. The CDN is shared by all. So there are words for each.</p>
<p><code>private</code> says that only the browser may keep the answer. <code>public</code> says that everybody may. <code>s-maxage</code> is a max-age that counts only for shared caches, so you can say 10 seconds for the browser and 60 for the CDN. There is also a header of its own, <code>CDN-Cache-Control</code>, which a CDN obeys in place of the normal one.</p>
<p>Two words are confused all the time. <code>no-cache</code> does not forbid storing. It says: keep it, but ask me every time before you use it. <code>no-store</code> is the one that forbids keeping it at all. A page with a bank balance needs no-store. A home page that should always be the newest needs no-cache, and thanks to the tag this is cheap.</p>
<h3>Two words for hard times</h3>
<p>You know the problem of the reader who comes right after the end of a life and has to wait. HTTP has the cure from the last chapter built in. <code>stale-while-revalidate=30</code> says: for 30 more seconds you may hand out the old copy at once, while you fetch a new one in the background. And <code>stale-if-error=3600</code> says: if I do not answer, use the old copy for up to an hour, better than an error.</p>
<p>In the animation one reader comes every 10 seconds. The page changes at second 50, and the origin breaks down at second 130. Play it with max-age alone. Then add the two words one after the other.</p>
{viz('sdcdnfresh')}
<p>With max-age alone the origin was asked 5 times for 20 readers. Three readers waited, one saw the old version for a moment, and the last two saw an error, because the copy had run out during the outage. With 30 seconds of stale-while-revalidate only the very first reader waited. Two people saw an old page, and that is the price. The errors were gone, too, but only by luck, because the old copy lasted just long enough. Let the outage begin at second 100, and the last five readers see errors. With stale-if-error on top the number falls to zero. Two words in a header, and a dead origin stays invisible for as long as you allow.</p>
<h3>A real edge in fifty lines</h3>
<p>The next program contains an origin and an edge server with a cache that obeys these rules. The menu may be kept for one second, so that you do not have to wait long. The origin counts how often it is asked. Look for four things: a hit, a confirmation without content, a changed menu, and a dead origin.</p>
{real('cdn', CDN, {35: 'A page for one person. The edge must not keep it.', 37: 'The label of the menu: one second fresh, and usable for 60 seconds if the origin is down.', 39: 'Not modified: only the header travels, no content.', 49: 'Fresh copy: the origin hears nothing.', 52: 'A stale copy is not thrown away. The edge asks whether its version is still the newest.', 57: 'The origin is dead, and an old menu is better than none.', 64: 'Store it only if the label allows it.'},
       why='It starts an origin and an edge server on real sockets.', needs=('http',))}
<p>The first visitor is a miss, the second a hit, and the origin was not asked. A second later the copy is stale. The word REVALIDATED means that the origin was asked and answered with 304, so the edge used its own copy. The next visitor is a hit again. Then the menu changes at the origin, and the visitor still sees soup for 90. This is no fault. The label said that one second is acceptable. A second later the edge asks, the tag is different, and the new menu arrives with soup for 95.</p>
<p>The private page is a miss both times, since the edge never keeps it. At the end the origin is switched off. The menu is still served, marked as STALE, and the account page ends with an error 502. If you replace max-age=1 by max-age=0, you get no hits, only confirmations.</p>
{table(['Word', 'What it says', 'Use it for'], [
    ['max-age=N', 'Fresh for N seconds everywhere', 'Everything that may be a little old'],
    ['s-maxage=N', 'Fresh for N seconds in shared caches', 'Longer at the CDN than in the browser'],
    ['no-cache', 'Keep it, but ask before each use', 'The HTML page, together with an ETag'],
    ['no-store', 'Do not keep it at all', 'Bank data, personal pages'],
    ['private', 'Only the browser may keep it', 'Pages for one signed in person'],
    ['stale-while-revalidate=N', 'Hand out the old copy while renewing', 'Busy pages'],
    ['stale-if-error=N', 'Hand out the old copy when the origin fails', 'Nearly every public page']])}
<p>How to choose for a new address: first ask whether the answer is the same for everybody. If not, take private and no-store and stop. If yes, ask how many seconds of an old page would hurt nobody, and write this as s-maxage. Give the browser a shorter time, because you can empty the CDN with a command and you can never empty a browser.</p>
<h3>Saying nothing is also a choice</h3>
<p>Many people believe that a page without a Cache-Control header is not cached. The standard allows the opposite. Without a clear time a cache may choose one by itself. Some browsers and CDNs do this for files, and then a change seems to be stuck and nobody knows why. So write a label on every answer, even if it says only no-store.</p>
<p>The rule to keep: the origin decides, the label carries the decision, and every answer needs one.</p>
''', kw=['Cache-Control', 'max-age', 's-maxage', 'no-cache', 'no-store', 'private', 'ETag', '304', 'stale-while-revalidate', 'stale-if-error', 'Age'])

K.lesson('key', 'The name of a copy: cache keys', f'''
<h3>Coats without numbers</h3>
<p>A cloakroom hangs up coats under names. If it writes the name, the shoe size, the weather and the time on each label, no label ever matches again when the guest returns. If it writes only the word coat, everybody who asks for a coat gets the first one on the rail. The first cloakroom is useless, and the second one is dangerous.</p>
<p>A cache finds a copy by its name, and this name is called the cache key. By default it is made of the method and the full address of the request. The guest is the request, the label is the key, and the wrong coat is somebody else's page. In a cloakroom you would notice the wrong coat at once. A visitor who sees another person's orders may only take a picture of it and write to a newspaper.</p>
<h3>Too long, and nothing ever hits</h3>
<p>An address contains more than it needs. A newsletter adds <code>utm_source=mail</code> so that the marketing team can count clicks. A social network adds an id of its own to every link. Some programs write the colour first and then the size, and others do it the other way round. To a person it is the same page. To a machine that compares letters, these are ten thousand different pages, each stored once and hardly ever used again.</p>
<p>The cure is to normalise the key. Take the address, remove the parameters that do not change the answer, sort the rest, and write the host in small letters. The program does it for five requests.</p>
{run('keys')}
<p>With the whole address as the key all five are misses, and five copies are stored. With the clean key the second, third and fourth are hits, and only two copies exist, one for each size. The last one is a miss in both cases, and that is correct, since size 43 is really another page. If you take <code>"session"</code> out of the list IGNORE and put a session into the addresses, you see how one forgotten word destroys the hit rate again.</p>
<h3>Too short, and somebody gets the wrong page</h3>
<p>Now the other direction. The shop answers in the language that the browser asks for in a header. The address is the same for a German and an English visitor, and the answers differ. If the key contains only the address, the first visitor decides the language for everybody. So the language belongs into the key.</p>
<p>The origin can say this itself with the header <code>Vary: Accept-Language</code>. It tells every cache that the answer depends on this request header as well. Use it with care. Browsers send very many different lines for their languages, and each one makes a new copy. It is better to boil the header down first, to en or de, and to use only this result in the key.</p>
<p>The same goes for the compressed form of an answer. A browser that cannot read a certain compression must not get it. This is why <code>Vary: Accept-Encoding</code> stands on almost every page.</p>
<h3>See the three keys at work</h3>
<p>In the animation eight requests reach an edge. The first five want the same shoes in different spellings and two languages. Two people ask for their orders. Start with the long key, then take the short one and watch Ben.</p>
{viz('sdcdnkey')}
<p>The long key was safe and useless, with no hit at all. The short one had many hits, and three of them were wrong. Two people got the wrong language, which is annoying. Ben got the orders of Asha, and that is a breach of privacy that must be reported in many countries. The careful key gave four hits and no wrong page, and the private pages were never stored.</p>
<h3>How private pages end up on the shelf</h3>
<p>Nobody plans this mistake. It happens in small steps. A developer sets a rule at the CDN that says cache everything under /shop for a minute, because it is slow. Later somebody adds the name of the visitor to the top of the page. Or the origin sets a cookie in an answer that gets stored, and the next hundred visitors receive this cookie and are now signed in as the first one.</p>
<p>There is also an attack that uses the same hole from outside. It is called web cache deception. The attacker sends a victim a link such as /account/photo.css. The CDN sees the ending css and believes that it is a public file. The origin ignores the strange ending and answers with the account page. Now the private page lies in a public cache under a name that the attacker knows. The reverse exists too. In web cache poisoning the attacker sends a request with an unusual header that changes the answer but is not part of the key, so the changed answer is stored for everybody.</p>
<p>The defence is the same against accidents and attacks. Every route says clearly whether it may be cached, and the default is no. The CDN decides by the header of the origin and never by the ending of the name. Everything that can change an answer is in the key, or it is removed before it reaches the origin. An answer that sets a cookie is never stored. And you test it with two accounts, through the real CDN, in an automatic test.</p>
{field('cache keys', [
    ['The hit rate is 30 percent and nobody knows why', 'List the addresses with the most misses. Usually a tracking parameter or a cookie is in the key'],
    ['Visitors see the wrong language now and then', 'The answer depends on a header that is not in the key. Add it in a simplified form'],
    ['A user reports the name of a stranger on the page', 'Empty the whole cache at once, switch off the rule, then look for the cause. Treat it as a security incident'],
    ['The number of stored copies explodes', 'Vary on User-Agent or on a cookie makes one copy per visitor. Remove it']])}
<h3>How many copies are too many</h3>
<p>Every value in the key multiplies. Four languages, three screen sizes and two forms of compression make 4 × 3 × 2 = 24 copies of each page. In a hundred cities each of them needs 24 misses to be filled. For a page with a million readers that does not matter. For a page with fifty readers a day it means that nearly everybody is a miss. Before you add a part to the key, ask whether the visitor would notice if it were missing.</p>
<h3>A higher hit rate is not always better</h3>
<p>The dashboard rewards hits, so there is a temptation to make the key shorter until the number is beautiful. But a wrong hit counts as a hit. The best hit rate in the world is reached by giving everybody the same page. A miss costs 200 ms, and a wrong hit can cost the trust of a customer. If you are in doubt, choose the miss.</p>
<p>Say it in one line: the key contains everything that changes the answer and nothing that does not, and answers for one person get no key at all.</p>
''', kw=['cache key', 'Vary', 'normalisation', 'query parameters', 'cache deception', 'cache poisoning', 'privacy', 'cookies'])

K.lesson('purge', 'Changing what is already everywhere', f'''
<h3>A mistake in the printed book</h3>
<p>A publisher finds a mistake in a cookbook that already stands in a thousand shops. He can call every shop and ask them to take it off the shelf. That works if all of them pick up the phone. Or he can print a second edition with a new number on the cover and change the catalogue. From now on everybody who looks into the catalogue orders number two, and the old copies gather dust and hurt nobody.</p>
<p>These are the two ways to change something on a CDN. The phone call is a purge, a command that removes copies. The new number on the cover is a versioned name. The catalogue is the HTML page that lists all other files. And as in the book trade, there are copies that you can never call back: the ones that people already took home. Those are the browser caches.</p>
<h3>New content, new name</h3>
<p>Take the script of your shop, app.js. If browsers keep it for a year, your page is very fast for returning visitors, since nothing is downloaded. But when you repair a mistake in it, they keep the old one for a year. If you allow only five minutes, repairs arrive quickly, and everybody downloads the same file again and again.</p>
<p>You can have both. Put a fingerprint into the name, a short hash of the content. The file is now called app.04c2bb79.js. A changed file has another hash and so another name. The HTML page asks for the new name, and no cache in the world has it yet, so it is fetched. The old one is never asked for again.</p>
{run('fingerprint')}
<p>On Tuesday the content changed by a few letters and the name became a different one. Browsers must load it. On Wednesday the team released again without touching this file. The name is the same, so nobody loads anything. The hash made this decision by itself, with no human who has to remember to raise a number. A file with such a name can carry the label <code>max-age=31536000, immutable</code>, one year, and never needs to be asked for.</p>
<p>The HTML page cannot have a changing name, because people type and save its address. So it gets <code>no-cache</code> and a tag. The browser asks each time and mostly gets a small 304. This pair, a small page that is always checked and large files that are kept for ever, is the standard recipe for websites. Build tools do it for you.</p>
<h3>The order of a release</h3>
<p>There is a trap in the moment of the release. For some seconds or minutes, old and new pages are both out there. If you first publish the new HTML, a visitor may ask for app.0fed5b73.js before it exists. He gets an error 404, and in the worst case the CDN stores this error. So first upload the new files. Then change the page. And do not delete the old files at once. A visitor who opened the page an hour ago may still load a part of the old version. Keep the last few versions for some days. They cost nearly nothing.</p>
<h3>Purging, when the name must stay</h3>
<p>For articles, prices and answers of an API you cannot change the name. Here you have the time, which cleans up by itself, and the purge, which cleans up now. The simplest purge names one address. But a product appears on its own page, in three categories, in the search and on the front page. Nobody can list all these addresses.</p>
<p>So the origin attaches tags to its answers, such as <code>product-17</code> and <code>category-shoes</code>. Many CDNs can then remove everything that carries the tag product-17 with one command. The page that shows ten products carries ten tags. Now the code that changes a price only needs to know which product it changed, and that is just the thing it knows.</p>
<p>A purge must reach every city. For a long time this took many seconds, and Cloudflare measured about 1.5 seconds in the middle case in 2022. In 2024 it reported 149 milliseconds after a new design, in which each machine checks for itself whether a copy has been called back. With a purge that is this fast, you can keep even changing pages for a long time and call them back when they change. But the message can still fail for one of many places. So a purge is always used together with a time limit and never instead of one.</p>
<h3>The danger of emptying everything</h3>
<p>There is always a button that removes all copies. It looks like the easy way after a mistake. Think of what happens next. The hit rate falls from 95 percent to zero in every city at the same moment, and the origin gets twenty times its usual load. You have made a stampede with your own hands. Purge the smallest thing that is wrong. If your CDN offers a soft purge, use it. It marks the copies as stale and does not delete them, so they can still be handed out while new ones are fetched.</p>
{versus('Two ways to change a copy', ['', 'New name', 'Purge'], [
    ['Works in browsers', 'Yes', 'No, only at the CDN'],
    ['Needs a second system to work', 'No', 'Yes, a command to all cities'],
    ['Can go back to the old version', 'At once, the old file is still there', 'Only by publishing the old content again'],
    ['Fits', 'Scripts, styles, pictures, fonts', 'Pages, articles, API answers'],
    ['Danger', 'Wrong order of the release', 'Purging too much']],
    'Change the name wherever you control the page that contains it. Purge by tag for the rest.')}
<p>In words: all files that your own pages point to should have a fingerprint, without exception. Then only the pages themselves and the API are left, and for these a short time plus a purge by tag is enough. If you catch yourself purging a script, something is wrong with its name.</p>
{cfg('labels for a whole site', HEADERS, {2: 'A year, since the content under this name never changes.', 5: 'The browser keeps the page and asks each time.', 6: 'A label only for the CDN. It may be longer, because you can purge the CDN.', 10: 'Ten seconds in the browser, sixty at the CDN.', 14: 'Never on a shared shelf, and not in the browser either.'}, lang='http')}
<h3>What you cannot take back</h3>
<p>Once a browser has a file with a life of a year, no command from you will reach it. People learn this in a painful way. Somebody sets a year on index.html by mistake, or on an answer that sends visitors to another address. For these visitors the page is frozen. The only way out is a new address. So use long lives only for names with a fingerprint, and test a new label with a short life first.</p>
<h3>Deleting at the origin does not delete it from the world</h3>
<p>When something must disappear, for example a private photo, it is not enough to delete it on your server. The copies at the edge live on until their time is over, and so do the ones in browsers. Delete it, purge it, and check from several places that it is gone. If this may be needed by law, plan for it from the start with a short life and a tag for each person.</p>
<p>The heart of this lesson: give new content a new name, change the page last, and use a purge for the few things whose name must stay.</p>
''', kw=['purge', 'cache tags', 'surrogate keys', 'fingerprint', 'versioned files', 'immutable', 'release order', 'soft purge'])

K.lesson('shield', 'A hundred cities, a hundred misses: the shield', f'''
<h3>The regional warehouse</h3>
<p>The cake is now sold in a hundred shops. Each shop orders by itself when its shelf is empty. On the day of a new recipe all shelves are cleared, and a hundred orders arrive in Mumbai within an hour, all for the same cake. The baker is back where she started. So she rents one warehouse in the middle. The shops order from the warehouse, and only the warehouse orders from her. For each new recipe she gets a single order.</p>
<p>The warehouse is called an origin shield, or the upper tier of a tiered cache. The shops are the edge locations. In one respect the warehouse is not free. A cake that goes through it travels a longer way for the first customer.</p>
<h3>Why more cities make the hit rate worse</h3>
<p>It is natural to think that more locations are always better. Look at a page that is read once per second and may be kept for 60 seconds. In one location there are 60 readers in the life of a copy. One is a miss and 59 are hits, 98 percent. Spread the same readers over a hundred cities. Now each city gets a reader only every 100 seconds on average, and the copy lives for 60. Most of the readers find an empty or old shelf. We moved closer to the people and lost most of the hits.</p>
<p>For very popular things it does not matter, since every city is busy enough. It hurts for the long tail, the many pages that are read now and then. And for most sites most pages belong there.</p>
<h3>Two rows of shelves</h3>
<p>With a shield, a city that has no copy does not go to the origin. It asks the shield, which collects the readers of all cities. One reader per second is plenty for the shield. It keeps a warm copy, and the origin hears one question a minute. The reader in the far city waits for the way to the shield, which is long, and then gets a good answer without the work at the origin.</p>
<p>In the animation twenty readers in twelve cities want the same page. Play it without a shield and count how often the origin is asked. Then add the shield. At last let a new version empty all shelves.</p>
{viz('sdcdntier')}
<p>Without the shield the origin was asked ten times, once for each city that had a reader. With it, one time. In the last example a purge came after 15 readers, and every city had to start again, so the origin was asked 18 times by 36 readers. This is what a release looks like from the point of view of the origin. A site with a few hundred locations and a thousand pages can produce hundreds of thousands of questions in the minutes after a full purge.</p>
<h3>An hour with a hundred cities</h3>
<p>The next program lets readers arrive for one hour, 1, 10 or 100 per second, in random cities. The copy lives for 60 seconds. It counts the hits at the edge and the questions at the origin, with and without a shield.</p>
{real('tiers', TIERS, {8: 'For each city the second at which it got its copy.', 15: 'A fresh copy in this city.', 18: 'The shield has a fresh copy and fills the city.', 21: 'Only here the origin has to work.'},
       why='It simulates several hundred thousand readers.', needs=())}
<p>With 1 reader per second only 37 percent found a copy in their city, although the page is not rare at all. The origin was asked 2,262 times. With 100 readers per second the hit rate at the edge is a proud 98 percent, and the origin had even more to do, 6,000 questions. That is the largest possible number: 100 cities × 60 lives in an hour. Behind the shield it was 60 in all three cases, one for each minute, no matter how many readers there were.</p>
<p>So the load of the origin without a shield grows with the number of cities, and with a shield it depends only on the life of the copy. If you change CITIES to 300, the middle column can triple, and the last one stays.</p>
{fx('Questions at the origin per hour for one page', '<p>without a shield: at most cities × 3,600 ÷ life. With a shield: 3,600 ÷ life.</p>', 'Multiply by the number of pages.')}
<h3>Many readers, one question</h3>
<p>Inside one location the stampede from the last chapter waits as well. A thousand people in one city want the new page in the same second, and it is not there. A good edge sends one question to the origin and lets the other 999 wait for the same answer. This is request coalescing, also called request collapsing. It has one enemy. If the edge collapses requests and the answer turns out to be private, it must not be given to the others. Then the 999 have waited for nothing and go one after another. So mark private pages clearly, and tell the edge not to collapse them.</p>
<h3>Where the shield should stand</h3>
<p>Put it close to the origin and not close to the readers. The way from the shield to the origin is travelled for every real miss, and the origin may need several questions for one page. A shield that is next door makes these short. The long way, from the city to the shield, is travelled once over a warm connection.</p>
<p>The price is one more stop for every miss at the edge, some extra fees with many providers, and a second row of old copies. The ages add up. If a city takes a copy from the shield that is already 50 seconds old and keeps it for 60 more, the reader may see a page that is 110 seconds old. A correct cache subtracts the Age header, and then the total stays at 60. Look at the Age header to see whether yours does.</p>
{field('tiers', [
    ['The edge reports 98 percent hits and the origin is overloaded', 'Many cities miss separately. Turn on the shield and look at the hit rate of the origin side'],
    ['After each release the origin has a peak', 'A full purge emptied all cities. Purge by tag, use a soft purge, and let the shield collect the questions'],
    ['One slow page blocks many visitors', 'The edge collapses requests for a page that turns out to be private. Mark it so that it is passed through'],
    ['Pages are older than the allowed time', 'Ages add up over two tiers. Check that the inner cache respects the Age header']])}
<h3>The hit rate has two meanings</h3>
<p>People compare hit rates as if there were only one. The share of requests that are answered at the edge tells you how the readers feel. The share of bytes tells you about your bill, and one large video can change it completely. And the number of questions that reach the origin tells you whether your server survives. A site can be excellent in the first and bad in the third, as the program showed. Always ask which of the three is meant.</p>
<p>Keep this picture: the edge is there for the readers, the shield is there for the origin.</p>
''', kw=['origin shield', 'tiered cache', 'upper tier', 'long tail', 'request collapsing', 'coalescing', 'hit ratio', 'origin offload'])

K.lesson('compute', 'Running code at the edge', f'''
<h3>The shopkeeper learns to bake a little</h3>
<p>So far the small shop only sells what the bakery sends. But some wishes are tiny. A customer wants her name on the cake. It would be silly to send the cake back to Mumbai for this. So the shopkeeper gets a small tube of icing and a page of instructions. He can write names. He still cannot bake, because he has no oven, no flour and no list of customers.</p>
<p>That is edge computing. The CDN runs small programs of yours in all its locations, before or after it looks for a copy. The icing is a little logic: read a header, change an address, check a signature, put two parts together. The missing oven is the important part of the picture. The program stands close to the user and far away from your database.</p>
<h3>What it is good for</h3>
<p>Think of decisions that need only the request itself, or a small amount of data that changes seldom. Send visitors from a country to the right language. Give 5 percent of the visitors the new design, always the same ones, by hashing their id. Check whether a login token is signed correctly and turn away false ones before they travel around the world. Remove tracking parameters to clean the cache key. Choose the picture size for a phone. Put the name of the visitor into a page that is otherwise the same for all.</p>
<p>Each of these used to need a trip to the origin of perhaps 170 ms. Now it takes a few milliseconds near the user.</p>
<h3>How a hundred cities can hold a thousand programs</h3>
<p>If each customer of a CDN had a virtual machine in each city, the machines would be full of idle programs. So the providers needed something smaller. One way is the isolate. It comes from the browser, where each tab must run foreign code without seeing the other tabs. One running process holds many isolates, and each has its own variables and cannot look into another. Starting one is much faster than starting a machine or a container. Cloudflare says about a hundred times faster than a Node process in a container, with a tenth of the memory.</p>
<p>The price is a list of limits. There is a small amount of memory and of processor time for each request. There is no local disk. Not every library works. And a program may be removed at any time and started somewhere else, so nothing that you keep in a variable is safe.</p>
<h3>The database is still far away</h3>
<p>Now the trap in which many teams have fallen. They move their whole page to the edge because the edge is fast. The page needs five queries, one after another. The program runs in Sydney, and the database is in Frankfurt with a round trip of 280 ms. Five queries are 5 × 280 = 1,400 ms. When the program ran next to the database, the visitor paid 280 ms once and the five queries took 5 ms. The program came closer to the user and moved away from its data, and it asks its data more often than the user asks it.</p>
{fx('Where should the code run', '<p>time = trips to the user × distance to the user + trips to the data × distance to the data</p>', 'Put the code next to the partner with whom it talks more often.', key=True)}
<p>There are three ways to live with this. Keep only code at the edge that needs no database. Or ask your origin one single question that brings everything back at once. Or bring data to the edge, too. CDNs offer simple key and value stores that are copied to all cities.</p>
<h3>Data at the edge, and who may write it</h3>
<p>Copies in a hundred cities are easy to read and hard to change. If a write in Sydney had to be confirmed by all other cities before it counts, it would take as long as the slowest way. So these stores let the change trickle out, and for some seconds, sometimes for a minute, cities disagree. For a list of blocked addresses, for settings, or for a switch that turns a feature on, this is fine. For a bank balance or the last ticket it is not.</p>
<p>If something must be exact, give each thing a home, one single place where all changes to it pass. A shopping basket can live in the city where the customer is. Two people who edit the same document must meet in one place, and one of them will have a longer way. You will see these choices again in the chapters on replication and on consistency. The edge does not remove them. It makes them visible.</p>
{versus('Where to put which work', ['Work', 'Edge', 'Origin'], [
    ['Redirects, headers, cleaning of keys', 'Yes', 'Only if there is no edge'],
    ['Checking the signature of a token', 'Yes', 'Again for important actions'],
    ['Showing a page made of cached parts', 'Yes', 'It delivers the parts'],
    ['Five queries that depend on each other', 'No', 'Yes, next to the database'],
    ['Payment, stock, booking', 'No', 'Yes, with one source of truth']],
    'Decide by the number of trips. Code that talks to the user belongs to the user, and code that talks to the data belongs to the data.')}
<p>Or shorter in words: begin with an empty edge program. Move a piece of work there only when you can say which trip it saves. Most sites need less than two hundred lines of code at the edge, and those lines save most of the trips.</p>
<h3>Security at the door</h3>
<p>Since all traffic passes here, the edge is also a good place for protection. It can hold back floods, limit the number of requests of one address, and compare each request with patterns of known attacks. The last part is called a web application firewall, a WAF. It stops many simple attacks before they reach you, and it is a second wall and not the first. A program that puts text from the user into a database query without care stays broken behind any firewall.</p>
<p>A token that was checked at the edge must arrive at the origin in a form that the origin can trust. If the origin believes a header like X-User: 17, then anybody who reaches the origin directly can be user 17. So the origin accepts only connections from the CDN and checks the signature itself for everything that matters.</p>
<h3>The edge is not the cloud, only nearer</h3>
<p>It is easy to believe that sooner or later everything will run at the edge. But a program is only as near as the thing it waits for. A page needs data, data needs one place where it is true, and that place is somewhere. The edge is a wonderful doorman, a good painter of names, and a poor bookkeeper.</p>
<p>Carry away: count the trips to the user and the trips to the data, and put the code where the sum is smaller.</p>
''', kw=['edge computing', 'isolates', 'edge functions', 'WAF', 'key value store at the edge', 'data locality', 'A/B test', 'cold start'])

K.lesson('fail', 'When the edge itself breaks', f'''
<h3>The key that opens every shop</h3>
<p>The chain of a hundred shops has one more secret. All of them have the same lock, and the head office can change all locks from its desk in a second. It is very practical. One day the office sends out a new lock with a small mistake, and one second later no customer in the world can enter any shop. Ninety nine shops could not help the hundredth, because they were never independent. They only looked like it.</p>
<p>A CDN has hundreds of locations, and one of them can burn down without anybody noticing. The network sends the users to the next. But all of them run the same program with the same rules, and new rules reach them all within seconds. This is the shared cause from the chapter on availability. Two real days show what it means.</p>
{story('One pattern stops the processors of a whole network', '2 July 2019, Cloudflare', '<p>At 13:42 UTC a new rule for the firewall was sent out. It contained a search pattern that should find dangerous scripts. Rules were pushed to all locations at once within seconds, unlike normal software, which first went to a few places. The rule was even in a test mode in which it should block nothing. But the pattern made the processors work so hard that every machine that served web pages reached its limit. Visitors all over the world saw error pages, and Cloudflare lost about 80 percent of its traffic. Three minutes after the start the first alarm came. At 14:07 the team switched off the whole firewall for the world, and at 14:09 the traffic was normal again, after 27 minutes. A protection against rules that use too much processor time had been removed by mistake some weeks earlier.</p>', 'https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/')}
<h3>How a line of text can stop a processor</h3>
<p>The heart of the pattern was <code>.*(?:.*=.*)</code>. The dot with the star means any number of any letters. So the pattern says: any letters, again any letters, then an equals sign, then any letters. A person sees that the first two parts say the same thing twice. A machine of the common kind tries out every way to share the letters between them.</p>
<p>It works like this. The first star takes the whole text. Then no equals sign is left, so it gives back one letter and tries again. For each position of the first star, the second one also tries every length. For a text of 20 letters without an equals sign this makes about 20 × 20 ÷ 2 pairs, and all of this starts anew at every letter of the text. The next program counts the steps of such a machine. It writes a star for any letters, so our pattern is <code>**=*</code>.</p>
{real('regex', REGEX, {7: 'Every attempt to continue counts as one step.', 11: 'A star tries the longest piece first and then shorter ones. This is backtracking.', 17: 'And all of it again from each place in the text.', 25: 'The same meaning with one star less.'},
       why='It counts many thousand steps.', needs=())}
<p>Look at the last column, where the equals sign is missing. With 40 letters it takes 13,243 steps and with 80 letters 95,283. Twice the text means about seven times the work. A normal request has hundreds or thousands of letters. The pattern with only one star finds exactly the same texts and needs 3,402 steps. And the simple question whether there is an equals sign in the text needs 80. The rule was not wrong in what it found. It was wrong in how long it needed when it found nothing, and this happens for almost all honest requests. There are engines for such patterns that never go back and whose work grows evenly with the text. Cloudflare moved to one of those.</p>
{story('A valid setting that woke up an old bug', '8 June 2021, Fastly', '<p>On 12 May Fastly had delivered new software that contained an unknown bug. Nothing happened for almost four weeks. On 8 June one customer changed a setting. The change was allowed and correct, and it met exactly the conditions of the bug. At 09:47 UTC 85 percent of the network began to return errors. The monitoring noticed it within one minute. At 10:27 the engineers had found the setting, from 10:36 on the services came back, and within 49 minutes 95 percent of the network worked as normal. Fastly said that it should have expected such a case, although the conditions were special.</p>', 'https://www.fastly.com/blog/summary-of-june-8-outage')}
<h3>What both days have in common</h3>
<p>Neither of them began with broken hardware, and neither with an attack. A small change reached every machine at the same moment. In one case it was a rule, in the other the setting of a customer, and both were thought to be harmless because they were not program code. Take this sentence with you: a change of a setting is a release. It deserves the same small steps. First one location, then a few, then a tenth, and time in between to look.</p>
<p>The second thing is the way out. Cloudflare had a switch that turned off the whole firewall. That is a great thing to have, and the engineers still lost minutes, partly because their own tools stood behind the same network and they could not sign in as usual. The way to repair a system must not lead through the system.</p>
<h3>What you can do as a customer</h3>
<p>You cannot repair your CDN. You can decide how much of your site depends on it. Start with the cheap things. Keep the DNS of your site with a second company, or at least where you can still reach it when the CDN is down. Write down how to send the traffic around the CDN directly to your origin, and think about whether the origin could carry it. With a hit rate of 95 percent it cannot, it would get twenty times its load. But perhaps it could carry the checkout and nothing else.</p>
<p>A second CDN is the strong answer. DNS sends a part of the visitors to each, and if one fails, all go to the other. It costs a lot in work. You must keep two sets of rules equal, purge in two places, and use only functions that both have. A shop with a million in sales per hour will do it. For most others an outage of half an hour once in some years is cheaper than the second system. It is a sum, as in the chapter on requirements, and you should do it before the outage and not during it.</p>
{field('the edge as a dependency', [
    ['The whole site shows errors and your servers are idle', 'Look at the status page of the CDN and test the origin directly. Do not start changing your own code'],
    ['You cannot reach your own admin page either', 'It is behind the same CDN. Give your tools a second way in'],
    ['A new edge rule breaks one country', 'Roll out rules in steps and keep the last version one click away'],
    ['The origin falls over when the CDN is bypassed', 'Limit what goes around it: only checkout and login, pages from old copies']])}
{setup('Tools for looking at caches', [
    ('Every system', 'curl is enough: <code>curl -sI https://example.com</code> shows only the headers. On Windows PowerShell write <code>curl.exe</code>.'),
    ('In the browser', 'Open the developer tools with F12, choose Network, load a page and add the columns for size and Cache-Control. The words memory cache and disk cache mark browser hits.'),
    ('Your own edge', 'On Linux or WSL <code>sudo apt install nginx</code>, on macOS <code>brew install nginx</code>. The directives proxy_cache_path and proxy_cache turn it into a caching edge.')])}
{lab('Read the labels of the web', 'Choose three sites you use. For each one look at the headers of the front page, of one script and of one picture. Write down Cache-Control, Age, ETag and any header with the word cache in its name. Load the script twice and see whether Age grows. Then download cdn.py, change max-age to 5 and add stale-while-revalidate: the edge should answer at once with the old copy and renew it in a thread. Print BEHIND in X-Cache when it does. At last add a second path that differs by language and make the key right.')}
{ladder(
    '<p>A CDN keeps copies near the people, so pages do not have to travel around the world each time.</p>',
    '<p>The origin writes a label, Cache-Control. The edge obeys it. The key must contain what changes the answer. New content gets a new name.</p>',
    '<p>Tiers turn cities × lives into lives alone. Soft purges and stale copies protect the origin. Edge code belongs where the sum of trips is smallest.</p>',
    '<p>Edge networks remove independent failures and leave correlated ones: configuration that spreads globally in seconds. Staged rollout, bounded work per request and recovery paths outside the network decide the real availability.</p>')}
{grow('Give each file of a small site the right label and check it with curl.', 'Find the ten addresses with the most misses on a real site and repair their keys.', 'Write a plan for the hour in which your CDN is down, with the sum that says whether a second one pays.')}
<h3>Many locations are not many systems</h3>
<p>A map with three hundred dots looks like three hundred chances to survive. For fire, floods and broken cables that is true. For a wrong rule it is one single system with three hundred windows. When a provider tells you about its locations, ask how a change travels between them.</p>
<p>The last word of this chapter: treat every rule as a release, bound the work of each request, and know what your site can do without its edge.</p>
''', kw=['Cloudflare 2019', 'Fastly 2021', 'regular expression', 'backtracking', 'staged rollout', 'multi CDN', 'configuration change', 'correlated failure'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Distance</b>: light needs 1 ms for 200 km. Three trips around the world cost half a second, and only a nearer copy helps.',
    '<b>Labels</b>: max-age, no-cache with a tag, no-store for private pages, and the two stale words for renewals and outages.',
    '<b>Keys</b>: everything that changes the answer, nothing else. A wrong hit is worse than a miss.',
    '<b>Changes</b>: a new name for new content, the page last, and a purge by tag for the rest.',
    '<b>Shield</b>: without it the origin is asked once per city and life, with it once per life.',
    '<b>Edge code</b>: put code next to the partner it talks to more often.',
    '<b>Failure</b>: many cities share one configuration. Roll out rules in steps.'],
    'Next: Object and blob storage, where the pictures and videos behind the CDN really live.')}
{files('Two tasks: read a Cache-Control header like an edge server, and build a clean cache key.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the origin of a CDN?', ['The first city that got a server', 'Your own server, where the true version of the content lives', 'The browser of the user', 'The DNS server'], 1, 'The bakery with the oven.', 'The edge keeps copies, and the origin has the original. The browser is the last cache on the way. DNS only helps to find the nearest location.')
K.quiz('e', 'A user on another continent waits 500 ms for the first byte, and the server needs 5 ms. What helps most?', ['A faster processor', 'A copy or at least a connection point near the user', 'More memory in the database', 'A new programming language'], 1, 'Look at where the time goes.', '495 of 500 ms are travel. Only a shorter way or fewer trips can reduce it. The other three answers can win back at most a part of the 5 ms.')
K.quiz('e', 'What does Cache-Control: no-cache mean?', ['Do not store the answer', 'Store it, but ask the origin before each use', 'Store it for one day', 'Only the CDN may store it'], 1, 'The name is misleading.', 'The copy may be kept, and it must be confirmed each time, often with a small 304. Forbidding storage is the job of no-store, and the two are confused all the time.')
K.quiz('e', 'What does status 304 save?', ['The round trip', 'The transfer of the content, because the copy is still right', 'The DNS lookup', 'The encryption'], 1, 'Not modified.', 'The question still travels to the origin and back, so the trip is not saved. But the answer has no body. For a file of 2 MB this is nearly everything.')
K.quiz('m', 'A file is called app.0fed5b73.js, and the middle part is a hash of its content. Which label fits?', ['no-store', 'max-age=60', 'max-age=31536000, immutable', 'private'], 2, 'Think about whether the content under this name can ever change.', 'New content gets a new name, so this name is always right and may be kept for a year. 60 seconds would be safe and wasteful. no-store and private give away the best case for caching.')
K.quiz('m', 'The page depends on the language header, and the cache key is only the address. What happens?', ['Nothing', 'The first visitor decides which language the others get', 'The cache is never used', 'The origin gets more requests'], 1, 'Coats under the label coat.', 'The first answer is stored under the address and is given to everybody. It looks like a very good hit rate, and it is wrong. The origin gets fewer requests, which is why nobody looks for the mistake there.')
K.quiz('m', 'Which order is right for a release with fingerprinted files?', ['First the page, then the files', 'First the files, then the page, and the old files stay for some days', 'Delete the old files, then upload the new ones', 'The order does not matter'], 1, 'The page asks for the files.', 'The page points to the files, so they must exist before it does. Old pages are still open somewhere and need the old files. With the page first, visitors get errors 404, and an edge may even store them.')
K.quiz('m', 'A page lives 60 seconds and is read by 200 people per second in 100 cities. About how often per hour is the origin asked with a shield?', ['60 times', '6,000 times', '720,000 times', 'Once'], 0, 'One question for each life.', '3,600 ÷ 60 = 60. 6,000 is the number without a shield, 100 cities × 60. 720,000 is the number of readers. Once would need a copy that lives for an hour.')
K.quiz('h', 'A program at the edge makes six queries, one after another, to a database that is 150 ms away. Before, it ran next to the database, and the user was 150 ms away. What happened to the speed?', ['It got better, since the edge is nearer', 'It got worse, from about 150 ms to about 900 ms', 'It stayed the same', 'It depends on the cache key'], 1, 'Count the trips on each side.', 'Six trips to the data now take 6 × 150 = 900 ms, against one trip to the user before. The edge is nearer to the user, and this is the tempting thought, but the program talks more to its data.')
K.quiz('h', 'What do the outages of Cloudflare in 2019 and Fastly in 2021 have in common?', ['An attack', 'A small change of a rule or setting took effect everywhere at once', 'A broken cable', 'A full disk'], 1, 'Neither was new program code on that day.', 'In one case a firewall rule went to all locations in seconds, in the other a valid customer setting met a hidden bug. Cables and disks fail in one place, and for that the many locations are a good protection.')
K.quiz('h', 'A link such as /account/photo.css returns the account page of the person who is signed in. The CDN stores files by their ending. What is the danger?', ['The page looks ugly', 'The private page is stored as a public file, and others can fetch it', 'The CDN refuses the request', 'The style sheet is loaded twice'], 1, 'Two machines read the same address differently.', 'This is web cache deception. The CDN trusts the ending and the origin ignores it. The defence is to store only what the origin marks as public, and to answer unknown addresses with 404.')
K.quiz('x', 'You empty the whole CDN after a mistake on one page. Minutes later the origin fails. Why?', ['The purge deleted the origin', 'The hit rate fell to zero everywhere, and the origin got many times its normal load', 'The DNS entry was lost', 'The ETags were wrong'], 1, 'Think of the miss rate before and after.', 'With 95 percent hits the origin was built for 5 percent of the traffic, and now it gets all of it. Purging one tag, or marking copies as stale, would have repaired the page without this. ETags would even make the refill cheaper.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'A user is 8,000 km from the server. Light in glass covers 200 km per ms. What is the smallest possible round trip in ms?', '80', 'There and back.', ['There and back: 2 × 8,000 = 16,000 km.', 'Divide by 200 km per ms.', eq('16,000 ÷ 200 = 80 ms')], check=80)
K.calc('e', 'A site sends 40 TB a day. The CDN answers 92 percent of the bytes. How many TB does the origin still send?', '3.2', 'Take the rest.', ['Share of the origin: 100 − 92 = 8 percent.', '40 × 0.08.', eq('3.2 TB')], check=3.2)
K.calc('m', 'A page may be kept for 30 seconds. The CDN has 200 busy cities and no shield. How many questions per hour reach the origin at most?', '24000', 'Lives per hour times cities.', ['Lives per hour: 3,600 ÷ 30 = 120.', 'Each city asks once per life.', eq('200 × 120 = 24,000')], check=24000)
K.calc('m', 'A key contains 5 languages, 4 screen sizes and 2 kinds of compression. How many copies of one page can exist in 50 cities?', '2000', 'Multiply everything.', ['Forms of the page: 5 × 4 × 2 = 40.', 'Each city may have all of them.', eq('40 × 50 = 2,000')], check=2000)
K.calc('m', 'A visitor needs 3 round trips of 180 ms to the origin. With a CDN he needs 3 round trips of 10 ms to the edge, and the edge needs one of 180 ms to the origin, because the page may not be cached. How many ms does he save?', '330', 'Add up both ways.', ['Without: 3 × 180 = 540 ms.', 'With: 3 × 10 + 180 = 210 ms.', eq('540 − 210 = 330 ms')], check=330)
K.calc('h', 'A shield hands out a copy that is 40 seconds old. The city ignores the Age header and keeps it for 60 seconds. How old can the page be in seconds when a reader sees it?', '100', 'The ages add up.', ['Age when it arrives: 40 seconds.', 'It is kept for 60 more.', eq('40 + 60 = 100 seconds')], check=100)
K.calc('h', 'A program needs 1 trip to the user and 4 trips to the database. The user is 160 ms from the database. How many ms are lost by moving it from the database side to the user side?', '480', 'Compare one trip with four.', ['Next to the database: 1 × 160 = 160 ms.', 'Next to the user: 4 × 160 = 640 ms.', eq('640 − 160 = 480 ms')], check=480)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('cachecontrol', 'm', 'Read the label like an edge server',
         '<p>Write <code>edge_ttl(header)</code>. header is the text of a Cache-Control header. Return the number of seconds for which a shared cache may keep the answer without asking. The rules: if private, no-store or no-cache is present, return 0. Otherwise s-maxage counts if it is present, then max-age. If neither is present, return 0. Upper and lower case and spaces around the commas do not matter.</p>',
         '''
def edge_ttl(header):
    # your code here
    return -1
''', [("edge_ttl('public, max-age=10, s-maxage=60')", 60), ("edge_ttl('Max-Age=300')", 300), ("edge_ttl('private, max-age=600')", 0), ("edge_ttl('max-age=60, no-cache')", 0), ("edge_ttl('')", 0)],
         '''
def edge_ttl(header):
    words = {}
    for part in header.lower().split(","):
        name, _, value = part.strip().partition("=")
        words[name] = value
    if "private" in words or "no-store" in words or "no-cache" in words:
        return 0
    for name in ("s-maxage", "max-age"):
        if name in words:
            return int(words[name])
    return 0
''', 'Turn the header into a dictionary first.', '<p>The third test is the important one. The age of 600 is meant for the browser of one person, and private keeps it off the shared shelf. A program that only searches for max-age would store a private page for ten minutes. Returning 0 for an empty header is stricter than the standard, which lets a cache choose a time itself, and for your own edge strict is the better habit.</p>')
K.assign('cleankey', 'm', 'Build a clean cache key',
         '<p>Write <code>cache_key(path, params, language, allowed)</code>. params is a list of pairs <code>(name, value)</code> in the order of the address. Keep only the names that are in the list allowed. Sort the pairs. language is the text that the browser sent, such as <code>de-AT,de</code>. Use only its first two letters in lower case, and use <code>en</code> if they are not de, fr or en. Return the text <code>path?name=value&amp;name=value|language</code>. Without parameters leave out the question mark.</p>',
         '''
def cache_key(path, params, language, allowed):
    # your code here
    return ""
''', [("cache_key('/shoes', [('size', '42'), ('utm', 'mail'), ('color', 'red')], 'de-AT,de', ['size', 'color'])", '/shoes?color=red&size=42|de'), ("cache_key('/shoes', [('utm', 'x')], 'EN-us', ['size'])", '/shoes|en'), ("cache_key('/', [], 'ja', [])", '/|en')],
         '''
def cache_key(path, params, language, allowed):
    kept = sorted((n, v) for n, v in params if n in allowed)
    query = "&".join(n + "=" + v for n, v in kept)
    lang = language[:2].lower()
    if lang not in ("de", "fr", "en"):
        lang = "en"
    return path + ("?" + query if query else "") + "|" + lang
''', 'A list of allowed names is safer than a list of forbidden ones.', '<p>With a list of allowed names a new tracking parameter is ignored by itself. With a list of forbidden ones it destroys the hit rate until somebody notices. But be careful: if a developer adds a parameter that does change the page and forgets the list, visitors get the wrong page. So the list belongs next to the code of the route, and the origin should not see parameters that are not on it.</p>')

K.must('Distance', 'Smallest round trip = 2 × km ÷ 200 ms. A new secure connection needs about three of them before the first byte.')
K.must('Cache-Control', 'max-age for freshness, s-maxage for shared caches, no-cache means ask first, no-store means never keep, private means browser only.')
K.must('Cache key', 'It contains everything that changes the answer and nothing else. Pages for one person are never stored in a shared cache.')
K.must('New name', 'Files with a hash in the name live for a year. The HTML page is checked each time. Files first, page last.')
K.must('Shield', 'Questions per hour: cities × 3,600 ÷ life without a shield, 3,600 ÷ life with one.')

T = K.topic(
    slug='sd-cdn-edge', topic='sd-cdn-edge', step=(1, 'In front of the servers', 'sd-b1', 'Load balancers, caches, the edge and object storage: the parts that carry most of the traffic of a large site.', 'Intermediate'),
    title='CDNs and the edge', short='CDN and edge', badge='2.3', minutes=115,
    lead='Copies of your site in hundreds of cities. Why distance cannot be repaired, how Cache-Control tells every cache what to do, what belongs into a cache key, how to change something that is already everywhere, why the origin needs a shield, which code should run at the edge, and two days on which the edge itself broke.',
    desc='CDN, edge location, origin, Cache-Control, max-age, s-maxage, no-cache, no-store, ETag, 304, stale-while-revalidate, stale-if-error, cache key, Vary, purge, cache tags, fingerprint, origin shield, tiered cache, edge computing, isolates, Cloudflare outage 2019, Fastly outage 2021',
    summary='From the speed of light to the shield: labels, keys, purges, tiers, edge code and the outages of 2019 and 2021, with a working edge server.',
    keywords=['CDN', 'edge', 'Cache-Control', 'ETag', 'cache key', 'purge', 'origin shield', 'edge computing'],
    recap='<p>Bring copies near the user, label every answer, keep the key exact, give new content a new name, and treat each rule as a release.</p>',
    added='2026-12-25')
