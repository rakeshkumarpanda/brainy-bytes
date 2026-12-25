# Foundations 1.3: latency numbers, percentiles and estimation. Checked against Peter Norvig's table of approximate
# timings in "Teach Yourself Programming in Ten Years" (norvig.com: L1 0.5 ns, branch mispredict 5 ns, L2 7 ns, mutex
# 25 ns, main memory 100 ns, 2 KB over 1 Gbps 20,000 ns, 1 MB from memory 250,000 ns, disk seek 8,000,000 ns, 1 MB from
# disk 20,000,000 ns, US to Europe and back 150 ms), Dean and Barroso, "The Tail at Scale", Communications of the ACM,
# February 2013 (1 percent of requests over 1 s at one server and a fan out to 100 servers gives 63 percent of user
# requests over 1 s; Table 1: 99th percentile 10 ms for one leaf against 140 ms for all leaves at the root; hedged
# requests sent after the 95th percentile delay cut the 99.9th percentile for 1,000 values from 1,800 ms to 74 ms),
# the M/M/1 queue formula W = S / (1 - utilisation) (MIT 2.854 lecture notes: 1 / (mu - lambda)), the Samsung 990 PRO
# data sheet (22K random reads per second at queue depth 1), the Prometheus page on histograms (averaging quantiles is
# statistically nonsensical) and the Redis benchmark page (72,144 to 180,180 SET per second without pipelining).
# The 44 ms story in the percentile lesson was measured here: with http.server's default unbuffered wfile the headers
# and the body leave in two small writes, and Nagle's algorithm (RFC 896) meets delayed ACK (RFC 1122).
# Little's law is taught in fd-sysdesign and k6-model.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-numbers')
K = Kit()

K.code('latency', r'''
# Peter Norvig's approximate timings, and the same numbers if 1 nanosecond lasted 1 second.
table = [
    ("L1 cache read", 0.5), ("main memory read", 100), ("send 2 KB over 1 Gbps", 20_000),
    ("read 1 MB from memory", 250_000), ("disk seek", 8_000_000),
    ("read 1 MB from disk", 20_000_000), ("US to Europe and back", 150_000_000),
]

def human(seconds):
    for unit, size in (("years", 31_536_000), ("days", 86_400), ("hours", 3_600), ("minutes", 60)):
        if seconds >= size:
            return f"{seconds / size:.1f} {unit}"
    return f"{seconds:.1f} seconds"

for name, ns in table:
    print(f"{name:24s} {ns:>13,} ns   like {human(ns)}")
''')

K.code('pct', r'''
# Twenty response times in ms from one minute of a service. Compare the mean with the percentiles.
times = [12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950]

def percentile(values, p):
    # nearest rank: the smallest value that at least p percent of the values are at or below
    ordered = sorted(values)
    rank = max(1, -(-p * len(ordered) // 100))     # ceiling of p * n / 100
    return ordered[int(rank) - 1]

mean = sum(times) / len(times)
print(f"mean {mean:.1f} ms")
for p in (50, 90, 95, 99):
    print(f"p{p:<3d} {percentile(times, p)} ms")
print("2 of 20 requests were slow, and the mean hides them: it is neither typical nor worst")
''')

K.code('fanout', r'''
# The tail at scale: a request waits for its slowest server.
q = 0.01                                  # one server is slow on 1 percent of requests
print("servers   plain   with a second try")
for n in (1, 10, 50, 100, 500):
    slow = 1 - (1 - q) ** n               # at least one of n answers is slow
    hedged = 1 - (1 - q * q) ** n         # slow only when two servers are slow together
    print(f"{n:7d}  {slow:6.1%}   {hedged:6.1%}")
''')

K.code('estimate', r'''
# Back of the envelope for a photo sharing app. Round hard, write every input next to the answer.
dau = 50_000_000            # daily active users
uploads_each = 2            # photos uploaded per user per day
views_per_upload = 20       # each photo is viewed this many times
photo_kb = 200              # average stored size
peak = 3                    # the busiest hour is about 3 times the average
years = 5
copies = 3                  # stored three times for safety

uploads_day = dau * uploads_each
write_qps = uploads_day / 86_400
read_qps = write_qps * views_per_upload
storage_year = uploads_day * photo_kb * 1_000 * 365 * copies
egress = read_qps * peak * photo_kb * 1_000

print(f"uploads a day      {uploads_day:,.0f}")
print(f"writes per second  {write_qps:,.0f} average, {write_qps * peak:,.0f} at peak")
print(f"reads per second   {read_qps:,.0f} average, {read_qps * peak:,.0f} at peak")
print(f"storage a year     {storage_year / 1e15:.1f} PB with {copies} copies")
print(f"storage in {years} years {storage_year * years / 1e15:.0f} PB")
print(f"peak egress        {egress * 8 / 1e9:.0f} Gbit/s")
''')

K.code('queueing', r'''
# Why servers slow down long before 100 percent busy. A simple queue (M/M/1):
# time in system W = service time / (1 - utilisation)
service_ms = 10
for busy in (0.10, 0.50, 0.70, 0.80, 0.90, 0.95, 0.99):
    w = service_ms / (1 - busy)
    print(f"{busy:4.0%} busy -> a request spends {w:6.0f} ms inside ({w / service_ms:4.0f} x the work)")
''')

PCT_REAL = r'''
# 1,000 real requests to a local server. Most answer at once, a few hit a slow path, as real services do.
import http.client
import math
import os
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
random.seed(7)
slow_paths = set(random.sample(range(1000), 15))     # 1.5 percent of requests take a slow path


class Service(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"                    # keep the connection open between requests
    wbufsize = -1                                    # send headers and body together

    def do_GET(self):
        n = int(self.path.strip("/"))
        time.sleep(0.05 if n in slow_paths else 0.001)   # 50 ms for a cache miss, 1 ms for a hit
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", PORT), Service)
threading.Thread(target=server.serve_forever, daemon=True).start()

conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
times = []
for n in range(1000):
    t0 = time.perf_counter()
    conn.request("GET", f"/{n}")
    conn.getresponse().read()
    times.append((time.perf_counter() - t0) * 1000)
conn.close()
server.shutdown()

times.sort()
def pct(p):
    return times[max(0, math.ceil(p * len(times) / 100) - 1)]

print(f"requests {len(times)}, mean {sum(times) / len(times):.1f} ms")
for p in (50, 90, 99, 99.9):
    print(f"p{p:<5} {pct(p):6.1f} ms")
print(f"max    {times[-1]:6.1f} ms")
print(f"slow requests: {sum(t > 25 for t in times)}")
'''

ONEBOX = r'''
# How many small operations per second can one machine do? Two standard tools, one Postgres and one Redis.
# Everything runs on this one computer: the tools and the servers share its processor cores.
import os
import re
import subprocess

PGBENCH = os.environ.get("PGBENCH", "/usr/lib/postgresql/16/bin/pgbench")
REDIS_PORT = os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0").split(":")[2].split("/")[0]


def out(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def nice(n):
    return f"{round(float(n), -2):>9,.0f}"               # the last digits are noise, so round to hundreds


print("processor cores on this machine:", os.cpu_count())
out(PGBENCH, "-i", "-q", "-s", "10")                     # a table with 1,000,000 accounts
for clients in (1, 8, 32):
    text = out(PGBENCH, "-S", "-M", "prepared", "-c", str(clients), "-j", "2", "-T", "5")
    rate = re.search(r"tps = ([\d.]+)", text)[1]
    wait = re.search(r"latency average = ([\d.]+)", text)[1]
    print(f"Postgres, {clients:2d} clients {nice(rate)} indexed reads a second, {float(wait):.2f} ms each")
for clients in (1, 50):
    text = out("redis-benchmark", "-p", REDIS_PORT, "-t", "get", "-n", "200000", "-c", str(clients), "--csv")
    rate = text.strip().splitlines()[-1].split(",")[1].strip('"')
    print(f"Redis,    {clients:2d} clients {nice(rate)} reads a second")
'''

POWERS = [
    ['Thousand', '10<sup>3</sup>', 'KB', 'Requests a day at a small shop'],
    ['Million', '10<sup>6</sup>', 'MB', 'Daily users of a popular app'],
    ['Billion', '10<sup>9</sup>', 'GB', 'Rows in a big table, people on a big network'],
    ['Trillion', '10<sup>12</sup>', 'TB', 'Bytes on one server\u2019s disks'],
    ['Quadrillion', '10<sup>15</sup>', 'PB', 'Bytes in a large photo store']]

