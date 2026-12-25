# Building blocks 2.6: rate limiting. Checked against "Scaling your API with rate limiters" (Paul Tarjan, Stripe, 30 March
# 2017: four limiters, millions of refusals a month mostly from test scripts, 20 open requests as an example, fail open,
# dark launch), "How we built rate limiting capable of scaling to millions of domains" (Cloudflare, 7 June 2017: two
# counters, 42 x 0.75 + 18 = 49.5, 0.003 percent wrong of 400 million requests from 270,000 sources), RFC 6585 section 4
# (429, Retry-After, not stored by caches), draft-ietf-httpapi-ratelimit-headers-12 (20 November 2026, still a draft: the
# listing uses the syntax of its appendix A.1.3), the Redis page on scripting (atomic, blocks the server, KEYS declared,
# TIME allowed before writes since effects replication became the default in 5.0), "Rate limiting, cells and GCRA"
# (brandur.org: ATM, cells), the nginx module limit_req (leaky bucket, burst, nodelay), Google SRE book chapter 21 (client
# side throttling with factor 2 over two minutes, four classes), "Using load shedding to avoid overload" (Amazon Builders'
# Library: goodput, health checks first) and the Google Cloud incident report of 12 June 2025 (Service Control). The
# programs ran on redis-server 7.0.15. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-rate-limiting')
K = Kit()
STEP = (2, 'Behind and around the servers', 'sd-b2', 'Queues, rate limits and search: how to do work later, how to say no in time and how to find one thing among millions.', 'Intermediate')

K.code('windows', r'''
# The same requests under three rules. The limit is 5 requests per 60 seconds.
LIMIT, WINDOW = 5, 60
arrivals = [50, 52, 54, 56, 58, 61, 63, 65, 67, 69, 112, 118]      # seconds

def fixed(t, state):
    slot = t // WINDOW                                  # the number of the current minute
    state[slot] = state.get(slot, 0) + 1
    return state[slot] <= LIMIT

def log(t, state):
    times = state.setdefault("times", [])
    while times and times[0] <= t - WINDOW:             # forget what is older than 60 seconds
        times.pop(0)
    if len(times) < LIMIT:
        times.append(t)
        return True
    return False

def two_counters(t, state):
    slot, inside = divmod(t, WINDOW)
    share = (WINDOW - inside) / WINDOW                  # how much of the last minute still counts
    estimate = state.get(slot - 1, 0) * share + state.get(slot, 0)
    if estimate < LIMIT:
        state[slot] = state.get(slot, 0) + 1
        return True
    return False

print("second       ", *(f"{t:3d}" for t in arrivals))
for rule in (fixed, log, two_counters):
    state = {}
    print(f"{rule.__name__:13s}", *("  +" if rule(t, state) else "  ." for t in arrivals))
''')

K.code('bucket', r'''
# A token bucket without a clock that ticks. The tokens are worked out when a request comes.
class Bucket:
    def __init__(self, size, per_second):
        self.size, self.rate = size, per_second
        self.tokens, self.last = size, 0.0              # a new customer starts with a full bucket

    def allow(self, now):
        gained = (now - self.last) * self.rate
        self.tokens = min(self.size, self.tokens + gained)   # never more than the bucket can hold
        self.last = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

bucket = Bucket(size=4, per_second=0.5)
for now in (0, 0, 0, 0, 0, 1, 2, 2.5, 4, 20, 20):
    ok = bucket.allow(now)
    print(f"second {now:4}: {'yes' if ok else 'no '}   {bucket.tokens:.2f} tokens left")
''')

K.code('gcra', r'''
# GCRA: the same decisions as a token bucket, with one number instead of two.
import random

STEP, SIZE = 2000, 4                      # one request every 2,000 ms, and up to 4 at once

def bucket(now, s):
    tokens, last = s.get("b", (SIZE * STEP, 0))         # counted in ms, so that nothing is rounded
    tokens = min(SIZE * STEP, tokens + now - last)
    ok = tokens >= STEP
    s["b"] = (tokens - STEP if ok else tokens, now)
    return ok

def gcra(now, s):
    due = max(s.get("due", 0), now)                     # when the next request would come at an even pace
    ok = due - now <= (SIZE - 1) * STEP                 # how far ahead of the pace may somebody be
    if ok:
        s["due"] = due + STEP
    return ok

random.seed(8)
now, state, yes, same = 0, {}, 0, 0
for _ in range(100):
    now += random.randrange(2600)
    a, b = bucket(now, state), gcra(now, state)
    yes += a
    same += a == b
print("allowed", yes, "of 100, equal decisions:", same)
''', long=True)

K.code('shed', r'''
# A server that can do 100 requests per second. Three kinds of requests, and the load grows.
CAPACITY = 100
kinds = [("pay", 20), ("browse", 50), ("report", 30)]          # requests per second on a normal day

def blind(load):
    total = sum(n for _, n in load)
    share = min(1, CAPACITY / total)                            # everybody loses the same part
    return [round(n * share) for _, n in load]

def by_importance(load):
    left, served = CAPACITY, []
    for _, n in load:                                           # the list is sorted, the most important first
        now = min(n, left)
        served.append(now)
        left -= now
    return served

print("load   wanted pay/browse/report   refuse blindly   refuse the least important")
for times in (1, 1.5, 2, 4):
    load = [(kind, round(n * times)) for kind, n in kinds]
    wanted = [n for _, n in load]
    print(f"x{times:<4}  {str(wanted):26s} {str(blind(load)):16s} {by_importance(load)}")
''')

RACE = r'''
# 20 requests of one customer arrive on many app servers in the same moment. The limit is 10.
import os
import threading

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
LIMIT, CROWD = 10, 20
together = threading.Barrier(CROWD)


def look_then_write(key):
    count = int(r.get(key) or 0)
    together.wait()                       # the unlucky moment: everybody has looked, nobody has written
    if count >= LIMIT:
        return False
    r.set(key, count + 1, ex=60)
    return True


def one_step(key):
    count = r.incr(key)                   # Redis adds and answers in one step
    together.wait()
    if count == 1:
        r.expire(key, 60)
    return count <= LIMIT


def crowd(rule):
    answers = []
    team = [threading.Thread(target=lambda: answers.append(rule(rule.__name__))) for _ in range(CROWD)]
    for t in team:
        t.start()
    for t in team:
        t.join()
    print(f"{rule.__name__:16s} allowed {sum(answers):2d} of {CROWD}, the counter in Redis says {r.get(rule.__name__)}")


crowd(look_then_write)
crowd(one_step)
'''

LUA = r'''
# A token bucket that all app servers share. The whole decision runs inside Redis.
import os
import threading
import time

import redis

URL = os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0")
TAKE = """
local size, rate = tonumber(ARGV[1]), tonumber(ARGV[2])
local t = redis.call('TIME')
local now = t[1] * 1000 + math.floor(t[2] / 1000)
local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
local tokens = tonumber(b[1]) or size
local at = tonumber(b[2]) or now
tokens = math.min(size, tokens + (now - at) * rate / 1000)
local wait = 0
if tokens >= 1 then
  tokens = tokens - 1
else
  wait = math.ceil((1 - tokens) * 1000 / rate)
end
redis.call('HSET', KEYS[1], 'tokens', tokens, 'at', now)
redis.call('PEXPIRE', KEYS[1], math.ceil(size * 1000 / rate))
return {wait == 0 and 1 or 0, math.floor(tokens), wait}
"""


class AppServer:
    def __init__(self):
        self.redis = redis.from_url(URL)
        self.take = self.redis.register_script(TAKE)

    def ask(self, customer, size=20, rate=10):
        ok, left, wait_ms = self.take(keys=[f"limit:{{{customer}}}"], args=[size, rate])
        return ok, left, wait_ms


servers = [AppServer() for _ in range(3)]


def rush(n):
    """n requests of one customer, spread over the three servers, all at once"""
    answers = []
    team = [threading.Thread(target=lambda s=servers[i % 3]: answers.append(s.ask("asha"))) for i in range(n)]
    for t in team:
        t.start()
    for t in team:
        t.join()
    return sum(ok for ok, _, _ in answers)


print("a rush of 60 requests: allowed", rush(60))
print("one more:", "allowed" if servers[0].ask("asha")[0] else "refused with a waiting time")
print("another customer:", "allowed, tokens left " + str(servers[1].ask("ben")[1]))
time.sleep(1.02)
print("a second later, 60 again: allowed", rush(60))
r = servers[0].redis
print("keys in Redis:", sorted(k.decode() for k in r.keys()), " life of the key at most", 1000 * 20 // 10, "ms")
start = time.perf_counter()
for i in range(2000):
    servers[0].ask(f"user{i % 100}", size=1000, rate=1000)
print("one decision takes less than a millisecond:", (time.perf_counter() - start) / 2000 < 0.001)
'''

