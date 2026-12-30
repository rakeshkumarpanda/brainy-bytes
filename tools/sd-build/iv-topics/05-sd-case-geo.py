# Interviews 8.5: nearby search and ride hailing. Checked against the Redis documentation of GEOADD (geohash, 52 bit integer
# in a sorted set, removal with ZREM, error up to 0.5 percent), "H3: Uber's Hexagonal Hierarchical Spatial Index" (Isaac
# Brodsky, 27 June 2018: one distance to all neighbours, sixteen resolutions, 64 bit index, surge pricing), the H3 table
# of cell statistics (resolution 8 and 9), "Pharos, searching nearby drivers on road network at scale" (Grab, 22 December
# 2020: straight line against driving distance, positions in memory, two replicas, P99 of 10 ms and 50 ms, throughput
# over strong consistency), Uber's page on matching (from the closest driver to batches of a few seconds) and "A Better
# Match for Drivers and Riders" (Lyft, arXiv 2310.13810). All loads and sizes of the design are ours. The programs ran on
# Postgres 16 and redis-server 7.0.15. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-case-geo')
K = Kit()

K.code('geohash', r'''
# From two numbers to one short word: the geohash of a place, and the edge where the trick fails.
LETTERS = "0123456789bcdefghjkmnpqrstuvwxyz"          # 32 letters, so each one stands for 5 bits


def geohash(lat, lon, length=6):
    bits = length * 5 // 2                             # half of the bits for each direction
    x = int((lon + 180) / 360 * 2 ** bits)             # which column of the world, counted from the west
    y = int((lat + 90) / 180 * 2 ** bits)              # which row, counted from the south
    mixed = "".join(a + b for a, b in zip(f"{x:0{bits}b}", f"{y:0{bits}b}"))
    return "".join(LETTERS[int(mixed[i:i + 5], 2)] for i in range(0, len(mixed), 5))


cafe = (12.9712, 77.6050)
places = {"bank, 60 m away": (12.9716, 77.6054), "park, 3 km away": (12.9760, 77.5790), "Mysuru, 130 km away": (12.2958, 76.6394)}
print("cafe".ljust(22), geohash(*cafe))
for name, spot in places.items():
    print(name.ljust(22), geohash(*spot))

print("two doors of one shop", geohash(12.9712, 77.60741), geohash(12.9712, 77.60743))
''')

K.code('match', r'''
# Three riders, three drivers, and the minutes each driver would need. Greedy against the best plan.
from itertools import permutations

minutes = {"Asha": [2, 3, 9], "Bela": [1, 8, 12], "Chen": [4, 5, 6]}      # to drivers 0, 1 and 2
riders = list(minutes)

free, greedy = {0, 1, 2}, []
for r in riders:                                          # each request is served at once
    best = min(free, key=lambda d: minutes[r][d])
    free.remove(best)
    greedy.append(minutes[r][best])
print("one after the other:", greedy, "sum", sum(greedy), "longest", max(greedy))

plans = [[minutes[r][d] for r, d in zip(riders, plan)] for plan in permutations(range(3))]
best = min(plans, key=sum)                                # look at all together
print("all together:       ", best, "sum", sum(best), "longest", max(best))
print("plans compared:", len(plans))
''')

NEARBY = r'''
# Half a million places in a real Postgres, and one question: what is within 4 km of me? Four ways to find out.
import json
import os
import random

import psycopg

LETTERS = "0123456789bcdefghjkmnpqrstuvwxyz"


def geohash(lat, lon, length=5):
    n = 5 * length
    x, y = int((lon + 180) / 360 * 2 ** (n - n // 2)), int((lat + 90) / 180 * 2 ** (n // 2))
    bits = "".join(a + b for a, b in zip(f"{x:0{n - n // 2}b}", f"{y:0{n // 2}b}" + " ")).strip()
    return "".join(LETTERS[int(bits[i:i + 5], 2)] for i in range(0, n, 5))


db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE place (id int, lat float8, lon float8, cell text)")
random.seed(5)
with db.cursor().copy("COPY place FROM STDIN") as out:
    for i in range(500_000):                                   # spread over about 1,000 km in each direction
        lat, lon = random.uniform(10, 19), random.uniform(74, 83)
        out.write_row((i, lat, lon, geohash(lat, lon)))
db.execute("CREATE INDEX by_lat ON place (lat)")
db.execute("CREATE INDEX by_cell ON place (cell)")
db.execute("CREATE INDEX by_point ON place USING gist (point(lon, lat))")
db.execute("""CREATE FUNCTION km(a float8, b float8, c float8, d float8) RETURNS float8 IMMUTABLE LANGUAGE sql AS
  'SELECT 12742 * asin(sqrt(sin(radians(c - a) / 2) ^ 2 + cos(radians(a)) * cos(radians(c)) * sin(radians(d - b) / 2) ^ 2))'""")
db.execute("VACUUM ANALYZE place")

LAT, LON, R = 12.97, 77.60, 4
dlat = R / 111.2                                               # one degree of latitude is about 111.2 km
dlon = dlat / 0.9744                                           # degrees of longitude are narrower here: cos(12.97)
me = {"lat": LAT, "lon": LON, "a": LAT - dlat, "b": LAT + dlat, "c": LON - dlon, "d": LON + dlon,
      "nine": sorted({geohash(LAT + i * 180 / 2 ** 12, LON + j * 360 / 2 ** 13) for i in (-1, 0, 1) for j in (-1, 0, 1)})}
RING = "km(%(lat)s, %(lon)s, lat, lon) <= 4"
STRIP = "lat BETWEEN %(a)s AND %(b)s"
WAYS = {"every row": RING,
        "a strip by latitude": f"{STRIP} AND {RING}",
        "nine geohash cells": f"cell = ANY(%(nine)s) AND {RING}",
        "a tree of boxes": f"point(lon, lat) <@ box(point(%(c)s, %(a)s), point(%(d)s, %(b)s)) AND {RING}"}


def total(node, field):
    return node.get(field, 0) * node.get("Actual Loops", 1) + sum(total(n, field) for n in node.get("Plans", []))


print("way                    rows looked at    found    pages read")
for name, where in WAYS.items():
    plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT id FROM place WHERE " + where, me).fetchone()[0][0]["Plan"]
    found = db.execute("SELECT count(*) FROM place WHERE " + where, me).fetchone()[0]
    thrown = total(plan, "Rows Removed by Filter")
    print(f"{name:22s} {round(found + thrown):14,}   {found:6}   {plan['Shared Hit Blocks'] + plan['Shared Read Blocks']:11,}")

near = db.execute("SELECT id, km(%(lat)s, %(lon)s, lat, lon) FROM place ORDER BY point(lon, lat) <-> point(%(lon)s, %(lat)s) LIMIT 3", me).fetchall()
print("the three nearest:", ", ".join(f"{d:.2f} km" for _, d in near))
'''

DRIVERS = r'''
# Moving drivers in a real Redis: write a position, find the nearest, and get rid of ghosts.
import os
import random
import time

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
random.seed(3)
NOW = 1_800_000_000                                           # we play with our own clock, in seconds


def report(driver, lon, lat, at):
    pipe = r.pipeline()
    pipe.geoadd("pos:blr", (lon, lat, driver))                # where the driver is, the old place is overwritten
    pipe.zadd("seen:blr", {driver: at})                       # when we heard of the driver last
    pipe.execute()


def nearest(lon, lat, km, n):
    return r.geosearch("pos:blr", longitude=lon, latitude=lat, radius=km, unit="km", withdist=True, sort="ASC", count=n)


def sweep(now, silence=30):
    quiet = r.zrange("seen:blr", "-inf", now - silence, byscore=True)
    if quiet:
        r.zrem("pos:blr", *quiet)
        r.zrem("seen:blr", *quiet)
    return len(quiet)


for i in range(5000):
    report(f"d{i}", random.uniform(77.45, 77.75), random.uniform(12.85, 13.10), NOW - random.randrange(5))
report("ghost", 77.6051, 12.9712, NOW - 600)                  # this phone fell silent ten minutes ago

print("drivers known:", r.zcard("pos:blr"))
print("one position is one number:", int(r.zscore("pos:blr", "ghost")), "and as text", r.geohash("pos:blr", "ghost")[0])
print("before the sweep:", [(d, f"{km * 1000:.0f} m") for d, km in nearest(77.6050, 12.9712, 2, 3)])
print("swept away:", sweep(NOW))
print("after the sweep: ", [(d, f"{km * 1000:.0f} m") for d, km in nearest(77.6050, 12.9712, 2, 3)])

report("d42", 77.6052, 12.9713, NOW + 4)                      # driver 42 moves next to us
print("d42 has moved:   ", [(d, f"{km * 1000:.0f} m") for d, km in nearest(77.6050, 12.9712, 2, 1)], "known:", r.zcard("pos:blr"))

start, pipe = time.perf_counter(), r.pipeline(transaction=False)
for i in range(100_000):
    pipe.geoadd("pos:blr", (random.uniform(77.45, 77.75), 12.97, f"d{i % 5000}"))
    if i % 500 == 499:
        pipe.execute()
print(f"positions written per second by one client, in groups of 500: about {round(100_000 / (time.perf_counter() - start), -4):,.0f}")
'''