SHEET = '''Estimate for: ______________________     date: ____

Inputs (write the source or say "assumed")
  daily active users ............ DAU = ________
  actions per user per day ....... writes = ____  reads = ____
  size of one item ............... ______ KB
  peak factor ..................... ____ (busiest hour / average)
  keep data for ................... ____ years, copies ____

Results (round to one significant figure)
  writes/s = DAU x writes / 100,000   = ______   peak ______
  reads/s  = writes/s x read ratio     = ______   peak ______
  storage/day = writes/day x size      = ______
  storage total = per day x 365 x years x copies = ______
  egress = reads/s x size              = ______

What changes the design
  [ ] one database is enough      [ ] needs a cache or replicas
  [ ] needs sharding              [ ] needs a CDN or object store'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('latency', 'Latency numbers every engineer should feel', f'''
<h3>A desk, a shelf and a warehouse</h3>
<p>You sit at your desk and write a letter. The pen is in your hand. The dictionary lies on the desk, and you reach it in a second. The folder with last year's letters stands in a cupboard down the hall, and fetching it takes a few minutes. The really old papers are in a warehouse in another city. For those you fill in a form, and they arrive in four days.</p>
<p>You do not need to be told how to work in such an office. You keep what you use often on the desk. If you must go to the cupboard, you bring everything you need in one walk. And you never order one single sheet from the warehouse, look at it, and then order the next one.</p>
<p>A computer lives in the same kind of office. The pen in the hand is the cache inside the processor. The desk is the main memory. The cupboard is the disk. The warehouse is a server on another continent. The rules of good work are the same as well. The only trouble is that all of these places feel instant to a person, so we do not notice when a program walks to the warehouse a thousand times.</p>
<p>The office picture is too kind in one respect. In the office the warehouse is perhaps a hundred thousand times slower than the desk. Inside a computer the distance from the hand to the other continent is a factor of 300 million. No everyday picture has room for that, so we will need a trick to feel it.</p>
<h3>Units smaller than a blink</h3>
<p>First we need words for very short times. A millisecond, ms, is a thousandth of a second. A blink of an eye takes a hundred or more of them. A microsecond, µs, is a thousandth of a millisecond. A nanosecond, ns, is a thousandth of a microsecond. In one nanosecond light travels about 30 centimetres, the length of a ruler. A modern processor does a few simple steps in that time.</p>
<p>The word latency means the time you wait from asking until the answer begins to arrive. This lesson is about a small table of latencies. Peter Norvig, who worked at Google for many years, published it in an essay on learning to program, as rough values for a typical computer. Engineers learn such a table by heart, for the same reason that a cook knows that an egg needs minutes and a roast needs hours. Nobody needs the exact number. Mixing up minutes and hours would ruin the dinner.</p>
<h3>Stretch time until you can feel it</h3>
<p>Here is the trick. Pretend that one nanosecond lasts one second. Everything becomes a thousand million times slower, and we get times that we know from daily life. In the animation each Step adds one line of the table. Before you press it, guess how long the next operation will take in stretched time. Watch the two big jumps, from memory to disk and from disk to the ocean.</p>
{viz('sdlatnum')}
<p>A read from the first cache took half a second, like looking at the pen in your hand. Reading from main memory took under two minutes, a walk to the shelf. Then came the jump. A disk seek took three months. A question to Europe and back took almost five years. For the processor, waiting for a server across the ocean is like sending a letter and getting the reply when the children have changed school.</p>
<h3>One page, two ways to build it</h3>
<p>Let us use the numbers. A page needs 50 small facts, such as names, prices and ratings. If they are in main memory, 50 reads take 50 × 100 ns = 5,000 ns, which is 5 µs, or 0.005 ms. If they lie at 50 different places on an old spinning disk, each one needs a seek of 8 ms, and the total is 400 ms. If the program asks a server across the ocean for each one in turn, the total is 50 × 150 ms = 7.5 seconds.</p>
<p>The page is the same in all three cases, and so is the amount of data. One is ready before you can lift your finger, one feels slow, and one loses the customer. A better programming language or a faster processor would change nothing here. The choice was made by the person who decided where the data lives and how many separate questions are asked.</p>
<p>The next program prints the table and does the stretching for you.</p>
{run('latency')}
<p>Each line shows the real time in nanoseconds and the stretched time. Read the line for 1 MB from memory next to the one for 1 MB from disk. They are 250,000 and 20,000,000 ns, so the disk is 80 times slower. Now read the line of the seek next to it. Finding the place on the disk takes 8 ms, and reading a whole megabyte once you are there takes 20 ms. In 20 ms you could also have done two seeks and got two tiny pieces. That is why databases go to great trouble to read things that lie next to each other. You can add a line of your own, for example a query of your application that takes 40 ms. In stretched time it is about 1.3 years.</p>
{table(['Operation', 'Approximate time', 'If 1 ns were 1 second', 'What it means for a design'], [
    ['L1 cache read', '0.5 ns', 'half a second', 'Loops over data that fits in the cache are almost free'],
    ['Main memory read', '100 ns', 'under 2 minutes', 'Caches such as Redis are built on this'],
    ['Send 2 KB over a 1 Gbit/s network', '20 µs', 'about 5.6 hours', 'Small messages inside a data centre are cheap'],
    ['Read 1 MB from memory', '250 µs', 'about 3 days', 'Very large objects cost time even in memory'],
    ['Disk seek', '8 ms', 'about 3 months', 'Jumping around on a spinning disk is slow, so avoid it'],
    ['Read 1 MB from disk', '20 ms', 'about 7.5 months', 'Reading in one long piece is far better than jumping'],
    ['US to Europe and back', '150 ms', 'about 4.8 years', 'Users feel every extra round trip across an ocean']])}
<h3>What has changed since the table was made</h3>
<p>The table describes a computer with a spinning disk, where a metal arm has to move to the right place. That movement is the seek. Most servers today use an SSD, a disk without moving parts. A current one for home computers, the Samsung 990 PRO, is specified at 22,000 random reads per second when they are done one after another. One second divided by 22,000 is about 45 µs for each. That is nearly 180 times faster than the seek in the table, and still about 450 times slower than main memory.</p>
<p>So the cupboard has moved closer, but it did not become the desk. The order of the ladder is the same: cache, memory, SSD, spinning disk, another continent. The last step has not improved at all, because it is made of distance. What was a good rule in the past has even become stronger. A trip across the ocean used to equal about 19 disk seeks. Today it equals more than 3,000 reads from an SSD.</p>
{note('These are rough values from the table on <a href="https://norvig.com/21-days.html" target="_blank" rel="noopener">norvig.com</a>, not measurements of your machine. Learn the steps between the lines, and measure your own system before you promise anything.', 'tip')}
<h3>How the numbers mislead</h3>
<p>There are two ways to misuse such a table. The first is to worry about the wrong line. A programmer spends a day to save 200 ns in a function, inside a request that asks the database 30 times. The day bought nothing that anybody can notice. Look at the largest number in your request first, and then at how often it occurs.</p>
<p>The second is to forget that a fast thing done often is a slow thing. One memory read takes 100 ns. A search that looks at 50 million rows in memory, one by one, may need 50 million × 100 ns = 5 seconds. In practice the processor fetches neighbours in advance and does better, but the point stands. Data in memory is not automatically fast. How many times you touch it counts as much as where it lies.</p>
<p>You notice this in production when a page becomes slower month after month although nobody changed the code. The table grew, and each request walks through all of it. The number on each step stayed the same. The number of steps did not.</p>
<p>So carry the ladder with you, and for each request ask two things: which is the lowest step it has to go down to, and how many times it goes there.</p>
''', kw=['latency numbers', 'nanosecond', 'L1 cache', 'main memory', 'disk seek', 'SSD', 'round trip', 'orders of magnitude', 'Norvig'])

K.lesson('pct', 'Averages lie: percentiles and the tail', f'''
<h3>The river that is one metre deep on average</h3>
<p>There is an old joke about a man who could not swim and drowned in a river that was one metre deep on average. Most of it reached his knees. One place in the middle was four metres deep. The average was correct, and it was useless to him.</p>
<p>Response times are such a river. A response time is how long one request takes from the click until the answer. Most requests on a site are quick, a few are very slow, and the average mixes them into a number that nobody experiences. In this picture the walk through the river is a user session of many requests, the knee deep water is the fast ones, and the deep place is the rare slow one. A user who makes many requests will step into it sooner or later.</p>
<p>The picture leaves out one thing. In a river the deep place is always at the same spot, and you can put up a sign. In a system the slow requests appear here and there, for different people at different moments. That makes them easy to overlook and easy to deny.</p>
<h3>Twenty requests and one misleading number</h3>
<p>Take twenty response times from one minute, in milliseconds: 12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13 and 950. Eighteen of them lie between 11 and 16. Two are terrible.</p>
<p>The sum is 1,664, and divided by 20 the average is 83.2 ms. Now look for a request that took about 83 ms. There is none. The number is five times too high for the happy eighteen, and far too low for the unhappy two. If you put it on a dashboard, a manager will think that everybody waits a little. In truth, almost nobody waits and two people are furious.</p>
<p>It gets worse when things change. Suppose you fix something, and the fast requests drop from 13 to 8 ms, while the slow ones grow from 950 to 1,000. The average falls. The chart looks better, and the people who had a reason to complain have a worse day than before.</p>
<h3>Sorting tells the truth</h3>
<p>We want a number that says what a typical person sees and another that says what an unlucky person sees. The way there is very simple. Put all the values in a row, from the smallest to the largest. Then walk along the row and stop where you like.</p>
<p>Stop in the middle, and half of the requests were as fast as this or faster. This value is called the median, or p50. Stop after 90 of every 100 requests, and you have p90. Stop after 99 of 100, and you have p99. In general the p-th percentile is the value that p percent of the requests did not exceed. The slow end of the row is called the tail, because in a drawing of the values it looks like a long thin tail on the right side.</p>
<p>For our twenty values the sorted row begins 11, 11, 12, 12 and ends 15, 15, 16, 480, 950. To find the position for a percentile we take p × n ÷ 100 and round up, where n is how many values there are. For p50 that is 50 × 20 ÷ 100 = 10, and the 10th value is 13. For p90 it is 18, and the 18th value is 16. For p95 it is 19, and there stands 480. For p99 it is 19.8, rounded up to 20, and that is 950.</p>
{fx('Percentile (nearest rank)', '<p>Sort the n values. The p-th percentile is the value at position ⌈p × n ÷ 100⌉. With 20 values, p95 is the 19th value and p99 is the 20th.</p>', key=True)}
<p>The program does exactly this. The odd looking line with the minus signs is a short way to divide and round up.</p>
{run('pct')}
<p>The first line prints the average, 83.2 ms, the number that describes nobody. The next lines print 13, 16, 480 and 950. Read them as a story. Half of the users get an answer within 13 ms. Nine out of ten get it within 16. After that something changes completely, because the next step is 480. This cliff between p90 and p95 is a clue. Two different things are happening to requests, a normal path and a bad path, and no single average could have told you so. If you remove the 950 from the list and run it again, the average falls to 37.6, while p50 stays at 13. The median hardly notices a few wild values. That is its strength, and also the reason why it must never be shown alone.</p>
<h3>A thousand real requests</h3>
<p>Now the same with a real server. The next program starts one on this machine and sends it 1,000 requests. For 985 of them the server pauses 1 ms, as if the answer were in a cache. For 15 of them, chosen by chance, it pauses 50 ms, as if it had to ask a database. So 1.5 percent of the requests take the slow path. Before you look at the result, guess what the p50, the p90 and the p99 will be.</p>
{real('percentiles', PCT_REAL, {11: 'A fixed seed picks the same 15 slow requests on every run.', 16: 'HTTP/1.1 keeps one connection open for all 1,000 requests, so handshakes do not blur the numbers.', 17: 'Collect the headers and the body and send them in one piece. The text below tells why this line matters.', 21: '50 ms on the slow path, 1 ms on the fast one.', 37: 'Time each request from the client side, which is what a user feels.', 46: 'Nearest rank percentile on the sorted times.'},
       why='It starts a real server and measures real requests over a socket.', needs=('http',))}