POLITE = r'''
# A server with a limit and two clients that each need 10 answers. One reads the waiting time, one does not.
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8000"))
SIZE, RATE = 4, 2                                        # 4 at once, then 2 per second
buckets, lock = {}, threading.Lock()


class Shop(BaseHTTPRequestHandler):
    wbufsize = -1                                        # headers and body leave together

    def do_GET(self):
        who, now = self.headers["X-Api-Key"], time.monotonic()
        with lock:
            tokens, last = buckets.get(who, (SIZE, now))
            tokens = min(SIZE, tokens + (now - last) * RATE)
            ok = tokens >= 1
            buckets[who] = (tokens - 1 if ok else tokens, now)
        self.send_response(200 if ok else 429)
        if not ok:
            seconds = (1 - tokens) / RATE
            self.send_header("Retry-After", str(int(seconds) + 1))    # whole seconds, rounded up
        body = b"here you are" if ok else b"too many requests"
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def ask(who):
    request = urllib.request.Request(f"http://127.0.0.1:{PORT}/", headers={"X-Api-Key": who})
    try:
        with urllib.request.urlopen(request) as answer:
            return answer.status, None
    except urllib.error.HTTPError as e:
        return e.code, int(e.headers["Retry-After"])


def client(who, patient):
    good = refused = 0
    start = time.monotonic()
    while good < 10:
        status, seconds = ask(who)
        if status == 200:
            good += 1
        else:
            refused += 1
            time.sleep(seconds if patient else 0.01)
    return good, refused, time.monotonic() - start


server = ThreadingHTTPServer(("127.0.0.1", PORT), Shop)
threading.Thread(target=server.serve_forever, daemon=True).start()
for who, patient in (("patient", True), ("hasty", False)):
    good, refused, seconds = client(who, patient)
    shown = refused if patient else f"more than {refused // 100 * 100}"
    print(f"{who:8s} {good} answers, refused {shown} times, finished after about {round(seconds)} s")
server.shutdown()
'''

DRILL = r'''
# Two parts of the drill: fewer trips to Redis with small loans of tokens, and what happens when Redis is gone.
import os
import time

import redis
from redis.backoff import NoBackoff
from redis.retry import Retry

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"))
LIMIT = 1000                                              # requests per minute for one customer


class Server:
    """An app server that borrows tokens in packets and spends them from its own memory."""
    def __init__(self, packet):
        self.packet, self.mine, self.trips = packet, 0, 0

    def allow(self, customer):
        if self.mine == 0:
            self.trips += 1
            taken = r.incrby(f"minute:{self.packet}:{customer}", self.packet)
            self.mine = max(0, min(self.packet, LIMIT - (taken - self.packet)))
        if self.mine > 0:
            self.mine -= 1
            return True
        return False


print("packet   allowed of 990   trips to Redis   tokens left unused in servers")
for packet in (1, 10, 100):
    fleet = [Server(packet) for _ in range(8)]
    allowed = sum(fleet[i % 8].allow("asha") for i in range(990))
    print(f"{packet:6d} {allowed:16d} {sum(s.trips for s in fleet):16d} {sum(s.mine for s in fleet):16d}")

gone = redis.Redis(port=1, socket_connect_timeout=0.05, socket_timeout=0.05, retry=Retry(NoBackoff(), 0))


def guarded(customer):
    try:
        return gone.incr(f"minute:{customer}") <= LIMIT, "decided by Redis"
    except redis.exceptions.RedisError as e:
        return True, "let through, " + type(e).__name__        # fail open, and count it for the alarm


start = time.perf_counter()
print("Redis is gone:", *guarded("asha"), "  in less than 60 ms:", time.perf_counter() - start < 0.06)
'''

REFUSAL = '''
HTTP/1.1 429 Too Many Requests
Retry-After: 12
RateLimit-Policy: "basic";q=100;w=60
RateLimit: "basic";a=0;w=12
Content-Type: application/problem+json

{"title": "Too many requests", "detail": "Your plan allows 100 requests per minute. Try again in 12 seconds."}
'''

PATH = '''
client  ->  load balancer  ->  gateway (20 of them)

gateway:   rule = rules_in_memory[plan of the key]
           ok, left, wait = redis.script(key, rule.size, rule.rate)
redis:     8 servers, the key is hashed to one of them

if not ok: 429, Retry-After, a line for the statistics
if ok:     gateway  ->  the service that does the work
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why a good service sometimes says no', f'''
<h3>The well in the village</h3>
<p>A village has one well. It gives water for everybody as long as each family takes some buckets a day. One summer a man starts to fill a swimming pool. He is not a thief, he uses the same rope and the same bucket as all others. By noon the well is dry, and thirty families have nothing to cook with. The next year the village has a rule: at most forty buckets per family and day. The rule takes nothing from normal people. They never reach forty. It only makes sure that one family cannot use up what belongs to all.</p>
<p>A rate limit is this rule. It says how many requests one customer may send in a certain time. The well is your system, with its database, its workers and the services it pays for. The families are your customers, and the man with the pool is, in most cases, not an enemy but a program with a mistake. The comparison ends where the numbers begin. A village notices the pool by noon. A script in an endless loop can send ten thousand requests before you have read this sentence.</p>
<h3>Where the flood comes from</h3>
<p>Many people think of attackers first. In daily life the reasons are more boring. A customer writes a loop that asks for an order again and again until it is ready, without a pause. A phone app has a bug and repeats a failed call for ever. A partner copies your whole catalogue every night with a hundred threads. A search engine finds a calendar page with a link to the next day and follows it to the year 9000. The payment company Stripe wrote in 2017 that its request limit had refused millions of requests in that month alone, and that most of them came from test scripts that had run away.</p>
<p>Look at what one of them can do. Your service can handle 1,000 requests per second and normally gets 300 from 5,000 customers. One script now sends 2,000 per second. Together 2,300 requests want the place of 1,000. If the server treats all requests alike, the script gets 2,000 ÷ 2,300 = 87 percent of your service, and the 5,000 honest customers share the other 13 percent. More than half of their requests fail. With a limit of 20 per second for each customer, the script gets its 20, the others get their 300, and nobody except the script notices anything.</p>
{wwh('A rate limit is a rule that allows each client only a certain number of requests in a certain time, and refuses the rest at once with a clear answer.',
     'It keeps one client from using up what belongs to all, it protects the parts behind it, it keeps bills for paid services under control and it slows down people who try out passwords.',
     'For each client the system keeps a small counter in a fast place. Each request looks at the counter and changes it in one step. If the limit is reached, the request is refused before it costs anything.')}
<h3>Who is one customer</h3>
<p>The rule needs a name for the family. This is called the key of the limit, and choosing it is harder than all the mathematics that follows.</p>
<p>The address of the sender, the IP address, is always there, even before anybody logs in. But a whole university can stand behind one address, because its network shows the outside world a single one. A limit of ten per minute would lock out a lecture hall. On the other side, a person with a new kind of address, IPv6, may own billions of them and use a new one for each request. People therefore count IPv6 by the network, for example the first 64 bits, and give addresses a generous limit.</p>
<p>The account or the API key is much better, since it names the one who is responsible. It works only after login. For the login page itself you count twice: by address, and by the account that somebody tries to open. An attacker who uses a thousand machines against one account is stopped by the second counter, and one who tries a thousand accounts from one machine by the first.</p>
<p>Real systems use several limits together. For example 20 per second for each account, 1,000 per second for each company, and 5 per minute for the expensive report. A request must pass all of them.</p>
<h3>Requests are not all equally heavy</h3>
<p>Forty buckets are forty buckets, but one request can cost a thousand times more than another. Reading one order takes a millisecond. Exporting all orders of a year takes half a minute. If both count as one, a customer who stays politely below the limit can still bring you down.</p>
<p>There are three answers. Count points and not requests, so that the export costs 200. Or give expensive calls their own small limit. Or limit how many requests of one customer may be open at the same time. This last one is called a concurrency limit, and it measures heavy requests by itself. A request that takes long keeps its place for long. Stripe uses it beside the normal one and gives 20 open requests as an example.</p>
<h3>Where to put the gate</h3>
<p>Refuse as early as you can. A request that is refused at the edge, in the CDN from an earlier chapter, never reaches your network. The gateway or the load balancer is the next good place. It sees all traffic, and one rule there protects all services behind it. What it cannot know is the meaning of a request, for example that this customer has a paid plan for ten exports per day. Such rules live in the service itself. So the coarse rules are placed outside and the fine ones inside.</p>
{table(['Place', 'What it can see', 'Good for'], [
    ['CDN or edge', 'Address, path, headers', 'Floods, scrapers, before they cost you anything'],
    ['Gateway or load balancer', 'The above and the API key', 'A limit per account for all services'],
    ['The service', 'The user, the plan, the cost of the work', 'Limits with a meaning, such as exports per day'],
    ['The client library', 'Its own requests', 'Politeness, so that the limit is never reached']])}