OFFER = r'''
# Twenty riders want a car in the same second. Two ways to give out drivers, on a real Postgres.
import os
import threading
import time
from collections import Counter

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE driver (id int PRIMARY KEY, km float8, state text NOT NULL, rider int)")


def look_then_write(con, rider):
    d = con.execute("SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1").fetchone()[0]
    time.sleep(0.05)                                          # the app thinks for a moment
    con.execute("UPDATE driver SET state = 'offered', rider = %s WHERE id = %s", (rider, d))
    return d


def claim(con, rider):
    return con.execute("""
        UPDATE driver SET state = 'offered', rider = %s
        WHERE id = (SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1 FOR UPDATE SKIP LOCKED)
        RETURNING id""", (rider,)).fetchone()[0]


def rush(way):
    db.execute("TRUNCATE driver")
    db.execute("INSERT INTO driver SELECT n, n * 0.1, 'free' FROM generate_series(1, 30) n")
    got, together = [], threading.Barrier(20)

    def one(rider):
        with psycopg.connect(DSN) as con:
            together.wait()
            got.append(way(con, rider))

    people = [threading.Thread(target=one, args=(n,)) for n in range(1, 21)]
    for p in people:
        p.start()
    for p in people:
        p.join()
    crowd = Counter(got).most_common(1)[0]
    print(f"{way.__name__:16s} 20 riders were promised {len(set(got))} different drivers, the busiest got {crowd[1]} promises")


rush(look_then_write)
rush(claim)
row = db.execute("UPDATE driver SET state = 'on trip' WHERE id = 1 AND state = 'offered'").rowcount
again = db.execute("UPDATE driver SET state = 'on trip' WHERE id = 1 AND state = 'offered'").rowcount
print("driver 1 accepts:", row, "row changed. The phone sends it again:", again, "rows changed")
'''

NOTES = '''Nearby places and ride hailing, agreed in the first five minutes

Users          riders and drivers in one country, 20 million people open the app each day
Functions      1. show places within a radius     2. order a car     3. follow the trip
Not now        payment, pooling two riders in one car, maps and routes (we call a service for them)
Load           5 searches for each person a day   10 million trips a day (a)
               1 million drivers online in the peak, each reports every 4 seconds
Speed          a search answers within 200 ms, a driver is found within a few seconds
May be old     a car on the map may be 5 seconds behind, a new cafe may appear after a minute
Never          two riders in the same car by mistake, a trip that nobody has written down'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('clarify', 'The dot on the map, and the table that cannot find it', f'''
<h3>Standing in the rain</h3>
<p>You come out of a cinema at eleven at night, and it rains. You open an app. A map appears with your own dot in the middle and six small cars around it. They move. You press one button, and after a few seconds a name appears with a number plate and the words &ldquo;3 minutes&rdquo;. You watch the little car turn into your street. That is the whole product as a rider sees it, and it is so simple that nobody thinks about what lies below.</p>
<p>The same app, or its cousin, also answers a calmer wish. You are in a strange town and would like a coffee. The list shows eleven cafés, the nearest first. Nothing moves here. The cafés have stood there for years.</p>
<p>Both screens ask the same thing of the computer: tell me what is close to this point. In the first case the answers drive around, in the second they stand still. This chapter designs both, because the first half of the work is the same and the difference is the interesting part.</p>
<h3>What a taxi office knew</h3>
<p>Before the apps there was a taxi office with a telephone and a city map on the wall. A woman with a microphone put a pin into the map for each car. When a call came from the station, she looked at the area around the station and saw three pins. She did not measure the distance to all 200 cars in town. Her eye went to the right place at once, and only there did she compare.</p>
<p>Hold on to this picture. The wall map is our data, a pin is a row, and her eye is what we must build: a way to go to the right area first and to compare only there. In two respects the picture is too kind. She had 200 pins and we have a million. And her pins stayed where she had put them until a driver called, while ours move every few seconds.</p>
<h3>The simple version and its price</h3>
<p>Let us begin as a beginner would, with one server and one table. Each place is a row with a latitude, which says how far north it lies, and a longitude, which says how far east. To find what is near, the database calculates the distance from you to each row and keeps the small ones. The code is five lines long and always right. For the cafés of one village it is the best design there is.</p>
<p>Later in this chapter we measure this on a real Postgres with half a million places. One search reads the whole table, 3,712 pages of 8 kilobytes. A country has perhaps 20 million places, which is forty times as much, so one search would read about 148,000 pages or 1.2 gigabytes. If 5,800 people search in the same second, the machine would have to read about 7 terabytes per second. No machine does that. The cost of one question grows with the size of the country, although the answer is always eleven cafés.</p>
<p>A normal index does not save us at once, and it is worth seeing why. An index is a sorted copy of a column, and with it the database can jump to a value. We could sort all places by latitude. Then the database finds quickly everything that lies as far north as you do. But this is a strip around half the earth. The café next door is in it, and so is a café 900 kilometres to the east. Sorting works along one line, and a map has two directions. This is the special problem of the whole case, and the next lessons solve it.</p>
<h3>Asking before drawing</h3>
<p>We follow the method from the chapter on the design interview: clarify, estimate, API, data, sketch, deep dive, wrap up. So first the questions whose answers change the drawing.</p>
<p>You ask who uses it. Riders and drivers in one country, and people who search for places. You ask how many. Twenty million people open the app each day, and at the busiest time a million drivers are on the road. You ask how exact the map must be. The interviewer says that a car may be some seconds behind, nobody can notice this. You ask what must never happen. Two riders must not be sent to the same car by mistake, and a trip must never be forgotten while someone sits in it, because of the money and because of safety.</p>
<p>Look at what these two answers do together. The position of a car may be old, and it may even be lost, because the next one comes in a few seconds. The trip must be exact and safe. So we have two kinds of data with opposite needs in one product. If you see this in the first five minutes, the design nearly draws itself later. If you miss it, you will put both into the same database and wonder why it groans.</p>
<p>Then the border. You propose to leave out payment, which has its own chapter, shared rides, and the calculation of routes. For the last one you say that you will call a service that knows the roads. The interviewer agrees and adds one wish: he would like to hear how a driver is chosen.</p>
{tmpl('notes after five minutes', NOTES)}
<p>The letter (a) marks a number that you assumed yourself. In our case that is the count of trips. Say aloud that it is a guess, so that the other person can correct it in two seconds.</p>
<h3>Questions that look good and lead nowhere</h3>
<p>Some candidates ask which map provider will be used, whether the icons rotate, or in which programming language the app is written. These questions are harmless and cost minutes, and no answer to them changes a box. Others ask nothing and say at once that they would use a quadtree. They have learned a word. When the interviewer then says that the restaurants change once a month and the cars every four seconds, the word does not help, because the choice depends exactly on this difference.</p>
<p>People often believe that such an app is hard because of the map. The map is a picture that is delivered like any other picture, from a cache close to the user. The hard parts are a question with two directions, a flood of small writes, and a promise that may be given to only one person. These three are our deep dives, in this order.</p>
{see('system-design', 'sd-interview-method', 'The design interview method', 'The seven steps that this chapter and all other cases follow.')}
''', kw=['proximity service', 'ride hailing', 'latitude', 'longitude', 'requirements', 'nearby search', 'clarify'])

K.lesson('numbers', 'Numbers, calls and the first drawing', f'''
<h3>Two rivers of different width</h3>
<p>Picture two rivers that flow into one lake. One is broad and calm and comes from a million springs, a few drops from each. The other is narrow, and each drop in it is gold. An engineer who measures only the water in the lake would build one pipe for both. Measured one by one, they need quite different pipes. In our system the broad river is the stream of positions, and the narrow one is the trips. We measure them separately, by hand and with round numbers.</p>
<h3>The estimate</h3>
<p>Start with the searches. 20 million people × 5 searches = 100 million searches per day. A day has 86,400 seconds, so that is about 1,160 per second on average. People search at lunch and in the evening, so we take five times the average for the peak: 5,800 per second.</p>
<p>Now the positions. A million drivers are on the road, and each phone reports every 4 seconds. 1,000,000 ÷ 4 = 250,000 writes per second. This is the largest number of the design by far, more than forty times the searches.</p>
<p>And the trips. 10 million per day are 116 per second on average, and about 580 in the peak. Each trip changes its state some six times, from asked to finished. So we write about 3,500 small changes per second at the busiest time. One good database can carry this.</p>
<p>Last the size. 20 million places with 1 kilobyte each are 20 gigabytes. The newest position of a million drivers, with 100 bytes for each, is 100 megabytes. That is a surprise worth saying aloud: the heaviest stream of the whole system leaves almost nothing behind, because each position replaces the one before. If we keep every position forever, the picture changes. 250,000 × 100 bytes = 25 megabytes per second, or up to 2.16 terabytes per day.</p>
{table(['What', 'Per second in the peak', 'Size', 'So'], [
    ['Searches for places', '5,800 reads', '20 GB', 'Fits on one machine, needs an index for two directions'],
    ['Positions of drivers', '250,000 writes', '100 MB for the newest', 'Keep them in memory, split them by city'],
    ['Trips', '580 new, 3,500 changes', 'some GB per day', 'A normal database with transactions'],
    ['History of positions', '250,000 records', 'up to 2 TB per day', 'A log on cheap storage, not the main path']])}