<p>The p50 and the p90 are both under 2 ms. If you had only these two, you would say that the service is perfect. The p99 is about 50 ms, some thirty times higher, because 15 slow requests in 1,000 are more than one in a hundred. The average is a little over 2 ms, and it looks harmless. The last line confirms the 15 slow ones. If only 5 requests were slow, the p99 would show nothing, and you would need the p99.9 to see them. So choose the percentile by asking how rare a problem may be before you stop caring.</p>
<h3>A true story from writing this page</h3>
<p>The first version of this program gave a strange result. The p50 was 44 ms, although the server paused for only 1 ms. Every request was slow, not only the 15.</p>
<p>The cause was two polite habits of TCP that do not go well together. The server sent the headers and the two bytes of the body as two separate small pieces. The sending side likes to collect small pieces, so it held the second one back until the first had been confirmed. The receiving side likes to save confirmations, so it waited a moment, about 40 ms, in the hope of sending the confirmation together with something else. Each side was waiting for the other. With the line wbufsize = -1 the server sends both pieces as one, and the 40 ms are gone.</p>
<p>There are two lessons in it. A percentile showed the problem at once, since a p50 of 44 cannot come from a pause of 1. And a number that is almost the same every time, such as 40 or 200 ms or exactly 5 seconds, usually means that somebody is waiting for a timer.</p>
<h3>Which number to use for what</h3>
<p>Use the p50 to know how the service feels on a normal day. Use the p95 or the p99 for promises and for alarms, because that is where trouble appears first. Use the average only for sums, for example to find how much processor time all the requests need together. Do not build a goal on the slowest request of all. One user with a bad mobile signal decides that value, and you cannot improve his signal.</p>
{table(['Number', 'What it tells you', 'Use it for'], [
    ['Mean (average)', 'The total time divided by the count', 'Capacity sums, never for the experience of users'],
    ['p50 (median)', 'What a typical request sees', 'The everyday feel of the service'],
    ['p90, p95', 'What a slow but common request sees', 'Dashboards and most targets'],
    ['p99, p99.9', 'The tail, which heavy users meet in every session', 'Important paths, and services that many others depend on'],
    ['Max', 'The single worst request', 'Finding bugs, not for targets, since it jumps around']])}