<p>To choose, ask what the rule must know. If the address is enough, put it at the edge. If it needs the account, put it at the gateway. Only a rule about the content of the work belongs into the service.</p>
<h3>What it costs, and how it goes wrong</h3>
<p>A limit is a decision to refuse people who may be right. If you set it from the average use, you hit your best customers first, because they use you the most. So look at the real distribution before you begin. Take the 99.9th percentile of what customers do today, and double it. Then let the limit run for some weeks without refusing anybody, and only write down whom it would have refused. This is called a dark launch, and Stripe recommends it for every new limit. You will find a cron job of your own company in that list. Everybody does.</p>
<p>A limit also does not make a large attack disappear. If ten thousand machines send ten requests each, no single one is above the limit. For this there are other tools at the edge, and the last lessons show what the server itself can do when everybody together is too much.</p>
<h3>A limit is not a punishment</h3>
<p>Some teams see the limit as a fence against bad people and make the refusal as unfriendly as possible. Most of those who meet it are your own customers on a busy day. For them the limit is a part of the product, like the price. It should be written in the documentation, it should tell them how much is left, and it should say when to come back.</p>
<p>What this lesson leaves you with: a limit protects the many from the accident of one, and its hardest part is deciding what counts as one.</p>
''', kw=['rate limiting', 'quota', 'API key', 'IP address', 'IPv6', 'concurrency limit', 'gateway', 'dark launch', 'login protection', 'cost based limit'])

K.lesson('window', 'Counting in a window, and the trick with midnight', f'''
<h3>The cinema ticket that is valid today</h3>
<p>A swimming pool sells a card with five visits per day. A clever boy comes on Monday at nine in the evening and swims five times until midnight, in and out. At one minute past midnight he begins with the five visits of Tuesday. He has been in the water ten times within a few hours, and the woman at the desk has made no mistake. Her rule says per day, and a day begins at midnight.</p>
<p>The boy has found the weak point of the simplest rate limit. The card is the counter, midnight is the moment when it returns to zero, and the hours around it are the time in which a client gets twice what you wanted. In the pool this is a funny story. In a system whose database can take 1,000 requests per second and gets 2,000, it is an outage at exactly the full minute.</p>
<h3>The fixed window</h3>
<p>The simplest limit divides time into equal pieces, say minutes. For each customer and each minute there is one counter. A request adds one. If the counter is above the limit, the request is refused. The number of the current minute is found by dividing the time by 60 and dropping the rest, so all servers agree on it without talking to each other.</p>
<p>It is cheap. One small number per customer, one addition per request, and old counters disappear by themselves if you give them an expiry time. Many real systems use nothing else and are happy. You only need to know what it promises. It does not promise that never more than five requests come in any 60 seconds. It promises five in each minute of the clock, and around the full minute it can be ten.</p>
<h3>The log of times</h3>
<p>To be exact we must ask a better question. Not how many came in this minute, but how many came in the 60 seconds before now. The window then slides along with the time. The direct way is to remember the time of each request in a list. For a new request, first throw away all times older than 60 seconds, then count what is left.</p>
<p>This is exact and has no midnight. The price is memory. A limit of 5,000 per hour needs up to 5,000 times for each customer. With 8 bytes per time and 100,000 busy customers that is 5,000 × 8 × 100,000 = 4 GB, only to say no from time to time. For small limits, such as five login attempts in 15 minutes, the log is perfect. For large ones it is a waste.</p>
<h3>Two counters are almost as good</h3>
<p>There is a clever way between the two. Keep only two numbers, the count of the last minute and the count of this minute. Now it is 15 seconds past the full minute. The 60 seconds before now consist of these 15 seconds and the last 45 of the minute before. So 45 ÷ 60 = 0.75 of the last minute still count. We do not know when exactly its requests came, so we assume that they were spread evenly.</p>
{fx('Sliding window with two counters', '<p>estimate = count of last window × (part of it that still counts) + count of this window</p>', 'The part goes from 1 at the start of the window to 0 at its end.', key=True)}
<p>Cloudflare described this in 2017 and gave an example. The limit is 50 per minute. In the last minute there were 42 requests, and in this one there have been 18, and it is 15 seconds old. The estimate is 42 × 0.75 + 18 = 49.5. One more request is over the limit. The assumption is not exactly true, of course. The company compared it with the truth for 400 million requests from 270,000 sources, and 0.003 percent of the requests got the wrong answer. Such a small mistake for only two numbers per customer is a very good deal.</p>
<h3>The same crowd under three rules</h3>
<p>The player has ten requests around second 60 and two late ones. The limit is five. Look at the shaded area, which shows what the rule counts at each moment. Play the fixed window first, then the log and then the two counters.</p>
{viz('sdrlwin')}
<p>With the fixed window all ten of the crowd passed in 19 seconds, and then the two late ones were refused although it had been quiet for 43 seconds. So it was too generous and too strict within one minute. The log let five pass, refused the rest of the crowd, and accepted the late ones. The two counters were wrong once. In second 61 they still counted 98 percent of the last minute, so the estimate was 4.92. That is below five, and a sixth request slipped through. All others got the right answer.</p>
<h3>The three rules as code</h3>
<p>The program runs the same list. A plus means let through and a dot means refused. Each rule is only a few lines long, and the difference lies in what it keeps in <code>state</code>.</p>
{run('windows')}
<p>Compare the first and the second row, starting at second 61. The fixed window has begun a new count, so it says yes five more times. The log still sees the five requests from seconds 50 to 58, and says no until the first of them is 60 seconds old. The third row agrees with the log everywhere except at second 61. If you move the crowd into the middle of a minute, for example by adding 20 to the first ten numbers, all three rows become the same. This is why nobody finds the problem in a test. A crowd must meet the full minute to show it, and jobs that people schedule, sadly, love the full minute.</p>
{versus('Three ways to count', ['', 'Fixed window', 'Log of times', 'Two counters'], [
    ['Memory for each customer', 'One number', 'One time for each request', 'Two numbers'],
    ['Worst case in 60 seconds', 'Twice the limit', 'Exactly the limit', 'A little above it'],
    ['Work for each request', 'One addition', 'Clean a list and count', 'Two reads and an addition'],
    ['Good for', 'Daily quotas, simple protection', 'Few and strict, such as logins', 'General limits with many customers']],
    'Start with two counters if you want a window. Take the log when each single request matters.')}
<p>Put into words: ask how bad twice the limit would be. For a daily quota that is printed on a bill, a fixed window is even better than the others, because customers understand it at once. For protection of a database you want one of the sliding ones.</p>
<h3>Do refused requests count</h3>
<p>One detail decides how your limit feels. In the fixed window above, the counter also grows for requests that were refused. That changes nothing there, because it starts again at the next minute. In a sliding rule it changes a lot. If refused requests count, a client that knocks without a pause stays locked out for ever, since its own knocking keeps the counter high. If they do not count, it gets through whenever a place becomes free. Our versions do not count them. For logins you may want the strict form.</p>
<h3>A shorter window is a different promise</h3>
<p>It sounds as if 60 per minute and 1 per second were the same limit. They are not. With the first a client may send 60 at once and then rest. With the second it must be even, and a web page that loads eight things at once is refused, although it asks for little. So a window mixes two different wishes: how much in the long run, and how much at once. The next lesson keeps them apart.</p>
<p>In one sentence: a fixed window is simple and doubles at the border, a log is exact and large, and two counters are nearly exact and small.</p>
''', kw=['fixed window', 'sliding window log', 'sliding window counter', 'boundary burst', 'counter', 'Cloudflare', 'quota'])

K.lesson('bucket', 'The token bucket, and its twin with one number', f'''
<h3>Pocket money</h3>
<p>A girl gets one coin every day and keeps the coins in a small box that holds seven. On some days she spends nothing. After a week the box is full, and another coin would fall out, so she never has more than seven. Then the fair comes to town, and she spends all seven in one afternoon. That is allowed. It is her savings. The next day she has one coin again.</p>
<p>In a token bucket each customer has such a box. The coins are tokens, and every request costs one. New tokens come at a steady rate, and the box has a size. If there is no token, the request is refused. The two numbers do two different jobs. The rate decides what is possible in the long run. The size decides how much may happen at once. A real box needs somebody who puts in a coin each day. In a program nobody does this, and we come to it in a moment.</p>
<h3>Why this fits real traffic</h3>
<p>People and programs do not send requests evenly. A page opens and asks for eight things in the same moment. Then somebody reads for a minute. A strict limit of one per second would refuse seven of the eight, although the user is far below the limit on average. With a size of ten and a rate of one per second, the page opens at once, and a script in a loop still gets no more than one per second in the long run.</p>
{fx('What a token bucket allows', '<p>at most in t seconds = size + rate × t</p>', 'With size 20 and rate 10 per second, one minute allows at most 20 + 10 × 60 = 620 requests.', key=True)}
<p>That formula also tells you what the systems behind must survive. If 1,000 customers with size 20 send their whole savings in the same second, 20,000 requests arrive. So the size must not be chosen only by kindness.</p>
<h3>The bucket with a hole</h3>
<p>A cousin works the other way round. Requests are poured into a bucket and leave through a hole in the bottom at an even pace. If the bucket is full, new requests are refused. This is the leaky bucket. Requests wait inside, so it is in fact a queue with a limit, as in the last chapter, that is emptied at a fixed rate. The service behind it never sees a burst. The web server nginx describes its own limit with this name. Its setting <code>burst</code> says how many may wait, and with <code>nodelay</code> they are let through at once and only their places are blocked for a while, which feels like a token bucket.</p>
<p>In the player twelve seconds pass. Play the token bucket first and watch how the quiet seconds fill it. Then change to the leaky one and look at the row that says what leaves.</p>
{viz('sdrlbucket')}
<p>The token bucket let the first burst of five through immediately. Then the bucket was empty, so of the next three only one passed. Four quiet seconds saved up new tokens, and the burst of four in second 7 found enough. The leaky bucket accepted the same requests but sent out one per second, never more. The four that came in second 7 were served over several seconds. If somebody waits at a screen, take the token bucket. If the thing behind you breaks under bursts, for example an old printer service that handles two per second, take the leaky one.</p>
<h3>Nobody has to drop the coins</h3>
<p>A million customers would need a million boxes, and a program that puts a token into each of them every second would do nothing else. But the box does not have to be right all the time. It has to be right only when somebody looks into it. So we store two numbers, the tokens and the time of the last look. When a request comes, we work out how many tokens would have fallen in since then, cut at the size, and go on. This is called lazy refill.</p>
{run('bucket')}
<p>The size is 4 and a token comes every two seconds. Four requests in second 0 use up the bucket, and the fifth is refused. In second 1 half a token is there, which is not enough. In second 2 it is a whole one, and the request passes. In second 2.5 there is a quarter. Then look at second 20. Sixteen seconds at 0.5 per second would give 8 tokens, but the box holds only 4, so after one request 3 are left. If you change <code>size</code> to 1, only one request passes in second 0, and the two at second 20 become a yes and a no.</p>
<h3>The twin with a single number</h3>
<p>There is another way to say the same thing, and it has an unpleasant name, GCRA, the generic cell rate algorithm. It comes from ATM, a network technology that sent data in small packets of equal size called cells. The idea is a doctor with appointments every ten minutes. For each patient she notes one thing only, the time at which the next visit is due if the patient comes at an even pace. A patient who comes later than that is always welcome. One who comes a little early is welcome too. One who comes much too early is sent home.</p>
<p>We call this time <code>due</code>. After each accepted visit it moves forward by one step, the time between two requests at the allowed rate. How far <code>due</code> lies in the future says how much of the savings is used up. If it is in the past or now, the box is full. If it is three steps ahead, three tokens are gone.</p>
{steps('GCRA by hand: one request every 2 seconds, up to 4 at once', [
    'The step is 2 s. The tolerance is (4 − 1) × 2 = 6 s. At second 0, due is 0.',
    'First request at second 0: due lies 0 s ahead, at most 6 is allowed. Yes. due becomes 2.',
    'Second, third and fourth request at second 0: due lies 2, 4 and 6 s ahead. All are fine. due becomes 8.',
    'Fifth request at second 0: due lies 8 s ahead, more than 6. No. due stays 8. The customer has to wait 8 − 6 = 2 s.',
    'At second 2: due lies 6 s ahead. Yes. due becomes 10.',
    'At second 20: due lies in the past, so it is first set to 20. Yes. due becomes 22.'])}