<p>The last column holds the word &ldquo;so&rdquo;, which each estimate should end with. Without it the table would be decoration.</p>
<h3>Four calls</h3>
<p>The API follows from the functions. A person searches for places. A driver reports a position. A rider orders a car. A driver answers an offer. Everything else is small.</p>
{cfg('the calls that matter', """GET /v1/places?lat=12.9712&lon=77.6050&radius=2000&kind=cafe&limit=20
200 OK   {"places": [{"id": 811, "name": "Blue Cup", "metres": 140}, ...]}

(over an open connection, every 4 seconds)
{"driver": "d42", "lat": 12.9713, "lon": 77.6052, "at": 1800000004}

POST /v1/trips        Idempotency-Key: 5f0c...
{"from": [12.9712, 77.6050], "to": [12.9980, 77.5920]}
201 Created   {"trip": 90017, "state": "asked"}

POST /v1/trips/90017/accept
{"driver": "d42", "version": 2}
200 OK   {"state": "accepted"}      or   409 Conflict   {"state": "cancelled"}""", None, 'text')}
<p>Three details deserve a sentence each. The search has a limit, since a radius of 50 kilometres in a large city would otherwise return a novel. The report of a position is not a new request each time. A phone keeps one connection open, because opening a new one every 4 seconds would cost more than the message itself. That is the subject of the chapter on realtime. And the order of a car carries an idempotency key, a random number that the phone makes once for each press of the button. If the answer gets lost and the phone sends the order again, the server recognises the key and does not create a second trip.</p>
<h3>Where the data lives in the first version</h3>
<p>We write down the questions before the tables. Which places are within a radius. Which free drivers are within a radius. What is the state of this trip. The third question asks by one key and is easy. The first two ask by nearness, and no ordinary key fits. We leave a hole in the drawing there and say so: here I need an index for nearness, and it will be my first deep dive.</p>
<p>The first drawing has three boxes: phones, app servers and one Postgres with the tables place, driver and trip. An app server is a program that takes a request, checks it and answers. Several of them stand side by side and remember nothing between requests, so we can add more at will.</p>
<h3>Walk one ride through three boxes</h3>
<p>A rider presses the button. The phone sends the order to an app server. The server writes a row into trip with the state asked. It looks for the nearest free driver in the table driver, writes his number into the trip and sends an offer to his phone. He accepts, the state becomes accepted, and the rider sees his name. The driver arrives, the trip starts, it ends, and the row says finished. For a town with 200 drivers this works well. I would build it like this on the first day, and I would say so in the interview.</p>
<p>Then make it larger and listen for the pain. The next animation adds one box at a time and names the reason for each. Watch the calculation on the notepad beside it. At the end you can choose a box to be switched off. Decide first in your head what the rider will notice, and then look.</p>
{viz('sdygrowgeo')}
<p>You saw three reasons. The positions left Postgres because a database writes each change safely to disk, and safety is wasted on a value that is worthless after four seconds. The matcher came because two app servers that do not know each other had promised the same car twice. The log came last, and it stands beside the main path, so its failure hurts no rider. If you switch off the position store, the map is empty only for a moment, since all phones report again within 4 seconds. If you switch off Postgres, no new trip begins. This is the difference between the two rivers, now visible in the behaviour under failure.</p>
<h3>What I would not add</h3>
<p>There is no cache in front of the places, no queue in front of the trips and no second region. For 20 gigabytes of places a Postgres with a copy or two for reading has nearly everything in memory already. Every box that you add must be watched, paid for and repaired at night. When an interviewer asks why there is no cache, the answer is a number: 5,800 searches per second that each read a few dozen pages are within reach of a few machines.</p>
<p>A common mistake here is to add up all loads, 250,000 plus 5,800 plus 3,500, and to look for one database that can bear the sum. It exists, it is expensive, and it gives the strongest promise to the data that needs none. Keep the rivers apart, and each becomes simple.</p>
{see('system-design', 'sd-realtime', 'Realtime', 'How a phone keeps one connection open and how the server finds the right one.')}
''', kw=['estimation', 'API design', 'position update', 'data model', 'idempotency key', 'high level design'])

K.lesson('grid', 'Turning two numbers into one word', f'''
<h3>The postal code</h3>
<p>A letter carrier in a sorting office gets a letter to the postal code 560001. She does not know the street. She looks at the first digit and throws the letter into the bag for the south. The next office looks at the following digits and sends it to Bengaluru, and there the last digits lead it to one district. Each digit makes the area smaller. And two letters whose codes begin with the same four digits go to places that are not far from each other.</p>
<p>Someone once made one word out of a position on a map, and in such a way that places close together often get words with the same beginning. This is what we need, since a sorted index is very good at finding all words with the same beginning. The index lies in one line. If the code puts neighbours on the map next to each other on that line, the index becomes useful again. The postal code fails as a picture in one respect. People drew its borders along rivers and streets. Ours come from a simple rule of halving, and they cut through houses.</p>
<h3>Cutting the map in half</h3>
<p>Take a map and cut it in the middle from top to bottom. If a place lies in the left half, write 0, and in the right half, write 1. Now take only this half and cut it across. Lower part 0, upper part 1. Go on, always in turns. After each cut the box around the place is half as large, and the word is one digit longer.</p>
<p>Do it by hand for a café in a town of 100 by 100 streets, 30 from the left and 60 from below. First cut at 50 from the left: 30 is smaller, so 0. The box now goes from 0 to 50. Second cut at 50 from below: 60 is larger, so 1. Third cut in the middle of 0 to 50, which is 25: 30 is larger, so 1. Fourth cut in the middle of 50 to 100 from below, which is 75: 60 is smaller, so 0. The word so far is 0110, and it stands for the box from 25 to 50 and from 50 to 75. Every place in this box, and no other place, has a word that begins with 0110.</p>
<p>In the animation you see this done for two places at once. Follow the green cells, which mark the common beginning. Play the first example, and then the second one with great attention. The two places in it are only two streets apart.</p>
{viz('sdygeo')}
<p>In the first example the café and the bank share all eight digits, so one question to the index finds both. In the second they are two streets apart, and already the first digit is different. The line of the first cut runs between them. From then on the words have nothing in common. The third example has two places far apart, and they differ from the first digit on as well. So the code of the second pair looks just like the code of the third pair. Remember this sentence: a common beginning proves that two places are near, and a different beginning proves nothing.</p>
<h3>From digits to a geohash</h3>
<p>A long row of zeros and ones is hard to read, so five of them at a time are written as one letter. Five digits have 32 combinations, and there is an alphabet of 32 letters and numbers for it, without a, i, l and o, which are easily confused. The result is called a geohash. With 5 letters, which are 25 cuts of the whole earth, a box is about 4.9 kilometres wide and high near the equator. With 6 letters it is about 1.2 by 0.6 kilometres. The program calculates the geohash without a loop of cuts. It asks in which of 32,768 columns and rows a point lies, writes both numbers in binary and mixes their digits like a zipper. This gives the same result as cutting in turns.</p>
{run('geohash')}
<p>Café and bank are 60 metres apart and have the same word, tdr1vc. The park 3 kilometres away shares the first five letters and differs in the last. Mysuru, 130 kilometres away, shares only td. That is what we hoped for. The last line shows the trap. These are two doors of the same shop, two metres apart, and the words are tdr1vc and tdr1y1. A border of the grid runs between the doors. If you change the second longitude by a hair, from 77.60743 to 77.60742, look at which side it falls on.</p>
<h3>The missing café</h3>
<p>For a user this can go wrong in a quiet way. Assume the app looks for all places whose geohash begins like yours. You stand at the edge of your box, and the best café of the town is across the street, in the next box. It is not in the list. There is no error, no slow answer and no entry in a log. Such a fault can live for months, until someone from the café calls.</p>
<p>The cure is simple. Ask for your own box and for the eight boxes around it. Then measure the real distance to every place you got and throw away what is too far. So the grid only finds candidates, and the ruler decides. In the animation, stand at the same point and ask first for one box and then for nine. The third example has a second trap in it.</p>
{viz('sdynine')}
<p>With one box we measured 3 shops, found 1 and missed 3. With nine boxes we measured 16 of 22 and missed none. In the third example the boxes are 10 streets wide and the radius is 25. Even nine boxes do not cover the circle, and 6 shops are missed. So there is a condition: a box must be at least as wide as the radius. If the user searches 4 kilometres around him, boxes of 4.9 kilometres are fine, and boxes of 1.2 kilometres are not, unless you ask for many more of them.</p>
{fx('Which boxes to ask', '<p>width of a box ≥ radius → your box and its 8 neighbours are enough</p>', 'Then measure each candidate. Most of them are too far, because nine boxes are much larger than the circle.', key=True)}
<p>How much larger can be worked out. With boxes exactly as wide as the radius r, nine boxes have an area of 9 × r<sup>2</sup>, and the circle has 3.14 × r<sup>2</sup>. So at best about a third of the candidates are kept. This is the normal waste of a grid, and it is cheap, because measuring a distance takes less than a millionth of a second. What costs time is fetching rows, and we fetch a hundred and not half a million.</p>
<h3>Finding the neighbours</h3>
<p>Do not try to calculate a neighbour by changing the last letter. At the edge of a larger box several letters change at once, as the two doors have shown. The simple way is to go back to numbers. Take your own point, move it by one box width to the left, to the right, up and down, and calculate the geohash of each moved point. At the 180th degree of longitude, in the Pacific Ocean, the column numbers begin again at zero, so take the remainder there. And near the poles the boxes become narrow, because all lines of longitude meet. For a service in one country this is a remark, for a worldwide one it is a test case.</p>
<h3>Boxes with six sides</h3>
<p>Squares have one ugly property. Four neighbours touch you along a side, and four only at a corner, and these are further away. If you colour a map by how many people wait for a car, the result depends on this. Uber published a grid of hexagons for this reason, which are the shapes in a honeycomb.</p>
{story('H3, a grid of hexagons', '27 June 2018, by Isaac Brodsky at Uber', '<p>The post explains that the centre of a hexagon has the same distance to the centres of all its neighbours, while a square has two different distances and a triangle three. That makes it easier to smooth values over neighbouring cells. H3 has sixteen sizes of cells, and each cell has a number of 64 bits. Uber uses the cells to compare supply and demand in the parts of a city when it sets prices. The article also names the price: seven small hexagons do not fill a large one exactly, so the step from one size to the next is only approximate.</p>', 'https://www.uber.com/blog/h3/')}
<p>In the table of the H3 project, a cell of size 8 has an average area of 0.74 square kilometres and one of size 9 has 0.105. You use them like geohash boxes: calculate the cell of the point, take the ring of neighbours, measure. For finding what is near, both do the job. For statistics about areas, hexagons are nicer. If an interviewer asks which one is right, say this and move on.</p>
<p>What to carry away from the grid: one word made of two numbers brings the index back to life, nine boxes repair the borders, and the ruler has the last word.</p>
''', kw=['geohash', 'grid', 'prefix', 'neighbour cells', 'border problem', 'H3', 'hexagon', 'spatial index'])

K.lesson('trees', 'Boxes that follow the people, and a measurement', f'''
<h3>Drawers in a workshop</h3>
<p>A carpenter has a cabinet with a hundred equal drawers for screws. One drawer holds the common wood screw, and it is so full that it does not close. Thirty others hold two or three rare screws each. He looks for a long time in the full drawer and never opens the empty ones. One evening he takes the full drawer, puts walls into it and makes four small ones. A week later one of these is too full again, and he divides it once more. The rare screws stay in their large drawers.</p>
<p>A grid with equal boxes is the first cabinet. In the old town a box of 1.2 kilometres may hold 5,000 restaurants. In the hills it holds none. The carpenter&rsquo;s second cabinet is a quadtree, a tree of boxes in which each box that is too full is cut into four. The comparison breaks when things move. Screws do not change their drawer on their own, and drivers do, all the time. We will come back to this.</p>
<h3>How a quadtree grows</h3>
<p>Begin with one box for the whole country and a limit, for example 100 places for each box. Put in the places. As soon as a box holds more than 100, cut it into four equal quarters and hand the places down. Do the same with each quarter. In the end each small box holds at most 100 places, and it does not matter whether it covers a block of houses or a desert.</p>
<p>To search, walk down from the top. In each step choose the quarter in which you stand. With 20 million places and 100 in each box you need at least 200,000 small boxes. Each step divides by four, and four to the power of 9 is 262,144, so about nine steps are enough if the people were spread evenly. In crowded places it goes a few steps deeper. Then you look also into neighbouring boxes, just as with the grid, since the borders are still there.</p>
{viz('sdyquad')}
<p>In the first example 12 of 15 places are in one quarter of the town. This quarter was cut, and its fullest part once more. The other three quarters stayed large. The tree has 10 boxes with widths from 12.5 to 50 streets. In the example with evenly spread places all boxes end up with nearly the same size, and there the tree has no advantage over a grid. So the tree is an answer to crowding. If you set the limit to 8, fewer cuts are made, the tree is flatter, and each search has to measure more places. That is the choice you make with this number.</p>
<h3>Where the tree lives</h3>
<p>Some designs keep a quadtree in the memory of the app servers. It is quick, and it must be built again after each start, which can take minutes for a country. A change must reach all servers. For places that change once in a while this is possible, and it is work. Most teams let the database do it. Postgres has a kind of index called GiST, a tree in which each node knows the smallest box around everything below it. Boxes may overlap and have any shape, so they fit themselves to the data. The family name of this structure is R-tree. A widely used extension for maps, PostGIS, builds on the same GiST index and adds shapes, roads and exact distances on the globe. Our program uses only the simple type point that Postgres has built in.</p>
<h3>Measure four ways</h3>
<p>We now stop arguing and measure. The program puts 500,000 places into a real Postgres, spread over a square with sides of about 1,000 kilometres. It then asks for all places within 4 kilometres of a point in Bengaluru, in four ways. The first calculates the distance to each row. The second uses an index on latitude, the strip that we did not like. The third has a column with the geohash of 5 letters and asks for nine cells. The fourth uses the GiST index with a square around the circle. All four measure the exact distance at the end, so all must find the same places. We count how many rows were looked at and how many pages were read, since time would differ on your machine.</p>
{real('nearby', NEARBY, {25: 'An ordinary index on one number.', 26: 'An ordinary index on the geohash text.', 27: 'A tree of boxes for points.', 28: 'The exact distance on a globe in kilometres. This is the ruler.', 36: 'Your cell and its neighbours, found by moving the point by one cell width.', 42: 'A square around the circle. The ruler then removes the corners.', 56: 'The same tree can also answer: the nearest three, whatever the distance.'},
       why='It compares four ways to search on half a million rows and counts pages, not milliseconds.', needs=('pg',))}