<h3>Your best customers live in the tail</h3>
<p>One in a hundred sounds rare. Count it from the side of a person. A page of a shop may need 40 requests. If each one has a chance of 1 percent to be slow, the chance that all 40 are fast is 0.99<sup>40</sup>, about 0.67. So a third of the page views contain at least one slow request. Somebody who opens ten pages meets the tail almost surely. And the people who open the most pages, and who have the most data in their account, are the best customers. The tail is where they live.</p>
<h3>Percentiles cannot be added or averaged</h3>
<p>Suppose you have two servers. The first answered 9,900 requests, with a p99 of 20 ms. The second is ill. It answered 100 requests with a p99 of 2,000 ms. The average of the two is 1,010 ms, and this number means nothing. The first server alone had about 99 requests above 20 ms, and hidden among all the requests are the 100 of the ill one. To find the real p99 you must know the values of all 10,000 requests and sort them together.</p>
<p>Nobody can store every value for ever. So monitoring systems count instead. They keep a row of buckets, such as up to 10 ms, up to 25 ms and up to 50 ms, and each request adds one to its bucket. This is called a histogram. The buckets of two servers can be added without any error, and the percentile is then read from the sum. It is not exact, because you only know the bucket and not the value, but it is honest. The documentation of Prometheus, a widely used monitoring system, calls the average of percentiles statistically nonsensical.</p>
{note('Never average percentiles, not over servers and not over minutes. Add the histogram buckets first and take the percentile at the end.', 'warn')}
<p>What stays: an average describes a user who does not exist, p50 is the normal day, p99 is the bad day, and the bad day comes often to those who visit often.</p>
''', kw=['percentile', 'p50', 'p95', 'p99', 'median', 'mean', 'tail latency', 'histogram', 'Nagle', 'delayed ACK'])

K.lesson('tail', 'The tail at scale', f'''
<h3>The bus that waits for every child</h3>
<p>A class is on a trip. At four o'clock the bus should go home, and it leaves only when every child is inside. Each child is careful. A single one is late only once in a hundred trips. With a class of three the bus nearly always leaves on time. Now take a school with a hundred children in the same bus. Somebody has lost a shoe, somebody is still buying an ice cream. On most trips the bus is late, although not one child became less careful.</p>
<p>Large services are that bus. When you type a search, no single computer has the whole index of the web. The index is cut into pieces that lie on hundreds of servers. Your question goes to all of them at once, and the answer is ready when the last one has replied. Asking many servers at the same time is called fan out. The children are the servers, the bus is your request, and the departure is the moment when your page appears.</p>
<p>The comparison is too strict in one point. A teacher may never leave a child behind. A search engine sometimes may. If 99 of 100 servers have answered, the page is nearly as good without the last one. We will use this freedom later.</p>
<h3>Why a good server is still sometimes slow</h3>
<p>You could answer that we should simply build servers that are never slow. People have tried for decades. A server shares its processor, its memory and its network with other programs, and now and then a neighbour needs a lot at once. Some languages stop for a moment to clean up memory, which is called garbage collection. Disks do housekeeping of their own. A log file is compressed in the background. A processor slows down because it has become too warm. Each of these is rare and short, and none of them can be removed completely.</p>
<p>So we must accept that each server has a small chance of being slow at any moment. Call this chance q. The question is what happens to a request that needs many of them.</p>
<h3>The chance that everybody is fast</h3>
<p>Take q = 1 percent. One server is fast with a chance of 0.99. For two servers both must be fast, and if they are slow independently of each other, that has a chance of 0.99 × 0.99 = 0.9801. For ten it is 0.99<sup>10</sup>, about 0.904. For a hundred it is 0.99<sup>100</sup>, about 0.366.</p>
<p>Now turn it around. If the chance that all are fast is 0.366, then the chance that at least one is slow is 1 − 0.366 = 0.634. The request waits for the slowest, so 63 percent of the requests are slow. The event that was one in a hundred for a server is two out of three for the user.</p>
{fx('Fan out tail', '<p>P(user request slow) = 1 − (1 − q)<sup>n</sup>, where q is the share of slow answers of one server and n is how many servers are asked. With q = 0.01 and n = 100: 1 − 0.99<sup>100</sup> ≈ 0.63.</p>', key=True)}
<p>The animation adds more and more servers and draws the share of slow requests. Watch where the curve is steep. After the first run, make every server ten times better by setting the share to 0.1 percent, and see how far that takes you.</p>
{viz('sdtail')}
<p>The curve climbed fast at the beginning and then flattened near the top, because it cannot go above 100 percent. With servers that are ten times better, a fan out of 100 still gave about 10 percent slow requests, and a fan out of 2,000 brought us back to where we started. Better servers move the problem away. Growth brings it back. Something else is needed.</p>
<h3>Asking a second server</h3>
<p>Go back to the children. Suppose that each seat may be filled by either of two twins, and the bus leaves when one of each pair is there. Both twins would have to be late on the same day to stop the bus. If each is late once in a hundred trips, both are late once in ten thousand.</p>
<p>Services usually keep each piece of data on several servers anyway, in case one breaks. So a request that gets no answer for a while can be sent to a second server that holds the same data. Whichever answers first wins, and the other answer is thrown away. This is called a hedged request, from the expression to hedge a bet.</p>
<p>Sending every request twice would double the load, and that could make everything slower. The clever part is to wait a little. Give the first server the time in which 95 percent of all answers arrive. Only 5 percent of the requests are still open at that moment, so only these are sent again. For about 5 percent more work you get a second chance for every slow case.</p>
<p>The program computes both. The first column is the plain fan out. The second assumes that an answer is slow only when two servers are slow together, with a chance of 0.01 × 0.01 = 0.0001.</p>
{run('fanout')}
<p>The line for 100 servers shows 63.4 percent slow without help and 1.0 percent with a second try. With 500 servers it is 99.3 against 4.9 percent. No server was improved. Change q to 0.05, five slow answers in a hundred, and the plain column for 100 servers jumps to 99.4 percent, while the hedged one shows 22.1. The second try is strong, and it is not magic. It rests on the assumption that the two servers are slow for reasons that have nothing to do with each other.</p>
<h3>What Google measured</h3>
<p>Two engineers at Google, Jeffrey Dean and Luiz André Barroso, described all this in an article in 2013. It is short, and still one of the best things to read about large systems.</p>
{story('The Tail at Scale', 'Communications of the ACM, February 2013', '<p>The article uses the example you have just worked out: a server that usually answers in 10 ms, with a 99th percentile of one second. If a request must wait for 100 such servers, 63 percent of the user requests take longer than one second. It also shows real values from a Google service. For one randomly chosen server the 99th percentile was 10 ms. For the moment when all servers had answered, it was 140 ms. The last 5 percent of the servers were responsible for half of that, since waiting for only 95 percent of them gave 70 ms. In a test that read 1,000 values spread over 100 servers of the BigTable storage system, a second request sent after 10 ms brought the 99.9th percentile from 1,800 ms down to 74 ms, and it added only 2 percent more requests.</p>', 'https://research.google/pubs/pub40801/')}
<p>Look at the middle of that story once more. Waiting for the last few servers doubled the time, from 70 to 140 ms. This is the reason for the second great trick: do not always wait for everybody. A search page that misses one server out of a hundred is still a good page. Say how much of the answer you need, set a time limit, and show what you have.</p>
{table(['Technique', 'How it fights the tail', 'Cost'], [
    ['Hedged request', 'Ask a second server after a short wait and use the first answer', 'A few percent more requests'],
    ['Tied request', 'Send to two servers, and the first one that begins tells the other to stop', 'The servers must be able to talk to each other'],
    ['Good enough answer', 'Return what has arrived when the time is up', 'The answer may miss a small part'],
    ['Smaller fan out', 'Put together what is often asked together, so fewer servers are needed', 'Larger pieces, which are harder to spread evenly'],
    ['Remove causes', 'Do background work in small steps, away from busy hours', 'Engineering time, and new causes appear']])}