<p>These are the same answers as in the program above. The next program checks it with 100 random requests and compares each decision of the two rules.</p>
{run('gcra')}
<p>All 100 decisions are equal, and 68 of them were a yes. The program counts in milliseconds and whole numbers, because fractions of tokens are rounded by a computer, and a rounding error of a billionth can turn a yes into a no exactly at the border. So why the second form. It needs one number instead of two, so in Redis it is one simple key. The waiting time falls out for free, as in step four. And an old key can expire exactly at <code>due</code>, because after that moment the customer is like a new one.</p>
{versus('Two sides of the same rule', ['', 'Token bucket', 'GCRA', 'Leaky bucket with waiting'], [
    ['It stores', 'Tokens and a time', 'One time', 'A queue of requests'],
    ['A burst', 'Passes, up to the size', 'Passes, up to the tolerance', 'Is smoothed by waiting'],
    ['Easy to explain', 'Yes', 'No', 'Yes'],
    ['Good for', 'Limits of an API', 'The same, with many customers', 'Protecting a slow machine']])}
<p>In words: think and talk in tokens, because everybody understands them. Store it as GCRA if the memory or the simplicity in Redis matters to you. Both make the same decisions. Take the leaky form only if waiting is better than being refused.</p>
<h3>The average rate is not the whole limit</h3>
<p>When people hear 10 per second, they expect that there are never more than 10 in a second. With a size of 20 there can be up to 30 in one second, and that is not a bug. If you publish a limit, publish both numbers. A customer who knows only the rate will be surprised by a refusal, and one who knows both can plan.</p>
<p>So remember the two dials: the size is for kindness to bursts, the rate is for the long run, and nobody has to drop the coins.</p>
''', kw=['token bucket', 'leaky bucket', 'GCRA', 'burst', 'refill', 'lazy refill', 'theoretical arrival time', 'nginx limit_req', 'nodelay'])

K.lesson('redis', 'Twenty servers, one count: the race and the script in Redis', f'''
<h3>Two doormen and one list</h3>
<p>A club has room for a hundred guests. At the front door and at the back door stands a doorman, and between them hangs one slate with the number of people inside. The man at the front reads 99, the man at the back reads 99. Both turn to their guest and say welcome. Then both go to the slate, wipe the number away and write 100. Now 101 people are inside, the slate says 100, and nobody will ever find the mistake by looking at it.</p>
<p>The doormen are two of your app servers, the slate is a counter in Redis, and the time in which they turn around is the trip through the network. In one respect the club is lucky. Two guests in the same second are rare there. A customer who opens forty connections to your load balancer produces this moment on purpose, or simply by being in a hurry.</p>
<h3>Why the count must be shared</h3>
<p>The first idea is to give each server its own counter. No network, no race, very fast. With 20 servers and a limit of 100 per minute, each could allow 5. But the load balancer does not spread the requests of one customer evenly. One server gets 9 of them and refuses 4, another gets none, and the customer is refused although he sent only 30. If you allow 100 on each server instead, the true limit is 2,000. And the number changes whenever a server is added. So local counters are fine as a coarse protection, and a promise like 100 per minute needs one place that knows the sum.</p>
<p>Redis is the usual place. It is fast, all servers can reach it, and its keys can delete themselves. But the shared slate brings the race with it.</p>
<h3>See the race happen</h3>
<p>In the player the limit is 5 and the counter stands at 4. Two requests arrive at two servers. Play the first example and stop after each server has asked. Then try the second example, which is what your test shows on a quiet afternoon.</p>
{viz('sdrlrace')}
<p>In the first example both servers saw 4, and both were right at that moment. The mistake was born between looking and writing, because the world went on. In the second example the same code worked. This is the nasty side of races. They are green in every test and red in the evening of the big sale. The command INCR closes the gap, because Redis adds and answers in one step. Redis handles one command after the other, so two INCR commands can never overlap. One of them gets 5 and the other gets 6.</p>
<p>Here is the same with twenty threads on a real Redis. A barrier makes sure that all have looked before anybody writes. It only makes the unlucky moment certain, it does not create it.</p>
{real('race', RACE, {12: 'Three steps with gaps between them.', 14: 'The barrier waits until all 20 threads have looked.', 17: 'Everybody writes the same number, 1.', 22: 'One step inside Redis. Each thread gets its own number.', 25: 'The first one of the minute gives the counter an end.'},
       why='It needs a Redis server.', needs=('redis',))}
<p>With look then write all 20 passed, twice the limit, and the counter says 1. So the damage cannot even be seen afterwards. With one step exactly 10 passed, and the counter says 20, because refused requests were counted too.</p>
<p>The second version has a small hole of its own. If the program crashes between INCR and EXPIRE, the counter has no end and lives for ever. When it has passed the limit, this customer is locked out until somebody deletes the key by hand. It happens rarely, and it is a terrible bug to search for. Again two steps should have been one.</p>
<h3>A whole decision in one step</h3>
<p>A token bucket needs more than one addition. Read two numbers, work out the refill, compare, write two numbers. No single command does this. But Redis can run a small program for us, written in the language Lua. The documentation promises that a script is atomic. While it runs, nothing else happens in the server. For all others the script has either not begun or is completely finished.</p>
<p>That is exactly the slate that only one doorman can touch. The price is in the same sentence. While your script runs, everybody waits, also people who use Redis for something else. So a script must be short and must never loop over many things.</p>
{real('lua', LUA, {10: 'ARGV holds the values. They arrive as text, so they are turned into numbers.', 11: 'The time comes from Redis, so the clocks of the app servers do not matter.', 13: 'The two stored numbers: the tokens and the time of the last look.', 14: 'A new customer has no key yet and starts with a full bucket.', 16: 'The lazy refill from the last lesson.', 21: 'How long until one whole token is there.', 24: 'After this time the bucket would be full anyway, so the key may go.', 32: 'The client sends the script once and then only its short fingerprint.', 35: 'The name of the customer in braces, for a Redis cluster.'},
       why='It needs a Redis server. Three objects play the three app servers.', needs=('redis',))}
