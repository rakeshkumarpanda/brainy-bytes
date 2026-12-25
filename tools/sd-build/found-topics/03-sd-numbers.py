# Foundations 1.3: latency numbers, percentiles and estimation. Checked against Peter Norvig's table of approximate
# timings in "Teach Yourself Programming in Ten Years" (norvig.com: L1 0.5 ns, branch mispredict 5 ns, L2 7 ns, mutex
# 25 ns, main memory 100 ns, 2 KB over 1 Gbps 20,000 ns, 1 MB from memory 250,000 ns, disk seek 8,000,000 ns, 1 MB from
# disk 20,000,000 ns, US to Europe and back 150 ms), Dean and Barroso, "The Tail at Scale", Communications of the ACM,
# February 2013 (1 percent of requests over 1 s at one server and a fan out to 100 servers gives 63 percent of user
# requests over 1 s; Table 1: 99th percentile 10 ms for one leaf against 140 ms for all leaves at the root; hedged
# requests sent after the 95th percentile delay cut the 99.9th percentile for 1,000 values from 1,800 ms to 74 ms),
# and the M/M/1 queue formula W = S / (1 - utilisation). Little's law is taught in fd-sysdesign and k6-model.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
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
for n in (1, 10, 50, 100, 500):
    slow = 1 - (1 - q) ** n
    print(f"fan out to {n:3d} servers -> {slow:6.1%} of user requests are slow")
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
    return times[max(0, -(-p * len(times) // 100) - 1)]

print(f"requests {len(times)}, mean {sum(times) / len(times):.1f} ms")
for p in (50, 90, 99, 99.9):
    print(f"p{p:<5} {pct(p):6.1f} ms")
print(f"max    {times[-1]:6.1f} ms")
print(f"slow requests: {sum(t > 25 for t in times)}")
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
{talk('If you could think a thousand times faster, a sip of tea would take a month. Computers live in that kind of stretched time. Reading something from the processor\u2019s own cache takes about half a nanosecond. Reading from main memory takes about a hundred nanoseconds. A disk seek takes about eight million, and a round trip from the United States to Europe takes about one hundred and fifty million. Peter Norvig wrote these down as a table of approximate timings, and engineers learn it because the gaps decide designs. A request that touches memory is in one world. A request that goes to disk, or across an ocean, is in another.')}
{viz('sdlatnum')}
{run('latency')}
{table(['Operation', 'Approximate time', 'If 1 ns were 1 second', 'What it means for a design'], [
    ['L1 cache read', '0.5 ns', 'half a second', 'Tight loops over data in cache are almost free'],
    ['Main memory read', '100 ns', 'under 2 minutes', 'In memory caches such as Redis are built on this'],
    ['Send 2 KB over 1 Gbps', '20 µs', 'about 5.5 hours', 'Small messages inside a data centre are cheap'],
    ['Read 1 MB from memory', '250 µs', 'about 3 days', 'Scanning big objects in memory still adds up'],
    ['Disk seek', '8 ms', 'about 3 months', 'Random reads on spinning disks are slow, so databases avoid them'],
    ['Read 1 MB from disk', '20 ms', 'about 7.5 months', 'Sequential reads beat random ones by far'],
    ['US to Europe and back', '150 ms', 'about 4.8 years', 'Every extra round trip across an ocean is felt by users']])}
{note('These are rough, old orders of magnitude, from Peter Norvig\u2019s table on <a href="https://norvig.com/21-days.html" target="_blank" rel="noopener">norvig.com</a>. An SSD read takes tens to hundreds of microseconds, far faster than a disk seek, and networks inside one data centre often have round trips well under a millisecond. What stays true is the ladder: cache, memory, network in a building, disk, network across the world, each a big step slower than the one before.', 'tip')}
''', kw=['latency numbers', 'L1 cache', 'main memory', 'disk seek', 'SSD', 'round trip', 'orders of magnitude', 'Norvig'])

K.lesson('pct', 'Averages lie: percentiles and the tail', f'''
{talk('Imagine a bus that comes every ten minutes, except once a day when it is an hour late. The average wait sounds fine, but the person who misses a job interview remembers that one day. Response times are the same. Most requests are fast, a few are very slow, and the average mixes them into a number that describes nobody. Engineers use percentiles instead. The p50, or median, is what a typical request sees. The p99 is the time that ninety nine requests in a hundred beat, so one in a hundred is slower. Your busiest users, who make the most requests, meet the p99 many times a day.')}
{run('pct')}
{fx('Percentile (nearest rank)', '<p>Sort the n values. The p-th percentile is the value at position ⌈p × n ÷ 100⌉. With 20 values, p95 is the 19th value and p99 is the 20th.</p>', key=True)}
<p>Here are a thousand real requests against a small local server where 1.5 percent of requests take a slow path, like a cache miss. Look at how far apart the mean, the p50 and the p99 are.</p>
{real('percentiles', PCT_REAL, {11: 'A fixed seed picks the same 15 slow requests on every run.', 15: 'HTTP/1.1 keep alive: one connection for all 1,000 requests, so handshakes do not blur the numbers.', 19: '50 ms on the slow path, 1 ms on the fast one.', 35: 'Time each request from the client side, which is what a user feels.', 44: 'Nearest rank percentile on the sorted times.'},
       why='It starts a real server and measures real requests over a socket.', needs=('http',))}
{table(['Number', 'What it tells you', 'Use it for'], [
    ['Mean', 'The total time divided by the count', 'Capacity sums, never for user experience'],
    ['p50 (median)', 'What a typical request sees', 'The everyday feel of the service'],
    ['p90, p95', 'What a slow but common request sees', 'Dashboards and most SLOs'],
    ['p99, p99.9', 'The tail that heavy users hit every session', 'SLOs for important paths, fan out planning'],
    ['Max', 'The single worst request', 'Finding bugs, not for targets, it is too noisy']])}
{note('Percentiles cannot be averaged. The p99 of a whole fleet is not the mean of each server\u2019s p99. Keep the raw values or a histogram, such as the buckets of a Prometheus histogram, and compute the percentile from all of them together.', 'warn')}
''', kw=['percentile', 'p50', 'p95', 'p99', 'median', 'mean', 'tail latency', 'histogram'])

K.lesson('tail', 'The tail at scale', f'''
{talk('Picture a school trip where the bus leaves only when every child is back. Each child is late only one time in a hundred. With three children, the bus is almost always on time. With a hundred children, it is late most days, because someone is nearly always late. Big services have the same problem. One search may ask a hundred servers for their part of the answer and wait for all of them. Each server is slow only rarely, but with a hundred of them, the rare case becomes the common one. Jeff Dean and Luiz Barroso of Google called this the tail at scale.')}
{viz('sdtail')}
{run('fanout')}
{fx('Fan out tail', '<p>P(user request slow) = 1 − (1 − q)<sup>n</sup>. With q = 0.01 and n = 100: 1 − 0.99<sup>100</sup> ≈ 0.63.</p>', key=True)}
{story('The Tail at Scale', 'Communications of the ACM, February 2013', '<p>Dean and Barroso showed that if a server answers 1 request in 100 in more than a second, and a user request must wait for 100 such servers, then 63 percent of user requests take more than a second. In a real Google service, the 99th percentile for one random leaf to answer was 10 ms, while the 99th percentile for all leaves to answer was 140 ms. They described tail tolerant techniques. One is the hedged request: send the same request to a second replica if the first has not answered within the 95th percentile time. In a Bigtable benchmark this cut the 99.9th percentile for fetching 1,000 values from 1,800 ms to 74 ms.</p>', 'https://research.google/pubs/pub40801/')}
{table(['Technique', 'How it fights the tail', 'Cost'], [
    ['Hedged requests', 'Ask a second replica after a short delay, use whichever answers first', 'A few percent more requests'],
    ['Tied requests', 'Send to two replicas, the first to start tells the other to cancel', 'More complex servers'],
    ['Timeouts with partial answers', 'Return what arrived in time, for example search results without one shard', 'Answers may be slightly incomplete'],
    ['Fewer fan out hops', 'Ask fewer servers, or merge in a tree', 'Bigger servers or more work per server'],
    ['Find the slow causes', 'Garbage collection pauses, noisy neighbours, background jobs', 'Engineering time, but it fixes the root']])}
{note('Hedging only helps when slowness is random. If a request is slow because it is heavy, a second copy is just as slow and doubles the load. Hedge after a percentile delay, not at once, and cap how many hedges are in flight.', 'warn')}
''', kw=['tail at scale', 'fan out', 'hedged requests', 'Dean and Barroso', '63 percent', 'tied requests', 'partial results'])

K.lesson('estimate', 'Back of the envelope estimation', f'''
{talk('Before a party you do not count grains of rice. You say: thirty guests, a plate each, a little extra, so three big pots. That rough sum takes a minute and stops you cooking for five or for five hundred. Engineers do the same before designing. Start from people: how many use the service a day, what they do, how big each thing is, and how busy the busiest hour is. Round hard, write each input down, and the numbers tell you whether one database is enough or you need a cache, replicas, sharding or a CDN.')}
{viz('sdestimate')}
{run('estimate')}
{table(['Power of ten', 'Number', 'Bytes', 'Feels like'], POWERS)}
{fx('Seconds in a day', '<p>86,400 seconds. Round it to 10<sup>5</sup>, so <b>per second ≈ per day ÷ 100,000</b>. One million a day is about 12 per second, one billion a day is about 12,000 per second.</p>', key=True)}
{fx('Peak load', '<p>peak = average × peak factor. A factor of 2 to 3 is common for consumer apps with a daily rhythm. Size servers for the peak, and storage for the total.</p>')}
{steps('The order that works', [
    '<b>Users</b>: daily active users, and how many are active at the same time.',
    '<b>Actions</b>: writes and reads per user per day, which gives the read to write ratio.',
    '<b>Rates</b>: per day ÷ 100,000 = per second, then × the peak factor.',
    '<b>Storage</b>: writes per day × size × days kept × copies.',
    '<b>Bandwidth</b>: reads per second × size.',
    '<b>Decide</b>: compare each number with what one machine can take, and say what the design needs.'])}
{tmpl('estimation sheet', SHEET)}
''', kw=['estimation', 'back of the envelope', 'QPS', 'DAU', 'peak factor', 'storage', 'bandwidth', 'powers of ten', '86,400'])

K.lesson('capacity', 'How much one machine can take', f'''
{talk('A cash desk can serve a customer a minute. If customers arrive every two minutes, the line is short. If they arrive every minute and ten seconds, the cashier is busy almost all the time and the line grows long whenever two people arrive close together. Servers behave the same way. A server that is half busy answers quickly. A server that is ninety percent busy makes requests wait in line much longer than the work itself takes, even though it is not full. That is why teams plan to run machines well below one hundred percent, and why estimation must compare the load with what one machine can really take.')}
{run('queueing')}
{fx('Waiting grows near full load', '<p>For a simple queue, time inside W = S ÷ (1 − ρ), with S the service time and ρ the utilisation. At ρ = 0.5 a request takes 2 × S, at 0.9 it takes 10 × S, at 0.99 it takes 100 × S.</p>', key=True)}
{fx('Little\u2019s law', '<p>L = λ × W: requests in flight = arrival rate × time inside. It holds for any stable system and sizes thread pools, connection pools and queues.</p>')}
{table(['Box', 'Rough capacity of one node (orders of magnitude, measure your own)', 'What usually limits it'], [
    ['Stateless app server', 'Thousands of simple requests per second', 'CPU per request, and waiting on slower boxes'],
    ['In memory cache (Redis, Memcached)', 'Tens of thousands to over a hundred thousand simple operations per second', 'Network, one hot key, big values'],
    ['Relational database', 'Thousands to tens of thousands of indexed queries per second', 'Disk, locks, connections, write volume'],
    ['Queue or log broker', 'Tens of thousands to millions of small messages per second across partitions', 'Disk throughput and partitions'],
    ['One network interface', '10 to 100 Gbit/s on servers today', 'Bandwidth for big responses']])}
{note('Treat any capacity number you did not measure as a guess. Load test your own service with your own data, then plan to run it at a utilisation where latency is still flat, often well under 70 percent at the peak.', 'warn')}
{see('fde', 'fd-sysdesign', 'System design for FDEs', 'Little\u2019s law with a waiting line simulation, and the 429 and backoff rules when a dependency is full.')}
{see('k6', 'k6-model', 'Workload models in k6', 'Little\u2019s law derived properly, and open against closed load models for a real load test.')}
''', kw=['capacity', 'utilisation', 'queueing', 'M/M/1', 'Little\u2019s law', 'headroom', 'load test'])

K.lesson('practice', 'A full estimate, checked out loud', f'''
{talk('Estimation is a skill you get better at by doing it out loud, the way a good cook tastes as they go. Take one design, a chat app with two hundred million daily users. Say each input, say each sum, round it, and after every number ask what it changes in the design. The goal is not a precise answer. It is to find the one or two numbers that force a decision, such as a write rate too high for one database or a storage size that only an object store can hold.')}
{steps('Chat app: 200 million daily users, 40 messages each a day, 200 bytes a message', [
    '<b>Messages a day</b>: 200 million × 40 = 8 billion.',
    '<b>Writes per second</b>: 8 × 10<sup>9</sup> ÷ 10<sup>5</sup> ≈ 80,000 per second on average, about 240,000 at a peak factor of 3.',
    '<b>Storage a day</b>: 8 × 10<sup>9</sup> × 200 bytes = 1.6 TB a day, about 584 TB a year before copies.',
    '<b>Reads</b>: each message is read about once by each person in the chat, so reads are close to writes for one to one chats.',
    '<b>What it changes</b>: 240,000 writes per second is far beyond one relational database, so messages must be sharded, for example by conversation id, onto a store built for heavy writes.'])}
{versus('Two numbers, two different designs', ['', 'Photo app', 'Chat app'], [
    ['Hard number', 'Storage: about 110 PB a year with 3 copies', 'Writes: about 240,000 per second at the peak'],
    ['Easy number', 'Writes: about 3,500 per second at the peak', 'Storage per message: 200 bytes'],
    ['Design answer', 'Object storage for photos, a CDN for reads, a small database for metadata', 'A sharded write heavy store, per conversation ordering'],
    ['Taught in', 'Object storage, CDNs and the edge', 'Sharding, and the chat case study']],
    'Estimation finds the number that hurts. That number chooses the architecture.')}
{field('estimates at work', [
    ['A product manager says lots of users', 'Ask for daily actives, a growth target for a year, and the busiest hour from any similar product'],
    ['Your estimate and the real traffic disagree', 'Keep the sheet, put real numbers in it, and see which input was wrong'],
    ['Storage looks huge', 'Check copies, compression, retention and which data can move to cheaper cold storage'],
    ['A number is close to one machine\u2019s limit', 'Plan for two years of growth and headroom, so design for the next step now']])}
{ladder(
    '<p>Computers are very fast at some things and slow at others. Memory is quick, disks and faraway servers are slow.</p>',
    '<p>Learn the latency ladder, use percentiles not averages, and turn daily users into requests per second, storage and bandwidth by rounding.</p>',
    '<p>Fan out turns a rare slow server into common slow requests, utilisation near 100 percent makes queues explode, and the hard number in an estimate picks the architecture.</p>',
    '<p>At scale, tail tolerance (hedging, tied requests, partial results), histogram based SLOs, headroom planning from queueing theory and measured capacity per node drive both design and cost.</p>')}
{grow('Estimate requests per second for an app you use every day.', 'Write a one page estimate with inputs, results and what each result changes.', 'Defend an estimate in a design review and update it with production numbers.')}
{lab('Measure a tail', 'Download percentiles.py and run it. Then change 15 slow paths to 50 and to 1, and the slow sleep from 0.05 to 0.2. Before each run, predict the p50, p99 and mean. Finally, put the numbers of your favourite app into the estimation sheet and write one sentence on what the design needs.')}
''', kw=['worked estimate', 'chat app', 'photo app', 'storage', 'write rate', 'sharding', 'estimation practice'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The latency ladder</b>: cache about 1 ns, memory 100 ns, a data centre round trip well under a millisecond, a disk seek milliseconds, an ocean round trip about 150 ms.',
    '<b>Percentiles</b>: the mean hides the slow requests. Use p50 for the typical case and p99 for the tail, and never average percentiles.',
    '<b>The tail at scale</b>: with fan out to n servers, 1 − (1 − q)<sup>n</sup> of requests are slow. Hedge, time out with partial results and cut fan out.',
    '<b>Estimation</b>: per second ≈ per day ÷ 100,000, then × the peak factor. Storage = writes × size × days × copies.',
    '<b>Capacity</b>: waiting grows as S ÷ (1 − ρ). Run below full, measure one node, and let the hardest number choose the design.'],
    'Next: Requirements, availability and scalability, turning a vague ask into nines, SLOs and a plan to scale.')}
{files('Two tasks: compute a nearest rank percentile, and turn daily users into peak requests per second.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which is fastest?', ['A disk seek', 'A main memory read', 'A round trip from the US to Europe', 'Reading 1 MB from disk'], 1, 'Climb down the ladder.', 'Main memory is about 100 ns, the others are milliseconds.')
K.quiz('e', 'What does p99 latency mean?', ['The average time', '99 percent of requests are at or below this time', 'The slowest request', '99 ms'], 1, 'One in a hundred is slower.', 'It is the time that 99 requests in 100 beat.')
K.quiz('e', 'About how many seconds are in a day, rounded for estimation?', ['1,000', '100,000', '1,000,000', '10,000'], 1, '86,400.', 'Round to 10<sup>5</sup>, so per second ≈ per day ÷ 100,000.')
K.quiz('m', 'Why is the mean response time a poor measure of user experience?', ['It is hard to compute', 'A few very slow requests pull it up while it hides how slow they are', 'It is always smaller than the median', 'It ignores fast requests'], 1, 'The bus that is late once a day.', 'Use percentiles: the mean describes no real request.')
K.quiz('m', '10 million writes a day with a peak factor of 3. Roughly how many writes per second at the peak?', ['30', '300', '3,000', '30,000'], 1, 'Divide by 100,000, then multiply.', '10<sup>7</sup> ÷ 10<sup>5</sup> = 100 per second, × 3 = 300.')
K.quiz('m', 'A server is 90 percent busy and the work takes 10 ms. Using W = S ÷ (1 − ρ), how long does a request spend inside?', ['11 ms', '19 ms', '100 ms', '900 ms'], 2, '1 − 0.9 = 0.1.', '10 ÷ 0.1 = 100 ms: most of it is waiting in line.')
K.quiz('m', 'Can you average the p99 of each server to get the p99 of the fleet?', ['Yes', 'No, percentiles must be computed from all the values or a merged histogram', 'Only for 2 servers', 'Only at night'], 1, 'Percentiles do not add up.', 'Merge histograms or raw values first, then take the percentile.')
K.quiz('h', 'Each server is slow on 1 percent of requests. A request fans out to 100 servers. About what share of user requests are slow?', ['1 percent', '10 percent', '63 percent', '100 percent'], 2, '1 − 0.99<sup>100</sup>.', 'About 0.63, the Dean and Barroso example.')
K.quiz('h', 'When does a hedged request help?', ['When a request is slow because it is heavy', 'When slowness is random, for example a pause on one replica', 'Always', 'Never'], 1, 'A second copy must have a chance to be faster.', 'Heavy requests are slow everywhere, so hedging them only doubles load.')
K.quiz('h', 'A photo app stores 100 million photos a day of 200 KB with 3 copies. About how much storage a day?', ['6 TB', '20 TB', '60 TB', '600 TB'], 2, 'Count, size, copies.', '10<sup>8</sup> × 200 KB = 20 TB, × 3 copies = 60 TB a day.')
K.quiz('h', 'Your estimate says 240,000 writes per second at the peak. What does it change?', ['Nothing, buy a bigger server', 'One relational database cannot take it, so writes must be sharded onto a store built for heavy writes', 'Add a CDN', 'Lower the DNS TTL'], 1, 'Compare with one node.', 'The hardest number picks the architecture.')
K.quiz('x', 'A service has p50 of 20 ms and p99 of 900 ms. Users complain. What do you look for first?', ['A faster CPU for every request', 'What the slow 1 percent have in common: a cache miss path, garbage collection pauses, a noisy neighbour or one slow dependency', 'A shorter DNS TTL', 'A bigger disk'], 1, 'The tail has a cause.', 'Find the cause of the tail before adding hardware or hedging.')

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
    title='Latency numbers, percentiles and estimation', short='Numbers and estimation', badge='1.3', minutes=55,
    lead='The numbers every design starts from: the latency ladder from cache to ocean, why averages lie and percentiles do not, the tail at scale with fan out, back of the envelope estimation of requests, storage and bandwidth, and how utilisation makes queues explode near full load.',
    desc='latency numbers, Norvig, percentiles, p50, p99, tail latency, tail at scale, fan out, hedged requests, estimation, back of the envelope, QPS, storage, bandwidth, peak factor, utilisation, queueing, Little\u2019s law',
    summary='The latency ladder, percentiles, the tail at scale, back of the envelope estimation and utilisation, with real measured percentiles from a local server.',
    keywords=['latency numbers', 'percentiles', 'p99', 'tail at scale', 'estimation', 'QPS', 'capacity'],
    recap='<p>Feel the latency ladder, judge by percentiles, fear the fan out tail, round your estimates and keep headroom.</p>',
    added='2026-12-25')
