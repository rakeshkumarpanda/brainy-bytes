# Building blocks 2.2: caching. Checked against "Scaling Memcache at Facebook" (Nishtala et al., NSDI 2013: look aside
# cache, delete on write because deletes are idempotent, leases against stale sets and thundering herds, one token per key
# every 10 seconds, peak database rate 17K/s without and 1.3K/s with leases, gutter machines), the Redis documentation on
# key eviction (policies, sampling with maxmemory-samples 5, LFU counter 0 to 255 with lfu-log-factor 10 and
# lfu-decay-time 1, allkeys-lru as a good default, LRM from Redis 8.6), "More Details on Today's Outage" (Facebook, 23
# September 2010: about 2.5 hours, invalid configuration value, feedback loop, traffic stopped), "Optimal Probabilistic
# Cache Stampede Prevention" (Vattani, Chierichetti, Lowenstein, VLDB 2015: XFetch, exponential gap, beta 1) and "Caching
# challenges and strategies" from the Amazon Builders' Library (soft and hard TTL, cold start, coalescing, negative
# caching). The programs ran on redis-server 7.0.15 and Postgres 16. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-caching')
K = Kit()

K.code('hitrate', r'''
# What a hit rate means for the user and for the database.
requests = 10_000            # reads per second
cache_ms, db_ms = 1, 20      # one look in the cache, one query

print("hit rate   average time   queries per second at the database")
for hit in (0, 50, 80, 90, 95, 99):
    miss = 100 - hit
    average = cache_ms + db_ms * miss / 100          # everybody pays the look, only misses pay the query
    queries = requests * miss // 100
    print(f"{hit:4d}%      {average:5.1f} ms       {queries:6,d}")
''')

ASIDE = r'''
# Cache-aside on a real Redis in front of a real Postgres. We count every query that reaches the database.
import json
import os

import psycopg
import redis

cache = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE product (id int PRIMARY KEY, name text, price int)")
db.execute("INSERT INTO product VALUES (1, 'teapot', 450), (2, 'cup', 120)")
queries = 0


def get_product(pid):
    global queries
    key = f"product:{pid}"
    text = cache.get(key)                                  # 1. look in the cache
    if text is not None:
        return json.loads(text), "hit"
    queries += 1                                           # 2. on a miss, ask the database
    row = db.execute("SELECT name, price FROM product WHERE id = %s", (pid,)).fetchone()
    value = {"name": row[0], "price": row[1]} if row else None
    cache.set(key, json.dumps(value), ex=60 if row else 5)  # 3. leave a copy, with an expiry time
    return value, "miss"


def set_price(pid, price):
    db.execute("UPDATE product SET price = %s WHERE id = %s", (price, pid))   # first the truth
    cache.delete(f"product:{pid}")                                           # then remove the copy


for pid in (1, 1, 2, 1):
    print("read", pid, *get_product(pid))
print("seconds the copy may still live:", cache.ttl("product:1"))
set_price(1, 500)
print("price changed in the database, copy deleted")
for pid in (1, 1):
    print("read", pid, *get_product(pid))
for pid in (99, 99):
    print("read", pid, *get_product(pid))
print("reads: 8, queries at the database:", queries)
'''

RACE = r'''
# The stale set. A slow reader puts an old price into the cache after the writer has deleted it.
# We play the unlucky order step by step on a real Redis, first without and then with a lease.
import os
import uuid

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
database = {"price": 450}

# Store the value only if the token from our own miss is still there. Redis runs a script without interruption.
SET_WITH_LEASE = r.register_script("""
if redis.call('GET', KEYS[2]) == ARGV[1] then
  redis.call('SET', KEYS[1], ARGV[2], 'EX', 60)
  redis.call('DEL', KEYS[2])
  return 1
end
return 0
""")


def play(with_lease):
    r.delete("price", "price:lease")
    database["price"] = 450
    token = uuid.uuid4().hex
    print("reader: looks in the cache and finds", r.get("price"))
    if with_lease:
        r.set("price:lease", token, nx=True, ex=10)       # the miss gives the reader a token
    seen = database["price"]
    print("reader: reads", seen, "from the database and is then held up")
    database["price"] = 500
    r.delete("price", "price:lease")                      # a write deletes the copy and the token
    print("writer: sets the price to 500 and deletes the copy")
    if with_lease:
        stored = SET_WITH_LEASE(keys=["price", "price:lease"], args=[token, seen])
        print("reader: wants to store", seen, "->", "stored" if stored else "refused, the token is gone")
    else:
        r.set("price", seen, ex=60)
        print("reader: stores", seen)
    print("result: cache", r.get("price"), "database", database["price"])


print("without a lease")
play(False)
print("with a lease")
play(True)
'''

K.code('lru', r'''
# An LRU cache in a few lines. A dictionary keeps the order, the oldest entry is at the front.
from collections import OrderedDict

class LRU:
    def __init__(self, size):
        self.size = size
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return None
        self.data.move_to_end(key)              # used just now, so it goes to the back
        return self.data[key]

    def put(self, key, value):
        self.data[key] = value
        self.data.move_to_end(key)
        if len(self.data) > self.size:
            old, _ = self.data.popitem(last=False)      # the front was not used for the longest time
            return old

cache = LRU(3)
for key in "A B C A D E A".split():
    if cache.get(key) is None:
        thrown = cache.put(key, "page " + key)
        print(key, "miss", "  throws out", thrown or "nothing", "  now", " ".join(cache.data))
    else:
        print(key, "hit ", "                    now", " ".join(cache.data))
''')

POLICIES = r'''
# The same day of traffic against a real Redis with a memory limit, once for each eviction policy.
# 300 popular products are read all day. In between, a robot reads 6,000 other products once each.
import os
import random

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"))
VALUE = b"x" * 1000                                        # each product page is 1,000 bytes


def read(key):
    if r.get(key) is not None:
        return True
    r.set(key, VALUE, ex=3600)                             # a miss: load it and keep a copy
    return False


def one_day(policy):
    random.seed(1)
    r.flushall()
    r.config_set("maxmemory", 0)
    r.config_set("maxmemory-policy", policy)
    r.config_set("maxmemory", r.info("memory")["used_memory"] + 700_000)      # room for a few hundred pages
    for _ in range(6000):                                  # the morning: only people
        read(f"popular:{random.randrange(300)}")
    before = r.info("stats")["evicted_keys"]
    hits = 0
    for i in range(6000):                                  # the robot arrives, people go on
        read(f"robot:{i}")
        hits += read(f"popular:{random.randrange(300)}")
    evicted = r.info("stats")["evicted_keys"] - before
    return hits / 6000, r.dbsize(), evicted


for policy in ("allkeys-lru", "allkeys-lfu", "allkeys-random"):
    rate, keys, evicted = one_day(policy)
    print(f"{policy:15s} hit rate of people {rate:4.0%}   keys in memory about {round(keys, -2)}, evicted about {round(evicted, -3)}")

r.config_set("maxmemory-policy", "allkeys-lfu")
r.config_set("maxmemory", 0)
r.flushall()
r.set("quiet", "some text")
r.set("busy", "some text")
for _ in range(1000):
    r.get("busy")
print("LFU counter after 0 reads:", r.object("freq", "quiet"), "and after 1,000 reads: about", round(r.object("freq", "busy"), -1))

r.config_set("maxmemory-policy", "noeviction")
r.config_set("maxmemory", r.info("memory")["used_memory"] + 50_000)
try:
    for i in range(1000):
        r.set(f"fill:{i}", VALUE)
except redis.exceptions.OutOfMemoryError as e:
    print("noeviction:", e)
r.config_set("maxmemory", 0)                               # leave the server as we found it
r.flushall()
'''

STAMPEDE = r'''
# One popular page expires, and 50 readers want it in the same moment. Building the page takes 0.2 s.
import os
import threading
import time
import uuid

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
built = 0
counter = threading.Lock()
UNLOCK = r.register_script("if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end return 0")


def build_page():
    global built
    with counter:
        built += 1
    time.sleep(0.2)                                        # an expensive query
    return "front page"


def naive():
    page = r.get("page")
    if page is None:
        page = build_page()
        r.set("page", page, ex=60)
    return page


def one_builder():
    for _ in range(100):
        page = r.get("page")
        if page is not None:
            return page
        token = uuid.uuid4().hex
        if r.set("page:lock", token, nx=True, ex=5):       # only one reader can create the key
            page = build_page()
            r.set("page", page, ex=60)
            UNLOCK(keys=["page:lock"], args=[token])       # give back only our own lock
            return page
        time.sleep(0.02)                                   # the others wait a little and look again


def stale_is_fine():
    page = r.hgetall("page2")
    if float(page["fresh_until"]) > time.time():
        return page["text"]
    if r.set("page2:lock", 1, nx=True, ex=5):              # one reader renews it
        r.hset("page2", mapping={"text": build_page(), "fresh_until": time.time() + 60})
    return page["text"]                                    # all others get the old page at once


def crowd(reader):
    global built
    built = 0
    times = []
    def visit():
        start = time.perf_counter()
        assert reader() == "front page"
        times.append(time.perf_counter() - start)
    people = [threading.Thread(target=visit) for _ in range(50)]
    for p in people:
        p.start()
    for p in people:
        p.join()
    quick = sum(t < 0.15 for t in times)
    print(f"{reader.__name__:14s} page built {built:2d} times, readers served at once: {quick}")


r.ping()
crowd(naive)
r.delete("page")
crowd(one_builder)
r.hset("page2", mapping={"text": "front page", "fresh_until": time.time() - 1})      # it has just expired
crowd(stale_is_fine)
'''