<p>Three servers sent 60 requests of asha at the same moment, and exactly 20 passed, the size of the bucket. One more was refused. Ben has his own bucket and was not disturbed. After a little more than one second at 10 tokens per second, 10 more passed. There is one key per customer, and it disappears after two seconds of silence, because an empty bucket is full again by then. So a million customers who are asleep cost nothing. On this machine a decision takes well below a millisecond, network of the same computer included.</p>
<p>If you change <code>size</code> to 5 in the function ask, the first rush lets 5 pass, and the one after a second also 5, because the box cannot hold the 10 that would have come.</p>
<h3>Small things that matter later</h3>
<p>Look at where the time comes from. If each app server sent its own clock, a server that is two seconds ahead would give out 20 tokens for free, and one that is behind would see time run backwards. Redis asks its own clock, so all servers live in one time. Older versions of Redis did not allow a script to write after asking for the time. Since version 5 this is no problem.</p>
<p>Look at the braces in the name of the key. In a Redis cluster the keys are spread over several machines, and a script may only touch keys on one of them. The part in braces decides the machine. If a script checks a limit per second and a limit per day for the same customer, both keys carry the same braces and live together.</p>
<p>And look at the answer. A Lua fraction loses its digits when it is sent back, so the script returns whole milliseconds. Returning 0.7 seconds would arrive as 0, and your client would come back at once.</p>
{field('shared counters', [
    ['A customer is locked out for days', 'A counter without an expiry time. Set the end in the same step as the count'],
    ['Limits are too generous on one server only', 'It uses its own clock, and the clock is wrong. Take the time from Redis'],
    ['Redis is slow for everybody since the last release', 'A script loops over a list. Look at the slow log and shorten the script'],
    ['The limit works in the test and leaks in the evening', 'A look and a write in two steps. Send many requests at once in the test, as the program above does']])}
<h3>A lock is not the better answer</h3>
<p>Many people reach for a lock when they see a race. Take the lock for the customer, read, compare, write, give the lock back. It is correct, and it needs at least four trips through the network, and if a server dies with the lock in its hands, the customer waits until the lock ends. The script does the same in one trip and cannot die in the middle. Move the small calculation to the data, and not the data to the calculation.</p>
<p>The short form: any limit that is shared by several servers must be decided in one step at the place where the count lives.</p>
''', kw=['race condition', 'atomic', 'INCR', 'EXPIRE', 'Lua', 'EVAL', 'EVALSHA', 'Redis cluster', 'hash tag', 'clock', 'shared counter'])

K.lesson('answer', 'Saying no politely: 429, Retry-After and good clients', f'''
<h3>Two receptions</h3>
<p>You come to a doctor without an appointment. In the first practice somebody says no and closes the window. You do not know whether to wait five minutes or come back in a week, so you knock again. And again. In the second practice they say that the doctor is busy and that at twenty past four there is a place. You go and drink a coffee. The doctor had no more time in the second practice than in the first. Only the answer was better, and it saved work on both sides.</p>
<p>A refused request is such an answer. The person at the window is your server, and the patients are programs. A program does exactly what its author thought of, and many authors thought of nothing. So the refusal must be so clear that even a simple program does the right thing. The comparison is a little too friendly in one point. Patients get tired of knocking. Programs never do.</p>
<h3>The right number</h3>
<p>HTTP has a status code for it, 429 Too Many Requests. It was defined in RFC 6585, and it says that this client has sent too many requests in a given time. It is a code of the 4xx family, so it tells the client that the reason is on its side. Do not confuse it with 503 Service Unavailable. That one says that the server cannot serve anybody at the moment. The difference is important for the reader of a dashboard. Many 429 mean that a few customers send too much. Many 503 mean that you have a problem.</p>
<p>Both can carry a header with the name Retry-After. It holds a number of seconds, or a date. The same document says that a 429 must not be stored by a cache, for a good reason. A cache in the middle would hand the refusal of one customer to all the others.</p>
{cfg('A refusal that helps', REFUSAL, {1: 'The client sent too much. The server itself is fine.', 2: 'Come back in 12 seconds, not earlier.', 3: 'The rule: 100 requests in 60 seconds. This header is still a draft of the IETF.', 4: 'What is left of it now, and for how long this is true.', 7: 'A sentence for the person who reads the log at night.'}, 'http')}
<p>The two lines with RateLimit come from a draft of the IETF, the group that writes the internet standards. In December 2026 it was version 12 and not yet a standard. Many services send similar headers with names of their own. The idea is the same everywhere. Tell the client with every answer, also with the good ones, how much is left. Then a well written client slows down before it is refused.</p>
<h3>One patient client and one hasty client</h3>
<p>The next program starts a real server with a token bucket of size 4 that gets 2 tokens per second. Two clients need ten answers each. The first one reads Retry-After and sleeps for that time. The second one ignores it and tries again after a hundredth of a second. Guess who is finished first.</p>
{real('polite', POLITE, {10: 'Four at once, then two per second for each key.', 19: 'One process, so a lock around the decision is enough here.', 24: 'The status tells the program what happened.', 27: 'Retry-After has whole seconds, so round up, or the client is early.', 55: 'The only difference between the two clients.'},
       why='It opens a port on your machine.', needs=('http',))}
<p>Both needed about 3 seconds. The arithmetic says it before the program does. Four answers come from the full bucket, the other six need 6 ÷ 2 = 3 seconds. Nobody can be faster than the tokens. The patient client was refused 3 times, and the hasty one more than 200 times, for the same ten answers. Every one of these refusals cost the server a connection, a look into the bucket and a line in the log. If a thousand clients behave like this, you have an attack made of customers.</p>
<p>If you set <code>RATE</code> to 1, both need about 6 seconds, and the number of useless requests of the hasty one doubles as well.</p>
<h3>What a good client does</h3>
<p>If there is a Retry-After, it obeys. If there is none, it waits by itself, with the growing and random pauses from the chapter on queues. It adds a small random part even to Retry-After, because a hundred clients that were all told 12 seconds would otherwise return in the same moment. It gives up after some tries and says so. And it counts its own requests, so that a job of a million rows is spread over an hour from the start. Being refused is not a normal way to steer.</p>
<p>There is one more tool for clients that talk to a server in trouble, described in Google's book on site reliability. Each client remembers for the last two minutes how many requests it has sent and how many were accepted. As long as the sent ones are fewer than twice the accepted ones, it sends normally. When the ratio gets worse, it refuses a growing part of its own requests at home, without asking the server. So the server is spared even the work of saying no.</p>
<h3>A refusal may be repeated, a silence may not</h3>
<p>A 429 has one more good side. It says for sure that the work was not begun. A customer who wants to pay and gets a 429 can send the same payment again after 12 seconds, and there is no danger of paying twice. Compare it with a timeout. The client heard nothing, and perhaps the money has moved and only the answer was lost. Sending it again is then a risk, unless the server can recognise the second copy, as the workers did in the chapter on queues. This works only if you check the limit before the first change is made. A service that books half of an order and then says 429 has given up the best thing about a clear no.</p>
<h3>Saying no costs something too</h3>
<p>A refusal should be the cheapest thing your server does. Decide before you read the body, before you check the password and before you open a connection to the database. A refusal in 50 microseconds means that one processor core can say no 20,000 times per second. One that first looks up the customer in a slow database protects nothing. For the worst senders even that is too much, and then the gate must move outwards, to the edge.</p>
{field('limits as customers see them', [
    ['A customer complains about errors, and your dashboard is green', 'Count 429 for each customer and show it on their page. For you it was a success, for them it was an outage'],
    ['After a pause of one minute a wave of requests arrives', 'All clients got the same Retry-After. Add a random part on the server'],
    ['Requests stay high although nearly all are refused', 'A client ignores the answer. Contact the owner of the key, and block it at the edge for a while'],
    ['Users see a white page', 'The app treats 429 like a crash. It should keep what is on the screen and try again quietly']])}