<p>To choose, begin with the cheapest honest question: does the user need all of it. If not, take the good enough answer. If the user does need everything, and it is only being read, hedge. If the request changes something, such as a payment, be very careful, because a second copy may do the work twice. In that case put your effort into the causes and into a smaller fan out.</p>
<h3>When the second try makes things worse</h3>
<p>Hedging helps when slowness is bad luck. It fails when slowness has a reason that both servers share. A request that is slow because it asks for ten years of history is slow everywhere. The copy will be slow too, and you have paid twice.</p>
<p>The dangerous case is a busy hour. All servers become slow, so almost every request passes the waiting time, so almost every request is sent twice. The load doubles at the worst moment, the servers become slower still, and the system falls over because of its own medicine. Systems that hedge therefore keep a limit, for example that at most 5 in 100 requests may be second tries. When the limit is reached, they stop. Watch the share of hedged requests on a dashboard. If it rises, something else is wrong.</p>
{note('Hedge only requests that change nothing, wait a moment before the second try, and set a hard limit on how many second tries are allowed.', 'warn')}
<h3>One slow server in a hundred is not a small problem</h3>
<p>A team that owns one of the hundred servers sees a dashboard with 99 percent good answers and feels fine. The team that owns the page sees two thirds of the requests slow and is in despair. Both are right about their own numbers. This is why a service that is called by many others needs a stricter target than the page that calls it. In large systems you do not get the average of your parts. You get the worst of them, nearly every time.</p>
<p>In two sentences: when a request needs many servers, the rare slow answer becomes the normal one. Ask fewer, do not wait for the last, or give the slow ones a second chance.</p>
''', kw=['tail at scale', 'fan out', 'hedged request', 'tied request', 'Dean and Barroso', '63 percent', 'partial results'])

K.lesson('estimate', 'Back of the envelope estimation', f'''
<h3>Cooking for a wedding</h3>
<p>Your cousin gets married and you promised to cook rice. You do not count grains. You think: 300 guests, about 100 grams of dry rice for each, so 30 kilograms. Some will eat twice, so make it 40. Your largest pot takes 5 kilograms, so you need eight pots. You own two. Now you know something important. This is not a matter of cooking a little longer. You need another kitchen.</p>
<p>The sum took one minute and every number in it was rough. Perhaps 280 guests come, perhaps 320. It does not matter. Neither of them fits into two pots. The estimate did its work, because it told you what kind of plan you need.</p>
<p>Engineers do the same before they design a system. It is called a back of the envelope estimate, because it fits on the back of an old envelope. The guests are the users, the plates are the requests, the kilograms are the data to store, and the pots are the machines. One difference is worth noting. Wedding guests all eat at about the same time, and you see them coming. Users come all day long, with quiet hours and rush hours, and you must cook for the rush hour.</p>
<h3>What goes wrong without it</h3>
<p>Two mistakes are common. One team expects success and builds a system for a hundred million users, with twenty services and three databases. In the first year 2,000 people a day visit. That is one request every few seconds, and a single small machine would have been bored by it. The team spends the year looking after machines and not after users.</p>
<p>Another team plans to keep every photo inside its ordinary database. Nobody does the sum. After six months the database holds 40 TB, a backup takes days, and moving the photos out is a project of its own. One minute of multiplication on the first day would have shown both teams where they were going.</p>
<h3>The only numbers you need to remember</h3>
<p>Start with powers of ten, because they turn multiplication into counting zeros. A thousand has three zeros, a million six, a billion nine. For data the same steps are called KB, MB, GB, TB and PB, from a thousand bytes to a million billion bytes. Some programs count with 1,024 in place of 1,000. For an estimate this difference is far below the noise, so ignore it.</p>
{table(['Name', 'Number', 'Bytes', 'Feels like'], POWERS)}
<p>Then you need the length of a day. It has 24 × 60 × 60 = 86,400 seconds. That is an ugly number, so we call it 100,000, or 10<sup>5</sup>. Dividing by it means crossing out five zeros. One million a day becomes 10 per second. The exact value is 11.6, so rounding makes the result about 14 percent too small. We will add a large reserve for the rush hour anyway, and 14 percent disappears in it.</p>
{fx('Seconds in a day', '<p>86,400 seconds, rounded to 10<sup>5</sup>. So <b>per second ≈ per day ÷ 100,000</b>. One million a day is about 10 per second, one billion a day is about 10,000 per second.</p>', key=True)}
<h3>From people to numbers, one step at a time</h3>
<p>Every estimate starts with people, because people are the only thing you can ask the business about. How many of them use the service on a normal day is called daily active users, or DAU. We take a photo sharing app with 50 million of them.</p>
<p>Next, ask what each of them does. Say each person uploads 2 photos a day, and each photo is looked at 20 times. So there are 50 million × 2 = 100 million uploads a day. We call these writes, because something new is stored. Dividing by 100,000 gives 1,000 writes per second. Each photo is seen 20 times, so there are 20 × 1,000 = 20,000 reads per second.</p>
<p>But nobody uploads photos at four in the morning. The evening is much busier than the average. We multiply by a peak factor, the relation between the busiest hour and the average. For an app used in daily life 2 to 3 is a sensible assumption. A ticket shop on the day of a big concert may need 100. With 3 we get 3,000 writes and 60,000 reads per second at the peak. The machines must be able to carry this number and not the average.</p>
<p>Now the storage. A photo that has been made smaller for the web takes about 200 KB. So a day brings 100 million × 200 KB. Count zeros: 10<sup>8</sup> × 2 × 10<sup>5</sup> = 2 × 10<sup>13</sup> bytes, which is 20 TB. In a year that is 365 × 20 TB = 7,300 TB, or 7.3 PB. Data that matters is kept in three copies, so that a broken disk loses nothing, which makes about 22 PB a year, and 110 PB in five years.</p>
<p>Last, the bandwidth, the amount of data that leaves the servers each second. At the peak 60,000 photos of 200 KB each go out. That is 12,000,000 KB, or 12 GB per second. Network speed is counted in bits, and a byte has 8 of them, so this is about 100 Gbit per second. For the moment it is enough to see that it is far more than one machine can send.</p>
{fx('Peak load', '<p>peak = average × peak factor. A factor of 2 to 3 is a common starting point for apps with a daily rhythm. Size machines for the peak and storage for the total.</p>')}
<h3>Play with the inputs</h3>
<p>The animation does this sum for you, one number per Step. First run the photo app and compare with our result. Then choose the chat app and the link shortener. The point to watch is which of the results is frightening. It is a different one each time.</p>
{viz('sdestimate')}
<p>For the photo app the storage was enormous and the writes were modest. For the chat app it was the reverse, with small messages and a flood of writes. For the link shortener both were small, and only the reads needed thought. Three apps, three different hard problems. That is what an estimate is for. It does not tell you the design, but it points to the place where the design will be difficult.</p>
{run('estimate')}
<p>The program uses the exact 86,400 seconds, so it prints 1,157 writes per second where we had 1,000, and 3,472 at the peak where we had 3,000. The reads at the peak are 69,444 and not 60,000. All of these lead to the same decisions, which shows that the rounding did no harm. The storage is 21.9 PB a year and 110 PB in five years, and the traffic at the peak is 111 Gbit per second. Now change photo_kb from 200 to 2,000, as if you kept the original pictures of a good camera. The requests stay the same, while storage and traffic grow ten times. Change dau to 500,000, and the peak falls to about 35 writes and 700 reads per second. One database server smiles at that, although the photos still need more than 200 TB a year and belong in a store made for files.</p>
<h3>What to do with the results</h3>
<p>A number without a comparison is only decoration. After each one, ask what it changes. Here 3,500 small writes per second can be carried by one good database server, if only the description of the photo is stored there. The photos themselves, 22 PB a year, can not. So they go to object storage, a service made for huge numbers of files. More than 100 Gbit per second of the same popular pictures calls for a CDN, which serves copies from near the users. In three sentences the sketch of the architecture is there, and each part of it has a number as its reason.</p>
{steps('The order that works', [
    '<b>Users</b>: how many people are active on a normal day.',
    '<b>Actions</b>: what each one writes and reads. This gives the relation of reads to writes.',
    '<b>Rates</b>: per day ÷ 100,000 = per second, then × the peak factor.',
    '<b>Storage</b>: writes per day × size × days × copies.',
    '<b>Bandwidth</b>: reads per second × size.',
    '<b>Decide</b>: compare each number with what one machine can do, and say what follows.'])}
<h3>Where estimates go wrong</h3>
<p>Most wrong estimates are wrong in the inputs and not in the arithmetic. If somebody believes that each user uploads 2 photos, and in truth it is 0.2, everything is ten times too high. So write each input down next to its source, and write assumed where you have none. Later you can replace a guess by a measurement and see at once what changes.</p>
<p>Check the result against common sense as well. If your sum says that each inhabitant of the country sends 900 messages a day, a unit has slipped. The classic slips are bits and bytes, a factor of 8, and milli and micro, a factor of 1,000. Also remember what the simple sum leaves out. Real storage needs room for indexes, for thumbnails, for backups and for data that was deleted but not yet cleaned up. Adding half again is not too careful.</p>
{note('Two or three times wrong is fine. Ten times wrong is a different design. Spend your care on the inputs that can be wrong by ten.', 'tip')}
{tmpl('estimation sheet', SHEET)}
<h3>More digits do not make it better</h3>
<p>Beginners often write 1,157.4 writes per second and feel precise. The number of users behind it was a round guess, so the digits after the first one are invented. They also cost time and invite mistakes. Say about a thousand. In an interview and in a meeting it shows that you know which part of the number carries meaning.</p>
<p>The idea in one line: start from people, round hard, name your guesses, and stop as soon as you know what kind of system you need.</p>
''', kw=['estimation', 'back of the envelope', 'QPS', 'DAU', 'peak factor', 'storage', 'bandwidth', 'powers of ten', '86,400'])

K.lesson('capacity', 'How much one machine can take', f'''
<h3>The cashier who is busy but not too busy</h3>
<p>A cashier needs one minute for each customer. In one hour 60 customers could be served. The manager looks at the numbers and sees that only 50 come in an hour. The cashier is idle for ten minutes of each hour, and that looks like waste. So he sends the second cashier home for good. On paper everything still works, because 50 is less than 60.</p>
<p>In the shop there is now nearly always a line, and on some afternoons it reaches the door. The reason is simple. Customers do not come one by one, every 72 seconds. They come as they like. Three arrive together, then nobody for four minutes. The free minutes of the cashier are lost, since no one can be served before arriving. But the three who came together must wait for each other.</p>
<p>A server is this cashier. The minute at the desk is the time that the work itself takes, which we call service time. The share of time in which the server is busy is called utilisation. The line is the queue of waiting requests. And the manager who sees free capacity and removes it exists in every company. The comparison fails only in speed. A shop needs an afternoon to build up a line, and a server needs a second.</p>
<h3>Waiting comes from bunching</h3>
<p>We can see this with a pencil. A server needs 10 ms for each request. Send it ten requests in 120 ms, so that it is busy for 100 of 120 ms, or 83 percent. First, let them come evenly, one every 12 ms. Each one finds the server free, because the one before was finished 2 ms ago. Nobody waits at all.</p>
<p>Now let the same ten requests come in two groups of five, one group at 0 and one at 60 ms. In each group the first starts at once, the second waits 10 ms, the third 20, the fourth 30 and the fifth 40. The average wait is (0 + 10 + 20 + 30 + 40) ÷ 5 = 20 ms. The number of requests is the same, the work is the same, and the server is busy for the same 83 percent. Yet the average request now takes 30 ms in place of 10. The only change was that they came together.</p>
<p>Real users are not so friendly as to come evenly, and not so unfriendly as to come in exact groups. They come at random. For random arrivals and random service times mathematicians found a beautifully simple formula. The time inside the server is the service time divided by the share of time in which it is free.</p>
{fx('Waiting grows near full load', '<p>For a simple queue with random arrivals, W = S ÷ (1 − ρ). S is the service time, ρ (the Greek letter rho) is the utilisation, and W is the whole time a request spends inside. At ρ = 0.5 it is 2 × S, at 0.9 it is 10 × S, at 0.99 it is 100 × S.</p>', key=True)}
<p>The program computes W for a service time of 10 ms and seven levels of load. Before you look, guess how much slower a server at 90 percent is than one at 50 percent.</p>
{run('queueing')}
<p>At 10 percent load a request takes 11 ms, almost only the work. At 50 percent it takes 20, so half of the time is waiting. Up to 70 percent the values stay pleasant. Then the curve turns upwards. From 80 to 90 percent the time doubles from 50 to 100 ms. From 90 to 95 it doubles again, and at 99 percent a request takes 1,000 ms, of which 990 are spent standing in line. The last few percent of the machine are the most expensive ones in the world. If you change service_ms to 5, all the times fall by half. This is the second way out of a line. You can add a cashier, or you can make each customer quicker.</p>
<h3>Counting how many are inside</h3>
<p>There is a law for all of this that does not care about random or even. In the first chapter you met it as a rule for workers. The number of requests inside a system equals how many arrive per second, multiplied by how many seconds each one stays. It is called Little's law.</p>
{fx('Little\u2019s law', '<p>L = λ × W. L is the number inside, λ (the Greek letter lambda) is the number arriving per second, and W is the time each spends inside. It holds for any system that keeps up with its load.</p>')}
<p>Put the two together and you see how a system falls over. A service gets 90 requests per second, and W is 100 ms. So 90 × 0.1 = 9 requests are inside. The traffic grows a little, to 99 per second. With 10 ms of work for each request, the server is now 99 percent busy, W is 1 second, and 99 requests are inside. Only 10 percent more visitors came, and there are eleven times as many requests in memory, each with its connection and its data. If the memory was planned for 50, the server dies, and then all the visitors go to the remaining servers. That is how a small rise becomes an outage.</p>
<h3>Measuring one real machine</h3>
<p>So far we have used invented service times. The next program asks two real servers on one ordinary computer with four processor cores. The first is Postgres, a database, with a table of one million rows. The tool pgbench reads single rows by their key, first with one client, then with 8 and 32 at the same time. The second is Redis, a store that keeps everything in memory. Watch what happens to the last step from 8 to 32 clients.</p>
{real('one_machine', ONEBOX, {7: 'pgbench comes with Postgres. Set PGBENCH if it lives in another place on your computer.', 20: 'Fill a table with 1,000,000 rows. All of it fits in memory.', 22: '-S means only reads, one row by its key. -c is how many clients ask at the same time, -T is the length in seconds.', 27: 'redis-benchmark comes with Redis and sends small GET requests.'},
       why='It measures your own processor, so your numbers will differ.', needs=('pg', 'redis'))}