<p>All four find the same 33 places. The first looked at every one of the 500,000 rows and read 3,712 pages, the whole table. The strip looked at 3,975 rows. That is much better, and still 120 times more than the answer needs. It also read 2,453 pages, because these rows are scattered over the table and nearly each one lies on another page. The nine cells gave 114 candidates and read 137 pages. The tree looked at 39 rows and read 45 pages.</p>
<p>Now check the waste of the grid with the calculation from the last lesson. Nine cells of about 4.9 kilometres cover some 210 square kilometres, and the circle with a radius of 4 covers 50. So about one candidate in four should stay, and 33 of 114 is a little more than one in four. The square around the circle has 64 square kilometres, so four of five should stay, and 33 of 39 did. When a measurement agrees with a calculation, you understand the system.</p>
<p>The last line is a gift of the tree. It can answer &ldquo;give me the nearest three&rdquo; without a radius, by going through the boxes in the order of their distance. With a grid you must guess a radius, look, and ask again with a larger one if you found too few.</p>
<h3>Which one to choose</h3>
{versus('Finding what is near', ['', 'Geohash or H3 in a column', 'Quadtree in memory', 'GiST or PostGIS'], [
    ['Works in', 'Any database with a sorted index', 'Your own program', 'Postgres'],
    ['Crowded and empty areas', 'Boxes of equal size', 'Adapts', 'Adapts'],
    ['Nearest without a radius', 'Try and enlarge', 'Possible', 'Built in'],
    ['Many moves per second', 'Very good, one small write', 'Hard, boxes split and join', 'Costly, index work for each move'],
    ['Splitting over machines', 'By cell or city', 'By hand', 'By city, with more work']],
    'Places in Postgres with GiST. Moving things in memory with a grid. A quadtree of your own only if neither is enough.')}