<h3>Silence is not a gentle refusal</h3>
<p>Some teams let requests over the limit wait instead of refusing them, because it feels softer. Each waiting request holds a connection and memory, and the client may give up and send a second one. A short pause of some milliseconds is fine and evens out small bursts. Everything longer is a queue, and we know from the last chapter what a queue without a limit does. A quick no is kinder than a slow maybe.</p>
<p>What remains: refuse early and cheaply, use 429 for the client and 503 for yourself, and always say when to come back.</p>
''', kw=['429 Too Many Requests', 'Retry-After', '503', 'RateLimit headers', 'RFC 6585', 'client side throttling', 'backoff', 'jitter'])

K.lesson('shed', 'When everybody is polite and it is still too much', f'''
<h3>The lifeboat rule in a hospital</h3>
<p>After a large accident forty people reach a small hospital at once. None of them did anything wrong. Nobody came twice. A limit per person would not help at all. A nurse stands at the entrance and looks at each one for some seconds. Those who are in danger go in, those with a broken finger get a chair and a kind word, and those who came for a vaccination are asked to return tomorrow. This sorting is called triage. It feels hard, and it saves the most lives with the same number of doctors.</p>
<p>A server on the evening of a big sale is in the same position. Each customer stays below the limit, and together they are three times too many. Now the question is not who sends too much, but which work is worth most. Refusing work because the whole system is full is called load shedding. The hospital differs in one way that makes our life easier. A web request that is turned away can come back in a minute without harm.</p>
<h3>What happens if you do nothing</h3>
<p>A server can do 100 requests per second, and 150 arrive. Without a rule it begins all of them. Memory and processor are divided among more and more open requests, each one gets slower, and the line inside grows as in the last chapter. After some seconds the answers take longer than the clients are willing to wait. They give up and send the request again, so now 200 arrive. The server is busy to the last drop, and the number of useful answers falls toward zero. We called this number goodput.</p>
<p>So the honest choice is not between serving 150 and serving 100. It is between serving 100 and serving nearly none. Whoever refuses 50 has not lost them. They were lost already.</p>
<h3>Whom to refuse</h3>
<p>If you refuse by chance, every kind of work loses the same share. The program calculates it for a shop with three kinds: paying, browsing and reports for the office.</p>
{run('shed')}
<p>On a normal day there is exactly room for all. At one and a half times the load, the blind rule still answers 20 payments, but 30 people wanted to pay. A third of the income is gone. The other rule answers all 30, nearly all visitors, and no report. At four times the load it still answers all 80 payments and drops most of the browsing. The sum is 100 in every row. The rule does not make the server stronger. It only spends the same strength on better things.</p>
<p>The player shows it second by second, with a wave that rises and falls. Watch the light red part of the bar for payments under the blind rule, then change the rule.</p>
{viz('sdshed')}
<p>With the blind rule 8 payments were lost, together with 22 page views and 14 reports, 44 requests in all. With the other rule no payment was lost, and 14 page views and 30 reports were. That is also 44. The reports can run at night, and nobody will ever ask about them. In the third example the load is six times the normal one, and even then payments get through, since they are only a fifth of all requests.</p>
<h3>How a server knows that it is full</h3>
<p>The number of requests per second is a poor sign. We saw that one request can cost a thousand times more than another, and what the server can do changes with each release. Better signs are inside the machine. One is the number of requests that are being worked on right now. By Little's law it is the rate multiplied by the time, so it rises when requests become more or when they become slower. Both are reasons to stop. Another good sign is the time that a request has waited before anybody began with it. If this is more than some milliseconds for a while, a line is standing inside.</p>
<p>So the simplest load shedder is one number: at most 200 requests at the same time in this process. The 201st gets a 503 at once. To find the number, multiply what the server can do by its normal time. 1,000 per second × 0.05 s = 50 are open on a good day, so 100 to 200 leave room for a slow moment.</p>
{deep('A limit that finds itself', '<p>The right number changes when the code or the database changes. There are limits that learn it. The server starts with a small number, raises it by one while the answers stay quick, and cuts it, for example by a tenth, as soon as they become slow or fail. TCP uses the same pattern to find out how much a network can carry. It is called additive increase, multiplicative decrease. It is elegant, and it needs care. If all answers become slow because of a database, the limit falls on every server at the same time. Begin with a fixed number from a load test, and move on only if you must change it often.</p>')}
<h3>Classes that everybody understands</h3>
<p>The server must know how important a request is, and it should not have to guess. So the first service that receives a request writes a class into a header, and all later services pass it on. Google uses four classes, from requests whose failure users would feel seriously down to work that may fail often and sometimes completely. Four are enough. If each team can invent its own, soon everything is the most important thing.</p>
<p>Two kinds of requests deserve special care. The health check of the load balancer must always be answered. If an overloaded server refuses it, the balancer takes the server out, the rest get its load and fall one after the other. And the second half of something that has begun is worth more than the first half of something new. A customer who has filled the cart should be able to pay, even if new visitors have to wait.</p>
{story('The gatekeeper that fell and took the house with it', '12 June 2025, Google Cloud', '<p>In front of the services of Google Cloud stands a system called Service Control. It checks for each request whether it is allowed and whether the quota of the customer is used up. In May a new kind of quota check had been added to it. The new code had no proper handling for errors and could not be switched off for a part of the traffic. On 12 June a policy with empty fields was written into its tables, and within seconds it was copied around the world. The new code met the empty fields and crashed, everywhere at once, and it crashed again after each restart. Requests to a large number of products failed, although these products were healthy. The engineers switched the code off within about 40 minutes. In the largest region it took up to 2 hours and 40 minutes, because all the restarting tasks ran to the same table at the same time and overloaded it. Google promised two things that belong into this chapter: the check will let requests pass when it fails itself, and restarts will use random and growing pauses.</p>', 'https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW')}
<h3>Open or closed when the limiter fails</h3>
<p>This report asks a question that every limiter must answer before the bad day. If it cannot decide, because Redis is gone or its own code has a bug, one of two things can happen. Fail open means that requests pass without a check. Fail closed means that they are refused. For most limits open is right. For some minutes nobody is limited, which is unpleasant and rarely deadly. Stripe gives the same advice, to catch every error in the limiter and let the request go on. For the number of attempts to guess a password or a code for a payment, closed is right, or at least a small limit in the memory of each server.</p>
<h3>More servers instead</h3>
<p>The natural objection is that one could simply add machines. Over weeks this is correct. But a new machine needs minutes to start, and a wave builds up in seconds. And often the full part is a database that does not grow with a click. Load shedding is not a replacement for capacity. It is what keeps you alive until the capacity arrives.</p>
<p>The heart of it: a system that is too full can only choose what it loses, and it should choose early and by importance.</p>
''', kw=['load shedding', 'triage', 'priority', 'criticality', 'goodput', 'concurrency limit', 'additive increase multiplicative decrease', 'fail open', 'fail closed', 'Google Cloud 2025', 'health check'])

K.lesson('drill', 'The interview drill: design a distributed rate limiter', f'''
<p>This is one of the most popular questions in system design interviews, and you now know all of its parts. We walk through it in the seven steps of the method from the first section, the way you would talk in 45 minutes. Read each step, close your eyes and say it in your own words before you read on. An answer is good when each choice has a reason and a price.</p>
<h3>Clarify, minutes 0 to 5</h3>
<p>The task is one sentence: design a rate limiter for our public API. Do not begin to draw. Ask who is limited, and hear that it is each API key, with different plans. Ask what a wrong decision costs, and hear that a few percent too many are fine, but that refusing somebody who is within the limit is bad. Ask how much delay is allowed, and hear at most 5 ms at the 99th percentile. Ask what should happen when the limiter itself fails, and hear that the API must stay up. Ask whether there is one region or several. For now one, with a question about more at the end.</p>
<p>Write down what follows from it. Exactness is not needed, but availability is. This single sentence will decide most of the later choices.</p>
<h3>Estimate, minutes 5 to 8</h3>
<p>Say there are 100,000 keys that are active in a minute and 200,000 requests per second at the peak. The state of one key is a name and a number or two, roughly 100 bytes with all the bookkeeping of Redis. 100,000 × 100 bytes = 10 MB. Memory is no topic at all. The rate is. One Redis server can do in the order of 100,000 simple operations per second, and scripts are heavier, so take 50,000. We need 200,000 ÷ 50,000 = 4 servers at the peak, and with half of it kept free 8.</p>
<p>Notice what the estimate has done. It told you that you may forget about storage and must think about the number of trips to Redis.</p>
<h3>The interface and the rules, minutes 8 to 12</h3>
<p>The limiter answers one question. The input is a key, the name of a rule and a cost, normally 1. The output is yes or no, how much is left, and how many milliseconds to wait. The rules are data and not code: plan free has size 20 and rate 10, plan pro has size 200 and rate 100. They live in a small store, and every gateway keeps a copy in memory and renews it once a minute.</p>
<h3>The sketch, minutes 12 to 20</h3>
{cfg('The path of one request', PATH, {1: 'The gateway knows the API key and is the first place that can use it.', 3: 'The rules come from memory, so no trip is needed for them.', 4: 'One script, one key, one step.', 5: 'The key decides which machine is asked.', 7: 'The refusal is made here. The services never see the request.'}, 'text')}
<p>Say aloud why the limiter sits in the gateway and is not a separate service that every request must visit. A separate service is one more trip and one more thing that can fail. A library in the gateway with Redis behind it has fewer parts. If ten teams in five languages need it, the choice can be different.</p>
<p>Then say which rule you take. A token bucket, because an API is used in bursts and you can explain it to customers in one sentence. Store it as one script in Redis, because twenty gateways share the count and two steps would race.</p>
<h3>Deep dive one: too many trips, minutes 20 to 30</h3>
<p>The interviewer asks what happens with one customer who sends 80,000 requests per second. All of them hit the same key, so the same Redis server, and it can do 50,000. More servers do not help, as with every hot key.</p>
<p>The answer is a loan. A gateway does not ask for one token but for a packet of 10. It spends them from its own memory and comes back when they are used up. That is a tenth of the trips. The price is that tokens lie around unused in some gateways while another one is refused. The program below plays it with 8 servers and shows both sides. It also shows what happens when Redis is not there.</p>
{real('drill', DRILL, {21: 'Take a whole packet in one step.', 22: 'Near the limit only a part of the packet is really free.', 24: 'The normal case: no network at all.', 35: 'A Redis that does not exist, with a short timeout and no retries.', 41: 'Any error of the limiter lets the request pass.'},
       why='It needs a Redis server.', needs=('redis',))}