<p>One client gets around twenty thousand answers in a second, and most of its time goes to sending the question and waiting. With 8 clients the total is several times larger, because the waits overlap. From 8 to 32 clients the total hardly grows any more, but each request takes about three to four times as long. The four cores are full. The additional clients did not bring more work done, they only made the line longer. You are looking at the curve from the formula, drawn by a real database.</p>
<p>Redis behaves in the same way, and with many clients it answers more than a hundred thousand small reads in a second. The documentation of Redis shows results of the same size without special tricks, 72,000 to 180,000 per second.</p>
<p>Be careful with these numbers. They are for the friendliest case, tiny reads by key, all in memory, on one machine without a network in between. A query that joins five tables may take a thousand times as long. A write must reach the disk before it counts. So never copy such a number into a promise. Use it to know the size of the thing.</p>
<h3>A rough map of what one machine can do</h3>
<p>For a first estimate you still need some starting values. The table gives sizes and not promises, with the thing that usually becomes full first.</p>
{table(['Box', 'Size of what one node can take', 'What usually limits it'], [
    ['App server', 'Hundreds to thousands of requests per second', 'Processor time per request, and waiting for slower boxes'],
    ['Cache in memory, such as Redis', 'Around a hundred thousand small operations per second', 'The network, one very popular key, large values'],
    ['Relational database, small reads by key', 'Tens of thousands per second when the data is in memory', 'Memory, then disk, and the number of connections'],
    ['Relational database, writes', 'Usually thousands per second', 'The disk, locks, and every index that must be updated'],
    ['Network of one server at 10 Gbit/s', '1.25 GB per second', 'Large answers such as pictures and films']])}
<p>To use it, take your peak from the estimate and divide by the size of one node. If the result is far below 1, one machine is enough, and you add a second only for safety. If it is between 1 and about 10, add copies. If it is far above that for writes, you need to split the data, which is a much larger step. A whole section of this course deals with it.</p>
<h3>How much room to leave</h3>
<p>Nobody can run at 99 percent, and running at 10 percent is expensive. Many teams aim for 50 to 70 percent at the busiest hour. The upper part of the room is for the curve you have just seen. The lower part is for accidents. If you have three servers at 60 percent and one of them breaks, the other two must carry the work of three, and they go to 90 percent. With the formula, a request that took 25 ms now takes 100. That is uncomfortable, and it works. Had they been at 70 percent, the two would need 105, and everything would stop.</p>
{note('Plan for the day when one machine is missing. With n machines, each may be at most (n − 1) ÷ n busy before a failure, and in practice clearly less.', 'warn')}
<h3>A busy machine is not an efficient machine</h3>
<p>In a factory a machine that stands still costs money, so people try to keep it busy. With a server that answers people, this thinking does harm. The free time is not waste. It is what makes the answers quick. You pay for it as you pay for an empty lane that lets an ambulance through.</p>
<p>There is an exception, and it is useful. Work that nobody is waiting for, such as nightly reports, may run at full load, since a long line harms no one there. Put such work on other machines or in a queue, and let it use what is left over.</p>
<p>So the answer to how much one machine can take has two parts: measure it with your own work, and then use only a part of it, because the last part is paid for in waiting.</p>
{see('fde', 'fd-sysdesign', 'System design for FDEs', 'Little\u2019s law with a waiting line simulation, and the 429 and backoff rules when a dependency is full.')}
{see('k6', 'k6-model', 'Workload models in k6', 'Little\u2019s law derived properly, and open against closed load models for a real load test.')}
''', kw=['capacity', 'utilisation', 'queueing', 'M/M/1', 'Little\u2019s law', 'headroom', 'load test', 'pgbench', 'redis-benchmark'])

K.lesson('practice', 'A full estimate, checked out loud', f'''
<h3>Thinking so that others can hear it</h3>
<p>A doctor who examines you and then says take these pills leaves you worried. A good one talks while working. Your pulse is normal, so it is probably not the heart. You have no fever, so an infection is unlikely. You can follow the thought, and you can correct it, for example by saying that you had a fever yesterday.</p>
<p>An estimate should be made in this way. The listener is a colleague, a manager or an interviewer. They cannot check a result, but they can check a thought. In this lesson we do one estimate from start to end, with every sentence you could say out loud. The task is a chat app with 200 million daily users.</p>
<h3>The inputs, with their weak points</h3>
<p>I assume that each person sends 40 messages a day. It is a guess. Some send 5 and some 300, and if we have real data from another product, we should use it.</p>
<p>I assume 200 bytes for a message. The text itself is short, perhaps 60 bytes. Around it we store who sent it, in which conversation, when, and an id. Pictures and films are not in this number. They would go to another store, and I leave them out for now and say so.</p>
<p>I assume a peak factor of 3. On New Year's Eve it will be more, and we should ask whether the service must survive that night without delay or whether messages may arrive a minute late.</p>
<h3>The sum</h3>
<p>200 million people × 40 messages are 8,000 million, so 8 billion messages a day. I divide by 100,000 and get 80,000 per second. At the peak that is 240,000 writes per second.</p>
<p>For the storage, 8 billion × 200 bytes are 1,600 billion bytes, which is 1.6 TB a day. A year has 365 days, so 584 TB. With three copies it is about 1.75 PB a year. Search indexes will add to that.</p>
<p>For the reads I look at how people use a chat. In a conversation between two people each message is read about once, right after it was sent. So the reads are about as many as the writes. In a group of 50 people one message is read 49 times, so groups change this number a lot, and I want to know how common they are.</p>
<p>Last, the open connections. If 200 million people use the app in a day, perhaps a tenth of them have it open at the busiest moment. That is 20 million connections. If one server holds 100,000, we need 200 servers only to keep the lines open.</p>
<h3>What the numbers decide</h3>
<p>I compare them with one machine. A good relational database may take some thousands of writes per second, perhaps ten thousand and more with effort. We need 240,000. This is not a question of a better machine. The messages must be spread over many machines, and I would split them by conversation, so that everything in one conversation stays together and in order.</p>
<p>The storage is large, but the messages arrive in order of time, and old ones are rarely read. So old months can move to cheaper disks. The connections need a layer of servers that does nothing but hold them. And because the reads are near the writes, a cache helps less here than in the photo app.</p>
<p>Look at how much we know after five minutes. We know the hardest part, the writes. We know a way to split them. We know about a second layer that the first sketch would have forgotten. And we know two questions that we must ask, about groups and about New Year's Eve.</p>
{steps('Chat app: 200 million daily users, 40 messages each a day, 200 bytes a message', [
    '<b>Messages a day</b>: 200 million × 40 = 8 billion.',
    '<b>Writes per second</b>: 8 × 10<sup>9</sup> ÷ 10<sup>5</sup> = 80,000 on average, 240,000 at a peak factor of 3.',
    '<b>Storage</b>: 8 × 10<sup>9</sup> × 200 bytes = 1.6 TB a day, 584 TB a year, about 1.75 PB with three copies.',
    '<b>Reads</b>: close to the writes in conversations between two people, far more in large groups.',
    '<b>Open connections</b>: a tenth of 200 million is 20 million, or 200 servers with 100,000 each.',
    '<b>What it changes</b>: the messages are split by conversation over many machines, and a separate layer holds the connections.'])}