<p>In words: for cafés, which move seldom, take the index that your database already has. For drivers the size of the answer matters less than the cost of a move, and there the plain grid wins. A move in a grid is one small change of one entry. A move in a tree may split one box and join another. So the best structure for standing things is not the best for moving things, and this is the sentence the interviewer is waiting for.</p>
<p>Many people think that a special map database is needed from the first day. With 20 million places and a good index, one Postgres reads some dozens of pages for each search, and most of them are already in memory. Look at your rows before you look at products.</p>
{field('search for places', [
    ['Results are missing near certain streets', 'Test with points on a cell border. Count results with the slow exact query and compare every night on a sample'],
    ['A search in the centre of a city is slow', 'Many candidates in one cell. Use smaller cells there, or filter by kind and open now inside the index'],
    ['Users zoom out to the whole country', 'Limit the radius and show counts for each cell that were calculated before'],
    ['A new café does not appear', 'Check how the copy for reading and the caches learn about it, and promise a time such as one minute']])}
''', kw=['quadtree', 'R-tree', 'GiST', 'PostGIS', 'nearest neighbour', 'spatial index', 'pages read'])

K.lesson('moving', 'A million pins that never stand still', f'''
<h3>The school trip</h3>
<p>A teacher takes sixty children through a large museum. Every few minutes she calls: where are you. Each child answers with the name of a room. She does not write these answers into a book. She keeps only the last one of each child in her head, and it replaces the one before. If a child does not answer three times, she does not believe the last answer any more. She assumes that the child is lost and stops telling the others to go and meet him there.</p>
<p>This is all we have to do with the drivers. Keep the last position, forget the older ones, and stop believing in someone who is silent. Her head is a store in memory, the call is the report of the phone, and the lost child is a driver whose battery has died. One thing is different. She calls the children, while our phones report by themselves, so we cannot know at once whether silence means a tunnel or the end of a working day.</p>
<h3>Why not into the database</h3>
<p>250,000 times per second a row would change. A database such as Postgres writes each change into its log, waits until the disk has it, creates a new version of the row, changes the index and later cleans up the old version. We learned in the chapter on storage engines that all this work buys a promise: after the word yes, nothing is lost, even if the power fails. For a trip we want this promise. For a position we do not, because the next one arrives in four seconds.</p>
<p>So positions go into memory. Redis is a server that keeps its data in memory, and it was taught in the chapter on caching. It has commands for positions, and we can now understand what they do. GEOADD takes a longitude and a latitude, mixes their digits exactly as we did, and gets a number with 52 binary digits. It stores this number in a sorted set, a list that is always sorted by a number. That is all. A position in Redis is a geohash in a sorted list. GEOSEARCH takes a point and a radius, looks into the boxes around it and measures. The documentation says that the distance can be wrong by up to 0.5 percent, because the earth is treated as a perfect ball. For cars this does not matter.</p>
<h3>Try it with five thousand drivers</h3>
<p>The program writes 5,000 drivers into a real Redis. Beside each position it stores when it last heard from the driver, in a second sorted set. One phone, called ghost, reported its last position ten minutes ago, 11 metres from us. Watch what the first search says. Then a sweep removes everyone who has been silent for more than 30 seconds. At the end one driver moves, and we measure how many positions one client can write per second.</p>
{real('drivers', DRIVERS, {15: 'A new position replaces the old one. The set does not grow.', 16: 'The time of the last report, in its own sorted set.', 21: 'The boxes around the point are searched, then the distances are measured.', 25: 'All drivers whose last report is older than the limit.', 34: 'The phone with the empty battery.', 46: 'Many small commands in one packet, so that the network is not the limit.'},
       why='It needs a Redis. Install the client with pip install redis.', needs=('redis',))}
<p>The second line shows that our geohash and the one in Redis are the same idea. The text begins with tdr1vc, the same six letters that our own program gave to the café. The first search proudly offers the ghost, 11 metres away. He is the best driver of the town, and he does not exist. A rider would wait for him until the offer runs out. After the sweep the ghost is gone, and the next best is 274 metres away. When d42 has moved, he is found at once at 24 metres, and the number of drivers known is still 5,000, because the new position replaced the old one.</p>
<p>In the last line one client writes about 100,000 positions per second. The number on your machine will be different. Its use is the comparison. We need 250,000 per second in the whole country, so in this run one Redis is not enough. With a faster client it would just be enough and have no room left for a busy evening. Ten would be plenty. Keep in mind that we sent 500 commands in one packet. If each report travelled alone, the network would be the limit long before Redis is.</p>
<h3>Splitting by city, and why it is natural</h3>
<p>Nobody in Delhi looks for a car in Chennai. So all data of one city can live together, and different cities can live on different machines. This is called sharding, dividing the data over machines by a key, and here the key is the city. Most systems have a hard time finding a good key. This one gets it as a present from geography. The largest city may have 100,000 drivers on the road, which makes 25,000 reports per second, a quarter of what the Python program just measured on one machine.</p>
<p>The key has one weakness. Cities have very different sizes, so machines are filled by hand: one for the giant, one for ten small towns. And at the border of two regions a rider may stand on one side and the best car on the other. Then we ask both stores and join the lists. It is again the problem of the nine boxes, one level higher.</p>
<h3>The way from the phone to the store</h3>
<p>Each phone holds one open connection to a gateway, a server that does nothing but hold connections. With 1,000,000 drivers and 50,000 connections for each gateway we need 20 gateways, and a few more in case one fails. The gateway collects reports for a tenth of a second and sends them on in one packet. This small delay is invisible on the map, and it makes the packets that were so quick in our measurement.</p>
<p>In the other direction, riders who look at the map need the cars around them. They do not get each move of each car. The server sends the visible cars every few seconds, and the app draws the movement in between by itself. The car that glides over your screen so smoothly is a guess between two reports.</p>
<h3>Less is possible</h3>
<p>Before you add machines, look at the load itself. A car in a jam does not have to report every 4 seconds. If the phone sends only after it has moved 20 metres, or at least every 15 seconds as a sign of life, the broad river becomes a brook. If a third of the drivers stand at any moment, their reports fall to about a quarter, and the total falls from 250,000 to roughly 190,000. This saves battery as well. The price is that silence takes longer to notice, since we must now wait for more than 15 seconds before we may call someone a ghost.</p>
<h3>A company that needed more than a radius</h3>
{story('Pharos, nearest by road and not by air', '22 December 2020, Grab engineering', '<p>The team explains that the driver with the shortest straight line is often not the one who arrives first, because of rivers, one way streets and motorways. So they built a store called Pharos. It keeps the road network and the positions of the drivers in memory and searches outwards along the roads from the place where the rider stands. They report that 99 of 100 updates are done within 10 ms and 99 of 100 searches within 50 ms. Each part of the data has two copies in different data centres. And they write openly that they prefer high throughput to strong consistency, since small differences between the copies hardly change which driver is chosen.</p>', 'https://engineering.grab.com/pharos-searching-nearby-drivers-on-road-network-at-scale')}
<p>For our design we take the simpler way. We ask Redis for the twenty nearest by air and then ask the service that knows the roads for the driving time of these twenty. The grid finds candidates, and a better ruler decides. It is the same pattern for the third time in this chapter.</p>
<h3>When the store dies</h3>
<p>The machine with the positions of a city stops. A copy, called a replica, takes over within seconds, and it may lack the last moments. Even if we had no copy at all, the store would fill itself again, because each phone reports within 4 seconds. Data that comes again by itself needs no backup. What we must watch is the moment after the restart. All phones connect at once, and that is a herd. So the app waits a random time before it connects again.</p>
<p>A widespread belief says that data in memory is unsafe and therefore wrong for serious systems. Ask instead what a loss would cost. For a position it costs four seconds. For the state of a trip it costs a person in a car whom the system has forgotten. The first may live in memory, the second goes to the database, in the same system and in the same second.</p>
{see('system-design', 'sd-caching', 'Caching', 'What Redis is, how keys expire, and how a herd is held back.')}
''', kw=['Redis GEO', 'GEOADD', 'GEOSEARCH', 'heartbeat', 'stale driver', 'sharding by city', 'location update', 'batching'])

K.lesson('match', 'One car, one promise', f'''
<h3>The dance class</h3>
<p>In a dance class twelve people wait on each side of the room. The teacher can say: whoever comes first, choose the partner nearest to you. The first ones are happy. The last one has to walk across the entire hall. Or she can say: wait a moment, let me look at all of you. Then she pairs them so that nobody walks far. It takes her ten seconds, and some do not get the nearest one but the second nearest. In sum they walk much less.</p>
<p>Choosing drivers is the same decision. The dancers are riders and drivers, walking is waiting time, and the ten seconds are the price for looking at everybody. In one respect our hall is worse. New dancers come in all the time and others leave, so there is never a moment at which everybody is there.</p>
<h3>The nearest is not always the best</h3>
<p>The simple rule is to send the nearest free driver at once. Take a small example with minutes. Asha could have driver 0 in 2 minutes or driver 1 in 3. Bela could have driver 0 in 1 minute, driver 1 in 8 and driver 2 in 12. Chen needs 4, 5 and 6. Asha asks first and gets driver 0. Bela asks one second later, and her good driver is gone. She waits 8 minutes. Chen gets the last one, 6 minutes. The sum is 16.</p>
<p>If we had waited two seconds and looked at all three, Asha would have taken driver 1 and waited one minute longer. Bela would have driver 0 and wait 1 minute and not 8. The sum is 3 + 1 + 6 = 10. Asha gives one minute, and Bela gets seven. The program does this for all six possible plans.</p>
{run('match')}
<p>The first line is the simple rule, the second is the best plan of all six. The longest wait falls from 8 to 6 minutes. Trying all plans works for three riders. For ten there are more than three million plans, so real systems use an algorithm that finds the best plan without trying all of them. It is known as maximum weight matching, and the Hungarian method is a classic way to solve it. You need not write it in an interview. You should know that the problem has a name and that it can be solved exactly for some hundreds on each side within a fraction of a second.</p>
<p>Play with it on a street. Type your own positions of riders and drivers and find a street where waiting pays off, and one where it does not.</p>
{viz('sdymatch')}
<p>In the first example each rider gets a car that is one minute away, until the last one waits 10 minutes. The total is 13. Seen together the total is 7, and nobody waits longer than 4. In the third example, with cars everywhere, both ways give the same result. So collecting requests helps when cars are few, for example in the rain at eleven at night. In a quiet hour it only costs the two seconds.</p>
{story('From the closest car to a batch', 'read in December 2026, Uber', '<p>Uber writes on its page about matching that in the early days a rider was at once matched with the closest available driver. Today the system waits just a few seconds and then looks at nearby riders and drivers together, with the aim of reducing the average waiting time for everyone.</p>', 'https://www.uber.com/us/en/marketplace/matching/')}
<p>Lyft describes the same basis in a paper from 2023: requests and drivers are collected for a few seconds, each pair gets a value, and the best set of pairs is chosen. The value can be more than minutes. It may contain how probable it is that this driver accepts, or where he will be useful afterwards.</p>
<h3>The promise that was given twenty times</h3>
<p>Now comes a problem that is not about distance at all. Two app servers look for a driver in the same moment. Both see that driver 1 is free and nearest, and both send him an offer. Each of them did everything right. The time between looking and writing is the hole. The program opens this hole on purpose. Twenty riders ask in the same instant, on a real Postgres with 30 free drivers.</p>
{real('offer', OFFER, {15: 'Look for the nearest free driver.', 17: 'Write some milliseconds later. In between nineteen others have looked as well.', 24: 'Look and write in one statement. A row that another one is holding is skipped.', 48: 'The state before is part of the condition.'},
       why='It lets twenty connections compete for the same drivers.', needs=('pg',))}