XFETCH = r'''
# Renewing early by chance. Each reader throws a die, and the closer the end, the more likely it renews.
import math
import random

random.seed(4)
delta = 0.5                      # seconds it takes to build the page
per_second = 100                 # readers per second

def first_renewal(beta):
    t = -10.0                    # seconds before the expiry at 0
    while t < 0:
        if t - delta * beta * math.log(random.random()) >= 0:      # the rule of XFetch
            return -t
        t += 1 / per_second
    return 0.0

for beta in (0.5, 1, 2):
    early = [first_renewal(beta) for _ in range(500)]
    late = sum(e < delta for e in early) / len(early)
    print(f"beta {beta}: first renewal {sum(early) / len(early):.1f} s before the end on average, too late in {late:.0%} of the cases")
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why a small memory can carry a large site', f'''
<h3>The desk and the archive</h3>
<p>A doctor works in a clinic with an archive in the cellar. It holds the files of 40,000 patients. Fetching one takes four minutes. On her desk there is room for twenty files. After some weeks she notices that nearly every file she needs is already on the desk, because the people who came this week are mostly the people who came last week. The archive did not become faster. She only walks down seldom.</p>
<p>The desk is a cache. A cache is a small and fast store that keeps copies of things which are slow to fetch or slow to compute. The archive is the database, the place where the true version lives. Walking down for nothing is saved each time the file is on the desk, and we call that a cache hit. When it is not there, we call it a cache miss.</p>
<p>In one point the desk is kinder than a computer. When a colleague writes something new into a file in the cellar, the doctor would hear about it at lunch. A cache hears nothing. It keeps showing the old page until somebody removes it. Half of this chapter is about that one difference.</p>
<h3>Why it works at all</h3>
<p>A shop has 100,000 products. If visitors chose among them like a machine that draws lots, a cache with room for 1,000 would answer one question in a hundred, and nobody would build it. But people do not behave like that. A few products are in the news, and everyone looks at the front page. What was read just now will probably be read again soon. This habit of data is called locality, and caches live from it.</p>
<p>So before you add a cache, look at how the reads are spread. If the top one percent of your keys gets 80 percent of the reads, a tiny cache takes 80 percent of the work off the database. If all keys are read equally often, only a cache with room for everything helps, and that is no longer a cache.</p>
<h3>The hit rate, and the number that really matters</h3>
<p>The hit rate is the share of reads that are answered from the cache. Say that a look into the cache takes 1 ms and a query 20 ms. With a hit rate of 90 percent, ninety readers of a hundred wait 1 ms. The other ten look first, find nothing, and then ask the database, so they wait 21 ms. The average is 0.9 × 1 + 0.1 × 21 = 3 ms.</p>
{fx('Average time with a cache', '<p>average = time of the cache + miss rate × time of the database</p>', 'Everybody pays for the look. Only the misses pay for the query.', key=True)}
<p>That is nice for the user. For the database something else counts: the misses. With 10,000 reads per second and 90 percent hits, 1,000 queries arrive per second. Improve the hit rate to 95 percent. It sounds like a small step, 5 points. But the misses fall from 10 to 5 percent, and the load of the database is cut in half. The program prints the row for several hit rates.</p>
{run('hitrate')}
<p>Compare the last two columns. From 90 to 99 percent the average time falls from 3.0 to 1.2 ms, which no human can feel. In the same step the database goes from 1,000 to 100 queries per second. So always think in misses. A dashboard that shows 99 percent hides a lot, because a fall to 98 looks like nothing and doubles the work of the database. If you change <code>db_ms</code> to 200, the averages grow, and the column of queries stays the same.</p>
<h3>Where a cache can live</h3>
<p>There is a cache at almost every stop of a request. The browser keeps pictures. A CDN keeps pages in many cities, which is the topic of the next chapter. The app server can keep things in its own memory. A separate server such as Redis or Memcached keeps things for all app servers. The database itself keeps recently used parts of its tables in memory. Each one takes a part of the work away from the next.</p>
<p>The important choice in your own code is between the second and the third of these. A local cache sits inside the program. It is the fastest of all, since there is no network, a fraction of a microsecond. But twenty app servers have twenty separate copies. Each one must be filled, and after a change they disagree with each other. A shared cache costs a trip through the network, often about half a millisecond. It is filled once for everybody, and it can be corrected in one place.</p>
{versus('Two places for a copy', ['', 'Inside the app', 'A shared cache server'], [
    ['Speed', 'Nanoseconds to microseconds', 'Around a millisecond or less'],
    ['After a restart of the app', 'Empty', 'Still full'],
    ['After a change of the data', 'Every server has its own old copy', 'One copy to correct'],
    ['Limit', 'The memory of one app server', 'Many servers together'],
    ['Good for', 'Settings, a few very hot keys, for seconds', 'Sessions, products, results of queries']],
    'Begin with a shared cache. Add a very short local cache only for the few keys that are asked for all the time.')}
<p>Said in words: choose the shared one first, since being correct in one place is worth more than the last half millisecond. A local cache is a spice. It is wonderful for a handful of values that everybody reads and that may be some seconds old, and it becomes a mess when it holds everything.</p>
<h3>What is worth keeping</h3>
<p>Three questions decide: whether the value is read much more often than it is changed, whether it is expensive to get, and whether it may be a little old. A product page answers yes three times. The number of free seats in a sale changes all the time and must be right, so it says no twice. The balance of an account may be shown a little late on a start page and never during a payment. The same number can be fit for a cache in one place and unfit in another.</p>
<h3>What a cache costs you</h3>
<p>You now have two versions of the truth, and they will differ sometimes. You have a new server that can fail. And you have a trap that opens slowly. With a hit rate of 95 percent your database sees only a twentieth of the reads, so the company gives it a smaller machine. From that day on the cache is not a luxury. If it falls, twenty times the load hits a database that was made for one. A cache that you cannot live without is a part of your system that must be protected like the database itself. The last lesson works on this.</p>
<h3>A cache is not the cure for a slow query</h3>
<p>When a page is slow, many people reach for a cache at once. If the query is slow because an index is missing, the first visitor still waits, every miss still waits, and the database still suffers. Now the fault is only harder to see. Repair the query first. Then cache it, if it is still worth it. A cache multiplies something good, and it covers something bad until the worst moment.</p>
<p>Remember from here: a cache works because people want the same few things, and its success is measured in the misses that are left.</p>
''', kw=['cache', 'hit rate', 'miss rate', 'locality', 'local cache', 'shared cache', 'Redis', 'Memcached'])

K.lesson('patterns', 'Four ways to read and write through a cache', f'''
<h3>Who walks to the cellar</h3>
<p>Back to the clinic. There are several ways to organise the files. In the first one the doctor does everything herself. She looks on the desk, and if the file is missing, she goes to the cellar and puts it on the desk afterwards. In the second one she has an assistant. She only ever asks him, and he worries about the cellar. When she writes something, there is a choice again. The assistant can walk down and correct the original at once, while she waits. Or he can say yes, put the note in his pocket and go down in the evening with all notes together.</p>
<p>These four habits are the four caching patterns. The doctor is your app, the assistant is a cache that knows the database, and the notes in the pocket are changes that exist only in memory. If the assistant loses his jacket, the notes are gone. The picture is right about that, too.</p>
<h3>Cache-aside, the usual one</h3>
<p>In cache-aside the app does the work. To read, it looks in the cache. On a miss it asks the database, gives the answer to the user and leaves a copy in the cache. To write, it changes the database first and then deletes the copy. The next reader misses and fetches the new value.</p>
<p>It is the most used pattern for good reasons. The cache needs to know nothing about your tables. Only things that somebody asked for are stored. And if the cache is down, the app can still go to the database directly, slower but alive. Its weakness is that the rules live in your code. If one of forty places that change a price forgets to delete the copy, you have a bug that appears only sometimes.</p>
<h3>Why delete, and not correct</h3>
<p>It seems wasteful to delete the copy when we already hold the new value in our hands. Think of two people who change the same price at the same moment, first to 500 and then to 520. The database puts them in order and ends with 520. But the two messages to the cache travel on their own. If the message with 500 arrives last, the cache says 500 for the next hour. If both messages say delete, the order does not matter. Deleting twice gives the same result as deleting once. Such an action is called idempotent, and the engineers at Facebook gave exactly this reason for deleting in their paper on Memcache.</p>
<h3>Read-through and write-through</h3>
<p>In read-through the app asks only the cache, and the cache fetches from the database by itself. The behaviour is the same as before, but the code for it exists once, in the cache or in a library, and not in forty places.</p>
<p>In write-through a write goes into the cache and into the database before the app may go on. After a write the copy is fresh, so the next read is a hit. This helps when people read what they have just written. The price is that every write does two things and is as slow as the slower one, and that you store many values that nobody will ever read.</p>
<h3>Write-behind, the fast and dangerous one</h3>
<p>In write-behind, also called write-back, the app writes only into the cache and is told that all is well. The cache saves its changes later, many at once. Writes become very fast, and a value that is changed a hundred times per second reaches the database once per second. For a counter of views this is ideal. But between the write and the saving, the only true copy is in memory. If the machine stops, those changes never happened.</p>
<h3>Compare them on the same events</h3>
<p>In the animation a price is read and written, and at the end the cache restarts. Start with cache-aside and watch what each write does to the copy. Then play write-behind with the same events, and look very closely at the last read.</p>
{viz('sdcachepat')}
<p>With cache-aside the database was asked three times to read, since each write emptied the cache, and in the end the price was right. Write-through needed one read less, because the first write left a good copy behind. Write-behind wrote nothing at all to the database, and then the crash came. The last reader got 100, although three people had successfully changed the price to 130. Nobody saw an error. In the last example of the player the cache saved its list in time, and three writes had become one.</p>
<h3>Cache-aside on a real Redis and a real Postgres</h3>
<p>The next program is a complete cache-aside, and it counts how often the database is asked. It reads some products, changes a price, reads again, and asks for a product that does not exist. If the pattern works, repeated reads cost nothing and the changed price is seen at once.</p>
{real('aside', ASIDE, {18: 'Step 1: look in the cache. The key names the kind of thing and its number.', 22: 'Step 2: only a miss reaches the database.', 24: 'Step 3: leave a copy with an expiry time. A product that does not exist is remembered too, for 5 seconds.', 29: 'A write changes the database first.', 30: 'Then the copy is deleted, not corrected.'},
       why='It needs a Redis and a Postgres. Install the clients with pip install redis and pip install \"psycopg[binary]\".', needs=('pg', 'redis'))}