<p>The limit is 1,000 and the customer sent only 990, so all of them should pass. With packets of 1 they do, and it takes 990 trips. With packets of 10 the trips fall to 114, and 14 requests were refused although the customer was within the limit. The missing tokens were in the pockets of other servers. With packets of 100 it gets worse, only 848 passed. So the size of the packet is a trade between trips and mistakes. A sensible start is one percent of the limit, and only for customers with large limits. For somebody with 20 requests per second every token should be asked for.</p>
<p>You can also turn the error around. Let the gateway count alone and report its number to Redis every 100 ms, and read the total back. Then nobody waits for the network, and a customer can be above the limit for a moment. We were told that a few percent too many are fine and wrong refusals are not. So this second form fits better to our requirements. Say this sentence in the interview. It connects a choice to the first five minutes.</p>
<h3>Deep dive two: Redis is gone, minutes 30 to 37</h3>
<p>The last line of the program answers it. The call failed in less than 60 ms, and the request was let through. Three parts make this safe. A short timeout, because a slow Redis is worse than a dead one. A fallback, a local bucket in each gateway with a generous limit, so that a runaway script does not get everything. And an alarm, because a limiter that is open and silent can stay broken for months.</p>
<p>After a few failures in a row the gateway should stop asking for some seconds, so that not every request pays the timeout. This is called a circuit breaker, and the chapter on resilience builds one. Each Redis server also has a copy that takes over. A few counters may be lost in the change, and customers get some free requests. Nobody will complain.</p>
<h3>Several regions, minutes 37 to 41</h3>
<p>If the API runs in Europe and in India, one shared count would cost more than 100 ms for each request from far away. That breaks the 5 ms. So each region counts for itself. Either each region gets the full limit, and a customer can use it twice, or the limit is divided by the usual traffic, and the regions exchange their numbers every few seconds. For protection the first is fine. For a paid monthly quota you add the numbers up later, with a queue and a database, and not in the path of the request.</p>
<h3>Wrap up, minutes 41 to 45</h3>
<p>End with what you would watch and what is still weak. Watch refused requests for each key, the time of a decision at the 99th percentile, the number of decisions made without Redis, and the busiest Redis server. Start every new rule in the mode that only writes down. Weak points are the hot key, which the loan only softens, and customers who create many keys, which is a matter of accounts and not of counters.</p>
{table(['Question that will come', 'Short answer', 'Where you learned it'], [
    ['Why not a fixed window', 'Up to twice the limit around the full minute', 'Lesson 2'],
    ['Why Lua', 'Reading and writing must be one step when several gateways share the count', 'Lesson 4'],
    ['What do you return', '429 with Retry-After, and the remaining quota on every answer', 'Lesson 5'],
    ['What if Redis is slow', 'Short timeout, then local limit, fail open, alarm', 'Lessons 6 and 7'],
    ['What if all customers together are too many', 'That is load shedding, by importance, with 503', 'Lesson 6']])}
<p>Use the table to test yourself. Cover the middle column. If you can give each answer with a number in it, you are ready for this question.</p>
{ladder(
    '<p>A rate limiter counts how many requests each customer sends. If somebody sends too many, it says no and tells them when to come back.</p>',
    '<p>I use a token bucket for each API key, stored in Redis, because it allows short bursts. The gateway asks it and answers 429 with Retry-After.</p>',
    '<p>The decision is one Lua script, sharded by key, with the time of Redis. With a timeout of a few milliseconds and a local fallback it fails open. Large customers borrow tokens in packets.</p>',
    '<p>I start from the cost of errors. Wrong refusals cost customers, too many requests cost capacity, so I choose counting that is asynchronous and errs upward, separate protection from billing, roll rules out in dry run, and combine it with load shedding by class, since limits per key say nothing about the sum.</p>')}
<h3>What weak answers have in common</h3>
<p>Many candidates name five algorithms and draw a Redis, and stop there. The algorithm is a small part. What makes an answer strong is the talk about wrong decisions, about the moment when Redis is missing and about the one customer who is bigger than a server. Another weak habit is to promise exact limits over all regions with no delay. Nobody can build that, and the interviewer knows it.</p>
{setup('Redis and its command line', [
    ('Windows', 'Install Ubuntu in WSL with <code>wsl --install</code>, then follow the Linux line inside it.'),
    ('macOS', '<code>brew install redis</code>, then <code>brew services start redis</code>.'),
    ('Linux', '<code>sudo apt install redis-server</code> on Debian or Ubuntu. <code>redis-cli ping</code> answers PONG.'),
    ('Python client', 'In a virtual environment: <code>pip install redis</code>.')])}
{lab('Attack your own limiter', 'Put the script of lua.py in front of the server of polite.py, so that the bucket lives in Redis. Start the server twice on two ports. Write a client that sends 200 requests with 20 threads to both ports and count the answers with 200. It must be the size of the bucket plus the refill, never more. Then stop Redis while the client runs. The server must go on answering, and it must write one line in its log for the alarm. At last add a second rule of 100 requests per hour for the same key, and check both rules in one script.')}
{grow('Add a limit of five attempts in 15 minutes to a login form, and show the waiting time.', 'Run a limit for a week in the mode that only writes down, and set the number from what you find.', 'Practise the drill aloud with a clock, then again for a limiter over three regions with a monthly quota that is billed.')}
<p>The sentence to take into the interview: decide what a wrong answer costs, and the algorithm, the place and the failure mode follow from it.</p>
{see('system-design', 'sd-interview-method', 'The design interview method', 'The seven steps that this drill follows, from the first section.')}
''', kw=['system design interview', 'distributed rate limiter', 'token packets', 'hot key', 'fail open', 'circuit breaker', 'multi region', 'dry run'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: a limit protects the many from the accident of one. Choose the key with care.',
    '<b>Windows</b>: a fixed one allows twice the limit at the border. Two counters are nearly exact.',
    '<b>Buckets</b>: size for the burst, rate for the long run. GCRA is the same with one number.',
    '<b>Shared count</b>: look and write in one step, with INCR or a Lua script in Redis.',
    '<b>Answer</b>: 429 with Retry-After, early and cheap. Good clients wait and add a random part.',
    '<b>Shedding</b>: when the sum is too much, refuse the least important first with 503.',
    '<b>Failure</b>: a limiter fails open, with a short timeout, a local fallback and an alarm.'],
    'Next: search, how to find a few pages among millions in milliseconds.')}
{files('Two tasks: write GCRA yourself, and shed load by importance.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which status code tells a client that it has sent too many requests?', ['404', '429', '500', '200'], 1, 'Too Many Requests.', '429 is made for this. 404 means that something was not found, 500 is an error of the server, and 200 would hide the refusal.')
K.quiz('e', 'What does the header Retry-After say?', ['How many requests are left', 'When the client may try again', 'How long the answer may be cached', 'Which server answered'], 1, 'The second doctor.', 'It gives the seconds or the date of the next try. What is left is told by the RateLimit headers, and caching by Cache-Control.')
K.quiz('e', 'A token bucket has size 10 and a rate of 2 per second. It is full, and 15 requests arrive at once. How many pass?', ['2', '10', '12', '15'], 1, 'The savings in the box.', 'Ten tokens are there, so ten pass and five are refused. 12 would need one more second of refill, and 2 is only the rate.')
K.quiz('e', 'Why does an API usually count by API key and not by IP address?', ['Keys are shorter', 'Many people can share one address, and one person can have many', 'Addresses are secret', 'Redis cannot store addresses'], 1, 'The university.', 'A shared address would punish many for one, and a new address would free one from the limit. The key names who is responsible. Addresses are known to every server and can be stored without a problem.')
K.quiz('m', 'A fixed window allows 100 requests per minute. What is the largest number within some span of 60 seconds?', ['100', '150', '200', '6,000'], 2, 'The boy at midnight.', '100 at the end of one minute and 100 at the start of the next are both allowed. 100 is the answer that most people expect, and it is true only for minutes of the clock.')
K.quiz('m', 'What is the difference between a token bucket and a leaky bucket that lets requests wait?', ['None', 'The token bucket lets bursts pass, the leaky one evens them out', 'The leaky one needs no limit', 'The token bucket is only for networks'], 1, 'Look at what leaves in each second.', 'Saved tokens allow a burst at once. The leaky bucket sends out at a fixed pace, so the requests wait. The leaky bucket also has a size and refuses when it is full.')
K.quiz('m', 'Two servers read a counter of 9, the limit is 10, and both write 10 and let the request pass. What fixes this?', ['A faster network', 'Doing the check and the change in one step inside Redis', 'A longer expiry time', 'Reading twice'], 1, 'Two doormen, one slate.', 'INCR or a script leaves no gap. A faster network makes the gap smaller but does not close it, and a second read has the same gap after it.')
K.quiz('m', 'Every customer is within the limit, and the server is overloaded. What is the right tool?', ['A smaller limit for each customer', 'Load shedding, the least important requests first', 'A larger bucket', 'Retry without pause'], 1, 'The nurse at the entrance.', 'The sum is the problem and not one customer. Smaller limits would punish people who did nothing wrong and still do not bound the sum. A larger bucket allows more.')
K.quiz('h', 'Why does the Lua script take the time from Redis and not from the app server?', ['Lua has no numbers for time', 'The clocks of the servers differ, and a wrong clock gives out too many or too few tokens', 'It is faster', 'To save memory'], 1, 'All servers should live in one time.', 'A server that is two seconds ahead would add two seconds of tokens. Sending the time as a value works and is not slower, but it brings in the errors of every clock.')
K.quiz('h', 'A limiter in front of the API cannot reach Redis. The API must stay up. What should it do?', ['Refuse everything', 'Let requests pass, use a local limit and raise an alarm', 'Wait until Redis is back', 'Restart itself'], 1, 'Fail open.', 'The limiter must not become the outage. Refusing everything does exactly that. Waiting holds connections and fills the server. For guessing passwords the answer would be different.')
K.quiz('h', 'Eight gateways borrow packets of 100 tokens from a limit of 1,000. A customer sends 990 requests and some are refused. Why?', ['Redis has lost tokens', 'Tokens lie unused in some gateways while others have none', 'The limit is 990', 'The packets are too small'], 1, 'Tokens in the wrong pocket.', 'A packet that was taken counts as used, even if the gateway does not need it. Smaller packets would reduce the error and cost more trips.')
K.quiz('x', 'Your API runs in two regions, 120 ms apart. The limit is only for protection, and a decision may take 5 ms. What do you choose?', ['One Redis for both regions', 'A count in each region, and the numbers are exchanged now and then', 'No limit', 'A lock that both regions share'], 1, 'Light is not faster for rate limiters.', 'A shared count or a lock needs at least one trip of 120 ms and breaks the requirement. Separate counts allow up to twice the limit for a moment, which is acceptable for protection. A billing quota would be added up later.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'A token bucket has size 50 and a rate of 5 per second. How many requests can pass at most in the first 2 minutes?', '650', 'size + rate × time.', ['Two minutes are 120 seconds.', '5 × 120 = 600.', eq('50 + 600 = 650')], check=650)
K.calc('e', 'With the two counters: the last minute had 80 requests, this one has 30, and it is 45 seconds old. What is the estimate?', '50', 'Which part of the last minute still counts.', ['60 − 45 = 15 seconds of it still count.', '15 ÷ 60 = 0.25, and 80 × 0.25 = 20.', eq('20 + 30 = 50')], check=50)
K.calc('m', 'A bucket of size 30 is empty. The rate is 4 per second. After how many seconds is it full again?', '7.5', 'Size ÷ rate.', ['30 tokens are missing.', '4 fall in each second.', eq('30 ÷ 4 = 7.5 s')], check=7.5)
K.calc('m', 'A log of times uses 8 bytes per request. The limit is 2,000 per hour and 50,000 customers use it fully. How many MB is that? (1 MB = 1,000,000 bytes)', '800', 'Multiply all three.', ['2,000 × 8 = 16,000 bytes for each customer.', '16,000 × 50,000 = 800,000,000 bytes.', eq('800 MB')], check=800)
K.calc('m', 'GCRA allows one request every 200 ms and up to 5 at once. A new customer sends 6 requests at time 0. How many ms must the sixth one wait?', '200', 'Compare due with the tolerance.', ['The tolerance is (5 − 1) × 200 = 800 ms.', 'After five requests due is 5 × 200 = 1,000 ms.', eq('1,000 − 800 = 200 ms')], check=200)
K.calc('h', 'A server does 400 requests per second. 700 arrive, of which 25 percent are payments. Requests are refused by chance. How many payments per second are lost?', '75', 'Everybody loses the same share.', ['Payments: 700 × 0.25 = 175.', 'Answered share: 400 ÷ 700, so 175 × 400 ÷ 700 = 100 payments get through.', eq('175 − 100 = 75')], check=75)
K.calc('h', '300,000 requests per second are checked. 60 percent of them come from large customers whose gateways borrow packets of 20 tokens. The rest asks for each token. How many trips per second reach Redis?', '129000', 'Two groups.', ['Large customers: 180,000 ÷ 20 = 9,000 trips.', 'The rest: 120,000 trips.', eq('9,000 + 120,000 = 129,000')], check=129000, alt=['129,000'])

# ------------------------------------------------------------------------------------------------ assignments
K.assign('gcratask', 'm', 'Write GCRA with a waiting time',
         '<p>Write <code>gcra(times, step, size)</code>. times is a list of arrival times in milliseconds, in order, for one customer. step is the time between two requests at the allowed rate, and size is how many may come at once. Return a list with one number for each request: 0 if it is allowed, or the milliseconds to wait if it is refused. A refused request changes nothing.</p>',
         '''
