# Backend engineering 6.7: resilience. Checked against "Handling Overload" and "Addressing Cascading Failures" (Google
# SRE book, chapters 21 and 22: three attempts per request, retries below 10 percent of the traffic of a client, growth to
# 1.1 times and not 3 times, 4 to the power of 3 = 64 attempts, deadline propagation, retry at one layer), "Timeouts,
# retries, and backoff with jitter" (Amazon Builders' Library: 243 times the load with five layers of three tries, token
# bucket, doubts about circuit breakers), gRPC proposal A6 (retryThrottling: maxTokens, tokenRatio, half as the
# threshold), Martin Fowler "CircuitBreaker" (6 March 2014, credit to Michael Nygard's Release It), "Metastable Failures in
# Distributed Systems" (Bronson et al., HotOS 2021: 300 QPS database, 280 QPS, 10 s outage, 560 QPS, below 150 QPS to
# recover), "Metastable Failures in the Wild" (USENIX ;login:, 21 incidents, retries in more than half, 1.5 to 73.53
# hours), "Static stability using Availability Zones" (Builders' Library: 50 percent more in three zones, 66 percent
# load), "Workload isolation using shuffle-sharding" (Builders' Library: 8 workers, 28 hands, Route 53 with 2048 virtual
# name servers, 4 per domain, 730 billion hands, at most two shared), and the AWS summaries of 20 September 2015
# (DynamoDB) and 7 December 2021 (Northern Virginia). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-resilience')
K = Kit()


def at(src, *pairs):
    """Notes for a listing: {line number: note}, found by a piece of the line."""
    lines, out = src.strip('\n').split('\n'), {}
    for piece, text in pairs:
        n = [i + 1 for i, l in enumerate(lines) if piece in l]
        assert n, piece
        out[n[0]] = text
    return out


K.code('budget', r'''
# One deadline for the whole journey. Every step looks at the time that is left. The clock is a number we move ourselves.
class TooLate(Exception): pass
now = 0

def call(name, takes, deadline, usual):
    """takes: how long it lasts today. usual: how long it normally lasts."""
    global now
    left = deadline - now
    if left < usual:
        print(f"  {now:5d} ms  {name}: {left} ms left, usually needs {usual}. Not even started")
        raise TooLate(name)
    spent = min(takes, left)
    now += spent
    if takes > left:
        print(f"  {now:5d} ms  {name}: stopped after {spent} ms, the time is up")
        raise TooLate(name)
    print(f"  {now:5d} ms  {name}: done, {deadline - now} ms left")

def order(stock_ms, payment_ms, deadline=1000):
    global now
    now = 0
    try:
        call("stock", stock_ms, deadline, usual=100)
        call("payment", payment_ms, deadline, usual=400)
        call("save", 50, deadline, usual=50)
        return "order accepted"
    except TooLate as e:
        return f"sorry, please try again ({e})"

for stock_ms, payment_ms in ((100, 400), (700, 400), (100, 5000)):
    print(f"stock takes {stock_ms} ms, payment {payment_ms} ms")
    print("  ->", order(stock_ms, payment_ms))
''')

K.code('jitter', r'''
# 1,000 clients fail in the same moment. When do they come back? We count the arrivals in each 100 ms.
import random
random.seed(7)

def arrivals(pause):
    buckets = {}
    for _ in range(1000):
        t = 0
        for attempt in range(4):
            t += pause(attempt)
            buckets[int(t // 100)] = buckets.get(int(t // 100), 0) + 1
    return buckets

ways = {
    "always 1 second": lambda a: 1000,
    "1, 2, 4, 8 seconds": lambda a: 1000 * 2 ** a,
    "the same with chance": lambda a: random.uniform(0, 1000 * 2 ** a),
}
for name, pause in ways.items():
    b = arrivals(pause)
    print(f"{name:22s} largest crowd in 100 ms: {max(b.values()):5d}   last arrival after {max(b) / 10:.0f} s")
''', long=True)

RETRY = r'''
# A client with a retry budget against a real server that counts what it receives.
import http.client
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
received = 0
broken = lambda n: False                                    # decides whether request number n fails


class Shop(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    wbufsize = -1

    def do_GET(self):
        global received
        received += 1
        self.send_response(503 if broken(received) else 200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


class Client:
    def __init__(self, most=None, ratio=0.1):
        self.conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
        self.most, self.ratio, self.tokens = most, ratio, most

    def once(self):
        self.conn.request("GET", "/")
        r = self.conn.getresponse()
        r.read()
        return r.status == 200

    def get(self, tries=4):
        for attempt in range(tries):
            ok = self.once()
            if self.most is None:                           # no budget: repeat whatever happens
                if ok:
                    return True
                continue
            if ok:
                self.tokens = min(self.most, self.tokens + self.ratio)
                return True
            self.tokens = max(0, self.tokens - 1)
            if self.tokens <= self.most / 2:                # the purse is half empty
                return False
        return False


server = ThreadingHTTPServer(("127.0.0.1", PORT), Shop)
threading.Thread(target=server.serve_forever, daemon=True).start()
for day, rule in (("one failure in 20", lambda n: n % 20 == 0), ("everything fails", lambda n: True)):
    broken = rule
    print(day)
    for name, client in (("no retries at all", None), ("up to 4 tries", Client()), ("4 tries with a budget", Client(most=10))):
        received = 0
        if client is None:
            single = Client()
            good = sum(single.get(tries=1) for _ in range(200))
        else:
            good = sum(client.get() for _ in range(200))
        print(f"  {name:22s} 200 clicks, {good:3d} succeeded, the server received {received}")
server.shutdown()
'''

K.code('breaker', r'''
# A circuit breaker. The clock is handed over, so that we can move it by hand.
class Refused(Exception): pass

class Breaker:
    def __init__(self, clock, limit=3, rest=10):
        self.clock, self.limit, self.rest = clock, limit, rest
        self.state, self.failures, self.opened = "closed", 0, 0
    def call(self, work):
        if self.state == "open":
            if self.clock() < self.opened + self.rest:
                raise Refused("not even tried")
            self.state = "half open"
        try:
            result = work()
        except Exception:
            self.failures += 1
            if self.state == "half open" or self.failures >= self.limit:
                self.state, self.opened = "open", self.clock()
            raise
        self.state, self.failures = "closed", 0
        return result

time = 0
healthy_from = 20
def reviews():
    if time < healthy_from:
        raise ConnectionError("no answer after 1 s")
    return "5 stars"

breaker = Breaker(lambda: time)
waited = 0
for time in (0, 2, 4, 6, 8, 13, 15, 16, 22, 24, 26):
    try:
        answer = breaker.call(reviews)
    except Refused as e:
        answer = f"page without stars ({e})"
    except ConnectionError as e:
        waited += 1
        answer = f"page without stars ({e})"
    print(f"second {time:2d}  {breaker.state:9s} {answer}")
print("customers who waited for nothing:", waited)
''')

BULK = r'''
# One service, two neighbours on a real server. The reviews hang, the stock is healthy.
import http.client
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))


class Neighbours(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):
        time.sleep(2.0 if self.path == "/reviews" else 0.02)
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


class Crowded(ThreadingHTTPServer):
    request_queue_size = 100
    daemon_threads = True


def fetch(path):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    c.request("GET", path)
    c.getresponse().read()
    c.close()


def minute(pool_for):
    """20 customers want reviews and 20 want to buy. Who has waited less than half a second?"""
    quick = []

    def visit(path, came):
        fetch(path)
        if path == "/stock" and time.perf_counter() - came < 0.5:
            quick.append(1)

    jobs = [pool_for(p).submit(visit, p, time.perf_counter()) for _ in range(20) for p in ("/reviews", "/stock")]
    for j in jobs:
        j.result()
    return len(quick)


server = Crowded(("127.0.0.1", PORT), Neighbours)
threading.Thread(target=server.serve_forever, daemon=True).start()

one = ThreadPoolExecutor(10)
print("one pool of 10 workers:     buyers served quickly:", minute(lambda path: one), "of 20")
shares = {"/reviews": ThreadPoolExecutor(4), "/stock": ThreadPoolExecutor(6)}
print("4 for reviews, 6 for stock: buyers served quickly:", minute(lambda path: shares[path]), "of 20")
server.shutdown()
'''