<p>The first read of product 1 is a miss and the second a hit. Product 2 is new, so it misses. The copy has a life of 60 seconds. This number is the TTL, the time to live, and Redis removes the key by itself when it is over. After the change of the price the next read is a miss and shows 500, and the one after it is a hit with 500. Product 99 does not exist. The first question goes to the database, and the answer that there is nothing is stored as well. So the second question is a hit that says None.</p>
<p>In total eight reads needed four queries. If we did not store the empty answer, it would be five, and with a program that asks for thousands of wrong numbers every second it would be thousands. This is called negative caching. Give it a short life, because the product may be created a minute later.</p>
<h3>The order inside a write</h3>
<p>Database first, then the cache. The other order is a common mistake. If you delete the copy first, a reader can come in between, miss, read the old price from the database and store it again. Then the database changes, and the old copy stays for its whole life. With the right order the gap is much smaller. It is not quite zero, and the next lesson closes it.</p>
<p>There is one more hole. The database is changed, and then the app crashes before it deletes the copy. Nothing in this code repairs that, except the TTL. That is why every key gets one, even if you delete carefully. The TTL is the longest time that a mistake can live.</p>
{table(['Pattern', 'Who asks the database', 'After a write', 'Lost in a crash of the cache', 'Good for'], [
    ['Cache-aside', 'The app', 'Copy deleted', 'Nothing', 'Almost everything'],
    ['Read-through', 'The cache', 'Copy deleted', 'Nothing', 'Many teams with the same rules'],
    ['Write-through', 'The cache', 'Copy fresh', 'Nothing', 'Values that are read right after a write'],
    ['Write-behind', 'The cache, later', 'Copy fresh, database old', 'The unsaved changes', 'Counters, views, sensor values']])}
<p>To choose, begin with cache-aside and a TTL. Move to write-through if you see many misses right after writes. Allow write-behind only for data whose last few seconds you could lose and still sleep well. Never use it for money.</p>
<h3>The cache is not a second database</h3>
<p>After some months it feels natural to put things into Redis and nowhere else. Remember what the word promises. A cache may throw away anything at any time, when it is full, when it restarts, when a key expires. If a value cannot be made again from somewhere else, it does not belong into a cache. Redis can also be used as a real store with saving to disk, but then you must set it up and guard it like one, and not mix both uses on one server.</p>
<p>The core of the lesson: read the copy, change the truth, delete the copy, and give every copy a date on which it dies.</p>
''', kw=['cache-aside', 'read-through', 'write-through', 'write-behind', 'TTL', 'negative caching', 'idempotent', 'look aside'])

K.lesson('stale', 'Old copies, and the race that leaves them behind', f'''
<h3>The sign in the shop window</h3>
<p>A baker writes the price of bread on a sign in the window. He asks his son to renew it. The son goes into the shop, reads the price in the book, 45, and walks out with chalk in his hand. On the way a neighbour stops him for a chat. Meanwhile the baker changes the price in the book to 50, goes to the window and wipes the sign clean, because the old price is wrong. Then the son arrives and writes 45 on the clean sign. Nobody did anything wrong. And the sign is wrong until somebody looks at it again, perhaps next week.</p>
<p>The book is the database, the sign is the cache, wiping is the deletion, and the son is a reader who had a miss. The chat with the neighbour is any small delay, a slow network, a pause of the program. The comparison is too gentle in one respect. In a shop this happens once a year. At ten thousand requests per second a one in a million accident happens every two minutes.</p>
<h3>Two hard questions</h3>
<p>There is an old joke among programmers that only two things are hard, and one of them is cache invalidation, which means to remove or renew copies when the original changes. It is hard for a simple reason. The database does not know who has a copy, and the copy does not know that it is old.</p>
<p>So we have three tools, and a good design uses all three. The first is time. Each copy dies after its TTL. The second is a message. Whoever changes the original deletes the copy. The third is the name. If the version is a part of the key, such as product:1:v7, a change creates a new name, and nobody ever asks for the old one again. It simply dies of age.</p>
<h3>How long may a copy live</h3>
<p>The TTL is a promise about the worst case. Ask what happens if somebody sees a value that is 60 seconds old. For the text of a product nothing happens. For a price the shop may lose a few rupees. For the right to enter a building after an employee has left, 60 seconds may be too much. So the TTL is decided by the harm and not by the machine.</p>
<p>The other side of the scale is the number of misses. If a key is read 100 times per second and lives 60 seconds, one read of 6,000 is a miss. If it lives 600 seconds, one of 60,000 is. The hit rate goes from 99.98 to 99.998 percent, and no user will notice. For a key that is read once a minute, the picture is different. With 60 seconds nearly every read is a miss, and with 600 seconds nine of ten are hits. So a longer life helps rare keys, and for the hottest ones a few seconds are already enough.</p>
<h3>The race, played slowly</h3>
<p>Even if you delete correctly, the son with the chalk remains. The next program plays the unlucky order on purpose, one line at a time. Then it plays it again with a small protection, a lease.</p>
<p>A lease is a token that the cache gives to a reader who had a miss. It means: you may write this value, once. Whenever the original changes, the deletion also destroys the token. When the reader comes back and wants to store the value, the cache compares. If the token is gone, the value may be old, and the cache refuses it.</p>
{real('race', RACE, {12: 'A small script that runs inside Redis. Nothing else can happen between its lines.', 13: 'Compare my token with the one that is stored.', 28: 'nx means: only if nobody else has a token. ex=10 lets it die after 10 seconds.', 29: 'The reader has the old price in its hand now.', 32: 'The writer deletes the copy and also the token.', 35: 'The reader tries to store what it has seen.'},
       why='It needs a Redis server.', needs=('redis',))}