def gcra(times, step, size):
    # your code here
    return []
''', [('gcra([0, 0, 0, 0, 0, 1000, 2000], 2000, 4)', [0, 0, 0, 0, 2000, 1000, 0]), ('gcra([0, 100, 200], 200, 1)', [0, 100, 0]), ('gcra([0, 0, 0], 200, 2)', [0, 0, 200]), ('gcra([], 200, 2)', []), ('gcra([5000, 5000, 9000], 1000, 1)', [0, 1000, 0])],
         '''
def gcra(times, step, size):
    due = 0
    tolerance = (size - 1) * step
    out = []
    for now in times:
        start = max(due, now)
        ahead = start - now
        if ahead <= tolerance:
            due = start + step
            out.append(0)
        else:
            out.append(ahead - tolerance)
    return out
''', 'due is never in the past when you use it: start with max(due, now).', '<p>The first test is the example that we did by hand, so you can compare each step. If you forget the max, a customer who was away for an hour has saved up an hour of requests, and the size means nothing any more. If a refused request also moves due forward, an impatient customer is never let in again.</p>')
K.assign('shedding', 'm', 'Refuse the least important first',
         '<p>Write <code>shed(requests, capacity)</code>. requests is a list of pairs (class, cost) in the order of arrival. Class 0 is the most important. The server can spend <code>capacity</code> units. Go through the classes from the most to the least important, and inside a class in the order of arrival. Take a request if its cost still fits, and refuse it otherwise. Go on after a refusal, because a cheaper one may still fit. Return the list of the positions (starting with 0) that are answered, in increasing order.</p>',
         '''
def shed(requests, capacity):
    # your code here
    return []
''', [('shed([(1, 1), (0, 1), (2, 1), (0, 1)], 3)', [0, 1, 3]), ('shed([(2, 5), (1, 5), (0, 5)], 10)', [1, 2]), ('shed([(0, 8), (0, 5), (1, 2)], 10)', [0, 2]), ('shed([(0, 1)], 0)', []), ('shed([], 5)', [])],
         '''
def shed(requests, capacity):
    order = sorted(range(len(requests)), key=lambda i: requests[i][0])
    taken = []
    for i in order:
        cost = requests[i][1]
        if cost <= capacity:
            capacity -= cost
            taken.append(i)
    return sorted(taken)
''', 'sorted in Python keeps the order of equal elements, so sorting by class alone is enough.', '<p>In the third test the first request takes 8 of 10 units. The second one is as important, but it does not fit, and the cheap one of class 1 fills the rest. In a real server requests arrive one by one, and you cannot sort the future. There you keep a small reserve for class 0 and refuse the lower classes when the free part becomes smaller than that.</p>')

K.must('Token bucket', 'At most size + rate × t requests in t seconds. The size is for bursts, the rate for the long run. Refill lazily.')
K.must('Two counters', 'estimate = last window × part that still counts + this window. A fixed window can let twice the limit through.')
K.must('Shared limit', 'Check and change in one step: INCR or a Lua script in Redis, with the time of Redis and an expiry on each key.')
K.must('Refusal', '429 with Retry-After when the client sends too much. 503 when the server is full. Early and cheap.')
K.must('Too much in sum', 'Shed load by importance. A limiter fails open, with a short timeout, a local limit and an alarm.')

T = K.topic(
    slug='sd-rate-limiting', topic='sd-rate-limiting', step=STEP,
    title='Rate limiting and load shedding', short='Rate limiting', badge='2.6', minutes=130,
    lead='How to say no fairly, early and politely. Fixed and sliding windows and the trick with midnight, the token bucket and its twin GCRA, one count for many servers with a Lua script on a real Redis, 429 and Retry-After with real clients, load shedding by importance, and the whole distributed rate limiter as an interview drill.',
    desc='rate limiting, quota, fixed window, sliding window log, sliding window counter, token bucket, leaky bucket, GCRA, Redis, Lua, race condition, INCR, 429 Too Many Requests, Retry-After, load shedding, criticality, fail open, distributed rate limiter interview',
    summary='From one counter to a distributed rate limiter: the algorithms traced by hand, the race and its cure on a real Redis, polite refusals, and a full interview drill.',
    keywords=['rate limiting', 'token bucket', 'GCRA', 'sliding window', 'Lua', '429', 'load shedding', 'fail open'],
    recap='<p>Decide who counts as one, count in one step, say when to come back, and choose what to lose before the house is full.</p>',
    added='2026-12-25')