<h3>Test your own estimate</h3>
<p>Before you trust the result, shake it. Take the input you are least sure of and make it three times larger and three times smaller. If people send 13 messages a day in place of 40, the peak is 80,000 writes per second. That is still far too much for one machine, so the decision stands. With 120 messages it is 720,000, and the decision also stands, with more machines. An estimate that survives this test is a safe ground for a design.</p>
<p>Now do the same with the photo app. There the number of writes at the peak was about 3,500, close to what one database can do. If the guess is three times too small, we have 10,000, and one machine becomes tight. So this is an input worth asking about. You see that the test does more than calm you. It tells you which question to ask next.</p>
{versus('Two estimates, two different designs', ['', 'Photo app', 'Chat app'], [
    ['Hard number', 'Storage: about 22 PB a year with 3 copies', 'Writes: about 240,000 per second at the peak'],
    ['Easy number', 'Writes: about 3,500 per second at the peak', 'Size of a message: 200 bytes'],
    ['What follows', 'Object storage for photos, a CDN for reads, one database for the descriptions', 'Messages split over many machines, kept in order inside each conversation'],
    ['Taught in', 'Object storage, CDNs and the edge', 'Sharding, and the chat case study']],
    'An estimate finds the number that hurts, and that number chooses the architecture.')}
<p>Put the two columns side by side, and you see why copying the architecture of a famous company is a bad idea. Both apps are used by many millions of people. Their hard numbers are different, so almost nothing in their designs is the same. Ask for the hard number first and look for examples that share it.</p>
<h3>Estimates after the launch</h3>
<p>The sheet is not thrown away when the system runs. After a month you know the real number of users, the real size of a message and the real peak. Write them next to the guesses. The guess that was wrong by the most teaches you something about your users. And the corrected sheet tells you when the next limit will be reached. If one part is 40 percent full and grows by 10 percent each month, it reaches 70 percent after about six months. That is the date before which the next step must be ready.</p>
{field('estimates at work', [
    ['A product manager says there will be lots of users', 'Ask for the daily users expected after one year and for the busiest hour of a similar product'],
    ['The estimate and the real traffic disagree', 'Keep the sheet, put in the real numbers, and find the input that was wrong'],
    ['The storage looks frightening', 'Check the copies, the compression, how long data must be kept, and what can move to cheaper storage'],
    ['A number is close to the limit of one machine', 'Measure that machine with your own data before deciding, because here the guess is not good enough']])}
<h3>The estimate is not an exam in arithmetic</h3>
<p>People who prepare for interviews often train to multiply fast. The multiplication is the least important part, and you may take your time or use paper. What is judged, by an interviewer and by a good colleague, is whether you know which number to look for, whether you say what you assumed, and whether you use the result. An estimate that ends with a number is unfinished. It ends with a sentence that begins with so.</p>
<p>Take this with you: say each input and its weak point, find the number that does not fit on one machine, shake it, and draw the conclusion out loud.</p>
{ladder(
    '<p>Computers are very fast at some things and slow at others. Memory is quick, disks and faraway servers are slow.</p>',
    '<p>Learn the ladder of latencies, use percentiles and not averages, and turn daily users into requests per second, storage and bandwidth by rounding.</p>',
    '<p>Fan out turns a rare slow server into common slow requests, a machine near 100 percent load makes queues explode, and the hard number in an estimate picks the architecture.</p>',
    '<p>At scale, hedged and tied requests, partial results, targets based on histograms, headroom planned from queueing theory and measured capacity per node drive both the design and its cost.</p>')}
{grow('Estimate requests per second for an app you use every day.', 'Write a one page estimate with inputs, results and what each result changes.', 'Defend an estimate in a design review and update it with production numbers.')}
{setup('The tools of this chapter', [
    ('Python', 'percentiles.py needs only Python 3, installed in the first chapter.'),
    ('Windows', 'Install Postgres 16 from postgresql.org. pgbench.exe is in its bin folder. Redis runs best inside WSL: <code>sudo apt install redis-server</code>.'),
    ('macOS', '<code>brew install postgresql@16 redis</code>. pgbench and redis-benchmark come with them.'),
    ('Linux', '<code>sudo apt install postgresql redis-server</code> on Debian or Ubuntu. pgbench is in <code>/usr/lib/postgresql/&lt;version&gt;/bin</code>.')])}
{lab('Measure a tail', 'Download percentiles.py and run it. Then change the 15 slow requests to 50 and to 5, and the slow pause from 0.05 to 0.2. Before each run, predict the p50, the p99 and the mean. After that, remove the line wbufsize = -1 on a Linux machine and see what two small packets can do. Finally, put the numbers of your favourite app into the estimation sheet and write one sentence that begins with so.')}
''', kw=['worked estimate', 'chat app', 'photo app', 'storage', 'write rate', 'sharding', 'sensitivity', 'estimation practice'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The latency ladder</b>: processor cache about 1 ns, memory 100 ns, an SSD tens of µs, a disk seek several ms, an ocean round trip about 150 ms. Ask how far down a request goes, and how often.',
    '<b>Percentiles</b>: the average describes nobody. p50 is the normal case, p99 is the tail, and percentiles are never averaged.',
    '<b>The tail at scale</b>: with a fan out to n servers, 1 − (1 − q)<sup>n</sup> of the requests are slow. Ask fewer, do not wait for the last, or try a second server.',
    '<b>Estimation</b>: per second ≈ per day ÷ 100,000, then × the peak factor. Storage = writes × size × days × copies. Each result ends in a decision.',
    '<b>Capacity</b>: the time inside grows as S ÷ (1 − ρ). Measure one node, leave room, and plan for the day when one machine is missing.'],
    'Next: Requirements, availability and scalability, turning a vague wish into numbers that can be checked.')}
{files('Two tasks: compute a nearest rank percentile, and turn daily users into peak requests per second.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which is fastest?', ['A disk seek', 'A main memory read', 'A round trip from the US to Europe', 'Reading 1 MB from disk'], 1, 'The desk, the cupboard or the warehouse.', 'A main memory read takes about 100 ns. The other three take milliseconds, at least 80,000 times longer. A seek sounds small because it reads little, but the arm of the disk has to move first.')
K.quiz('e', 'What does a p99 latency of 300 ms mean?', ['The average is 300 ms', '99 percent of the requests took 300 ms or less', 'The slowest request took 300 ms', '99 requests took 300 ms'], 1, 'One in a hundred is slower.', 'Sort the times, walk past 99 of every 100, and you stand at 300 ms. The slowest request is the maximum and can be far worse. The average is a different calculation and hides the slow ones. The last answer mixes up a share with a count.')
K.quiz('e', 'About how many seconds are in a day, rounded for estimation?', ['1,000', '100,000', '1,000,000', '10,000'], 1, 'It is really 86,400.', '86,400 is close to 100,000, or 10<sup>5</sup>, so dividing a daily number means crossing out five zeros. 10,000 is less than three hours, and a million seconds are more than eleven days.')
K.quiz('m', 'Why is the mean response time a poor measure of user experience?', ['It is hard to compute', 'A few very slow requests pull it to a value that no user experiences', 'It is always smaller than the median', 'It ignores fast requests'], 1, 'The river that is one metre deep on average.', 'The mean mixes many quick requests with a few terrible ones, so it is too high for most users and far too low for the unlucky ones. It is easy to compute, which is why it is popular. With a slow tail it is larger than the median, not smaller, and it counts all requests.')
K.quiz('m', 'An app has 10 million writes a day and a peak factor of 3. Roughly how many writes per second at the peak?', ['30', '300', '3,000', '30,000'], 1, 'Cross out five zeros, then multiply.', '10<sup>7</sup> ÷ 10<sup>5</sup> = 100 per second, and 100 × 3 = 300. The other answers are off by one or two zeros, the most common slip. Writing the numbers as powers of ten protects you from it.')
K.quiz('m', 'A server is 90 percent busy and the work takes 10 ms. By W = S ÷ (1 − ρ), how long does a request spend inside?', ['11 ms', '19 ms', '100 ms', '900 ms'], 2, 'Divide by the free share.', '1 − 0.9 = 0.1, and 10 ÷ 0.1 = 100 ms, of which 90 are waiting. 19 comes from adding 90 percent to the work, which feels natural and is wrong, because waiting does not grow in a straight line. 11 ms is the value at 10 percent load.')
K.quiz('m', 'Can you average the p99 of each server to get the p99 of all servers together?', ['Yes', 'No, percentiles must be computed from all the values or from added histograms', 'Only for 2 servers', 'Only when they have the same traffic'], 1, 'A percentile is a position in one sorted row.', 'The position in a common row cannot be found from two separate positions. Same traffic does not rescue it, because the slow requests of one server can fill the whole common tail. Add the histogram buckets and read the percentile from the sum.')
K.quiz('h', 'Each server is slow on 1 percent of requests. A request fans out to 100 servers and waits for all. What share of user requests is slow?', ['1 percent', '10 percent', '63 percent', '100 percent'], 2, '1 − 0.99<sup>100</sup>.', 'All 100 are fast with a chance of 0.99<sup>100</sup>, about 0.37, so 63 percent wait for at least one slow server. 100 percent comes from multiplying 100 × 1 percent, which forgets that several slow servers can fall into the same request. 1 percent is what each server team sees on its own dashboard.')
K.quiz('h', 'When does a hedged request help?', ['When a request is slow because it is heavy', 'When slowness is random, for example a pause on one server', 'Always', 'When all servers are overloaded'], 1, 'The second server must have a chance to be faster.', 'If one server pauses, another one most likely does not, so the second try wins. A heavy request is heavy everywhere. When all servers are overloaded, second tries add load at the worst moment and can bring the system down.')
K.quiz('h', 'A photo app stores 100 million new photos a day of 200 KB each, in 3 copies. How much storage does one day need?', ['6 TB', '20 TB', '60 TB', '600 TB'], 2, 'Count, then size, then copies.', '10<sup>8</sup> × 200 KB = 20 TB, and three copies make 60 TB. 20 TB forgets the copies. 6 and 600 TB are slips by one zero.')
K.quiz('h', 'Your estimate says 240,000 writes per second at the peak. What does it change?', ['Nothing, buy a bigger server', 'One relational database cannot take it, so the data must be split over many machines', 'Add a CDN', 'Lower the DNS TTL'], 1, 'Compare it with one node.', 'One database node takes thousands of writes per second, so 240,000 needs many nodes and a rule for splitting. No single bigger server is that much bigger. A CDN helps with reads of files, and the TTL has nothing to do with writes.')
K.quiz('x', 'A service has a p50 of 20 ms and a p99 of 900 ms. Users complain. What do you look for first?', ['A faster processor for every request', 'What the slow 1 percent have in common: a cache miss, a pause, a busy neighbour or one slow dependency', 'A shorter DNS TTL', 'A bigger disk'], 1, 'The typical request is fine.', 'The normal path takes 20 ms, so it is healthy. The slow ones take another path, and you must find what they share. A faster processor improves the 20 ms that nobody complains about. The other two are guesses without evidence.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An app has 2 million daily users and each does 50 requests a day. About how many requests per second on average, using 1 day ≈ 100,000 s?', '1000', 'Per day, then divide.', ['Requests a day: 2,000,000 × 50 = 100,000,000.', 'Divide by 100,000.', eq('1,000 per second')], check=1000)
K.calc('e', 'Twenty sorted response times end with 15, 16, 480 and 950 ms. Using nearest rank, which position holds p95?', '19', '⌈p × n ÷ 100⌉.', ['n = 20, p = 95.', '95 × 20 ÷ 100 = 19.', eq('position 19 (480 ms)')], check=19)
K.calc('m', 'Each server is slow 2 percent of the time and a request fans out to 50 servers. What percent of requests are slow, to the nearest whole percent?', '64', '1 − 0.98<sup>50</sup>.', ['0.98<sup>50</sup> ≈ 0.364.', '1 − 0.364 = 0.636.', eq('about 64 percent')], check=64, tol=0.5)
K.calc('m', 'A chat app sends 8 billion messages a day of 200 bytes each. How many TB a day before copies?', '1.6', 'Count × size.', ['8 × 10<sup>9</sup> × 200 = 1.6 × 10<sup>12</sup> bytes.', '10<sup>12</sup> bytes = 1 TB.', eq('1.6 TB a day')], check=1.6)
K.calc('m', 'The work takes 10 ms and a server is 80 percent busy. How many ms does a request spend inside, by W = S ÷ (1 − ρ)?', '50', 'Divide by what is left.', ['1 − 0.8 = 0.2.', '10 ÷ 0.2.', eq('50 ms')], check=50)
K.calc('h', 'A video site serves 20,000 reads per second at the peak, each 2 MB. What is the egress in Gbit per second?', '320', 'Bytes per second, then bits.', ['20,000 × 2 MB = 40,000 MB = 40 GB per second.', '× 8 bits per byte = 320 Gbit per second.', eq('320 Gbit/s')], check=320)
K.calc('h', 'A service gets 400 requests per second and each spends 0.25 s inside. How many are in flight, by Little\u2019s law?', '100', 'L = λ × W.', ['λ = 400 per second.', 'W = 0.25 s.', eq('L = 400 × 0.25 = 100')], check=100)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('pctfn', 'e', 'Nearest rank percentile',
         '<p>Write <code>percentile(values, p)</code>. Sort the values. Return the value at position ⌈p × n ÷ 100⌉ counting from 1, where n is the number of values. Use position 1 when that works out to 0.</p>',
         '''