<p>Read the first block like a film. The reader finds None, so it was a miss. It reads 450. The writer sets 500 and deletes the copy, but there was no copy yet, so the deletion had nothing to delete. Then the reader stores 450. The last line shows the damage: the cache says 450, the database says 500, and this stays so until the TTL ends after 60 seconds.</p>
<p>In the second block the order of events is the same. But the deletion also removed the token. When the reader wants to store 450, it is refused. The cache is empty, which is always safe, and the next reader fetches 500. The protection did not make anybody faster or slower. It only recognised that the world had changed in between.</p>
<h3>Leases at Facebook</h3>
<p>This idea comes from Facebook, which described its use of Memcache in 2013. There a lease had a second use. The server gives a token for the same key only once in 10 seconds. Everybody else who misses in that time is told to wait a moment and ask again, because somebody is already fetching the value. So one tool solves two problems, the old value and the crowd at the database. For a set of keys that were especially prone to such crowds, the highest rate of database queries fell from 17,000 per second to 1,300. We come back to the crowd in a later lesson.</p>
<h3>Who sends the message</h3>
<p>The deletion in the code of the app can be forgotten, and it can be lost when the app crashes. A stronger way listens to the database itself. Every database writes a log of its changes, so that it can recover after a crash. A small program can read that log and delete the copies of everything that changed. Then no developer can forget it, and changes made by hand in the database are seen too. Facebook ran such a program next to each of its databases. The general name is change data capture, and a later chapter builds one.</p>
<h3>Copies of copies</h3>
<p>Now count the places. The product is in Redis, in the local memory of twenty app servers, in a CDN in many cities and in the browser of the visitor. You delete the copy in Redis, and nineteen others still show the old price. Worse, a lower layer may refill an upper one with an old value just after you cleaned the upper one. The lives also add up. With 60 seconds in Redis, 10 in the local memory, 60 in the CDN and 60 in the browser, the worst case is 190 seconds.</p>
<p>So keep the outer lives short, or put a version into the name wherever you can. For pictures and scripts the version in the name is perfect, and the next chapter uses it a lot.</p>
{field('old copies', [
    ['A customer sees an old price for exactly one hour', 'A deletion was missed and the TTL saved you. Find the code path that writes without deleting'],
    ['Only some page views are wrong', 'One of several copies is old, often a local one. Print the source of the value in a header'],
    ['A bug report cannot be repeated', 'By the time you look, the TTL is over. Compare a sample of copies with the database all the time and count the differences'],
    ['After a release the app reads nonsense from the cache', 'The format of the value changed. Put the version of the format into the key']])}
<h3>A shorter TTL does not solve the race</h3>
<p>People who meet this bug often cut the TTL from an hour to a minute and are satisfied. The bug happens as often as before, or more often, because there are more misses. It only lives for a shorter time. That can be good enough, and for many pages it is. But say it honestly: you have limited the damage and not removed the cause.</p>
<p>In short: time limits every mistake, a deletion repairs most of them at once, and a token closes the small gap between a miss and its answer.</p>
''', kw=['cache invalidation', 'stale', 'race condition', 'lease', 'TTL', 'versioned keys', 'change data capture', 'Memcache at Facebook'])

K.lesson('evict', 'When the cache is full: FIFO, LRU and LFU', f'''
<h3>The small fridge</h3>
<p>A student has a fridge with three shelves, and it is full. He comes home with milk. Something must go. He could throw out what he bought first, but that is the butter he uses every morning. He could throw out what he has not touched for the longest time, the jar of olives from the party. Or he could throw out what he uses least in general. And if he knew the future, he would throw out the thing that he will need again last of all.</p>
<p>A cache is this fridge. Its memory is limited, and it should be, because memory is expensive and the whole archive never fits. The act of throwing something out to make room is called eviction, and the rule that picks the victim is the eviction policy. This is a different thing from expiry. Expiry removes a copy because it is too old to be trusted. Eviction removes a copy that is still good, because the place is needed.</p>
<p>The student has one advantage. He can remember why he bought the olives. A cache knows only what was read and when, so every rule is a guess about the future that is made from the past.</p>
<h3>First in, first out</h3>
<p>The simplest rule treats the cache as a queue. The oldest entry leaves first. It needs no work when something is read, and it is easy to build. But it ignores the most useful thing we know, namely whether anybody still wants the entry. The most popular page of the site is thrown out just because it came early, and one moment later it is fetched again.</p>
<h3>LRU, the least recently used</h3>
<p>So let us look at the last use. LRU stands for least recently used. The victim is the entry that nobody has touched for the longest time. It lives from the habit of locality: what was wanted just now will probably be wanted again. In practice LRU is good for so many kinds of traffic that it is the usual first choice.</p>
<p>To build it you need two things to be fast. You must find an entry by its name, and you must know which one was used longest ago. Searching through all time stamps at each eviction would be slow. The classic trick joins two structures. A hash table finds the entry. A list keeps all entries in the order of their last use, the newest at the back. When an entry is read, it is unhooked from its place and put at the back. The victim is always at the front. If each entry knows its neighbour on both sides, which is called a doubly linked list, unhooking takes the same few steps no matter how large the cache is. Python offers both together as an OrderedDict.</p>
{run('lru')}
<p>Follow the seven reads. A, B and C fill the three places. The second A is a hit, and now A moves to the back, so the order is B, C, A. D needs a place, and B stands at the front, so B leaves, although A is older. That is the whole difference to first in, first out. Then E pushes out C, and the last A is a hit again. If you remove the line <code>self.data.move_to_end(key)</code> from <code>get</code>, you have the FIFO rule, D throws out A, and the last read becomes a miss.</p>
<h3>The night when the robot came</h3>
<p>LRU has a famous weakness. At night a robot walks through the shop and reads every product once, or a colleague exports the whole table. Each of these pages is the newest one for a moment, so LRU keeps it. One after another they push out everything that people really want. After the robot has left, the cache is full of pages that nobody will ever read again. This is called cache pollution, or a scan.</p>
<h3>LFU, the least frequently used</h3>
<p>LFU stands for least frequently used. It counts how often each entry was read, and the victim is the one with the lowest count. A page that was read once by a robot has a count of 1 and goes at once. The stars of the shop with counts of thousands stay.</p>
<p>But now we have the opposite trouble. A product was in the news in spring and collected a million reads. In summer nobody wants it, and its million still protects it. A new star arrives with a count of 1 and is thrown out before it can collect a second read. A pure LFU gets stuck in the past. So real caches let the counts decay. From time to time every count is made smaller, and old fame fades. An LFU with decay is a mixture. It asks how often something was used lately.</p>
<h3>Let the rules play against each other</h3>
<p>In the animation thirteen pages are read, and there are three places. A and B are the favourites, and C, D, E and F are read only once. Play LRU and count. Then play LFU on the same list. After that choose the third example, in which the taste changes.</p>
{viz('sdevict')}
<p>On the first list LRU got 3 hits and LFU got 7. The four strangers were poison for LRU and harmless for LFU. In the example with the changed taste the result turned around, 5 for LFU and 9 for LRU. LFU held on to A and B, which nobody wanted any more, and X and Y pushed each other out of the last free place. There is no best rule, only a rule that fits your traffic.</p>
<h3>The rule that knows the future</h3>
<p>The player also has a perfect rule. It throws out the page that will be needed again last. Nobody can build it for a live system, because it needs to know the future. But you can calculate it afterwards from a recorded list of reads, and so it is an excellent ruler. If LRU gets 82 percent on your recorded day and the perfect rule 84, stop searching for a better policy and buy memory instead. If the perfect rule gets 97, it is worth thinking about the policy.</p>
{versus('Four ways to choose a victim', ['Rule', 'It looks at', 'Strong when', 'Weak when'], [
    ['FIFO', 'When it came in', 'You need the cheapest rule', 'Old entries are popular'],
    ['LRU', 'When it was last read', 'What is new is wanted again', 'A scan reads many things once'],
    ['LFU with decay', 'How often it was read lately', 'A stable group of favourites, robots', 'Tastes change quickly'],
    ['Perfect', 'The next read', 'As a ruler for recorded traffic', 'Never available live']])}