<p>With the first way all twenty riders were promised the same driver, and 29 others were waiting for work. With the second way twenty different drivers were found. FOR UPDATE takes a lock on the chosen row, so nobody else can take it until the change is done. SKIP LOCKED tells the others not to wait at this row but to take the next free one. The whole thing is one statement, so there is no pause in which another could slip in.</p>
<p>The last line is about a different repeat. The driver presses accept, the answer gets lost in a tunnel, and his phone sends it again. The first message changes one row, from offered to on trip. The second changes none, because the state is no longer offered. We put the expected state into the condition, and the database does the check for us. This small pattern is called compare and set, and it is the most useful line in this chapter.</p>
<h3>A trip is a row with rules</h3>
<p>Many messages reach a trip: offer, accept, decline, arrive, start, finish, cancel, and also a timeout when a driver does not answer within, say, 10 seconds. They come from two phones over bad networks, so they can come late, twice, or in an order that makes no sense. A list of allowed steps brings order into this. We call it a state machine. It says that accept is allowed only when the trip is offered, start only when the driver is waiting at the door, and nothing at all when the trip has been cancelled.</p>
<p>Break it. Type messages in any order you like, also nonsense, and see which ones the trip refuses.</p>
{viz('sdytrip')}
<p>In the second example the rider cancels, and the driver&rsquo;s accept arrives a moment later. The trip is cancelled already, so the accept changes nothing, and the server answers with the true state. The driver sees &ldquo;the rider has cancelled&rdquo; and does not drive for nothing. Now turn it round. If the accept had been first, the cancel would still be allowed, perhaps with a fee, and the driver would be told. Whoever is first in the database is first. Both phones hear the same story, and this matters more than who was really faster by a few milliseconds.</p>
<p>In the third example the driver does not answer, the timeout takes the offer back, and then his accept arrives after all. It is refused, since the trip is open again. The version number that you see on the notepad grows with each step. Phones send the version they know, and the server can tell an old message at once.</p>
<h3>Who is allowed to match</h3>
<p>In our design one matcher works for each city, so two of them seldom compete. If it fails, another takes the city over. For a short time there may be two that both believe they are in charge, as we saw in the chapter on consensus. This is why the claim in Postgres stays, although one matcher alone would not need it. The matcher makes the choice good, and the database makes it safe. If the matcher works with old positions, somebody waits a minute longer. If the database promised twice, somebody stands in the rain.</p>
<p>Some people solve this with a lock in Redis that expires after some seconds. It works on most days. If the matcher pauses for longer than the lock lives, two hold it. For a promise that must never be given twice, put the check where the truth is stored.</p>
{see('system-design', 'sd-transactions', 'Isolation and transactions', 'What a row lock does, and what may happen between a read and a write.')}
''', kw=['matching', 'dispatch', 'batched matching', 'greedy', 'SKIP LOCKED', 'compare and set', 'state machine', 'double assignment'])

K.lesson('fail', 'What breaks, and what the interviewer asks next', f'''
<h3>The evening the stadium empties</h3>
<p>At 22:40 a football match ends. Within ten minutes 40,000 people leave through six gates, and 8,000 of them open the app. They all stand in the same few geohash boxes. All nearby cars are taken after the first hundred. The design that ran calmly all week is now a different system, and nothing in it is broken. Real trouble often looks like this. It does not come from a machine that dies but from the fact that people do the same thing at the same place.</p>
<p>A good last quarter of an interview walks through such evenings. We go through four of them. For each one we say what the user sees, why it happens, what the design does, and which number would have told us.</p>
<h3>One cell gets all the load</h3>
<p>8,000 riders look at the map, and each app asks for the cars every 4 seconds. That makes 2,000 questions per second for the same nine cells. All of them go to the machine of this city, which also takes the reports of the drivers. The answer is the same for all of them, so calculate it once. An app server keeps the list of cars for a cell for one second in its own memory and gives it to everyone who stands there. With 20 app servers at most 20 questions per second reach Redis for each cell, and it does not matter how many people stand at the gate. This is a small cache with a very short life, and it fits, because we agreed that a car may be some seconds behind.</p>
<p>The matching has a harder problem. There are simply not enough cars. No technology repairs that. The product has levers: a higher price that brings more drivers and lets some riders wait, a larger search radius, or an honest place in a line. As an engineer you provide the measurement, the number of open requests and free cars in each cell. This is the reason why Uber wanted cells with equal neighbours.</p>
<h3>The network of a district fails</h3>
<p>One mobile network goes down for five minutes. 3,000 drivers fall silent together. Our sweep removes all of them after 30 seconds as if they had gone home. The trips they are driving must not end. The state of a trip lives in Postgres and does not depend on reports, so the rider in the car notices nothing except that the dot stands still. When the network comes back, the phones send what they have kept: the finish of a trip that ended ten minutes ago, with the time at which it happened. The state machine accepts it, because the trip is still in the state driving. So the rule is that silence removes a driver from the search and never ends a trip.</p>
<h3>The city moves to another machine</h3>
<p>The machine with the positions of a large city fails, and the replica takes over. For some seconds the search returns fewer cars. Reports go to the wrong address until all gateways know the new one. The dangerous reaction is to panic: riders press the button again and again, and the load doubles at the worst moment. The app should show the last known cars, and a button that was pressed once must stay pressed. The idempotency key makes sure that ten presses are one trip.</p>
<h3>Two copies of the truth disagree</h3>
<p>The position store thinks that driver d42 is free. Postgres says that he is on a trip. This happens each time a message between the two is lost. Decide in advance who is right. In our design Postgres is, since the claim happens there. The store is only a hint about who might be free. The worst result of a wrong hint is that a claim fails and the matcher takes the next candidate. Once per minute a small job compares both and corrects the hint. If you can say of every pair of copies which one wins, you have understood your own design.</p>
{field('the numbers to watch', [
    ['Reports per second for each city', 'A sudden fall of 30 percent means a network or a gateway, and not that drivers went home'],
    ['Age of the positions used in a match', 'If the 95th percentile passes 10 seconds, riders see ghosts'],
    ['Share of claims that fail', 'A few percent are normal. A rise means that the hint store is behind the truth'],
    ['Seconds from the request to the accept', 'This is what the rider feels. Watch it for each city and hour, not as one average'],
    ['Trips in the state driving for more than 6 hours', 'A lost finish message or a person who needs help. Somebody should look']])}