K.code('meta', r'''
# The example of the HotOS paper: a database that can answer 300 requests per second, and an outage of 10 seconds.
LIMIT = 300

def day(new, budget=None, push=None):
    """new: requests per second. budget: at most so many retries per second. push: second in which we let only 100 in."""
    failed, back_at = 0, None
    for second in range(1, 61):
        gone = 11 <= second <= 20                          # the network is away
        arriving = 100 if push and push <= second < push + 3 else new
        retries = failed if budget is None else min(failed, budget)
        demand = arriving + retries
        ok = not gone and demand <= LIMIT                  # above the limit every answer is too late
        failed = 0 if ok else arriving                     # each failed request is repeated once
        if second > 20 and ok and back_at is None:
            back_at = second
    return f"works again in second {back_at}" if back_at else "still down after 60 seconds"

for new in (140, 150, 160, 280):
    print(f"{new} per second, every failure repeated once: {day(new)}")
print("280 per second, at most 15 retries per second:", day(280, budget=15))
print("280 per second, only 100 let in from second 40 to 42:", day(280, push=40))
''', long=True)

K.code('zones', r'''
# How much must run so that one zone may fail and nobody has to react?
from math import ceil
needed = 60                          # servers for the busiest hour
print("zones   per zone   in all   extra   load on a normal busy day")
for zones in (2, 3, 4, 6):
    per_zone = ceil(needed / (zones - 1))
    total = per_zone * zones
    print(f"{zones:5d} {per_zone:10d} {total:8d} {total / needed - 1:7.0%} {needed / total:12.0%}")
''')