<p>In words: start with LRU. If your hit rate falls every night when a job runs, or if robots visit you, try LFU. And before you change anything, record an hour of keys and let the rules play against each other on it, as in the player. That takes an afternoon and saves many opinions.</p>
{deep('What modern caches do', '<p>Several designs try to have both strengths. One idea divides the cache into a small entrance and a large main room. A new entry must first prove itself in the entrance with a second read before it may move into the main room. A robot only ever touches the entrance. Another idea keeps a tiny, approximate count for keys that are not even in the cache, and lets a new key in only if it was wanted more often than the victim. Such counts can be kept in very little memory with the count-min sketch, which has its own chapter in this course.</p>')}
<h3>What a cache pays for thinking</h3>
<p>Every rule costs memory and time. The list of LRU needs two pointers for each entry, about 16 bytes. For an entry of 1,000 bytes this is nothing, for one of 20 bytes it is a lot. Moving an entry on each read also means that reading changes the structure, so many threads that read at the same time must wait for each other. That is why real caches often approximate, and the next lesson looks at how Redis does it.</p>
<h3>A bigger cache is not always the answer</h3>
<p>If misses hurt, the first idea is more memory. Sometimes it helps a lot, and sometimes not at all. Once all popular keys fit, more room only holds more strangers. Draw the hit rate for different sizes from your recorded list. The curve climbs steeply at first and then becomes flat. Buy memory up to the bend and not beyond it.</p>
<p>What stays: expiry removes what is too old, eviction removes what is wanted least, and LRU and LFU are two honest guesses about what that is.</p>
''', kw=['eviction', 'LRU', 'LFU', 'FIFO', 'cache pollution', 'scan', 'doubly linked list', 'OrderedDict', 'decay', 'hit rate curve'])

K.lesson('redis', 'How Redis really evicts', f'''
<h3>The shopkeeper who asks five customers</h3>
<p>A small library must give away one book each day to make room. The strict librarian keeps a list of all 50,000 books in the order of the last reading, and rewrites it whenever somebody opens a book. He has no time left for anything else. His colleague does it differently. Every evening she walks along the shelves, pulls out five books at random, looks at the date of the last reading in each, and gives away the one with the oldest date. She never finds the very best victim. She nearly always finds a good one, and it takes her a minute.</p>
<p>Redis is the second librarian. Redis is a server that keeps keys and values in memory and answers over the network. It does not keep the exact list from the last lesson. The five books are its sample, and the date is a small clock value that it writes into each key when somebody uses it. The picture is honest except for one thing. Redis remembers good victims from earlier samples, so its choice becomes a little better than five blind picks.</p>
<h3>The limit and the policy</h3>
<p>Two settings matter. <code>maxmemory</code> says how much memory Redis may use for data. <code>maxmemory-policy</code> says what happens when it is reached. On a 64 bit machine there is no limit unless you set one. Then Redis grows until the operating system kills it, or until the machine begins to use its disk as memory and everything becomes slow. So the first rule for a cache is to set the limit.</p>
<p>The names of the policies have two parts. The first part says which keys may be thrown out: <code>allkeys</code> means any key, <code>volatile</code> means only keys that have a TTL. The second part says how: <code>lru</code>, <code>lfu</code>, <code>random</code>, and for volatile also <code>ttl</code>, which takes the key that would die soonest anyway. And there is <code>noeviction</code>. With it nothing is thrown out, and writes that need more memory get an error. Since version 8.6 there is also <code>lrm</code>, least recently modified, which looks only at writes.</p>
<p>The Redis documentation calls <code>allkeys-lru</code> a good choice when you have no reason for another one. One trap waits in the volatile policies. If no key has a TTL, there is nothing that may go, and they behave like noeviction.</p>
<h3>LRU by sampling</h3>
<p>When a command needs memory and the limit is reached, Redis picks a few keys at random, 5 by default, and evicts the one that was not used for the longest time. It repeats this until there is enough room. You can change the number with <code>maxmemory-samples</code>. With 10 it comes very close to the true LRU and uses a little more processor time.</p>
<p>Let us see why five are enough. Call the older half of all keys good victims. One random key is a good victim with a chance of one half. That all five picks are bad happens in (1 ÷ 2)<sup>5</sup> = 1 ÷ 32, about 3 percent. So in 97 of 100 cases the victim comes from the older half. Now take the oldest tenth. All five miss it with a chance of 0.9<sup>5</sup> = 0.59, so in 41 percent of the cases the victim comes from the oldest tenth, against 10 percent for a blind pick. For so little work this is a very good trade.</p>
<h3>LFU in one byte</h3>
<p>For LFU each key needs a counter. A key with a million reads would need a large one, and memory is what we want to save. Redis gives it only 8 bits, which can hold the numbers from 0 to 255. The trick is to count with dice. The larger the counter already is, the less likely it is that a read raises it. So the counter does not hold the number of reads, but something like its order of magnitude. This is named a Morris counter after its inventor.</p>
<p>With the default setting <code>lfu-log-factor 10</code>, the documentation gives a counter of about 10 after 100 reads, 18 after 1,000, 142 after 100,000, and 255, the end, after about a million. And there is decay. The setting <code>lfu-decay-time 1</code> lowers the counter with each minute in which nobody asks for the key. A new key does not begin at 0. It gets a small gift, so that it is not thrown out before it can prove itself.</p>
<h3>One day of traffic, three policies</h3>
<p>The next program plays the night with the robot against a real Redis with a real memory limit. There is room for about 600 pages. People read 300 popular ones, so all of them could fit. Then a robot reads 6,000 others, once each, while the people go on. We measure the hit rate of the people only. If the last lesson is right, LRU will suffer and LFU will not.</p>
{real('policies', POLICIES, {15: 'A miss stores the page. If memory is full, Redis evicts something by itself.', 24: 'The limit: what Redis uses now plus 700,000 bytes.', 25: 'The popular pages fill the cache and collect reads.', 30: 'Between two people there is always one page of the robot.', 47: 'Redis shows the small counter of a key when an LFU policy is active.', 54: 'With noeviction a full Redis refuses writes.', 56: 'Always reset such settings, other programs use the same server.'},
       why='It changes the memory limit of a Redis server, so use one of your own.', needs=('redis',))}
<p>With LRU people found their page in a little less than two thirds of the reads. In the middle of their traffic came 6,000 pages that nobody wanted twice, and each one was fresher than most of the popular ones. Choosing victims by chance gave the same result, so here the clever clock was worth nothing at all. With LFU the hit rate was 100 percent after rounding. The robot pages had a count of a beginner, and they were the only ones to go. That is why about 6,000 keys were evicted there, and about 8,000 in the other two cases, where popular pages were thrown out and loaded again and again.</p>
<p>The next line shows the counters. The key that nobody read has the starting gift of 5. The one with 1,000 reads has about 20, and not 1,000. The last line shows noeviction. Redis answers the write with an error that names <code>maxmemory</code>, and reading would still work.</p>
<p>Do not learn from this that LFU always wins. If you give the robot less to do, or if the popular pages change every hour, the difference shrinks or turns around. Change <code>range(300)</code> to <code>range(900)</code>, and the favourites no longer fit at all. Then every policy misses often, and only more memory helps.</p>
{table(['Policy', 'Take it when', 'Do not take it when'], [
    ['allkeys-lru', 'You run a normal cache and know nothing special', 'Scans and robots visit you often'],
    ['allkeys-lfu', 'A stable group of keys is much more popular than the rest', 'Popularity changes within minutes'],
    ['volatile-ttl', 'Your code gives short lives to unimportant keys', 'Most keys have no TTL'],
    ['allkeys-random', 'All keys are equally popular, or are read in a circle', 'Some keys are favourites'],
    ['noeviction', 'Redis is a store or a queue and nothing may vanish', 'Redis is a cache']])}
<p>To say it plainly: for a cache take allkeys-lru, look at the hit rate for a week, and try allkeys-lfu if there are scans. For queues, locks and sessions take noeviction on a separate server, together with an alarm on memory. If you mix both on one server, sooner or later either the cache fails with errors or a lock disappears.</p>
<h3>What you see in production</h3>
<p>Redis counts for you. <code>INFO stats</code> shows keyspace_hits, keyspace_misses, evicted_keys and expired_keys. Hits ÷ (hits + misses) is the hit rate. Evictions alone are not an illness. A full cache that throws out strangers does its work. It becomes one when evictions and misses rise together, because then something useful is being thrown out.</p>
<p>Leave some memory free on the machine. Redis needs room for connections and for copying itself when it saves to disk, and all of that comes on top of your data. A limit at about three quarters of the memory is a careful start.</p>
{field('memory in Redis', [
    ['Writes fail with an OOM error', 'The policy is noeviction or volatile without any TTL. For a cache use an allkeys policy'],
    ['The hit rate falls every night at two', 'A job scans everything. Let it bypass the cache, or use LFU'],
    ['Sessions vanish although the TTL is not over', 'They were evicted. Do not store sessions next to a cache'],
    ['Memory is full and there are few keys', 'Some values are huge. Look for them with redis-cli --bigkeys']])}