<h3>Three questions with weak and strong answers</h3>
<p><b>Why not store the positions in Postgres with GiST, as you did for the cafés.</b> A weak answer is that Postgres does not scale. The interviewer will ask what this means, and there is nothing behind it. A strong answer names the difference. Cafés are read and hardly change, so the work in the index pays off a thousand times. A position is replaced after 4 seconds, often before anyone has read it. Then each write pays for the log on disk, for a new row version and for the index, and nobody profits. With 25,000 moves per second in one city I would rather keep them in memory and accept that a crash costs four seconds.</p>
<p><b>How large should the cells be.</b> A weak answer is a number, for example six letters. A strong one gives the rule and then the number. The cell must be at least as wide as the search radius, or nine cells are not enough. It should not be much larger, or we measure too many candidates. For a radius of 4 kilometres five letters fit, which is about 4.9 kilometres. If the radius changes with the city, I would store the positions with full precision, as Redis does, and choose the size of the boxes for each question.</p>
<p><b>What changes if we want this in thirty countries.</b> A weak answer adds a load balancer for the world. A strong answer starts with the observation that riders and drivers of a trip are always in the same city. So each country runs its own complete copy near its users, and countries share nothing but the user accounts. A failure in one country then stays there. What becomes hard is outside the trips: the traveller whose account lives in another region, and the laws that say where data may be stored. This is the thinking in cells from the chapter on multiple regions.</p>
<h3>What the levels add</h3>
<p>A beginner gets a working drawing and can explain why a normal index does not help with two directions. An experienced engineer finds the nine boxes, the ghosts and the double promise without being asked. A senior one leads the talk to the promise, because damage is greater there than load, and names the signals. A staff engineer asks whether all this must be built: which parts come from a map provider, which team owns the state of a trip, and how one would move a running city from the old system to the new one without stopping a single ride. In this order you can also practise it.</p>
{ladder('To find the coffee shops near you, the app first looks into your square of the map and the squares around it. Only there does it measure with a ruler.',
 'A position is two numbers, and an index sorts along one line. A geohash mixes the bits of both numbers into one sortable word. Search the own cell and its eight neighbours, then filter by the true distance.',
 'Choose by the rate of change. Read mostly data goes into a tree such as an R-tree over GiST, which adapts to density and answers nearest neighbour queries. Data that moves goes into a flat grid in memory, where a move is one write, sharded by city.',
 'Curves that fill the plane, such as the Z order behind geohash, keep neighbours together only in part, and every such curve has jumps. Hexagonal grids give equal distances to neighbours and pay with inexact nesting. Distance over a road network needs search on a graph, and matching becomes an assignment problem whose weights are learned.', title='Finding what is near, at four depths')}
<h3>The four minutes at the end</h3>
<p>Say it in a few sentences. Places live in Postgres with a tree of boxes. Positions live in memory, for each city on its own machine, and heal themselves within seconds. Trips live in Postgres, and each step is a change with a condition, so no car is promised twice. The weak point is the largest city: it fits on one machine today, and when it no longer does, I would split it by cells and ask two machines at the border. I would introduce the new matching in one small city first and compare the waiting times for two weeks.</p>
<p>The last wrong idea is that a strong answer needs the famous names. Nobody expects you to rebuild what a company has built in ten years. The interviewer wants to see you go from a wet street at night to three streams of data with three different promises, and to hear why each one lives where it lives.</p>
{see('system-design', 'sd-multi-region', 'Several regions and recovery', 'Cells, damage that stays in one place, and moving traffic.')}
''', kw=['hot cell', 'failure modes', 'surge', 'monitoring', 'interview questions', 'multi region', 'follow up questions'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Two kinds of data</b>: places and trips must be right and stay. Positions may be old and heal themselves. Give each its own home.',
    '<b>Geohash</b>: halving the map in turns makes one word of two numbers. A common beginning means near, a different one means nothing.',
    '<b>Nine boxes and a ruler</b>: ask your box and its neighbours, boxes at least as wide as the radius, then measure each candidate.',
    '<b>Trees</b>: quadtree and GiST follow the crowd and suit things that stand still. Our tree read 45 pages where the full table had 3,712.',
    '<b>Moving pins</b>: newest position only, in memory, split by city, and silent drivers are swept away.',
    '<b>One promise</b>: look and write in one statement, name the state before in the condition, and let the database decide who was first.',
    '<b>Batching</b>: waiting a few seconds helps when cars are few and costs a little when they are many.'],
    'Next: Tickets and flash sales, where a million people want the same few things.')}
{files('Two tasks: find the cells that a circle touches, and run a trip through late and repeated messages.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why does an ordinary index on latitude not solve the search for nearby places?', ['Indexes work only for text', 'It finds a strip as far north as you, across the whole country', 'Latitude changes too often', 'It returns too few rows'], 1, 'A map has two directions.', 'The index sorts along one line. In our measurement the strip still meant 3,975 rows for 33 answers. It does work for numbers, and it returns too many rows and not too few. A café does not change its latitude.')
K.quiz('e', 'Two places share the first six letters of their geohash. What do you know?', ['They lie in the same small box, so they are near each other', 'They are the same place', 'They are in different cities', 'Nothing at all'], 0, 'Each letter makes the box smaller.', 'A common beginning is a common box. It is not the same as the same point, since a box of six letters is about a kilometre wide. The answer nothing would be right only for places with different beginnings.')
K.quiz('e', 'A position of a driver is lost in a crash. How bad is it?', ['The trip is lost', 'The next report comes within seconds, so the store heals itself', 'The driver must register again', 'It must be restored from a backup'], 1, 'The teacher asks again.', 'Positions come again by themselves, so they need no backup and may live in memory. The trip is stored in the database and does not depend on them. A backup would be older than the next report.')
K.quiz('m', 'Why do we search nine boxes and not one?', ['To get more results on the page', 'Because a near place can lie just behind a border of our box', 'Because Redis requires it', 'To make the search faster'], 1, 'The two doors of one shop.', 'At a border two neighbours have different codes. Nine boxes cost more work than one, so speed is not the reason. The results that are too far are removed by measuring, so the page does not become longer.')
K.quiz('m', 'The search radius is 3 km and the boxes are 1.2 km wide. What happens with nine boxes?', ['It works', 'Places at the edge of the circle are missed', 'All places are found twice', 'The search returns an error'], 1, 'Nine boxes reach only one box width to each side.', 'From your box you reach at most 1.2 km in the worst case, and the circle reaches 3. There is no error message, which makes the fault dangerous. Take boxes at least as wide as the radius, or ask for more of them.')
K.quiz('m', 'What is the special strength of a quadtree compared with an equal grid?', ['It needs no memory', 'It has small boxes where many places are and large ones elsewhere', 'It has no borders', 'It is better for things that move all the time'], 1, 'The carpenter and his drawers.', 'Each full box is cut into four, so the work for a search stays similar everywhere. It has borders like the grid. And for moving things it is rather worse, because boxes must be split and joined again.')
K.quiz('m', 'A phone has been silent for ten minutes, and its driver is still offered to riders. What is missing?', ['A faster database', 'The time of the last report and a sweep of old ones', 'A larger radius', 'A second matcher'], 1, 'The ghost, 11 metres away.', 'A position without an age cannot be trusted. We store when we heard of each driver last and remove the silent ones. A faster database would only deliver the ghost faster.')
K.quiz('m', 'When does it pay to collect requests for some seconds before matching?', ['Always, by the same amount', 'When cars are few and one good car is wanted by several riders', 'When there are more cars than riders everywhere', 'Never'], 1, 'Rain at eleven at night.', 'Then taking the nearest car away from the next person costs a lot. With cars everywhere both ways give the same plan, as the third example showed, and the wait of two seconds buys nothing.')
K.quiz('h', 'Twenty riders were all promised driver 1. What was the cause?', ['Postgres was too slow', 'Looking and writing were two steps, and the others looked in between', 'The index on distance was wrong', 'The riders had the same key'], 1, 'The hole between two statements.', 'Each server read free before anybody had written. Speed only makes the hole smaller. One statement with a lock and SKIP LOCKED closes it. The distances were correct, and that is why all chose the same driver.')
K.quiz('h', 'The rider cancels, and the driver&rsquo;s accept arrives a moment later. What should the server do?', ['Accept both', 'Change nothing and tell the driver the true state', 'Take the later message, because it is newer', 'Delete the trip'], 1, 'A message counts only in the state before it.', 'The condition state = offered no longer holds, so no row changes, and the driver hears that the trip was cancelled. Believing the newest message would send a car to nobody. Deleting would remove the proof of what happened.')
K.quiz('h', 'A district loses its mobile network for five minutes, and riders are sitting in cars there. What is right?', ['End their trips after 30 seconds of silence', 'Remove the drivers from the search, and leave their trips as they are', 'Send other drivers', 'Delete the drivers'], 1, 'Silence is not the end of a trip.', 'The sweep only affects who may be offered to new riders. The trip is in the database and waits for its finish message, which the phone sends later with the true time. Ending trips by silence would charge people wrongly.')
K.quiz('x', 'The position store says that a driver is free, and the trip database says he is driving. Which answer shows the best understanding?', ['Ask both again until they agree', 'The trip database decides, the store is a hint, and a failed claim leads to the next candidate', 'Use one database for both, so this cannot happen', 'Take the newer entry'], 1, 'Say for each pair of copies who wins.', 'The claim is made where the truth is stored, so a wrong hint costs one more try and no harm. Asking again may never end. One database for both would have to carry 250,000 writes per second with the strongest promise. The newer entry can be a late report.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '600,000 drivers report their position every 5 seconds. How many reports per second is that?', '120000', 'Drivers divided by the seconds between reports.', ['Each driver sends one report in 5 seconds.', '600,000 ÷ 5.', eq('120,000 reports per second')], check=120000)
K.calc('e', 'The newest position of 600,000 drivers is kept with 100 bytes for each. How many megabytes is that?', '60', 'A million bytes are a megabyte.', ['600,000 × 100 = 60,000,000 bytes.', 'Divide by 1,000,000.', eq('60 MB')], check=60)
K.calc('m', 'A map is cut in half 12 times, in turns from left to right and from bottom to top. Into how many boxes is it divided?', '4096', 'Each cut doubles the number of boxes.', ['After one cut there are 2 boxes, after two cuts 4.', 'After 12 cuts there are 2<sup>12</sup>.', eq('4,096 boxes')], check=2 ** 12)
K.calc('m', 'Boxes are 5 km wide and the radius is 4 km. Nine boxes are searched, and places are spread evenly. What percent of the candidates lie inside the circle? Use 3.14, and round to one decimal.', '22.3', 'Area of the circle divided by the area of nine boxes.', ['Circle: 3.14 × 4<sup>2</sup> = 50.24 km<sup>2</sup>.', 'Nine boxes: 9 × 25 = 225 km<sup>2</sup>.', eq('50.24 ÷ 225 = 22.3 percent')], check=22.3, tol=0.1)
K.calc('m', 'A quadtree has 5 million places and room for 20 in a box. If they were spread evenly, how many levels of cuts would be needed at least?', '9', 'Four to the power of the levels must reach the number of boxes.', ['5,000,000 ÷ 20 = 250,000 boxes.', '4<sup>8</sup> = 65,536 is too few, 4<sup>9</sup> = 262,144 is enough.', eq('9 levels')], check=9)
K.calc('h', 'Riders A and B and drivers X and Y. A needs 2 minutes to X and 4 to Y. B needs 3 to X and 11 to Y. A asks first. How many minutes of waiting in total does matching together save compared with serving at once?', '6', 'Calculate both sums.', ['At once: A takes X with 2, B gets Y with 11, together 13.', 'Together: A takes Y with 4, B takes X with 3, together 7.', eq('13 − 7 = 6 minutes')], check=6)
K.calc('h', 'A city has 90,000 drivers. A third of them stand still and report every 15 seconds, the others every 4 seconds. How many reports per second arrive?', '17000', 'Calculate the two groups on their own.', ['30,000 ÷ 15 = 2,000 per second from those who stand.', '60,000 ÷ 4 = 15,000 per second from those who drive.', eq('17,000 reports per second')], check=17000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('cells', 'm', 'The cells that a circle may touch',
         '<p>Write <code>cells(x, y, r, size)</code>. A map is cut into square cells with side size, and the cell of a point has the numbers <code>(x // size, y // size)</code>. Return a sorted list of all cells that the square from x − r to x + r and from y − r to y + r touches. This works for every radius, also when it is larger than a cell. All values are whole numbers and not negative, and cells with negative numbers do not exist.</p>',
         '''