K.code('shuffle', r'''
# Shuffle sharding: how many hands are there, and how much do two hands share?
from math import comb

def overlap(servers, hand):
    """Chance that another random hand shares exactly k servers with mine."""
    return [comb(hand, k) * comb(servers - hand, hand - k) / comb(servers, hand) for k in range(hand + 1)]

for servers, hand in ((8, 2), (20, 4), (100, 5), (2048, 4)):
    p = overlap(servers, hand)
    print(f"{servers} servers, {hand} for each customer: {comb(servers, hand):,} hands")
    print("   shares 0, 1, 2 ... with me:", "  ".join(f"{x:.2%}" for x in p[:3]), " all:", f"1 in {comb(servers, hand):,}")
customers = 1000
print("one bad customer among", customers, "on 8 servers takes down with him")
print("   everybody on all servers:", customers - 1)
print("   four fixed pairs        :", round((customers - 1) / 4))
print("   hands of two            : about", round((customers - 1) / comb(8, 2)))
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('budget', 'One slow neighbour, and a budget of time', f'''
<h3>The dinner with a train to catch</h3>
<p>Four friends eat in a restaurant, and their train leaves at nine. They tell the waiter as they sit down. The waiter tells the kitchen, and the cook, who sees that it is twenty past eight, says honestly that the roast will take an hour, so would they like the soup. Everyone catches the train. At the next table sits a family with the same train, but nobody has mentioned it. Their roast arrives, beautifully done, at half past nine, in front of four empty chairs.</p>
<p>In a system made of services the customer always has a train to catch. He waits two seconds, perhaps three, and then he closes the page. The waiter is the first service, the cook is a service further back, and the roast in front of the empty chairs is an answer that nobody reads any more. In this chapter we ask how a service can stay useful while its neighbours are slow, broken or overwhelmed. This ability is called <b>resilience</b>. The picture of the restaurant is friendlier than reality in one point: a family that has left does not block the kitchen, but in a computer every forgotten roast occupies a thread, a connection and a place in the pool.</p>
<h3>How slowness travels upwards</h3>
<p>A neighbour that is dead is easy to live with, since it refuses at once. A slow neighbour is dangerous. Suppose that your service gets 100 requests per second and that each one asks the review service, which normally answers in 50 ms. Then, by Little's law, 100 × 0.05 = 5 threads are busy with reviews. One morning the reviews need 5 seconds. Now 100 × 5 = 500 threads are wanted, and you have 200. After two seconds every thread of your service stands in the corridor of the review service, and nobody is left to serve a customer who only wanted to log in.</p>
<p>From outside, your service is now the broken one, and the services that call you begin to suffer in the same way. A fault in an unimportant corner has climbed to the front door. This is called a cascading failure, and nearly every technique in this chapter exists to stop it at one of its steps.</p>
<h3>From a limit for each call to a limit for the journey</h3>
<p>You already know the first defence, a timeout for every call. But separate timeouts add up. If a request makes three calls after one another and each may take a second, it may take three seconds, although the customer waits for two. And if each of the three services behind you calls others with timeouts of their own, nobody can say any more how long the whole may last.</p>
<p>The better idea is to give the whole journey one end, a <b>deadline</b>. It is a point in time and not a length. When the request arrives, the first service writes down that the answer must be ready at 12:00:02. Before each step it subtracts the clock from the deadline, and the result is the time that is left. It hands the deadline on with every call, for example in a header, and the next service does the same. Each one can now make the decision that the cook made: is what is left enough for what I am about to do?</p>
<h3>Watch the empty chairs</h3>
<p>The animation shows a chain of three services. In the first preset everyone works to the end without knowing of the customer's patience. Look at the red part. Then the second preset hands the time on.</p>
{viz('sdsvbudget')}
<p>In the first run 600 ms of work were done after the customer had left. In the second run service C looked at the clock, saw that 300 ms were left and that it would need 900, and refused. The customer did not get what he wanted in either case. But in the second one he heard of it early, while he was still there, and C was free for somebody else. When a system is overloaded, this is the difference between a system that spends its strength on empty chairs and one that serves at least those who are still sitting there.</p>
<h3>By hand, with the clock</h3>
{steps('An order with a deadline of 1,000 ms', [
    'The request arrives at 0. The deadline is 1,000.',
    'The stock service is asked. It needs 700 ms today, and normally 100. The clock now shows 700.',
    'Time left: 1,000 − 700 = 300 ms.',
    'The payment normally needs 400 ms. 300 is less than 400, so it is very likely that it would be cut off in the middle.',
    'A payment that is cut off in the middle is the worst case, because nobody knows whether the money has moved. So it is not started.',
    'The customer reads after 700 ms that he should try again, and nothing has to be cleaned up.'])}
<p>The program plays this and two other mornings. The clock is a plain number that we move ourselves, so you can follow every step.</p>
{run('budget')}
<p>On the first morning everything takes as long as usual, and 450 ms are left at the end. The second one is the example from above. The payment was not even started, and that is written in the log, which helps enormously the next day. On the third morning the stock is quick and the payment hangs. The payment gets all of the time that is left, 900 ms, and is then stopped. The last step, saving, is never reached, and here a careful designer frowns. If the payment did go through on the other side, the order is not saved. This is why payments need a key and a state called pending, as you learned in the chapter on delivery. If you change the deadline to 1,200, the second morning succeeds as well.</p>
<h3>Telling others to stop</h3>
<p>There is a second half to this idea. When a customer leaves or a deadline passes, the work that has already begun somewhere should stop. This is called cancellation. In gRPC and in Go it is built in, so that the end of a request travels down the chain and the database query is stopped as well. With plain HTTP you can at least notice that the connection was closed. It is worth the trouble, since the doomed work happens exactly when you can afford it least.</p>
<p>Two practical remarks. Different computers have slightly different clocks, so many systems hand on the time that is left and not the time of day, which is wrong by the travel time but not by the difference of the clocks. And leave yourself a small reserve. If you use up the last millisecond for waiting, you cannot even send the message that it did not work.</p>
<h3>What it costs</h3>
<p>A deadline must be carried through every function and every call, and one careless library in the middle breaks the chain. There is also work that must not be stopped by the impatience of a customer. If the money has been taken, the order has to be saved, whether he is still there or not. Such steps belong into a queue or a workflow that has its own, much longer time. So the deadline governs what the customer waits for, and what has been promised is carried out without him.</p>
<h3>A longer timeout does not make a system more tolerant</h3>
<p>When errors appear, somebody raises the timeout from 2 to 10 seconds, and for a slow afternoon that even helps. On the day of the real trouble it does the opposite. Five times as many requests stand in the corridor, five times as many threads are held, and the collapse comes sooner. Being tolerant means letting go early.</p>
<p>Give the whole journey one end, tell everybody on the way how much is left, and do not start what can no longer be finished.</p>
''', kw=['resilience', 'cascading failure', 'deadline', 'deadline propagation', 'time budget', 'cancellation', 'Little\u2019s law', 'slow dependency'])

K.lesson('retries', 'Trying again without doing harm', f'''
<h3>The busy telephone line</h3>
<p>A radio station gives away two tickets, and the first caller gets them. A thousand people call at the same time, 999 hear the engaged tone, and all of them press the button for repeating at once. The line stays engaged for an hour. Each single person behaves reasonably, since trying again costs nothing and might work. Together they make sure that it works for nobody, not even for the doctor who urgently needs to reach the station.</p>
<p>A <b>retry</b> is a second try after a failure, and it is the most helpful and the most dangerous thing in this chapter. It is helpful because many failures are small accidents that are over a moment later: a lost packet, a server that is just being replaced. It is dangerous because a failure can also mean that there is too much to do, and then the second try is more of what made it fail. The people in the example at least notice after a while that it is pointless. A program does not get tired.</p>
<h3>Multiplication</h3>
<p>One service that tries up to four times makes at worst four requests out of one. That sounds bearable. But services stand behind one another. If the first one tries four times, and the second one tries four times for each of these, and so does the third, then the last one in the chain receives 4 × 4 × 4 = 64 requests for one click. The engineers at Google use this very example in their book, and Amazon calculates that five layers with three tries each put 243 times the load on the database at the bottom.</p>
{viz('sdsvstorm')}
<p>You have seen that nobody in the picture did anything stupid. Each layer had the modest rule to try a few times. The third preset shows the first cure: only one layer repeats, and the others hand a failure straight up. Which layer should it be? The one directly above the place where it went wrong, because it knows best what happened and because everything above it does not have to start again from the beginning. In return the other layers must be able to recognise that repeating has been taken care of, and some companies have a special answer for this that says overloaded, do not retry.</p>
<h3>Not all at the same moment</h3>
<p>From the chapter on queues you know the second cure. After each failure the client waits longer, 1 second, then 2, then 4, and it adds chance, so that clients that failed together do not come back together. The added chance is called jitter. The program lets 1,000 clients fail in the same moment and counts how many come back in the same tenth of a second.</p>
{run('jitter')}
<p>With a fixed pause the whole crowd of 1,000 comes back at once, four times. Doubling the pause does not help against that either. The crowds come at greater distances, but each one still has 1,000 members. Only chance pulls them apart: the largest crowd is 157, and it all lasts no longer. If you give the first pause more room, for example 4,000 in place of 1,000, the largest crowd shrinks to 52, and in return the last arrival comes only after 55 seconds. Spreading more widely always means that somebody waits longer.</p>
<h3>What a pause cannot do</h3>
<p>Now a thought that many experienced people have missed. Waiting spreads the load in time, but it does not make it smaller. If a service is down for an hour, and new customers arrive all the time, then the later tries of the early customers meet the first tries of the later ones. After a short while just as many requests per second arrive as without any pause. With four tries it is four times the normal load, only better mixed. The pause helps against a short accident. Against a long one you need a limit on the number.</p>
<h3>Pocket money</h3>
<p>So the client gets a budget. Google uses the rule that retries may make up at most 10 percent of the requests of a client. As long as only one request in a hundred fails, every failure is repeated and nobody notices the rule. If everything fails, the load grows to 1.1 times and not to three times the normal one.</p>
<p>The gRPC library has a neat way to calculate this, without looking at the clock. The client has a purse with, say, 10 tokens. Each failure costs one token, and each success puts a tenth of a token back. As long as more than half of the purse is full, retries are allowed. In the animation you type the results of the calls yourself. Watch what happens after the fifth failure in a row, and then what happens to the first few successes.</p>
{viz('sdsvtokens')}
<p>The single failure at the beginning was repeated without discussion. In the long row of failures the purse fell below the line, and from then on each failure was simply reported. Notice that the purse fills slowly afterwards. The client stays careful until there have been many successes, and that is just what a service needs that is only getting up again.</p>
<h3>Counted at a real server</h3>
<p>The next program sends 200 clicks to a real server that counts what it receives. On the first day one request in 20 fails, and on the second day all of them do. Three clients take part, one without retries, one with up to four tries, and one that has a purse as well.</p>
{real('retry_budget', RETRY, at(RETRY, ('received += 1', 'The server counts every request, wanted or not.'), ('if self.most is None', 'The client without a budget goes on, whatever happens.'), ('self.tokens + self.ratio', 'A success earns a tenth of a token.'), ('self.tokens - 1', 'A failure costs a whole one.'), ('self.tokens <= self.most / 2', 'Half empty: report the failure and do not repeat.'), ('lambda n: n % 20 == 0', 'A normal day with small accidents, and a day on which nothing works.')), needs=('http',), why='It opens a real server and counts the requests that arrive.')}
<p>On the normal day both clients with retries reach 200 successes out of 200, at a price of only 10 additional requests. This is why nobody wants to do without retries. On the bad day nobody succeeds, and the server without protection received 800 requests, four times as many as there were clicks, at the very hour when it was in trouble. With the budget it received 203. Three additional tries, and then the client had understood. If you set most to 100, the client needs longer until it understands, and the server receives 237.</p>
<h3>A lesson from a large outage</h3>
{story('When clients forget how to step back', '7 December 2021', 'At 7:30 in the morning an automatic activity that added capacity to a service of AWS triggered an unexpected behaviour in a large number of clients inside the internal network. A surge of new connections overwhelmed the network devices between two networks. Delays and errors led to still more connection attempts and retries, and so the congestion kept itself alive. The clients had well tested rules for stepping back. A hidden fault prevented them from doing it well enough on this day. The devices had fully recovered at 2:22 in the afternoon.', 'https://aws.amazon.com/message/12721/')}
<p>The code that failed had been in use for years. It is in the nature of such code that it is only needed on the worst day, so a rule for stepping back that has never been tried under real pressure is a hope and not a protection.</p>
<h3>What may be repeated at all</h3>
<p>Before you think about how often, ask whether. A request that only reads may be repeated freely. A request that changes something needs a key, so that the other side can recognise the second try. An answer such as 400 or 404 will be the same tomorrow, and repeating it is pointless. And 503 with the header Retry-After tells you how long to wait, and you should obey it.</p>
{field('retries', [
    ['Traffic at the database triples in the minute after a small fault', 'Several layers repeat. Decide on one, and take the retries out of the others'],
    ['Customers are charged twice', 'A request that changes something is repeated without a key. Switch the retries off until there is one'],
    ['A library repeats without telling you', 'Read its defaults. Many clients for databases and cloud services do this on their own'],
    ['Nobody knows how many requests are retries', 'Count them separately. A rising share is one of the earliest signs of trouble']])}
<h3>The belief in the lucky fourth try</h3>
<p>If one request fails in a hundred by accident, then two in a row fail once in ten thousand, and three in a row once in a million. The second try brings nearly all the benefit. The third brings a little, and a fourth brings almost nothing on a good day and a disaster on a bad one. One or two retries with a purse are enough for nearly every call.</p>
<p>So repeat small accidents, at one place in the chain, after a pause with chance in it, and stop repeating as soon as failure has become the normal case.</p>
''', kw=['retry', 'retry amplification', 'exponential backoff', 'full jitter', 'retry budget', 'token bucket', 'retry throttling', 'idempotent', 'Retry-After', '7 December 2021'])

K.lesson('breaker', 'The circuit breaker, and what to show in the meantime', f'''
<h3>The fuse in the cellar</h3>
<p>In your house there is a small switch that jumps when too much current flows. The lamp goes out, and you are annoyed. But the cable in the wall does not begin to burn. The switch does not repair anything. It only separates the sick part from the healthy one, and it stays open until somebody has had a look and pushes it back.</p>
<p>The <b>circuit breaker</b> in software was named after this switch. It sits between your service and a neighbour, and all calls to this neighbour go through it. When too many of them fail, it opens, and from then on every call gets its refusal at once, without disturbing the neighbour. Michael Nygard made the idea popular with his book Release It. In two points the software version differs from the one in the cellar. Nobody has to go down and push it back, because it tries by itself from time to time. And there is not one for the house but one for each neighbour.</p>
<h3>What it is good for</h3>
<p>A timeout limits how long one customer waits. If the reviews have been dead for ten minutes, however, each of your customers still waits for a second before he sees the page without stars. Ten thousand people pay the same second to learn the same thing. That is absurd, since you knew it after the third. And the neighbour, who is trying to get up, gets all these useless calls as well. So the breaker saves time for your customers, threads for you, and peace for the neighbour.</p>
<h3>Three states</h3>
<p>In the normal state current flows, and therefore this state is called closed, which confuses everybody at first. The breaker counts failures. If there are too many, it opens. While it is open, no call goes through. After a rest it becomes half open, which means that it lets one single call through as a trial. If this one succeeds, the breaker closes. If it fails, the rest begins again.</p>
<p>In the animation you write down for each second whether the neighbour is up or down. Follow the count of failures at first, and then look for the moment at which the neighbour is back and the breaker does not know it yet.</p>
{viz('sdsvbreaker')}
<p>In the first preset the neighbour was down for seven seconds, and only three calls had to wait for it. Four were refused at once. In the third preset the breaker is nervous and opens after one single failure. There the neighbour failed only four times in 14 seconds, and still the breaker refused six calls that would have worked. So a breaker can also be the disturbance itself, and how sensitive it is matters a lot.</p>
<h3>Build one</h3>
<p>The class below is complete. It gets the clock handed over, as you learned in the chapter on anatomy, so that we can move the time by hand. The reviews are dead until second 20. Look at how many customers wait, and what they all get to see.</p>
{run('breaker')}
<p>Three customers wait for the dead service, at seconds 0, 2 and 4, and then the breaker opens. For the next ten seconds nobody waits any more. At second 15 the rest of ten seconds is over, a trial goes out and fails, and this is the fourth and last customer who waited for nothing. Now something instructive happens. The reviews are healthy from second 20 on, but at 22 and 24 customers still get a page without stars, because the breaker is resting until 25. Only the trial at 26 closes it. If you set rest to 3, the recovery is noticed sooner, and in return more customers have to serve as a trial.</p>
<h3>And what does the customer see</h3>
<p>The breaker answers the question of when to stop calling. It does not answer what to do then. For this you need a plan B, called a <b>fallback</b>. In our program it is a page without stars, and this is the best kind: leave out what is not essential. Another one is to show the last known value with a remark that it may be old. A third is to take the wish and to fulfil it later, through a queue. This behaviour, in which a system does less but does it reliably, is called graceful degradation.</p>
<p>Not everything has a plan B. If the payment is down, you must not show a page that pretends it worked. Then an honest error is the right answer. Make this decision with the people who know the business, since it is not a technical one. Is it better to sell a book without knowing whether it is in stock, or not to sell it? A bookseller and a hospital will answer differently.</p>
<p>And be careful with clever fallbacks. If the plan B for a dead cache is to ask the database directly, then the plan B is a flood. A path that is only used in emergencies is tested only in emergencies. The best fallback is either extremely simple or in use every day.</p>
<h3>How the count is really done</h3>
<p>Three failures in a row are a good model and a poor rule in practice. With 1,000 calls per second, three in a row happen by accident, and with a neighbour of whose ten servers one is dead, they almost never happen. Real libraries therefore look at the share of failures in a window of time. For example, they open when more than half of at least 20 calls in the last ten seconds failed. The smallest number is important, because one failure out of one call at night would otherwise be 100 percent. Slow answers are often counted as failures as well.</p>
<p>It also matters what counts as one neighbour. If the other service has ten machines and one is dead, then a common breaker sees 10 percent of failures and either does nothing or shuts out all ten. In this case it is better to keep the books for each machine, and this is exactly the outlier detection of the load balancer.</p>
{versus('Which protection for which trouble', ['', 'Timeout', 'Retry with a budget', 'Circuit breaker'], [
    ['The question it answers', 'How long do I wait this time', 'Is it worth another try', 'Is it worth calling at all'],
    ['Helps with', 'One slow answer', 'Small, rare accidents', 'A neighbour that is down for minutes'],
    ['Does harm when', 'It is shorter than normal answers', 'It runs without a limit', 'It opens for a small part of the trouble'],
    ['Needs', 'Measured times', 'Requests that may be repeated', 'A plan B']],
    'Always the first, nearly always the second, and the third where a neighbour is not essential.')}
<h3>Reasons to do without</h3>
<p>Not everybody loves breakers. The engineers who wrote about this for the library of Amazon point out that a breaker gives a system a second mode of operation, that such modes are hard to test, and that they can prolong the recovery. They prefer the purse from the last lesson, because it limits only the additional load and always lets the first tries through. That is a good argument. If the neighbour is essential for you, an open breaker means that you are down as well, and then you gain little. Its best place is in front of neighbours that you can do without.</p>
<h3>A breaker does not make anything more reliable</h3>
<p>People sometimes list the breaker as a measure for more availability. Yet it does not make a single call succeed that would otherwise fail. What it does is limit the damage and win time. If your page is still useful without the reviews, the credit goes to the decision that it should be, and the breaker only makes sure that this decision is applied quickly.</p>
<p>Stop asking somebody who does not answer, look in on him now and then, and know beforehand what you will show in the meantime.</p>
''', kw=['circuit breaker', 'closed', 'open', 'half open', 'fallback', 'graceful degradation', 'Michael Nygard', 'failure rate', 'sliding window', 'modal behaviour'])

K.lesson('bulkheads', 'Bulkheads: a leak in one room only', f'''
<h3>Walls in the belly of a ship</h3>
<p>A large ship is divided by strong walls below the water line. If the hull is damaged in one place, one chamber fills with water, and the ship lies a little deeper and sails on. Without these walls the water would run through the whole hull, and a hole the size of a table would be enough to sink a ship of a hundred metres. The walls are called bulkheads. They are expensive, they take away room, and on most voyages nobody needs them.</p>
<p>In a service the water is waiting work, and the chambers are the limited things that it can fill: threads, connections, memory. If all kinds of work share one pool, then one kind that hangs can fill all of it. A <b>bulkhead</b> in software gives each kind its own share. The comparison fits unusually well. Only one thing is different: a ship's wall stands where it stands, while a share in software can be changed with a setting, and so it often is at the wrong moment.</p>
<h3>Why the timeout is not enough</h3>
<p>You could object that we already have timeouts, so that nobody hangs for ever. Let us calculate. A service has 12 workers. Each second three customers want to see reviews and three want to buy. The reviews hang, and the timeout is 8 seconds. After one second three workers hang, after two seconds six, after four seconds all twelve. The first of them comes back in the ninth second and is taken at once by the next one who wants reviews. The buyers find nobody. With a timeout of 2 seconds only six workers would hang at any time, and the shop would live. But are you sure that you have set every timeout correctly, and that traffic will not double?</p>
<p>The animation shows these twelve workers. Try the first preset and then the second one, in which four of them are reserved for reviews.</p>
{viz('sdsvbulk')}
<p>With one pool the shop was dead from the fourth second on, although nothing was wrong with the stock or with the buying. With separate shares the reviews filled their four places and no more. All additional requests for reviews were refused at once, and that is not a flaw of the solution. It is the solution. The third preset shows that a short timeout reaches the same as long as the numbers are right. In practice you use both, since the bulkhead holds even when somebody has made a mistake with the timeout.</p>
<h3>The same with real threads</h3>
<p>The program starts a real server on which reviews take 2 seconds and the stock takes 0.02. Forty customers come at once, half for each. We count how many buyers have been served in less than half a second.</p>
{real('bulkheads', BULK, at(BULK, ('time.sleep(2.0', 'The reviews hang. The stock is as quick as ever.'), ('and time.perf_counter() - came < 0.5', 'The clock starts when the customer comes and not when a worker has time for him.'), ('one = ThreadPoolExecutor(10)', 'Everybody shares the same ten workers.'), ('shares = {{'.replace('{{', '{'), 'The same ten workers, divided.')), needs=('http',), why='It opens a real server and forty connections.')}
<p>With the common pool about half of the buyers were served quickly. They were lucky, since they came before the tenth request for reviews had taken the last worker. The others stood behind a door that had nothing to do with them. With divided shares all 20 were served, with the same number of workers. Nothing became faster and nothing was added. If you change the shares to 9 and 1, the buyers are normally still served in time, one after the other, because a single worker who does not hang can do a lot: at 0.02 seconds each, it serves 20 buyers in 0.4 seconds.</p>
<h3>How large should a share be</h3>
<p>Use Little's law once more. For the reviews in a healthy state, 30 requests per second at 50 ms need 1.5 workers. Give them 5, so that normal ups and downs have room. With this share and a neighbour that hangs for 1 second you can still ask 5 times per second, and the rest is refused. The sum of the shares may even be larger than the number of threads, because it is unlikely that all neighbours hang at the same time. In that case a simple counter for each neighbour is enough: whoever wants to call raises it, whoever is done lowers it, and at 5 the next one is refused. This counter is called a semaphore, and it costs next to nothing.</p>
<h3>Bulkheads of every size</h3>
<p>The idea works at every scale. Inside a process it is a counter for each neighbour. In front of the database it is a separate pool for reports, so that the monthly statistics cannot take the connections of the shop. Among services it is a separate group of machines for the important customers or for the mobile app. At the largest scale the whole system is built several times, each time complete with its own servers and its own database, and every customer belongs to one of these copies. Such a copy is called a <b>cell</b>. If a cell breaks, its customers are affected and nobody else. A later chapter on several regions returns to cells.</p>
{table(['The wall stands between', 'What it protects', 'What it costs'], [
    ['Neighbours inside one process', 'Threads', 'A counter and a sensible number'],
    ['Kinds of work on the database', 'Connections', 'A second pool'],
    ['Groups of machines', 'Processor and memory', 'Each group needs its own reserve'],
    ['Cells', 'Everything, even against a bad release', 'Several databases, and nobody sees all customers at once']])}
<p>From top to bottom the walls get stronger and more expensive. Begin with the counter for each neighbour, since it is almost free. Separate the pools as soon as slow and fast work meet on one database. Cells are for companies in which an outage for everybody would cost more than running everything several times.</p>
<h3>The price of walls</h3>
<p>Walls waste. If the share of the buyers is full while the share of the reviews is empty, buyers are turned away beside idle workers. The smaller the shares, the more often this happens, because small numbers vary more strongly than large ones. Twenty neighbours with a tiny share each can be worse than no walls at all. So put walls where the harm is large, and that means between the essential and the pleasant, and not between everything and everything.</p>
<h3>Asynchronous code does not make walls superfluous</h3>
<p>In a program with an event loop or with virtual threads there is no pool that fills up, and so some people think that the problem has gone. It has only moved. Ten thousand waiting requests take memory, hold open connections, and all rush to the neighbour in the moment in which it comes back. If threads no longer set the limit, you have to set one yourself. This is one of the reasons why newer frameworks have a setting for the greatest number of calls at the same time.</p>
<p>Decide beforehand how much each neighbour may take from you, and make sure that the most important work never has to stand in line behind the least important.</p>
''', kw=['bulkhead', 'thread pool', 'semaphore', 'concurrency limit', 'cell', 'isolation', 'blast radius', 'Little\u2019s law'])

K.lesson('meta', 'Metastable failures: down, although nothing is broken', f'''
<h3>The traffic jam without an accident</h3>
<p>On a busy motorway somebody brakes for a moment because a bird flies past. The car behind him brakes a little harder, the next one harder still, and half a kilometre further back the cars stand still. The bird has long gone. The first driver is home already. And the jam is still there two hours later, because just as many cars arrive at its end as leave at its front. If the same bird had flown past at three in the morning, nothing would have happened.</p>
<p>Many large outages have this shape. There is a cause, it is small, it is repaired, and nevertheless the system stays down. In 2021 four researchers and engineers gave this a name in a short paper, <b>metastable failure</b>. The cars are requests, the bird is the trigger, and the jam that feeds itself is what the paper calls the sustaining effect. There is one difference that you should keep in mind. A traffic jam dissolves in the evening because people go home. In a computer system the retries do not go home.</p>
<h3>Stable, vulnerable, stuck</h3>
<p>Imagine a ball in a landscape with a shallow hollow on a hillside. If you push it gently, it rolls back. If you push it harder, it leaps over the edge and rolls down into the valley, and there it stays, even if you stop pushing. The paper speaks of three states in this sense. In the <b>stable</b> state the system returns by itself after any trigger. In the <b>vulnerable</b> state everything works, all the graphs are green, and yet a push of the right size is enough. In the <b>metastable</b> state the system is busy to the limit and does almost nothing useful.</p>
<p>The treacherous thing is the state in the middle. It is not visible, since the system is fast and healthy. And it is not even a mistake to be there, because running with little reserve saves money. Most systems of the world live in the vulnerable state in their busiest hour, without knowing it.</p>
<h3>The example with numbers</h3>
<p>The paper calculates with a database that answers quickly as long as it gets fewer than 300 requests per second. If it gets more, the answers become so slow that every client gives up. The application sends one query for each customer and repeats it once if there was no answer. It has 280 customers per second. That fits. Now the network is gone for ten seconds. When it comes back, 280 new requests arrive per second, plus 280 repeated ones. That makes 560, far above 300. All of them come too late, all are repeated, and the next second is the same.</p>
{fx('When can the system come back by itself', '<p>new requests + repeated requests ≤ what the system can do</p>', 'If every failure is repeated once, this means 2 × load ≤ limit, so load ≤ 150 for a limit of 300. Above 150 the system is vulnerable.', key=True)}
<p>In the animation the outage lasts only three seconds. Watch the bars after second 6, when the network is healthy. Then compare the four presets.</p>
{viz('sdsvmeta')}
<p>In the first preset the system never comes back, although nothing is broken any more. In the second one it carries only 140 requests per second, and the repeated ones fit in as well. With a budget for retries it survives even at 280. And in the last preset somebody turned half of the people away for two seconds, and that was enough. This last picture shows what makes such failures so strange. You repair the system by doing less.</p>
<h3>Find the edge</h3>
<p>The program calculates the example of the paper for 60 seconds with an outage from second 11 to second 20. It should show where the edge between stable and vulnerable lies.</p>
{run('meta')}
<p>At 150 requests per second the system is well again in second 21, immediately after the outage. At 160 it is still down after a minute and would be for ever, because 2 × 160 = 320 is above 300. Between health and disaster there are ten requests per second, and until the outage nobody could see the difference. The last two lines are the two ways out. With at most 15 retries per second the total is 295, which fits. Without a budget, somebody has to intervene. If only 100 customers are let in from second 40 to 42, the pile of repeated requests melts, and after second 42 all 280 can come in again without any trouble.</p>
<h3>It really happens</h3>
{story('DynamoDB and the lists that had become too long', '20 September 2015', 'The storage servers of DynamoDB regularly ask a metadata service which pieces of data belong to them. If the answer takes too long, a server takes itself out of service. A new feature had made these lists much longer, and nobody had been watching their size. At 2:19 in the morning a brief network fault made many servers ask at the same time. The answers took longer than allowed, so the servers withdrew and asked again, and the metadata service was so busy with the repeated requests that engineers could not even add capacity to it. At 5:06 they paused the requests to the metadata service altogether. Then they could add capacity, and by 7:10 most customers could work normally.', 'https://aws.amazon.com/message/5467D2/')}
<p>Everything is there: a vulnerable state that had grown quietly, a small trigger, a loop of repeated requests, and a way out that began with switching the requests off. A second study examined 21 such failures at large companies. In more than half of them retries kept the failure alive, and the outages lasted between 1.5 and 73.5 hours, most of them between 4 and 10.</p>
<h3>Other loops than retries</h3>
<p>Retries are the most common engine, but not the only one. A cache can be one. A shop with a hit rate of 90 percent needs a database for a tenth of the reads. If the cache is emptied, ten times the load hits the database, the answers come too late, and because they come too late, they are never written into the cache. So it stays empty. Slow error paths are another engine, when handling an error costs more than handling a request, for example because of long reports in the log. And the restarts of healthy copies from the last chapter are a third one. You recognise the pattern by asking: does a failure in my system create more work than a success?</p>
<h3>How to get out, and how not to get in</h3>
<p>Getting out always means reducing the load strongly, and more than seems necessary, until the loop is broken. Turn away a large part of the traffic, switch the retries off, and then let people in again step by step. Adding servers helps less than one would think, because new servers start with cold caches and themselves cause load. Restarting everything often makes it worse.</p>
<p>Not getting in means weakening the loop. A budget for retries is the first measure, limits for the queues the second, and shedding load early the third, all of which you know by now. A reserve helps as well, but only the arithmetic above tells you how much. For our example it would be half of the machine. A budget is much cheaper than that.</p>
{note('Ask of every design: if this part is gone for ten seconds, does it come back by itself at the busiest hour? If you cannot answer with numbers, try it in a test.', 'tip')}
<h3>Finding the trigger is not the end of the inquiry</h3>
<p>After an outage people look for the cause and find the bird, a network fault or a release. They repair that and are satisfied. But next time it will be a cat. The trigger decides when it happens, and the loop decides how long it lasts. The authors of the paper therefore suggest calling the loop the true cause. If the loop is weak, a hundred triggers a year pass by without anybody noticing.</p>
<p>A system that is healthy only as long as nothing pushes it is not healthy. Look for the loops in which a failure creates more work, and break them on a quiet day.</p>
''', kw=['metastable failure', 'trigger', 'sustaining effect', 'vulnerable state', 'goodput', 'retry storm', 'load shedding', 'DynamoDB 2015', 'cold cache', 'feedback loop'])

K.lesson('static', 'Static stability: ready before it happens', f'''
<h3>The lamp in the drawer</h3>
<p>In the evening the power fails in the whole town. In one house somebody opens a drawer, takes out a lamp with a charged battery, and goes on reading. In the next house somebody wants to buy a lamp. The shop is dark as well, its door is electric, and half of the town is standing in front of it. Both families had a plan for a power cut. But the plan of the second one needed exactly the things that a power cut takes away.</p>
<p>A design that goes on working without having to do anything when something breaks is called <b>statically stable</b>. Static means that nothing has to move. The lamp in the drawer is capacity that is already running. The shop is everything that would have to help you in an emergency: the service that starts new machines, the one that distributes settings, the colleague who has to be woken up. The comparison is imperfect in that a lamp costs little, while capacity that waits costs money every day.</p>
<h3>Two kinds of machinery</h3>
<p>To see why the shop is dark so often, one has to know a distinction that runs through all large systems. The <b>data plane</b> is the part that does the daily work: passing on packets, answering queries, serving pages. The <b>control plane</b> is the part that makes changes: starting a machine, creating a database, adding an entry to a load balancer. The control plane is more complicated by far. It has to look for a free place, reserve things, inform many others and undo it all if a step fails. It is also used much less. For both reasons it fails more often.</p>
<p>And it fails at the wrong time. If a data centre breaks, all customers of the cloud notice it in the same minute, and all of them ask the control plane for replacements. The engineers at Amazon describe that their own services are built so that they do not need this help. A machine that is running goes on running, even if the service that starts machines is down.</p>
<h3>How much is enough</h3>
<p>Cloud providers offer several separate data centres in one region, called <b>availability zones</b>. If your busiest hour needs 12 servers and you want to survive the failure of a zone without starting anything, the remaining zones together must have 12. With three zones each needs 12 ÷ 2 = 6, and that makes 18 in all, 50 percent more than necessary. Try this in the animation, and look at what happens in the second preset, where the reserve is only a promise.</p>
{viz('sdsvstatic')}
<p>In the first preset the failure of the zone was a non event. In the second one the same failure left four servers missing, and the call for new ones went unanswered. With the hook for starting new servers it would have worked, after some minutes. Plans that depend on it are not wrong as such. They are cheaper, and they accept a gap. What is dangerous is only to have such a plan and to believe that one has the other kind.</p>
<h3>More zones make the reserve cheaper</h3>
{run('zones')}
<p>With two zones everything has to exist twice, 100 percent extra. With three it is 50 percent, with four 33, with six 20. The last column says the same from the other side. With three zones each server may only be loaded to 67 percent in the busiest hour, so that it can take on the share of the lost zone. The formula is simple: the extra share is 1 ÷ (zones − 1). If you change needed to 61, the numbers per zone are rounded up and the extra share becomes a little larger, because there are no half servers.</p>
<p>This also explains a common accident. A service runs in three zones, its servers are loaded to 85 percent, and the team feels safe because it uses three zones. If one fails, 85 × 3 ÷ 2 = 127 percent is demanded of the rest. They were not in three zones for safety. They had three places in which it could begin.</p>
<h3>Keep the last known answer</h3>
<p>Servers are only one thing that can be kept ready. The second is knowledge. Many services ask others for something that rarely changes: settings, the list of customers, the keys for checking a login. If such a service is away, the question is what your program does. A fragile one stops. A stable one goes on with the last copy that it has, for hours if necessary, and reports that it cannot renew it. So load such data in the background and not in the path of a request, keep the last good copy on disk, and never replace a good copy by an empty one. An empty list of customers is almost never the truth. It is a fault that looks like an answer.</p>
<p>A related idea is called constant work. A service that sends only the changes to its machines has much to do on a turbulent day. One that sends the complete list every ten seconds, whether something has changed or not, has the same work on every day. It seems wasteful, and it has the wonderful property that no disturbance can overload it. The health checks of a load balancer work like this. They cost the same whether all servers are healthy or all are sick.</p>
<h3>Look for the hidden shop</h3>
<p>Go through your own emergency plan and ask at each step what it needs. The deployment tool needs the login service, the login service needs the database that has just failed. The instructions are in a wiki that runs in the same data centre. The alarm goes out by a messenger that is hosted by the same provider. Facebook experienced this in October 2021, as you know from the chapter on networking, when the tools for the repair needed the network that was to be repaired.</p>
{field('static stability', [
    ['A zone fails and the rest collapses a minute later', 'The servers were too full. Calculate the load that is allowed with one zone less, and set an alarm for it'],
    ['Autoscaling did not react during the outage', 'It needs the control plane. Use it for the daily ups and downs and not for emergencies'],
    ['After a restart the service cannot start because the settings service is away', 'Keep the last good copy on the disk and start with that'],
    ['The failover was never tried', 'Take a zone out on purpose on a quiet morning, with everybody at the desk']])}
<h3>What it costs, and for whom it is not</h3>
<p>Half as many servers again is a lot of money. For an internal tool that may be away for an hour once a year, the cheaper plan is the right one. For a payment service it is cheap insurance. There is also a limit to what it protects against. If the error is in your own program, all zones have it, and the reserve runs the same faulty code. For that you need other means, such as releases in small steps.</p>
<h3>Automatic is not the same as stable</h3>
<p>A system that notices a failure, decides and starts replacements in two minutes looks more modern than one in which half of the machines are bored. But each of these steps can fail, and each is needed at a moment in which much is failing. The best reaction to a failure is none, because everything that is needed is already running.</p>
<p>Whatever you would need in an emergency should already be in use when it comes. Everything else is a wish list for a shop that may be closed.</p>
''', kw=['static stability', 'control plane', 'data plane', 'availability zone', 'over-provisioning', 'constant work', 'last known good', 'autoscaling', 'failover'])

K.lesson('shuffle', 'Shuffle sharding: dealing servers like cards', f'''
<h3>The dinner with a sick guest</h3>
<p>A hundred guests come to a wedding, and one of them has a bad cold. If all of them sit at one long table and pass the bread along, half of the party is ill on Monday. With ten separate tables only one table is. Now somebody has a stranger idea. Each guest eats his soup with one group, his main course with another and his dessert with a third, and all these groups are drawn by lot. The sick guest meets more people in this way. But hardly anybody shares all three courses with him, and those who have caught something at the soup still have two good courses.</p>
<p>In a system with many customers the sick guest is a customer whose requests do harm, by accident or on purpose. Perhaps he sends a hundred times as many as others. Perhaps one of his requests touches a fault that makes the server crash, and since his program repeats it politely, it kills one server after the other. The tables are groups of servers. The last idea, the one with the drawn groups, is <b>shuffle sharding</b>. The comparison breaks down in one place: a guest with a cold cannot skip a course, while a customer of a system can simply try his next server if one does not answer. That ability is what makes the trick work.</p>
<h3>From one pool to pairs</h3>
<p>Take eight servers and many customers. If everybody may use every server, the sick customer reaches all of them, and all customers are down. The part of the customers that is hit by a failure is called the blast radius, and here it is 100 percent. If you divide the servers into four fixed pairs and give each customer one pair, he kills two servers, and only those who have the same pair are down, a quarter. That is ordinary sharding used as a bulkhead.</p>
<p>Now deal the servers like cards. Each customer gets a hand of two out of eight. How many different hands are there? For the first card there are 8 possibilities, for the second 7, which makes 56. But the hand of servers 3 and 5 is the same as that of 5 and 3, so every hand has been counted twice, and there are 28. Only a customer with exactly the same hand as the sick one loses both servers. On average this is one in 28.</p>
{viz('sdsvshuffle')}
<p>In the first run all customers were down, in the second one other customer besides the sick one, and in the third nobody else. Two customers lost one of their servers and went on with the other. Look at what did not change: the number of servers, the number of customers, and the size of each hand compared with the fixed pairs. A better seating plan was all it took.</p>
<h3>The arithmetic</h3>
{fx('Number of hands', '<p>hands = n × (n − 1) × ... × (n − k + 1) ÷ (k × (k − 1) × ... × 1)</p>', 'n servers, k in each hand. For 8 servers and hands of 2: 8 × 7 ÷ (2 × 1) = 28. Mathematicians write C(n, k) and call it a binomial coefficient.', key=True)}
<p>The surprise is how fast this number grows. With 20 servers and hands of 4 there are 4,845 hands. The program also calculates how much two random hands have in common, since it matters not only who loses everything, but also who loses a part.</p>
{run('shuffle')}
<p>Read the first block. With 8 servers and hands of 2, 53.57 percent of the other customers share nothing with the sick one and notice nothing. 42.86 percent share one server, and 3.57 percent, which is 1 in 28, share both and are down. You can check the middle number by hand: my partner has one of my 2 servers and one of the 6 others, that is 2 × 6 = 12 hands out of 28. With 100 servers and hands of 5, about 77 percent notice nothing, and only 1 in 75 million is down.</p>
<p>The last block compares the three seating plans for 1,000 customers on eight servers. 999 down, 250 down, or about 36. If you change the hand to 4 of 8, there are 70 hands and only 14 customers are down, but now nearly everybody shares at least one server with the sick one. Larger hands lower the number of those who lose everything, and raise the number of those who lose something.</p>
<h3>Where it comes from</h3>
{story('Route 53 and 730 billion hands', 'described in the Amazon Builders\u2019 Library', 'Route 53 is the DNS service of Amazon. Attackers flood the names of single customers with requests, and every customer shares servers with others. Following this idea, the team divided its capacity into 2,048 virtual name servers and gave each domain a hand of four. That makes about 730 billion possible hands. In addition they made sure that no two domains ever share more than two of the four. So when one domain is attacked and all of its four servers suffer, every other domain has at least two left.', 'https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/')}
<p>You find the number in our output as well: 730,862,190,080. Note the additional rule. The system does not rely on luck. When a hand is dealt, it is compared with the existing ones and dealt again if it is too similar.</p>
<h3>What has to be true</h3>
<p>First, the client has to be able to go to another server when one does not answer, and to do so quickly. Without a second try, everybody who loses one server of his hand has a problem, and in our small example that would be 42.86 percent, which is worse than fixed pairs. DNS clients do this by nature. For other protocols you need a client that you control or a layer in front that knows the hands.</p>
<p>Second, each server must be able to serve any customer. For servers without data of their own this is easy. For databases it is not, because the data of a customer would have to be on all servers of his hand. Third, there must be enough servers. With four servers and hands of two there are only 6 hands, and the effect is modest.</p>
{steps('Choose the size of the hand', [
    'You have 16 servers and want at most 1 in 1,000 customers to be hit completely by a sick one.',
    'Hands of 2: 16 × 15 ÷ 2 = 120. Not enough.',
    'Hands of 3: 16 × 15 × 14 ÷ 6 = 560. Not enough.',
    'Hands of 4: 16 × 15 × 14 × 13 ÷ 24 = 1,820. Enough.',
    'Check the other side: how much load does one customer bring when only four servers carry it, and how much may two lost servers cost him? If one large customer needs more than four servers, he gets a larger hand or a house of his own.'])}
<h3>What it does not do</h3>
<p>Shuffle sharding protects customers from one another. It does not help when everybody is hit at the same time, by a faulty release or by a failure of the common database. It also makes the search for faults a little harder, because the load on each server is a mixture of many customers. You need a tool that tells you the hand of a customer. And the sick customer himself is down in any case. For him you need the limits from the chapter on rate limiting.</p>
<h3>Larger is not safer</h3>
<p>Intuition says that every customer should be allowed to use as many servers as possible, for then he always finds a healthy one. This is true for faults of the hardware. For faults that come from a customer, the opposite holds. The more servers he can reach, the more he can break. Shuffle sharding is so elegant because it gives each customer several servers against the first danger and denies him most of them against the second.</p>
<p>Give each customer a small hand, make sure that hands differ, and let clients try the next card. Then one sick guest no longer spoils the wedding.</p>
{ladder(
    '<p>If one guest is ill, do not let everybody eat at his table. And when a friend does not answer the telephone, wait a little before you call again.</p>',
    '<p>Use timeouts, retry with a pause and with chance, stop calling a dead neighbour for a while, and give every neighbour his own share of workers.</p>',
    '<p>One deadline travels through the whole chain. Retries have a budget of about a tenth. The blast radius follows from C(n, k), and the reserve for a lost zone is 1 ÷ (zones − 1).</p>',
    '<p>Failures that keep themselves alive are the main enemy. Look for loops in which a failure creates more work, calculate the load at which the system no longer returns by itself, and prefer designs that need no action when something breaks.</p>')}
{grow('Give every outgoing call in a small project a timeout and one retry with chance.', 'Add a budget for retries and a limit for each neighbour, and show with a load test what they do.', 'Calculate the load at which your system would not come back by itself, and prove it in a test.')}
{lab('Break your own neighbour', '<p>Start the program retry_budget.py from this chapter and change the server so that it is down between requests 100 and 400 and healthy otherwise. 1. Compare the number of received requests with and without a budget. 2. Put the class Breaker from the third lesson around the client and count again. 3. Now add a second path, /stock, which never fails, and let both paths use the same breaker. Count how many healthy calls are refused. 4. Give each path a breaker of its own and compare. You need nothing but Python 3 on Windows, macOS or Linux.</p>')}
''', kw=['shuffle sharding', 'blast radius', 'binomial coefficient', 'Route 53', 'sharding', 'noisy neighbour', 'poison request', 'isolation', 'virtual shards'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>One deadline</b> for the whole journey, passed on with every call. Do not start what can no longer be finished.',
    '<b>Retries</b> multiply through the layers. Repeat at one layer, with a pause and chance, and with a budget of about a tenth.',
    '<b>Circuit breaker</b>: closed, open, half open. It saves waiting for a dead neighbour, and it needs a plan B.',
    '<b>Bulkheads</b>: each neighbour gets a limited share, so that one leak fills one room.',
    '<b>Metastable failure</b>: the trigger is gone and a loop keeps the system down. Escape by reducing the load, prevent it by weakening the loop.',
    '<b>Static stability</b>: what you need in an emergency already runs. The extra share is 1 ÷ (zones − 1).',
    '<b>Shuffle sharding</b>: small, different hands of servers. C(8, 2) = 28 and C(2048, 4) is about 730 billion.'],
    'Next: monolith to microservices and back, when to split a program and when to leave it whole.')}
{files('Two tasks: write a retry budget, and calculate the blast radius of shuffle sharding.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why is a slow neighbour often worse than a dead one?', ['It costs more money', 'Each call to it holds a thread for a long time, until none are left', 'It sends wrong answers', 'It cannot be restarted'], 1, 'Who stands in the corridor?', 'A dead machine refuses at once, and the thread is free again. A slow one holds it. By Little\u2019s law the number of threads in use grows with the time of an answer. Wrong answers are a different problem.')
K.quiz('e', 'What does an open circuit breaker do?', ['It lets all calls through', 'It refuses calls at once, without disturbing the neighbour', 'It restarts the neighbour', 'It repeats every call'], 1, 'Think of the switch in the cellar.', 'Open means that no current flows. The word misleads, because an open door lets people through. A breaker never repairs or restarts anything.')
K.quiz('e', 'Three layers each try up to 4 times. How many requests can reach the database for one click?', ['12', '16', '64', '81'], 2, 'Multiply, do not add.', '4 × 4 × 4 = 64. The answer 12 comes from adding, but every try of the first layer causes all tries of the second.')
K.quiz('e', 'What is a bulkhead in a service?', ['A backup of the data', 'A separate, limited share of threads or connections for one kind of work', 'A firewall', 'A second data centre'], 1, 'Walls in the belly of a ship.', 'It limits how much one kind of work can take from the others. A second data centre protects against other things, namely the loss of a place.')
K.quiz('m', 'All clients use pauses of 1, 2, 4 and 8 seconds without chance. 1,000 of them fail at the same moment. What happens?', ['They come back spread out evenly', 'All 1,000 come back together, at growing distances', 'Nobody comes back', 'They come back in alphabetical order'], 1, 'Does doubling pull them apart?', 'Everybody calculates the same pause, so the crowd stays together. Only an added random part spreads it. Doubling just makes the gaps between the waves longer.')
K.quiz('m', 'A service is down for an hour, and customers keep arriving. What do long pauses between retries achieve?', ['They keep the number of requests low during the whole hour', 'They only shift the retries, and soon as many arrive per second as without pauses', 'They repair the service', 'They reduce the number of customers'], 1, 'The later tries of the early ones meet the first tries of the later ones.', 'A pause moves work in time and does not remove any. Against a long outage only a limit on the number helps, for example a budget of 10 percent.')
K.quiz('m', 'A database can do 300 requests per second. Each failed request is repeated once. Up to which load does the system come back by itself after a short outage?', ['300', '280', '150', '100'], 2, 'New ones plus repeated ones.', 'Right after the outage 2 × load arrives, and this has to be at most 300. So the edge is at 150. At 280 everything looks fine until the first push, and that is why this answer is tempting.')
K.quiz('m', 'You need 24 servers and have 4 zones. How many must run in all so that one zone may fail without any reaction?', ['24', '28', '32', '48'], 2, 'The other three must carry it.', '24 ÷ 3 = 8 in each zone, and 4 × 8 = 32. That is a third more. 28 would only replace a few servers, and 48 would be needed with two zones.')
K.quiz('h', 'A breaker for a service with ten machines opens when 5 percent of the calls fail. One machine is dead. What happens?', ['Nothing', 'All ten machines are shut out because 10 percent of the calls fail', 'Only the dead machine is shut out', 'The dead machine is repaired'], 1, 'What does the breaker count as one neighbour?', 'It sees one failing service with 10 percent failures and opens for all of it. The breaker turns a small fault into a large one. Keeping count for each machine, or outlier detection in the load balancer, would remove only the dead one.')
K.quiz('h', 'After an outage the cause is repaired, but the system stays down with very high load. What is the best first step?', ['Search for a second cause', 'Reduce the load strongly, for example by turning away a large part of the traffic, and then raise it slowly', 'Restart all servers at the same time', 'Raise all timeouts'], 1, 'Break the loop.', 'This is a metastable failure. The load feeds itself through retries or cold caches. Restarting everything empties the caches, and longer timeouts keep more work in the system, so both make it worse.')
K.quiz('h', 'Why does shuffle sharding need clients that try a second server?', ['Because servers are chosen at random each time', 'Because many customers share some server with the bad one and lose a part of their hand', 'Because it uses less memory', 'Because the hands change every day'], 1, 'Look at the middle number of the output.', 'With 8 servers and hands of two, 43 percent of the others share one server with the bad customer. Whoever can go to his other server hardly notices. Without a second try they would all see errors.')
K.quiz('x', 'A service in three zones has its servers at 80 percent load at the busiest hour and relies on autoscaling. One zone fails. What do you expect?', ['Nothing, three zones are enough', 'The other two would need 120 percent, and new servers come late or not at all, because everyone asks for them at the same time', 'The load drops to 53 percent', 'Autoscaling reacts in a second'], 1, '80 × 3 ÷ 2.', 'Each remaining server gets half as much work again: 80 × 1.5 = 120 percent. Starting servers needs the control plane, which is most in demand at this moment. Statically stable would be at most 67 percent. The 53 percent come from dividing in the wrong direction.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A service gets 80 requests per second, and each waits 3 seconds for a hanging neighbour. How many threads are held?', '240', 'Little\u2019s law.', ['Arrivals per second: 80.', 'Time in the corridor: 3 s.', eq('80 × 3 = 240')], check=240)
K.calc('e', 'Four layers try up to 3 times each. How many requests can reach the last service for one click?', '81', 'Multiply once for each layer.', ['3 for the first layer.', '3 × 3 × 3 × 3.', eq('3<sup>4</sup> = 81')], check=81)
K.calc('m', 'A client sends 2,000 requests per second. Its budget allows retries of 10 percent. How many requests per second arrive at most when everything fails?', '2200', 'First tries plus a tenth.', ['First tries: 2,000.', 'Retries: 2,000 × 0.1 = 200.', eq('2,000 + 200 = 2,200')], check=2200)
K.calc('m', 'A deadline is 1,500 ms. The first step took 400 ms and the second 650 ms. How many ms are left for the third?', '450', 'Subtract the clock from the deadline.', ['Clock: 400 + 650 = 1,050 ms.', 'Deadline minus clock.', eq('1,500 − 1,050 = 450 ms')], check=450)
K.calc('m', 'How many different hands of 3 servers can be dealt from 10?', '120', 'First count with order, then divide.', ['With order: 10 × 9 × 8 = 720.', 'Each hand was counted 3 × 2 × 1 = 6 times.', eq('720 ÷ 6 = 120')], check=120)
K.calc('h', 'A system can do 900 requests per second. Every failure is repeated twice. What is the greatest load, in requests per second, at which it comes back by itself after an outage?', '300', 'Count what arrives in one second when everything has failed.', ['New ones: L. Repeated ones: up to 2 × L.', 'All together 3 × L must be at most 900.', eq('L = 900 ÷ 3 = 300')], check=300)
K.calc('h', 'With 6 servers and hands of 2, how many percent of the other customers share no server with a bad one? Answer with one decimal.', '40', 'His hand must come from the 4 servers that are not mine.', ['All hands: 6 × 5 ÷ 2 = 15.', 'Hands from the other 4 servers: 4 × 3 ÷ 2 = 6.', eq('6 ÷ 15 = 0.4 = 40 percent')], check=40, tol=0.1)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('purse', 'm', 'A purse for retries',
         '<p>Write <code>retries(results, most, ratio)</code>. results is a text of the letters <code>s</code> (success) and <code>f</code> (failure), one for each call. The purse starts with <code>most</code> tokens. A success adds <code>ratio</code>, up to <code>most</code>. A failure takes 1, down to 0, and after that a retry is allowed only if more than half of <code>most</code> is left. Return how many failures may be repeated.</p>',
         '''
def retries(results, most, ratio):
    # your code here
    return -1
''', [('retries("ssfss", 10, 0.1)', 1), ('retries("ffffffff", 10, 0.1)', 4), ('retries("sfsfsfsf", 4, 1)', 4), ('retries("ffss" * 3, 4, 0.5)', 1), ('retries("", 10, 0.1)', 0)],
         '''
def retries(results, most, ratio):
    tokens, allowed = most, 0
    for r in results:
        if r == "s":
            tokens = min(most, tokens + ratio)
        else:
            tokens = max(0, tokens - 1)
            if tokens > most / 2:
                allowed += 1
    return allowed
''', 'Change the purse first and compare afterwards.', '<p>With 10 tokens the failures leave 9, 8, 7, 6 and then 5. Five is not more than half, so four retries are allowed. The client needs no clock and no message from anybody to notice that something is wrong.</p>')
K.assign('blast', 'm', 'Who goes down with him',
         '<p>Write <code>blast(hands, bad)</code>. hands is a dict from the name of a customer to the list of his servers. The customer <code>bad</code> kills all servers of his hand. Return a dict with three sorted lists of the <b>other</b> customers: <code>"down"</code> for those who have no server left, <code>"part"</code> for those who lost some, and <code>"fine"</code> for the rest.</p>',
         '''
def blast(hands, bad):
    # your code here
    return {}
''', [('blast({"a": [1, 4], "b": [1, 2], "c": [4, 1], "d": [5, 6]}, "a")', {'down': ['c'], 'part': ['b'], 'fine': ['d']}), ('blast({"a": [1, 2], "b": [1, 2], "c": [3, 4], "d": [3, 4]}, "c")', {'down': ['d'], 'part': [], 'fine': ['a', 'b']}), ('blast({"a": [1]}, "a")', {'down': [], 'part': [], 'fine': []})],
         '''
def blast(hands, bad):
    dead = set(hands[bad])
    out = {"down": [], "part": [], "fine": []}
    for name in sorted(hands):
        if name == bad:
            continue
        lost = dead & set(hands[name])
        kind = "fine" if not lost else "down" if lost == set(hands[name]) else "part"
        out[kind].append(name)
    return out
''', 'Work with sets. What do the two hands have in common?', '<p>The order of the cards does not matter, so customer c with [4, 1] has the same hand as a with [1, 4]. That is why there are 28 hands of two from eight servers and not 56.</p>')

K.must('Deadline', 'One end for the whole journey. Pass on what is left, and refuse early when it cannot be enough.')
K.must('Retries', 'One layer, a pause with chance, a budget of 10 percent. Tries at the bottom = tries to the power of the layers.')
K.must('Breaker and bulkhead', 'The breaker stops calls to a dead neighbour and needs a plan B. The bulkhead limits what a neighbour can take from you.')
K.must('Metastable', 'New + repeated requests above the limit: it stays down after the trigger has gone. Way out: far less load, then slowly up.')
K.must('Blast radius', 'Reserve for one lost zone: 1 ÷ (zones − 1). Shuffle sharding: C(n, k) hands, C(8, 2) = 28.')

T = K.topic(
    slug='sd-resilience', topic='sd-resilience', step=(3, 'Services that hold', 'sd-b3', 'What is inside a service, how it survives the trouble of its neighbours, when to split it, and how to test the whole.', 'Advanced'),
    title='Resilience: when the neighbours are in trouble', short='Resilience', badge='6.7', minutes=150,
    lead='How one slow neighbour stops a whole company, and how to prevent it: a budget of time for every request, retries that know when to stop, circuit breakers with a plan B, bulkheads, failures that keep themselves alive, spare capacity that already runs, and servers dealt like cards.',
    desc='resilience, cascading failure, deadline propagation, cancellation, retry amplification, exponential backoff, full jitter, retry budget, circuit breaker, half open, fallback, graceful degradation, bulkhead, semaphore, cell, metastable failure, goodput, static stability, control plane, data plane, availability zone, shuffle sharding, blast radius, binomial coefficient',
    summary='Timeout and retry budgets, jitter, circuit breakers, bulkheads, metastable failure, static stability and shuffle sharding with its maths, tried on real servers and told with real outages.',
    keywords=['resilience', 'circuit breaker', 'retry budget', 'bulkhead', 'metastable failure', 'static stability', 'shuffle sharding'],
    recap='<p>Let go early, repeat rarely, separate the shares, and build so that a failure never creates more work than a success.</p>',
    added='2026-12-25')