<h3>A TTL does not protect you from a full memory</h3>
<p>Many people believe that a cache cannot overflow if every key has a TTL. Count it. At 2,000 new keys per second, 1 KB each and a life of one hour, 7.2 million keys live at the same time, which is 7.2 GB. The TTL limits the age and not the size. You need both, the date on the package and the limit on the fridge.</p>
<p>Keep in mind: set a limit, choose a policy on purpose, and let the counters tell you whether the guess was good.</p>
''', kw=['maxmemory', 'maxmemory-policy', 'allkeys-lru', 'allkeys-lfu', 'noeviction', 'volatile-ttl', 'Morris counter', 'approximated LRU', 'maxmemory-samples', 'INFO stats'])

K.lesson('stampede', 'The stampede when a popular copy expires', f'''
<h3>The empty coffee pot</h3>
<p>In an office of two hundred people there is one large pot of coffee. It is fresh at eight, and everybody takes a cup within seconds. At ten the last cup is gone. In that minute thirty people come into the kitchen, and each of them sees an empty pot. Each of them, without a word to the others, begins to make new coffee. Thirty pots boil at once, the fuse blows, and nobody gets any coffee at all.</p>
<p>The pot is the copy of a popular page, and making coffee is the expensive query. The moment at ten is the end of the TTL. The fuse is your database. People in a kitchen would talk to each other after a moment. Requests on twenty different servers do not see each other, unless you build something through which they can.</p>
<h3>Why the danger hides behind success</h3>
<p>The front page is read 3,000 times per second, and the query for it takes half a second. While the copy lives, the database has nothing to do. At the moment when it expires, all readers miss. In the half second until the first one has stored the new copy, 3,000 × 0.5 = 1,500 readers arrive, and each starts the same query. The database was made for perhaps a hundred queries at once. With 1,500 every one of them becomes slower, so it takes not half a second but ten, and in these ten seconds 30,000 more readers arrive.</p>
{fx('Size of the crowd', '<p>queries at once ≈ readers per second × seconds to build the value</p>', 'It is Little’s law from the chapter on numbers. The better your cache works, the larger the crowd that stands behind it.')}
<p>This event has several names: cache stampede, thundering herd, dogpile. Note what does not cause it. Traffic did not rise, and nothing was changed. Such incidents seem to come from nowhere, and they often repeat at a regular distance, because the copy expires at a regular distance.</p>
<h3>Four ways to receive the crowd</h3>
<p>In the animation six readers arrive in every step, and the copy ends at step 5. Building the page takes four steps. Start without protection and look at the purple bars. Then play the other three.</p>
{viz('sdstampede')}
<p>Without protection the page was built 24 times, six new queries in each of the four steps until the first one was ready. With a lock it was built once, and 23 readers had to wait. With an old copy at hand it was built once and nobody waited. And when one reader renewed the page before the end, the end never came. These are the real choices, so let us go through them.</p>
<h3>One builds, the others wait</h3>
<p>The first cure is a lock. The first reader who misses writes a small key into Redis with the option NX, which means only if it does not exist. Only one can succeed. That one builds the page. All others see that the key exists, wait a few milliseconds and look for the page again. The key must have a TTL of its own, because the builder may crash, and then nobody would ever build the page. And when the builder is done, it may delete only its own lock, so it stores a random token in it and compares. If the building took longer than the life of the lock, somebody else may already hold a new one.</p>
<p>If all readers are inside the same program, you do not even need Redis. The program keeps a list of the questions that are being asked right now, and a second reader with the same question joins the first. This is called request coalescing. With twenty app servers it leaves at most twenty queries in place of 1,500, and that is often enough.</p>
<h3>Give them the old one</h3>
<p>The second cure starts from the thought that a front page which is two seconds older hurts nobody. So we keep two times with each value. After the soft one the copy is old but may still be given out. After the hard one it is gone. A reader who finds an old copy tries to take the lock. If he gets it, he renews the page. Everybody else takes the old copy and leaves at once. The library of Amazon for its builders recommends these two times for another reason as well. If the database is down, the old copy keeps the shop alive until the hard limit.</p>
<h3>The three ways on a real Redis</h3>
<p>Now 50 readers want the same page in the same moment, and building it takes 0.2 seconds. The program counts how often it is built and how many readers were served without waiting.</p>
{real('stampede', STAMPEDE, {12: 'Delete the lock only if it still holds my own token.', 19: 'Stands for the slow query.', 26: 'Without protection every reader who misses comes here.', 37: 'The lock. nx lets only one succeed, ex removes it if the builder dies.', 42: 'Everybody else sleeps for 20 ms and looks again.', 47: 'The soft limit is stored next to the text.', 51: 'No waiting: the old page is good enough for these readers.'},
       why='It starts 50 threads against a Redis server.', needs=('redis',))}
<p>The naive version built the page 50 times. Every reader missed, since the first one needed 0.2 seconds. With the lock it was built once, and still nobody was served at once, because all 49 others had to wait for the builder. With the old copy it was built once and 49 readers were served at once. Only the one who renewed the page paid with his time. If you raise the readers from 50 to 200, the first line becomes 200, and the other two stay at 1.</p>
<h3>Renew early, by chance</h3>
<p>The third cure needs no lock at all. Each reader throws a die before the end. Far from the end it almost never says renew, and close to the end more and more often. So with many readers, one of them renews the page a little too early, and the others never see a gap. A paper of 2015 named XFetch describes the best die for this. The value is stored with the time d that it took to build. A reader renews if now − d × β × ln(random) is later than the end. The random number lies between 0 and 1, so its logarithm is negative, and the reader acts as if it were a bit later than it is.</p>

{real('xfetch', XFETCH, {6: 'The page takes half a second to build.', 12: 'The rule. The logarithm of a number below 1 is negative, so the clock seems to run ahead.', 19: 'Too late means: the renewal began, but there was less than half a second left to finish it.'},
       why='It repeats the experiment 1,500 times.', needs=())}
<p>With 100 readers per second and β = 1 the first renewal came 2.3 seconds before the end on average, which is plenty of time for a page that takes 0.5 seconds. With β = 0.5 it came later, and in 3 percent of the cases it was too late to finish. With β = 2 it came 5 seconds early, so the page is built more often than needed. The standard value 1 is a good one. If you change the readers to 1 per second, the renewals come much later, and this is right, since with few readers there is no crowd to fear.</p>
<h3>When a thousand copies die together</h3>
<p>A cousin of the stampede is made of many keys. You start the shop at midnight, or you fill the cache with a script, and 100,000 keys get the same TTL of one hour. At one o'clock all of them expire in the same second. No key is very popular, and together they are a flood. The cure is one line: add some chance to each TTL. Instead of 3,600 seconds use a random number between 3,240 and 3,960, ten percent up or down. The deaths spread over twelve minutes. This random part is called jitter, and it helps in every place where many things would otherwise happen at the same time.</p>
{field('stampedes', [
    ['The database has a peak every 60 seconds, like a clock', 'One hot key with a TTL of 60 seconds. Serve the old copy while one reader renews it'],
    ['A flood one hour after each deployment', 'All keys were filled at once. Add jitter to the TTL'],
    ['Readers hang although the database is idle', 'A builder died and its lock has no TTL, or the lock lives much too long'],
    ['Coalescing works, and there are still 200 equal queries', 'There are 200 app servers, one query each. Add a lock in Redis if this is too much']])}