def percentile(values, p):
    # your code here
    return 0
''', [('percentile([12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 50)', 13), ('percentile([12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 95)', 480), ('percentile([5, 1, 3], 99)', 5), ('percentile([7, 9], 0)', 7)],
         '''
import math


def percentile(values, p):
    ordered = sorted(values)
    rank = max(1, math.ceil(p * len(ordered) / 100))
    return ordered[rank - 1]
''', 'math.ceil rounds up.', '<p>Every dashboard and SLO starts with this one function.</p>')
K.assign('peakfn', 'm', 'From users to peak requests',
         '<p>Write <code>peak_qps(dau, actions_each, peak_factor)</code>. Work out the actions a day, divide by 86,400 seconds for the average per second, multiply by the peak factor and return the result rounded to a whole number.</p>',
         '''
def peak_qps(dau, actions_each, peak_factor):
    # your code here
    return 0
''', [('peak_qps(50_000_000, 2, 3)', 3472), ('peak_qps(86_400, 1, 1)', 1), ('peak_qps(1_000_000, 10, 2)', 231), ('peak_qps(200_000_000, 40, 3)', 277778)],
         '''
def peak_qps(dau, actions_each, peak_factor):
    per_day = dau * actions_each
    return round(per_day / 86_400 * peak_factor)
''', 'A day has 86,400 seconds.', '<p>Peak requests per second is the first number of every design discussion.</p>')

K.must('Latency ladder', 'Cache about 1 ns, memory 100 ns, disk seek milliseconds, an ocean round trip about 150 ms. Each step is a different world.')
K.must('Percentiles', 'p50 is typical, p99 is the tail heavy users meet. The mean hides slow requests, and percentiles are never averaged.')
K.must('Tail at scale', 'Fan out to n servers: 1 − (1 − q)<sup>n</sup> of requests are slow. 1 percent and 100 servers gives 63 percent.')
K.must('Estimation', 'Per second ≈ per day ÷ 100,000, peak = average × factor, storage = writes × size × days × copies.')
K.must('Utilisation', 'Time inside W = S ÷ (1 − ρ). Plan headroom, measure one node, and let the hardest number choose the design.')

T = K.topic(
    slug='sd-numbers', topic='sd-numbers', step=(1, 'How the web works', 'sd-f1', 'Servers, the path of a request, the networking under it and the numbers every design starts from.', 'Beginner'),
    title='Latency numbers, percentiles and estimation', short='Numbers and estimation', badge='1.3', minutes=110,
    lead='The numbers every design starts from: the latency ladder from cache to ocean, why averages lie and percentiles do not, the tail at scale with fan out, back of the envelope estimation of requests, storage and bandwidth, and how utilisation makes queues explode near full load.',
    desc='latency numbers, Norvig, percentiles, p50, p99, tail latency, tail at scale, fan out, hedged requests, estimation, back of the envelope, QPS, storage, bandwidth, peak factor, utilisation, queueing, Little\u2019s law',
    summary='The latency ladder, percentiles, the tail at scale, back of the envelope estimation and utilisation, with real measured percentiles from a local server.',
    keywords=['latency numbers', 'percentiles', 'p99', 'tail at scale', 'estimation', 'QPS', 'capacity'],
    recap='<p>Feel the latency ladder, judge by percentiles, fear the fan out tail, round your estimates and keep headroom.</p>',
    added='2026-12-25')