def cells(x, y, r, size):
    # your code here
    return [(x // size, y // size)]
''', [('cells(49, 45, 15, 25)', [(1, 1), (1, 2), (2, 1), (2, 2)]), ('cells(12, 12, 5, 25)', [(0, 0)]), ('len(cells(49, 45, 25, 10))', 36), ('cells(2, 2, 5, 25)', [(0, 0)])],
         '''
def cells(x, y, r, size):
    left, right = max(0, x - r) // size, (x + r) // size
    low, high = max(0, y - r) // size, (y + r) // size
    return [(i, j) for i in range(left, right + 1) for j in range(low, high + 1)]
''', 'Find the first and the last column, then the first and the last row.', '<p>This is a little better than always asking nine cells. In the first test four are enough, and in the third the fixed nine would have missed places, since the radius is 2.5 cells wide and 36 cells are touched. The tempting starter answer, only your own cell, passes when the circle lies in the middle of a cell. That is why such a fault survives a quick test.</p>')
K.assign('trip', 'h', 'A trip that refuses nonsense',
         '<p>Write <code>trip(messages)</code>. A trip begins in the state asked. Allowed steps: asked with offer becomes offered. offered with accept becomes accepted, with decline or timeout it becomes asked again. accepted with arrive becomes waiting. waiting with start becomes driving. driving with finish becomes finished. cancel is allowed in asked, offered, accepted and waiting and leads to cancelled. Every other message is refused and changes nothing. Return a pair: the last state and the number of refused messages.</p>',
         '''
def trip(messages):
    state, refused = "asked", 0
    # your code here
    return (state, refused)
''', [('trip(["offer", "accept", "arrive", "start", "finish"])', ('finished', 0)), ('trip(["offer", "cancel", "accept"])', ('cancelled', 1)), ('trip(["offer", "timeout", "accept", "offer", "accept", "accept"])', ('accepted', 2)), ('trip(["offer", "accept", "arrive", "start", "cancel"])', ('driving', 1))],
         '''
def trip(messages):
    steps = {
        ("asked", "offer"): "offered", ("offered", "accept"): "accepted",
        ("offered", "decline"): "asked", ("offered", "timeout"): "asked",
        ("accepted", "arrive"): "waiting", ("waiting", "start"): "driving", ("driving", "finish"): "finished",
    }
    for state in ("asked", "offered", "accepted", "waiting"):
        steps[(state, "cancel")] = "cancelled"
    state, refused = "asked", 0
    for message in messages:
        if (state, message) in steps:
            state = steps[(state, message)]
        else:
            refused += 1
    return (state, refused)
''', 'Write the allowed steps into a dictionary with the pair of state and message as the key.', '<p>A table of allowed steps is easier to check than a chain of if statements, and anything you forgot is refused by default. In the third test the late accept after the timeout is refused, and so is the repeated one. With code that only looks at the message, the driver of the first offer would have got the trip after somebody else.</p>')

K.must('Nearness needs its own index', 'A sorted index follows one line. A geohash or a tree of boxes brings two directions into it.')
K.must('Nine boxes, then measure', 'Box at least as wide as the radius. Own box and 8 neighbours give candidates, the real distance decides.')
K.must('Standing or moving', 'Places: tree index in the database. Moving things: newest position in memory, plain grid, split by city.')
K.must('Age of a position', 'Store the time of the last report. Sweep the silent ones out of the search, and never end a trip because of silence.')
K.must('Compare and set', 'UPDATE ... WHERE state = the state before. One row changed means yes, zero rows means somebody was first.')

T = K.topic(
    slug='sd-case-geo', topic='sd-case-geo', step=(1, 'Case studies: products people use', 'sd-i1', 'Eight products designed from the first question to the last failure.', 'Advanced to staff'),
    title='Design nearby search and ride hailing', short='Nearby and ride hailing', badge='8.5', minutes=150,
    lead='You stand in the rain and press one button. This chapter designs what happens then: how a database finds what is near when it can sort only along one line, how a million cars report where they are, how the right one is chosen, and how it is promised to one rider and not to twenty. You measure four kinds of search on a real Postgres and move drivers in a real Redis.',
    desc='design Uber, design Yelp, proximity service, nearby search, geohash, quadtree, H3, R-tree, GiST, PostGIS, Redis GEOADD, driver location updates, matching, dispatch, trip state machine, double assignment, hot cell',
    summary='Nearby search and ride hailing from the first question to the last failure: geohash and trees, a million moving positions, batched matching, and a promise that is given only once.',
    keywords=['ride hailing', 'geohash', 'quadtree', 'H3', 'proximity', 'matching', 'location', 'state machine'],
    recap='<p>Turn two numbers into one word, ask nine boxes and measure. Keep moving pins in memory, and let the database give each promise only once.</p>',
    added='2026-12-25')