<h3>A longer TTL only moves the date</h3>
<p>After an incident somebody raises the TTL from one minute to one hour. The stampede now happens sixty times less often, and it is exactly as strong. It will simply come on another day, perhaps on the day of the sale. Rare failures are harder to fix than frequent ones. Protect the moment itself, and then choose the TTL by how old the value may be.</p>
<p>The message to take along: one missing copy must never cause more than one query, so let one reader work and give the others something old, or let them wait.</p>
''', kw=['cache stampede', 'thundering herd', 'dogpile', 'lock', 'request coalescing', 'stale while revalidate', 'soft TTL', 'XFetch', 'jitter'])

K.lesson('hot', 'Hot keys, and the day the cache is gone', f'''
<h3>One queue in a large post office</h3>
<p>A post office opens twenty counters and sends each customer to a counter by the first letter of the name. On most days this works well. Then a famous singer whose name begins with Q announces that her fans can collect a poster under her name. Nineteen counters are empty, and in front of the counter for Q stand four thousand people. Opening twenty more counters does not help. The letter Q still belongs to only one of them.</p>
<p>The counters are the servers of a cache, and the letter is the hash of the key, as in the last chapter. A key that is asked for much more than the others is a hot key. The post office could write a second sign and let two counters serve Q. We can do the same, and we will. Only one thing is different. The post office sees the crowd through the window. Your dashboard shows an average of all twenty servers, and the average looks fine.</p>
<h3>Why more servers do not help</h3>
<p>Say one Redis server can answer 100,000 simple reads per second, and you have ten of them, so a million together. A match is on, and 300,000 users per second want the key score:final. It lives on one server. That server is asked for three times what it can do, while the other nine are bored. If you double the number of servers, the key still lives on one.</p>
<p>The network may break even earlier. If the value has 50 KB, then 300,000 reads per second are 15 GB per second. A fast network card of 10 gigabits carries about 1.25 GB per second. So the first question about a hot key is how large it is.</p>
<h3>Three ways to cool a key</h3>
<p>The first is a local copy. Every app server keeps this one value in its own memory for one second. With 200 app servers, at most 200 reads per second reach Redis, whatever the crowd does. For a score that may be one second old this is almost free. It is the best answer in most cases.</p>
<p>The second is to copy the key. Store the same value under score:final:0 to score:final:9. Each reader picks one of the ten names by chance. The ten names hash to different servers, so the load is spread. A write must now change ten copies, which is fine if writes are rare. Facebook made a similar choice for small groups of very popular keys: whole copies on several servers, rather than cutting the group into pieces.</p>
<p>The third is for keys that are written all the time, such as a counter of likes. Here copies do not help, since each write would touch all of them. Split the number instead. Ten small counters, each write adds to a random one, and a reader adds the ten together. The writes are spread, and the read costs a bit more.</p>
<h3>Which key is hot</h3>
<p>You cannot cool what you do not see. Redis can list the keys with the highest counters with <code>redis-cli --hotkeys</code> if an LFU policy is on. You can also let each app server count a small sample of its own reads, one of a thousand, and report the top ten. The chapter on counting at scale shows how to do this with almost no memory. Look at the busiest server of a group, never only at the average.</p>
<h3>The day the cache is gone</h3>
<p>Now the event that every team should think through once in peace. The cache restarts and is empty. With a hit rate of 95 percent your database had 5 percent of the reads. In the next second it gets 100 percent, twenty times as much. It becomes slow. The queries take longer than the timeouts of the app. The app gives up, and so it does not fill the cache. The users press reload. The cache stays empty because the database is slow, and the database is slow because the cache is empty. The system has two stable states, a good one and a bad one, and it does not return from the bad one by itself.</p>
{story('Two and a half hours in a feedback loop', '23 September 2010, Facebook', '<p>An automatic check compared the settings in the cache with the original in the database and repaired what looked wrong. Then somebody changed the original itself to a value that the check considered wrong. Every client in the world saw a wrong value, and every one of them went to the same small group of databases to repair it. Hundreds of thousands of queries per second overwhelmed them. It got worse. When a client got an error from a database, it took this as a wrong value too and deleted the key from the cache. So the failure itself created new misses. The engineers wrote that they had entered a loop which did not let the databases recover. The way out was drastic. They stopped all traffic to these databases, which meant turning the site off, waited until they were healthy, and let the people back in slowly.</p>', 'https://engineering.fb.com/2010/09/23/uncategorized/more-details-on-today-s-outage/')}
<p>Two lessons stand in this report. An error from the database is not an answer, so it must never be stored as one and must never delete anything. And after a full stop the return has to be slow.</p>
<h3>Preparing for it</h3>
<p>First, protect the database from the app. Put a limit on how many queries may run at once, for example 200. The 201st gets an error at once and does not wait. Now the database always works at a speed at which it can finish, the finished answers fill the cache, and after some minutes the site is well again. Without the limit it never is.</p>
<p>Second, keep old copies. If the hard TTL is an hour and the soft one a minute, a slow database means old pages and not missing ones.</p>
<p>Third, do not lose the whole cache at once. With ten servers and consistent hashing, one crash costs a tenth of the keys. Facebook keeps about one percent of its cache machines as a reserve called the gutter. If a machine dies, its keys are stored there for a short time, and the crowd does not reach the database.</p>
<p>Fourth, warm up. A new cache server can first be filled from its old neighbour before the readers are sent to it. And practise all this. Switch off one cache server on a quiet morning and watch the database.</p>
{ladder(
    '<p>A cache is a small, fast memory with copies of things that many people want. If it is suddenly empty, everybody runs to the slow place at once.</p>',
    '<p>Think in misses. Use cache-aside with a TTL, delete after a write, add jitter, let one reader rebuild a value, and set a memory limit with a policy.</p>',
    '<p>Leases or versions close the race between a miss and a write. Hot keys need local copies or replicas, since sharding cannot split one key. Capacity without the cache decides whether you can recover.</p>',
    '<p>Caches create bistable systems. The bad state feeds itself through retries, timeouts and failed fills. Recovery needs load shedding below the point where work finishes, and tests must include the cold state.</p>')}
{setup('Redis and its command line', [
    ('Windows', 'Install Ubuntu in WSL with <code>wsl --install</code>, then follow the Linux line inside it.'),
    ('macOS', '<code>brew install redis</code>, then <code>brew services start redis</code>.'),
    ('Linux', '<code>sudo apt install redis-server</code> on Debian or Ubuntu. <code>redis-cli ping</code> answers PONG.'),
    ('Python client', 'In a virtual environment: <code>pip install redis \"psycopg[binary]\"</code>.')])}
{lab('Break your own cache', 'Start a Redis for this lab only: redis-server --port 6400 --maxmemory 20mb --maxmemory-policy allkeys-lru. Set SD_REDIS_URL to redis://127.0.0.1:6400/0 and run policies.py and stampede.py. Then open a second terminal with redis-cli -p 6400 --stat and watch keys and memory while policies.py runs. Change the number of popular pages from 300 to 900 and write down your guess for the three hit rates before you start it. At last, run aside.py, stop Redis, run it again and look at the error. Change get_product so that a Redis that is down counts as a miss.')}
{grow('Add a cache with a TTL to one slow page and count the queries before and after.', 'Record an hour of keys and compare LRU, LFU and the perfect rule for three sizes.', 'Run a planned test in which a cache server is switched off, with a limit on database queries in place.')}
<h3>A cache that is down is not just a slower day</h3>
<p>In drawings a cache is often a small optional box at the side. For a system that has lived with a hit rate of 99 percent for a year this picture is false. Without the cache it can serve one percent of its users. Either plan the database so that it can carry a large part alone, or treat the cache as a vital organ, with copies, alarms and practice.</p>
<p>So the last word of the chapter: know your hottest key, know what the database can do alone, and never let an error empty the cache.</p>
{see('system-design', 'sd-load-balancing#pin', 'Sending the same user to the same server', 'The hash ring that spreads keys over cache servers, and why one crash costs only a part of them.')}
''', kw=['hot key', 'big key', 'counter sharding', 'cold cache', 'feedback loop', 'Facebook 2010', 'gutter', 'load shedding', 'cache warming'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why it works</b>: people want the same few things. Think in misses, because 95 instead of 90 percent halves the load of the database.',
    '<b>Patterns</b>: read the copy, change the truth, delete the copy. Write-behind is fast and can lose writes.',
    '<b>Old copies</b>: the TTL limits every mistake, a deletion repairs most of them, a lease closes the race.',
    '<b>Eviction</b>: LRU looks at the last use and suffers from scans. LFU counts and needs decay.',
    '<b>Redis</b>: set maxmemory and a policy. It samples five keys for LRU and counts with dice for LFU.',
    '<b>Stampede</b>: one missing copy, one query. Lock, old copy, early renewal, and jitter for many keys.',
    '<b>Hot keys and cold caches</b>: copy a hot key, limit the queries at the database, and return slowly.'],
    'Next: CDNs and the edge, the same ideas with copies in hundreds of cities.')}
{files('Two tasks: replay a list of reads through LRU, and decide what a reader does with a copy that has two time limits.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a cache miss?', ['The cache server is down', 'The wanted value is not in the cache, so it must be fetched from the slower place', 'The value in the cache is wrong', 'The database has no such row'], 1, 'The file is not on the desk.', 'A miss only means that the copy is not there. A wrong value is a stale copy, which is a different problem. A missing row can even be a hit, if you store the empty answer.')
K.quiz('e', 'In cache-aside, what happens to the copy when the original changes?', ['It is corrected by the database', 'The app deletes it, and the next reader loads the new value', 'Nothing, copies never change', 'The cache asks the user'], 1, 'Deleting twice is the same as deleting once.', 'The app writes to the database and then deletes the copy. The database does not know that copies exist. If nothing happened, readers would see the old value until the TTL ends.')
K.quiz('e', 'What does LRU throw out?', ['The largest entry', 'The entry that was not used for the longest time', 'The entry with the fewest reads', 'A random entry'], 1, 'The jar of olives.', 'LRU looks only at the time of the last use. The fewest reads is the rule of LFU, and the names are easily confused. Size and chance play no role in either.')
K.quiz('e', 'The hit rate rises from 90 to 95 percent. What happens to the number of queries at the database?', ['It falls by 5 percent', 'It is halved', 'It stays the same', 'It falls to zero'], 1, 'Count the misses.', 'The misses go from 10 to 5 of 100, so the load is cut in half. Five percent is the change of the hit rate, and that is the number that misleads people on dashboards.')
K.quiz('m', 'Which pattern can lose a write that the app was told is done?', ['Cache-aside', 'Read-through', 'Write-through', 'Write-behind'], 3, 'The notes in the pocket of the assistant.', 'Write-behind saves later, so a crash before that loses the change. The other three put the value into the database before the write counts as done.')
K.quiz('m', 'Every night a job reads all products once, and the hit rate of the shop falls. What fits best?', ['Raise the TTL', 'Let the job bypass the cache or use an LFU policy', 'Use noeviction', 'Delete the cache each morning'], 1, 'Pages that are read only once.', 'The job fills the cache with strangers. LFU gives them a low count and removes them first, and bypassing avoids them completely. A longer TTL does not prevent eviction. noeviction would make writes fail, and deleting the cache makes the morning worse.')
K.quiz('m', 'A key is read 2,000 times per second, and building its value takes 0.3 seconds. The copy expires. About how many equal queries start without protection?', ['1', '300', '600', '2,000'], 2, 'Readers per second × seconds to build.', '2,000 × 0.3 = 600 readers arrive before the first one has stored the new copy. 1 is what a lock would give. 2,000 would be right if building took a full second.')
K.quiz('m', 'Redis is used as a cache with the policy volatile-lru, and no key has a TTL. Memory is full. What happens to new writes?', ['The oldest key is evicted', 'They fail with an error', 'They go to disk', 'All keys are deleted'], 1, 'Volatile means keys with a TTL.', 'Only keys with a TTL may be evicted. If there are none, the policy behaves like noeviction and writes get an error. The first answer describes allkeys-lru, which is what was probably meant.')
K.quiz('h', 'A reader misses and reads an old value from the database. Before it can store it, a writer changes the value and deletes the copy. What prevents the old value from being stored?', ['A shorter TTL', 'A lease: the deletion also removes the token, and the store is refused', 'A larger cache', 'Reading twice'], 1, 'The son with the chalk.', 'The token shows that the world changed after the miss. A shorter TTL only shortens the damage. A second read would still leave a small gap between the read and the store.')
K.quiz('h', 'One key gets 300,000 reads per second and its server can do 100,000. You double the number of cache servers. What changes for this key?', ['The load is halved', 'Nothing, the key still lives on one server', 'The key is split in two', 'The TTL gets shorter'], 1, 'The letter Q belongs to one counter.', 'Sharding divides keys and not the reads of a single key. A local copy for a second or ten copies under different names would help. Halving would happen for the average load, and the average is not the problem here.')
K.quiz('h', 'Why does an LFU cache need decay?', ['To save memory', 'So that keys which were popular long ago lose their protection', 'To make reads faster', 'To respect the TTL'], 1, 'The star of last spring.', 'Without decay an old million protects a key for ever, and new favourites are thrown out before they can collect reads. The counter takes the same memory with or without decay, and the TTL is a separate mechanism.')
K.quiz('x', 'After a full restart of the cache the database is overloaded, timeouts are frequent, and the cache does not fill up again. What helps most?', ['Longer TTLs', 'A limit on the number of queries at once, so that some finish and fill the cache', 'More retries in the app', 'Turning off the TTL'], 1, 'The loop must be broken where work is lost.', 'As long as every query times out, no answer is ever stored. With a limit some queries finish, their results fill the cache, and the load falls. Retries add more load. TTLs do not matter while nothing is stored.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'A look into the cache takes 1 ms and a query 40 ms. The hit rate is 90 percent. What is the average time in ms?', '5', 'Everybody pays the look.', ['All reads pay 1 ms.', '10 percent also pay 40 ms: 0.1 × 40 = 4 ms.', eq('1 + 4 = 5 ms')], check=5)
K.calc('e', 'There are 20,000 reads per second and the hit rate is 98 percent. How many queries per second reach the database?', '400', 'Take the misses.', ['Misses: 100 − 98 = 2 percent.', '20,000 × 0.02.', eq('400 queries per second')], check=400)
K.calc('m', 'The database can handle 3,000 queries per second and there are 50,000 reads per second. What hit rate in percent do you need at least?', '94', 'Find the allowed misses first.', ['Allowed miss rate: 3,000 ÷ 50,000 = 0.06.', 'Hit rate = 1 − 0.06.', eq('94 percent')], check=94)
K.calc('m', 'You store 1,500 new keys per second, 2 KB each, with a TTL of 1,800 seconds. How many GB does the cache hold? (1 GB = 1,000,000 KB)', '5.4', 'Count the keys that live at the same time.', ['Living keys: 1,500 × 1,800 = 2,700,000.', 'Size: 2,700,000 × 2 KB = 5,400,000 KB.', eq('5.4 GB')], check=5.4)
K.calc('m', 'A page is read 500 times per second and takes 0.4 seconds to build. How many readers miss before the first new copy is stored?', '200', 'Little\u2019s law.', ['Readers per second: 500.', 'Time until the copy is there: 0.4 s.', eq('500 × 0.4 = 200')], check=200)
K.calc('h', 'Redis samples 5 random keys. What is the chance in percent, to one decimal, that at least one of them belongs to the oldest 20 percent of the keys?', '67.2', 'First the chance that all five miss.', ['One key misses the oldest fifth with 0.8.', 'All five miss: 0.8 × 0.8 × 0.8 × 0.8 × 0.8 = 0.32768.', eq('1 − 0.32768 = 67.2 percent')], check=67.2, tol=0.05)
K.calc('h', '250 app servers keep a hot value in local memory for 2 seconds each. At most how many reads per second reach Redis for this value, with one reader per server renewing it?', '125', 'Each server asks once per life of its copy.', ['One server asks every 2 seconds, so 0.5 times per second.', 'There are 250 servers.', eq('250 × 0.5 = 125')], check=125)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('lruhits', 'm', 'Replay a day through LRU',
         '<p>Write <code>lru_hits(reads, size)</code>. reads is a list of keys in the order in which they are read. The cache has room for size keys and evicts the least recently used one. Every key that is read and not found is stored. Return the number of hits. A size of 0 gives no hits.</p>',
         '''
def lru_hits(reads, size):
    # your code here
    return -1
''', [("lru_hits(list('ABCADEA'), 3)", 2), ("lru_hits(list('AABABCDABEFAB'), 3)", 3), ("lru_hits(list('ABAB'), 1)", 0), ("lru_hits(list('AAAA'), 0)", 0)],
         '''
from collections import OrderedDict

def lru_hits(reads, size):
    if size == 0:
        return 0
    cache = OrderedDict()
    hits = 0
    for key in reads:
        if key in cache:
            hits += 1
            cache.move_to_end(key)
        else:
            if len(cache) == size:
                cache.popitem(last=False)
            cache[key] = True
    return hits
''', 'A hit must move the key to the back, or you build FIFO.', '<p>The second test is the list of the animation, with 3 hits. The third test shows the worst case of LRU. Two keys take turns in a cache of one place, and each one throws out the other just before it is needed. A circle of N + 1 keys does the same to any LRU cache with N places. Throwing out a random key would do better there.</p>')
K.assign('softttl', 'm', 'A copy with two limits',
         '<p>Write <code>decide(age, soft, hard, lock_free, db_ok)</code>. age is the age of the copy in seconds, or None if there is no copy. Return one of these words. <code>"fresh"</code>: a copy exists and age &lt; soft. <code>"old"</code>: soft ≤ age &lt; hard, and the lock is taken or the database is not ok, so give out the old copy. <code>"old and renew"</code>: the same age, with the lock free and the database ok. <code>"build"</code>: no usable copy, lock free and database ok. <code>"wait"</code>: no usable copy, the database is ok and the lock is taken. <code>"error"</code>: no usable copy and the database is not ok.</p>',
         '''
def decide(age, soft, hard, lock_free, db_ok):
    # your code here
    return ""
''', [('decide(10, 60, 600, True, True)', 'fresh'), ('decide(90, 60, 600, True, True)', 'old and renew'), ('decide(90, 60, 600, True, False)', 'old'), ('decide(None, 60, 600, False, True)', 'wait'), ('decide(700, 60, 600, True, False)', 'error'), ('decide(600, 60, 600, True, True)', 'build')],
         '''
def decide(age, soft, hard, lock_free, db_ok):
    if age is not None and age < soft:
        return "fresh"
    if age is not None and age < hard:
        return "old and renew" if lock_free and db_ok else "old"
    if not db_ok:
        return "error"
    return "build" if lock_free else "wait"
''', 'Handle the three ages one after another: fresh, old, gone.', '<p>The third test is the gift of the hard limit. The database is down, and the shop still shows a page that is 90 seconds old. The last test looks at the border: with an age of exactly 600 the copy is already gone. If the code asked for the lock before it looked at the age, fresh copies would cause work, which is a common mistake.</p>')

K.must('Average time', 'average = cache time + miss rate × database time. The load of the database is the miss rate × all reads.')
K.must('Cache-aside', 'Read the copy, on a miss ask the database and store it with a TTL. On a write change the database, then delete the copy.')
K.must('LRU and LFU', 'LRU evicts what was not used for the longest time, weak against scans. LFU evicts what was used least, needs decay.')
K.must('Stampede', 'Queries at once ≈ readers per second × build time. One builder with a lock, old copy for the others, jitter on the TTL.')
K.must('Without the cache', 'A hit rate of 95 percent hides twenty times the load. Limit queries at the database, keep old copies, come back slowly.')

T = K.topic(
    slug='sd-caching', topic='sd-caching', step=(1, 'In front of the servers', 'sd-b1', 'Load balancers, caches, the edge and object storage: the parts that carry most of the traffic of a large site.', 'Intermediate'),
    title='Caching patterns and failures', short='Caching', badge='2.2', minutes=125,
    lead='Why a small memory can carry a large site, and how it falls over. Cache-aside to write-behind, old copies and the race that leaves them behind, eviction with LRU and LFU from the idea to the real Redis, the stampede and its cures, hot keys, and the day the cache is gone.',
    desc='cache, hit rate, cache-aside, read-through, write-through, write-behind, TTL, invalidation, lease, eviction, LRU, LFU, FIFO, Redis maxmemory policies, cache stampede, XFetch, jitter, negative caching, hot keys, cold cache',
    summary='Patterns, invalidation, eviction and failures of caches, all played on a real Redis with a real memory limit and 50 readers at once.',
    keywords=['cache', 'Redis', 'cache-aside', 'LRU', 'LFU', 'eviction', 'stampede', 'hot key', 'TTL'],
    recap='<p>Think in misses, delete after a write, give each copy a date and the cache a limit, and let one missing copy cause one query.</p>',
    added='2026-12-25')
