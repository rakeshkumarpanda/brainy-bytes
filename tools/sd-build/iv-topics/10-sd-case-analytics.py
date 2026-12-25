# Interviews 8.10: ad clicks, top lists, metrics, leaderboards. Checked against Ananthanarayanan and others, "Photon: Fault-tolerant
# and Scalable Joining of Continuous Data Streams" (Google, SIGMOD 2013: millions of events a minute at peak, average delay below
# 10 seconds, no duplicates at any time and every joinable event in the end, click logs that arrive before the query logs, the
# IdRegistry), the help page of Google Ads on invalid clicks (support.google.com/adwords/answer/2616016), the Redis documentation
# on sorted sets (order by score, then by the name, ZADD and ZREVRANK in O(log N)) and on HyperLogLog (12 KB, standard error 0.81
# percent). All loads of the design are ours. The programs ran on Postgres 16 and redis-server 7.0.15. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-case-analytics')
K = Kit()

CLICKS = r'''
# 1,000 clicks lie in a log. The counter that reads them falls over three times. Two ways to remember how far it came.
import os
import random

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE per_minute (ad int, minute int, clicks int NOT NULL, PRIMARY KEY (ad, minute))")
db.execute("CREATE TABLE progress (name text PRIMARY KEY, next int NOT NULL)")
db.execute("CREATE TABLE seen (click_id int PRIMARY KEY)")

rnd = random.Random(7)
log = [(n, rnd.randrange(5), rnd.randrange(3)) for n in range(1000)]         # (click id, ad, minute in which it happened)
for n in rnd.sample(range(1000), 40):                                        # 40 phones got no answer and sent their click again
    log.append(log[n])
BATCH, CRASHES = 100, {200, 500, 900}


class Crash(Exception):
    pass


def add_up(batch, dedupe):
    if dedupe:                                                               # only clicks whose id is new count
        ids = [c[0] for c in batch]
        fresh = {r[0] for r in db.execute("INSERT INTO seen SELECT unnest(%s::int[]) ON CONFLICT DO NOTHING RETURNING click_id", (ids,))}
        batch = [c for c in batch if c[0] in fresh]
    sums = {}
    for _, ad, minute in batch:
        sums[ad, minute] = sums.get((ad, minute), 0) + 1
    for (ad, minute), n in sorted(sums.items()):
        db.execute("""INSERT INTO per_minute VALUES (%s, %s, %s)
                      ON CONFLICT (ad, minute) DO UPDATE SET clicks = per_minute.clicks + excluded.clicks""", (ad, minute, n))


def step(at, crashes, together, dedupe):
    batch = log[at:at + BATCH]
    if together:
        with db.transaction():                                               # sums and place in the log, both or none
            add_up(batch, dedupe)
            if at in crashes:
                crashes.remove(at)
                raise Crash
            db.execute("UPDATE progress SET next = %s", (at + BATCH,))
    else:
        add_up(batch, dedupe)
        if at in crashes:                                                    # the sums are saved, the place is not
            crashes.remove(at)
            raise Crash
        db.execute("UPDATE progress SET next = %s", (at + BATCH,))


def count(name, together, dedupe):
    db.execute("TRUNCATE per_minute, progress, seen")
    db.execute("INSERT INTO progress VALUES ('clicks', 0)")
    crashes, restarts = set(CRASHES), 0
    while (at := db.execute("SELECT next FROM progress").fetchone()[0]) < len(log):
        try:
            step(at, crashes, together, dedupe)
        except Crash:
            restarts += 1                                                    # a new process starts and reads the table progress
    total = db.execute("SELECT sum(clicks) FROM per_minute").fetchone()[0]
    print(f"{name:38s} {restarts} restarts, {total:5d} clicks on the bill")


print("true number of clicks:", len({c[0] for c in log}), "  lines in the log:", len(log))
count("place saved after the sums", together=False, dedupe=False)
count("place and sums in one transaction", together=True, dedupe=False)
count("the same, and each click id once", together=True, dedupe=True)
'''

K.code('late', r'''
# Clicks of one ad: (second in which it happened, second in which it reached us). Minutes are closed, late clicks go aside.
clicks = [(5, 6), (31, 33), (58, 61), (64, 65), (55, 72), (90, 91), (40, 200), (130, 131), (118, 140)]
WAIT = 15                                        # seconds that we wait after the end of a minute

live, late = {}, []
for happened, arrived in sorted(clicks, key=lambda c: c[1]):
    minute = happened // 60
    if arrived <= (minute + 1) * 60 + WAIT:
        live[minute] = live.get(minute, 0) + 1   # the minute was still open
    else:
        late.append((minute, arrived))
print("shown on the screen:", live)
print("came too late:      ", late)

final = dict(live)
for minute, _ in late:                           # the nightly count reads everything again
    final[minute] = final.get(minute, 0) + 1
print("on the bill:        ", final)
print("correction:         ", {m: final[m] - live.get(m, 0) for m in final if final[m] != live.get(m, 0)})
''')

K.code('top', r'''
# Three servers counted songs. Each one sends only its own best three. Who is number one of all?
servers = [{"ant": 90, "bee": 85, "cat": 80, "owl": 79},
           {"dog": 95, "elk": 88, "fox": 84, "owl": 78},
           {"gnu": 92, "hen": 86, "jay": 81, "owl": 77}]


def merge(lists, k=3):
    total = {}
    for counts in lists:
        for song, n in counts:
            total[song] = total.get(song, 0) + n
    return sorted(total.items(), key=lambda s: -s[1])[:k]


best = [sorted(s.items(), key=lambda x: -x[1])[:3] for s in servers]
print("each sends its best 3:", merge(best))
print("each sends everything:", merge([s.items() for s in servers]))

by_song = {}                                     # now each song belongs to one server, chosen by its name
for s in servers:
    for song, n in s.items():
        home = by_song.setdefault(sum(map(ord, song)) % 3, {})
        home[song] = home.get(song, 0) + n
best = [sorted(s.items(), key=lambda x: -x[1])[:3] for s in by_song.values()]
print("divided by song first:", merge(best))
''')

K.code('squeeze', r'''
# Sixty measurements of one server, one for each second. We keep one line for the minute. What survives?
import math
from bisect import bisect_right

times = [20] * 57 + [900, 950, 980]              # milliseconds: three seconds of this minute were terrible
print("average:", round(sum(times) / 60, 1), " largest:", max(times))

# Two servers with different load. The average of the averages is wrong, and so is the average of percentiles.
busy, quiet = [100] * 900 + [300] * 100, [10] * 9 + [2000]
avg = lambda v: sum(v) / len(v)
p99 = lambda v: sorted(v)[math.ceil(len(v) * 0.99) - 1]
print("average of two averages:", (avg(busy) + avg(quiet)) / 2, "  true average:", round(avg(busy + quiet), 1))
print("average of two p99:     ", (p99(busy) + p99(quiet)) / 2, "  true p99:", p99(busy + quiet))

# Counts in fixed boxes can be added, for any number of servers and minutes.
edges = [10, 25, 50, 100, 250, 500, 1000, 2500]
boxes = lambda v: [bisect_right(sorted(v), e) for e in edges]           # how many are at most 10, at most 25, ...
both = [a + b for a, b in zip(boxes(busy), boxes(quiet))]
need = math.ceil(both[-1] * 0.99)
print("p99 from added boxes: at most", next(e for e, n in zip(edges, both) if n >= need), "ms")
''')

UNIQUE = r'''
# How many different people saw the ad. The same people come back in other hours, so hours cannot simply be added.
import os
import random

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
rnd = random.Random(3)
truth, by_hour = set(), 0
for hour in range(6):
    people = [f"user{rnd.randrange(150_000)}" for _ in range(60_000)]            # 60,000 views in each hour
    truth.update(people)
    by_hour += len(set(people))
    for i in range(0, len(people), 5_000):
        r.pfadd(f"seen:{hour}", *people[i:i + 5_000])                            # the sketch
        r.sadd("exact", *people[i:i + 5_000])                                    # the full list

hours = [f"seen:{h}" for h in range(6)]
print("views:                    ", 6 * 60_000)
print("different people, exact:  ", len(truth))
print("the six hours added up:   ", by_hour)
guess = r.pfcount(*hours)
print("six sketches put together:", guess, f"  error {abs(guess - len(truth)) / len(truth):.1%}")
print("one sketch needs", r.memory_usage("seen:0") // 1000, "KB, the full list", r.memory_usage("exact", samples=0) // 1000, "KB")
'''

BOARD = r'''
# A leaderboard for 200,000 players on a real Redis: the top, my place, my neighbours, and what happens with equal points.
import os
import random

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
rnd = random.Random(11)
points = {f"p{n:06d}": rnd.randrange(1_000_000) for n in range(200_000)}
names = list(points)
for i in range(0, len(names), 10_000):
    r.zadd("board", {n: points[n] for n in names[i:i + 10_000]})

print("top three:", r.zrevrange("board", 0, 2, withscores=True))
me = "p123456"
place = r.zrevrank("board", me)
print(f"{me} has {points[me]:,} points and place {place + 1:,}")
print("counted by hand:", 1 + sum((v, n) > (points[me], me) for n, v in points.items()))
print("around me:", [(n, int(s)) for n, s in r.zrevrange("board", place - 1, place + 1, withscores=True)])
r.zincrby("board", 5_000, me)
print("after 5,000 more points: place", format(r.zrevrank("board", me) + 1, ","))

# Equal points: Redis orders by the name. Fair is who was there first, so we hide the time in the score.
END = 2_000_000_000                                            # some second far in the future
for name, pts, second in (("adam", 500, 1_800_000_000), ("zoe", 500, 1_800_000_060)):
    r.zadd("plain", {name: pts})
    r.zadd("fair", {name: pts * 2**31 + (END - second)})       # earlier means a larger rest
print("equal points, plain:", r.zrevrange("plain", 0, -1), "  with the time:", r.zrevrange("fair", 0, -1))
print("points of adam:", int(r.zscore("fair", "adam")) // 2**31, f"  exact up to {2**53 // 2**31:,} points")
'''

NOTES = '''Counting system, agreed in the first five minutes

Users          advertisers who pay for each click, our own people who watch the machines, players who want to know their place
Functions      1. clicks for each advertisement and minute   2. the ten best of the last hour   3. my place on the leaderboard
Not now        which advertisement to show, guessing what somebody will click next
Load           1 billion clicks a day, 50,000 per second at the best times
Speed          the screen of an advertiser is about one minute old, a place on the board is right at once
May be wrong   the top ten and the number of different viewers, by one percent
Never wrong    the number on the bill
Long memory    an advertiser may ask about a day of last year'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('clarify', 'Three screens that only show numbers', f'''
<h3>The baker, the caretaker and the boy</h3>
<p>A baker pays for a small picture of her bread at the top of a news page. Each time somebody touches it, she pays a few cents. In the evening she opens a screen and reads 1,214 touches. In a cellar across the town a caretaker of machines looks at a curve and sees that the answers have become slower since three o&rsquo;clock. And on a sofa a boy finishes a round of his game, and the screen says that he is number 160,868 in the world. He plays one more round.</p>
<p>Three people who have nothing in common look at the same thing, a number that was made out of very many small events. A touch, a measurement, a game that ended. Behind each of the three screens stands a system that does nothing but count. It sounds like the easiest task of the whole course, since a computer can add one to a number about a billion times per second.</p>
<h3>The doorman with a clicker</h3>
<p>At the entrance of a fair stands a man with a small counter in his hand. For each visitor he presses it once. In the evening he reads the number and is done. Now the fair gets forty gates. Each man has his own clicker, and somebody must walk around and add them up. One man drops his clicker in the middle of the day and does not remember whether he had pressed for the last three. A visitor leaves and comes back in. And the organiser does not want to know how many came but which gate was the busiest between two and three, and how many different people there were.</p>
<p>The gates are our servers, the clicker is a counter, dropping it is a crash, and the one who came back is an event that reaches us twice. The picture holds surprisingly far. It ends where the fair closes in the evening. A website has no evening, so we can never say &ldquo;now everybody is in, let us add up&rdquo;. A good part of this chapter is about that missing evening.</p>
<h3>The simple version, and where it stands still</h3>
<p>One table with one row for each advertisement, and for each click the command: set clicks to clicks plus one. For the local paper this is right, and you should say so. Then look at the best minute of a large football match. One advertisement gets 2,000 clicks per second. All of them want to change the same row. In the chapter on ticket booking we calculated what one row can take. If each change holds the row for 5 milliseconds, 200 changes per second pass. The other 1,800 stand in a line, and the line grows by 1,800 each second.</p>
<p>The second failure is quieter. The table says 1,214. The baker writes that she does not believe it. We have a number and nothing else. Which clicks were they, at what time, did one bored person touch the bread two hundred times. A counter forgets everything it was made of. So the simple version fails first at speed and then at trust, and the second one is worse.</p>
{story('A click must find its question', '2013, Google at the conference SIGMOD', '<p>When someone clicks on an advertisement in a search, the bill needs two records: the one of the search and the one of the click. They are written by different servers in different places. The paper about the system Photon describes how both streams are brought together. At peak it handles millions of events per minute, with an average delay of less than 10 seconds from end to end. Its authors promise that no pair ever appears twice in the result, and that in the end every pair that can be joined will be there. A detail shows how untidy real streams are. The records of the clicks often arrive before the records of the searches that caused them, so a click may have to wait and be tried again.</p>', 'https://research.google/pubs/photon-fault-tolerant-and-scalable-joining-of-continuous-data-streams/')}
<p>Look at the form of this promise. Never too much, at any time. Complete, but only in the end. We will arrive at the same two sentences from the other side.</p>
<h3>Clarify</h3>
<p>Ask first what the numbers are for, because this decides everything else. A number on a bill must be right, and it may be late. A curve for the caretaker must be quick, and it may be a little wrong. The place on a leaderboard must be quick and right, but it is a matter of a few million rows and not of a billion events. So these are three systems that share some boxes. Many candidates design one of them and are surprised by the questions about the other two.</p>
<p>Then ask how old the numbers may be. The advertiser is content with one minute. Ask in which pieces people want to see them: for each minute of today, for each hour of this month, for each day of last year. Ask what a click is. If a person touches twice within a second, is it one or two. That is a decision of the business, and we must write down the rule. At last ask how long the single clicks must be kept, because somebody will want to check. One year.</p>
{tmpl('notes after five minutes', NOTES)}
<h3>A wrong picture to throw away early</h3>
<p>Many people think of such a system as a very fast counter. Think of it as a diary with summaries. The diary contains every event and is never changed. The summaries are made from it, as many as you like, and each can be thrown away and written again. Whoever keeps the summary and throws away the diary has saved some disks and can never answer the baker.</p>
{see('system-design', 'sd-logs-streams', 'Logs, Kafka and brokers', 'The diary as a log: partitions, places in the log, and readers that can go back.')}
''', kw=['ad click aggregation', 'metrics', 'leaderboard', 'requirements', 'hot row', 'Photon', 'event log'])

K.lesson('numbers', 'From a billion clicks to one screen', f'''
<h3>How much is a billion a day</h3>
<p>A day has 86,400 seconds. 1,000,000,000 ÷ 86,400 = 11,574 clicks per second on average, so about 12,000. In the evening and during a match it is four times as much. We plan for 50,000 per second.</p>
<p>One click is a small record: its own number, the advertisement, the page, the time on the phone, the country, a mark for the person. 200 bytes are enough. 1,000,000,000 × 200 bytes = 200 gigabytes per day, and 73 terabytes in a year. Written in columns and packed it is perhaps a fifth of that. It is much for a database and little for an object store, so the raw clicks go into files.</p>
<h3>Why the sums are small</h3>
<p>Now the surprise. The advertiser never sees clicks, only sums for each minute. Say that 300,000 different advertisements get at least one click in a normal minute. Then 300,000 rows are written per minute, 5,000 per second, instead of 50,000 changes. In a day this makes 300,000 × 1,440 = 432 million rows, and with 40 bytes for each about 17 gigabytes. For last year nobody asks for minutes. If the advertisements have on average clicks in ten hours of a day, 3 million rows per day are enough for the hours. The further back we look, the coarser we may be.</p>
<p>The hot row has vanished on the way. The advertisement with 2,000 clicks per second is still one row per minute. A job adds up 120,000 clicks in its memory and writes one number. This is the whole trick of the chapter in one sentence: add in memory, write once per window.</p>
{table(['What', 'Number', 'So'], [
    ['Clicks', '12,000 per second, 50,000 in the peak', 'Append to a log, never update a row for each'],
    ['Raw data', '200 GB a day, 73 TB a year', 'Files in columns, cheap storage'],
    ['Sums for each minute', '432 million rows a day', 'A store that is good at time, thrown away after some weeks'],
    ['Sums for each hour', 'about 3 million rows a day', 'Kept for years'],
    ['Questions of advertisers', 'perhaps 500 per second', 'Read ready sums, 60 rows for an hour']])}
<p>In words: the events are many and the answers are few. Between them stands a machine that turns many into few, and it should do so as early as possible.</p>
<h3>The calls</h3>
{cfg('the calls of the counting system', """POST /v1/clicks
{"click_id": "c-7f31...", "ad": 881, "page": "news-front", "happened_at": 1800000031}
202 Accepted

GET  /v1/ads/881/clicks?from=2026-12-24T10:00Z&to=2026-12-24T11:00Z&step=minute
200 OK   {"sums": [[1800000000, 1183], [1800000060, 1201], ...], "complete_until": 1800003540}

GET  /v1/top?what=ads&window=1h&n=10
200 OK   {"list": [[881, 71230], ...], "about": true}

POST /v1/boards/spring/scores    {"player": "p123456", "add": 5000, "game_id": "g-55e1"}
GET  /v1/boards/spring/around/p123456?n=2""", None, 'text')}
<p>Three details carry the design. The click has a number of its own, made on the phone, so that a repeated message can be recognised. It carries the time at which it happened, because it may reach us much later. And the answer with the sums says until when they are complete. The last minute on the screen is always too low, since clicks are still on the way. If you do not say it, every advertiser will write to you each morning that the clicks are breaking down. Similarly the list of the best says that it is only about right.</p>
<h3>The data</h3>
<p>The raw click is a line in the log and later in a file. The files are sorted into folders by day and hour, so that a question about one day reads one folder. The sums are rows with the key made of advertisement, step and time. The question of the screen is &ldquo;this advertisement, these times&rdquo;, so an hour of it lies side by side. The third kind of data is the leaderboard. It has one entry for each player and is sorted by points, and it lives in memory. We come to it in the seventh lesson.</p>
<h3>Grow the drawing</h3>
<p>Play the growth. It starts with one table and an arrow that says plus one. Watch what happens to this arrow in the second step. At the end, switch off the boxes one after the other, and ask each time whether a click was lost or whether a number is only late.</p>
{viz('sdi3growcount')}
<p>The arrow with the plus one disappeared. A collector does only one thing now: it writes the click to the end of a log and says thank you. Everything after the log is a reader that can stop, restart and catch up. When you switched off the summing jobs, the numbers were late. When you switched off the table of sums, it was made again from the files. Only the log itself is dangerous, because a click that is not in the log is nowhere. So the collectors keep clicks on their own disk for some minutes if the log does not answer.</p>
<h3>One click on its way</h3>
<p>A person touches the picture of the bread at 10:00:31. The phone makes the number c-7f31 and sends the click to the nearest collector. The answer is 202, taken but not yet counted. The collector looks at whether the advertisement exists and whether the time makes sense, and writes it to the part of the log that belongs to this advertisement. Two seconds later a summing job reads it. It looks into the minute 10:00, finds 1,182 and makes it 1,183. At 10:01:15 the minute is closed and written. At 10:01:20 the baker&rsquo;s screen loads the new number. In the night a second program reads all clicks of the day again and finds one more, which had been stuck in a phone without a network.</p>
<p>A common mistake here is to begin with a famous product for streams. The interviewer will ask what it does for you, and then you need the next two lessons anyway. Name the work first, which is adding up by minute without counting twice. Then say that a stream processor such as Flink brings the windows and the safe restarts with it, and that you would not write them yourself in a real project.</p>
''', kw=['estimation', 'pre aggregation', 'minute rollup', 'raw events', 'columnar', '202', 'collector'])

K.lesson('window', 'The minute that is not over yet', f'''
<h3>Votes by post</h3>
<p>In a village the votes for the new mayor may be sent by post. The election is on Sunday. On Monday morning somebody wants to know who won. The postman is still bringing letters that were posted on Saturday. The village has a rule: letters with a stamp from Sunday or earlier count, if they arrive by Wednesday. On Wednesday evening the box is closed and the number is read out. On Friday one more letter arrives, posted in good time, from a mountain hut. It is put into a separate box, and if there is ever a recount, it will be in it.</p>
<p>The stamp is the time at which a click happened. The arrival is the time at which it reached us. The rule with Wednesday is called allowed lateness, and the closing of the box is what stream systems express with a watermark. You saw both in the chapter on batch and stream processing. The village has it easier in one respect: it knows how many people may vote. We never know how many clicks are still missing.</p>
<h3>Why not simply count by arrival</h3>
<p>Because the numbers would then describe our network and not the people. A train leaves a tunnel, and 300 phones send their clicks at once. By arrival this looks like a wonderful minute for the advertiser. A server of ours stands still for a quarter of an hour, and by arrival there is a hole in the day and a mountain after it. If the bill depends on the hour, because evening clicks are more expensive, it is even wrong in money. So we count by the time on the phone, and we pay for it with waiting.</p>
<p>How long to wait is a bargain. Say that 98 percent of all clicks reach us within 5 seconds, 99.5 percent within 15 and 99.9 percent within two minutes. These are invented numbers, and you would measure your own. If we close each minute after 15 seconds, the screen is quick and half a percent is missing. If we wait two minutes, a tenth of a percent is missing and everybody waits. For a screen take the 15 seconds. For the bill take neither, but wait for the night.</p>
<h3>Play with the closing time</h3>
<p>In the animation each click has a letter, the second in which it happened and the second in which it came. Play the first example and look at b, which is sent twice, and at d, which was in a tunnel. Then change the waiting time and the rule for repeats.</p>
{viz('sdi3window')}
<p>With a wait of 10 seconds, b came at 66, just in time for the first minute, and its repeat changed nothing. The click d came at 95, when the minute was closed at 70, and went aside. Without any wait two clicks were late. With 40 seconds none was late. But since the rule for repeats was switched off, the first minute showed 4 clicks and had only 3, and somebody would have paid for a click that never happened. Waiting repairs too little, and recognising repeats repairs too much. You need both.</p>
<h3>By hand</h3>
<p>Take nine clicks with their two times, a wait of 15 seconds, and do it with a pencil. The click (55, 72) belongs to minute 0, which is open until 75, so it counts. The click (40, 200) belongs to the same minute and comes 125 seconds too late. The click (118, 140) belongs to minute 1, open until 135, and is 5 seconds late. Now let the program do it.</p>
{run('late')}
<p>The screen shows 4, 2 and 1. Two clicks came too late. At night everything is counted again, and the bill says 5, 3 and 1. The last line is what we write down for the advertiser: one more in minute 0 and one more in minute 1. If you set WAIT to 30, the click from minute 1 comes in time and one correction is left. With 150 there is none, and the screen is two and a half minutes behind.</p>
<h3>Where the time comes from</h3>
<p>The clock of a phone can be wrong by hours, and some people set it wrong on purpose to win in a game. So we never trust it alone. The phone sends the time of the click and the time of the sending, both by its own clock. The difference tells how long the click lay in the phone, and this difference is right even if the clock is wrong. We subtract it from our own time of arrival. A click that claims to be from tomorrow, or from three days ago, does not count for the screen and is kept for a person to look at.</p>
<p>The end of the wait has a trap as well. If one part of the log has no clicks at all for a while, nothing tells the job that time has gone on there, and the minute never closes. Stream systems know this as an idle partition. The cure is that a quiet part of the log also says from time to time: nothing here, and it is 10:05 now.</p>
{field('windows', [
    ['The last bar of the curve is always low', 'It is not complete. Draw it in grey, and send complete_until with every answer'],
    ['Suddenly many late clicks from one country', 'A network was broken there. Show it on a graph of its own, and do not make everybody wait longer'],
    ['A minute never closes', 'One part of the log is silent. Let quiet parts report the time'],
    ['After a restart old minutes appear with tiny numbers', 'The job forgot its open windows. They belong into a checkpoint together with the place in the log']])}
<p>A frequent misunderstanding is that a watermark is a guarantee. It is a guess, written down as a rule: we now behave as if nothing older will come. Sometimes something older comes. Then the question is not whether the guess was bad, but whether you have a box for the late letters.</p>
''', kw=['event time', 'processing time', 'watermark', 'allowed lateness', 'tumbling window', 'late events', 'idle partition', 'clock skew'])

K.lesson('bill', 'A number that somebody pays for', f'''
<h3>The page torn out of the book</h3>
<p>A clerk copies long columns of numbers from one book into another and adds them up. At the foot of each page he writes the sum, and in a small notebook the number of the page he has finished. One day the lamp goes out just after he has written a sum and before he has written the page. When the light comes back, he looks into the notebook, sees page 11 and does page 12 once more. Now its numbers are in the total twice. Had he written the notebook first and the sum afterwards, page 12 would be missing. There is no order that is safe, as long as the two are written one after the other.</p>
<p>The columns are our log, the clerk is a summing job, the sum is the row in our table, and the notebook is the place in the log, called the offset. The way out is to have only one book: the sum and the page number stand in the same line and are written with one stroke of the pen. In a database this stroke is a transaction. The comparison stops at the lamp. The clerk remembers a little when the light returns. A new process remembers nothing at all.</p>
<h3>Three crashes on a real database</h3>
<p>The program puts 1,000 clicks into a log. 40 of them are in it twice, because the phone got no answer and sent them again. A job reads the log in parcels of 100, adds up and writes into Postgres. It crashes three times, always at the worst moment, after the sums and before the place. We try three ways.</p>
{real('clicks', CLICKS, {8: 'The sums, one row for each advertisement and minute.', 9: 'The notebook: how far have we read.', 10: 'Every click id that was counted.', 14: '40 clicks are in the log twice.', 26: 'Only ids that are new come back from this command.', 39: 'One stroke of the pen: the sums, the ids and the place.', 47: 'The careless way. After the crash the sums are saved and the place is not.'},
       why='It crashes on purpose and looks at what the tables say afterwards.', needs=('pg',))}
<p>The careless way puts 1,340 clicks on the bill. Three parcels of 100 were added twice, and the 40 repeats were counted too. With the place and the sums in one transaction, a crash undoes both, and the total is 1,040. The 40 repeats are still in it. Our job counts each line of the log exactly once, and the log itself contains some clicks twice. Only the third way, which remembers the ids, says 1,000. Two different doors lead to double counting, the restart of the reader and the repeat of the sender, and each needs its own lock.</p>
<p>If you delete the second crash from the set, the first number falls to 1,240 and the other two stay the same. This is a good test for any such job. If its result depends on how often it crashed, it is wrong, however small the difference looks today.</p>
<h3>What it costs to remember every id</h3>
<p>A billion ids each day with 16 bytes are 16 gigabytes, and with the index twice that. That is much for memory. But repeats come soon, nearly always within minutes. So the job keeps the ids of the last hour in memory, some 2 gigabytes when the hour is busy, divided over all jobs. The nightly count sees the whole day and finds the rest. Again the quick path is nearly right and the slow path is right.</p>
<p>In a stream processor you do not write this yourself. The chapter on delivery showed how it is done there: the open sums, the ids and the place in the log are saved together as a checkpoint. After a crash the job goes back to the last checkpoint, and results become visible only when it is complete. It is the same stroke of the pen under another name.</p>
<h3>Counting twice on purpose</h3>
<p>And still nobody would send a bill from the quick numbers. Clicks came late. A job had a mistake on Tuesday. So a second program runs every night. It reads the raw files of the day, removes repeats over the whole day, applies the rules of the business and writes the final sums. Then it compares both. This is called reconciliation, and you know it from the chapter on payments, where our book was compared with the book of the bank.</p>
<p>Take care that the two ways are really independent. If both use the same faulty function to recognise repeats, they will agree perfectly and both be wrong. Let them read from different places, one from the log and one from the files, and keep the second one as simple as a query. Then a difference tells you something. We decide in advance what is normal, for example that the nightly number is higher by up to half a percent because of late clicks. If it is lower, or higher by two percent, no bill leaves the house before a person has looked.</p>
<h3>Clicks that do not deserve to be paid</h3>
<p>Some clicks are not from customers. A program clicks through the night. A competitor wants the budget of the baker to be empty by noon. Google describes in its help pages that clicks judged invalid are filtered after they were recorded and are not billed, that a second click on the same view counts only if a certain time has passed, and that corrections may be paid back later. It adds that it does not publish the exact rules, because this would help those who want to get around them.</p>
<p>For the design the order is important: recorded first, filtered later. Never throw a suspicious click away at the door. Mark it. Rules get better, and if the rule of today turns out to be too strict, we can count last week again with the new one. A click that was not written down cannot be counted again.</p>
{table(['The number', 'Made from', 'Ready', 'Used for'], [
    ['Quick sum', 'the log, minute by minute', 'after about a minute', 'the screen, stopping a campaign whose money is used up'],
    ['Nightly sum', 'the raw files of the whole day', 'the next morning', 'the bill'],
    ['Correction', 'both, some days later', 'when a rule or a mistake changes', 'a line of its own on the next bill']])}
<p>In words: the quick number steers and the slow number pays. When you correct a bill, never change the old line. Write a new one that says why, exactly as a ledger does.</p>
<p>It is often said that exactly once means that an event is processed one time only. Look at our program. After each crash 100 clicks were read and added a second time. What happened once is the effect on the table. If you say it like this in an interview, the next question will be friendlier.</p>
{see('system-design', 'sd-delivery', 'Idempotency, exactly once, outbox and CDC', 'Repeats, transactions over a log, and why the place and the result belong together.')}
''', kw=['exactly once', 'offset', 'transaction', 'deduplication', 'reconciliation', 'click fraud', 'lambda architecture', 'billing', 'checkpoint'])

K.lesson('top', 'The ten best, without counting everybody', f'''
<h3>The song contest in three towns</h3>
<p>Three towns vote for the song of the year. Each town may report only its first two places to the capital. In the first town the songs Ant and Bee win, in the second Dog and Elk, in the third Gnu and Hen. The capital adds up the reports and announces a winner. In a corner sits a man who has seen all the paper. In every town the song Owl was in third place, only one vote behind the second. Added up, Owl had more than twice as many votes as anybody else, and nobody in the capital has ever heard its name.</p>
<p>The towns are our counting machines, and the reports are the partial lists that each one sends. The man in the corner is the full count, which we want to avoid because it is large. The story is unfair in one point. Towns belong to people who live there. Which click goes to which machine is our own decision, and that will be the solution.</p>
<h3>What makes it hard</h3>
<p>We want the ten advertisements, songs or search words with the most events in the last hour. Counting one of them is easy. The difficulty is that we do not know in advance which ones to count. There may be 50 million different search words in an hour, and most appear once. A table with all of them and their text needs perhaps 5 gigabytes per hour, spread over many machines, only to find ten lines in it.</p>
<p>Two ideas make it small. The first is about where to count, the second about how exactly.</p>
<h3>One home for each thing</h3>
<p>Play the three towns. First with the best two of each, then with three. Then let each song have a home, and look at what each server has to send.</p>
{viz('sdi3topk')}
<p>With two reports from each server, Ant was announced with 9, and Owl had 21. With three it worked, because Owl happened to be third everywhere. With a slightly different vote it would have failed again, and no number smaller than the full list is ever safe. When each song had a home, all 21 votes for Owl were counted on one server. Then it was the best of that server, and it was sent for certain. If something is among the ten best of all, it is also among the ten best of its home, since at most nine others anywhere are better. So ten names from each home are always enough.</p>
{run('top')}
<p>The program shows the same with larger numbers. The first line has a wrong winner, dog with 95. The second line is the truth, and there owl leads with 234. In the third line each song was first sent to one place chosen by its name, and the lists of three from each place give the exact truth. The numbers did not change, only the division did. If you try it with 100 servers, each home still sends three lines, so 300 lines give the exact answer for any number of songs.</p>
<p>The price of a home is the hot key. The song that everybody plays goes to one machine. If this is too much for it, add up in two stages: any machine counts a second in its memory and sends one sum per song to the home. A song with 50,000 plays per second becomes one message per machine and second.</p>
<h3>A table that is too small on purpose</h3>
<p>Now the memory. In the chapter on sketches we built the count-min sketch. It is a small table with a few rows of counters. Each word is turned into one place in each row by a hash function, and these counters go up by one. Later the smallest of its counters is the answer. Strangers may share a counter, so the answer can be too high and never too low.</p>
<p>There we also saw that with five rows and 2,719 counters in each, about 54 kilobytes, the error stays below a thousandth of all events in 99 of 100 cases. For ten million plays in an hour this is up to 10,000 too many. For a song with 400,000 plays it does not matter. For a song with 12 plays the answer is worthless. That is acceptable, because we only ask for the best. Beside the table stands a short list of the current candidates, perhaps 100 names. After each event we look whether its new count is larger than the smallest one in the list.</p>
<p>So the choice depends on the question. If you need the exact ten, count everything at home and keep the big tables. If about right is enough, a few kilobytes per machine do it, and sketches from many machines can be added, counter by counter. An interviewer likes to hear that you would begin with the exact way, as 5 gigabytes are not much today, and that you know the small way for the day on which there are a thousand such lists at once, for example one for each country and each kind of music.</p>
<h3>The last hour, moving</h3>
<p>&ldquo;The last hour&rdquo; is not the hour from two to three. At 14:37 it goes from 13:37 to 14:37, and a minute later it is another one. We cannot take single old events out of a counter without remembering all of them. So we cut the hour into 60 minutes, keep a table for each, and the sum of the last 60 tables is the hour. When a new minute is ready, the oldest table falls out. The list is then up to a minute old and moves in small steps, which nobody minds.</p>
<p>For a day one would not add 1,440 minutes but 24 hours and a few minutes at the edges. This is the reason why sums are kept in several sizes. Each question is then put together from few ready pieces.</p>
{field('top lists', [
    ['One name in the list has never been popular', 'A sketch gave it a too large number. Count the candidates of the final list exactly before showing them'],
    ['One machine is at its limit, the others sleep', 'The favourite has its home there. Add up for a second on all machines before sending'],
    ['The list looks different at every reload', 'Equal counts have no fixed order. Sort by count and then by name'],
    ['A new song never appears', 'The list shows totals since the beginning. Use a window, or divide by the usual count']])}
<p>You may meet the opinion that a sketch is a trick for people who cannot afford memory. It is a decision about where exactness is worth something. The bill of the last lesson gets exact counting and a second look. A list of popular songs gets 54 kilobytes, and nobody will ever notice.</p>
{see('system-design', 'sd-sketches', 'Counting and checking at scale', 'The count-min sketch and HyperLogLog, built and measured.')}
''', kw=['top k', 'heavy hitters', 'count-min sketch', 'partition by key', 'two stage aggregation', 'sliding window', 'trending'])

K.lesson('series', 'Curves, and what is lost when they shrink', f'''
<h3>The diary of the weather station</h3>
<p>On a mountain a woman writes down the wind each minute. After a year she has 525,600 lines, and the shelf is full. So she copies the old books. For each day she writes one number, the average wind. Ten years later somebody asks for the storm that broke the roof of the hut. The book says that the wind on that day was 31 kilometres per hour, a pleasant breeze. The gust of 160 lasted for two minutes, and in the average of a day it is gone. Had she written the average and the strongest gust, the storm would still be there.</p>
<p>The lines are measurements, for example the time that an answer took. Copying into coarser books is called downsampling, and it is what every system for metrics does with its past. The books are the storage. She can at least remember the storm herself. Our caretaker cannot remember what a machine did three weeks ago.</p>
<h3>Why we must shrink at all</h3>
<p>Take 10,000 machines. Each reports 500 different measurements every 10 seconds. That is 10,000 × 500 ÷ 10 = 500,000 points per second and 43.2 billion per day. In the chapter on data models you met Gorilla, a store of Facebook that packs a point of 16 bytes into 1.37 bytes on average, since neighbours in time look alike. Even so it is 59 gigabytes per day, and with 16 bytes it would be 691. At the same time hardly anybody looks at a point after a week.</p>
<p>So the store has steps. Points of 10 seconds are kept for a week. Then each 5 minutes become one line, kept for three months. Then each hour becomes one line, kept for two years. One hour of one curve has 360 points at first and 1 at the end. The question is what this one line should contain.</p>
<h3>See the storm disappear</h3>
<p>In the animation twelve measurements become two. One of them is a bad one, 900 milliseconds. Keep only the average, then only the largest, then three numbers. Change the values and look for the bad moment in the lower row.</p>
{viz('sdi3squeeze')}
<p>With the average alone, 900 became 167.8, and a reader would believe in a slightly tired machine. With the largest alone the bad moment is there, but the question about the usual speed has no answer any more. With count, sum and largest both can be answered. And these three have a property that the average does not have. They can be joined again. Two counts are added, two sums are added, and of two largest ones the larger one is kept. So five minutes become an hour and an hour becomes a day without going back to the points.</p>
<h3>Never average an average</h3>
<p>The program shows three mistakes that you will find on many walls in many offices. The first is the storm. The second is the average of two averages. The third concerns the p99, the time within which 99 of 100 answers were ready, which you know from the chapter on numbers.</p>
{run('squeeze')}
<p>The minute with three terrible seconds has an average of 66.2 milliseconds and a largest value of 980. Then come two servers. The busy one gave 1,000 answers and the quiet one 10. The average of the two averages is 164.5, and the true one is 120.9, because the quiet server got as much weight as the busy one. With the p99 it is worse. The average of both is 1,150, and in truth 99 of 100 people waited at most 300. A single slow answer on a sleepy machine made the number four times too large. On another day the same mistake hides a real problem.</p>
<p>The last line shows the way out. Decide on boxes in advance: at most 10 milliseconds, at most 25, and so on. Each server counts how many answers fall into each box. These counts can be added over servers and over time, and at the end one looks in which box the 99th of 100 lies. The answer here is &ldquo;at most 500&rdquo;, which is coarse, since the next smaller box ends at 250. But it is honest, and with more boxes around the interesting place it becomes finer. This is called a histogram, and the chapter on observability uses it for alarms.</p>
{fx('What can be joined', '<p>count, sum, smallest, largest, boxes of a histogram: <b>yes</b> &nbsp; average, percentile: <b>no</b></p>', 'Average = sum ÷ count, calculated at the very end. Percentiles come from added boxes.', key=True)}
<h3>How many different people</h3>
<p>One more number refuses to be added: how many different people saw the advertisement. If 60,000 people saw it in the first hour and 60,000 in the second, the number for both together lies somewhere between 60,000 and 120,000. It depends on who came back. The exact way needs the list of all people for each advertisement and each hour.</p>
<p>In the chapter on sketches we built HyperLogLog. It looks at the hash of each name and remembers only the rarest patterns that it saw. It needs 12 kilobytes for any number of names, with a usual error of 0.81 percent in Redis. The decisive property for us is that two of these sketches can be joined, and the result is the sketch of both groups together, with people who were in both counted once. The program asks a real Redis.</p>
{real('unique', UNIQUE, {11: 'The same 150,000 people come again and again.', 15: 'The sketch of this hour.', 16: 'The full list, only to check.', 22: 'Six sketches are joined, and people who came in several hours count once.'},
       why='It fills six sketches and one full list with the same names.', needs=('redis',))}
<p>360,000 views came from 136,540 different people. If the six hours are simply added, the result is 297,186, more than twice the truth, because most people came in several hours. The six sketches joined say 135,190, an error of 1.0 percent. One sketch takes 14 kilobytes in the memory of Redis, and the full list takes 8.6 megabytes. For a million advertisements with 24 hours each, the lists would not be possible at all. So for each advertisement and hour we store one more field beside the sum, a sketch, and any question about days or weeks is answered by joining.</p>
{versus('Which numbers may be stored as ready sums', ['', 'Clicks', 'Different people', 'Average time', '99th percentile'], [
    ['Store', 'the count', 'a sketch', 'sum and count', 'boxes of a histogram'],
    ['Join by', 'adding', 'joining sketches', 'adding both, then dividing', 'adding the boxes, then looking'],
    ['Exact', 'yes', 'about 1 percent', 'yes', 'as fine as the boxes']],
    'Store what can be joined, and calculate what people want to see at the end.')}
<p>In words: before you write a sum into a table, ask whether two such lines could become one. If not, you are storing an answer where you should store its ingredients.</p>
<h3>Many curves</h3>
<p>The size of such a store does not depend mainly on the time but on the number of different curves. A measurement with the labels machine, country and kind of answer has 10,000 × 50 × 5 = 2.5 million curves. If somebody adds the label customer, with 100,000 customers, nothing helps any more. This is called high cardinality, and it is the most frequent way in which a metrics system dies. Questions about single customers belong to the raw events in files, not to the curves.</p>
<p>The false comfort is that disks are cheap, so one can keep everything. Disks are cheap. Reading 43 billion points for a curve of the last month is not, neither in money nor in the patience of the caretaker at three in the morning.</p>
''', kw=['time series', 'downsampling', 'rollup', 'histogram', 'percentile', 'HyperLogLog', 'unique users', 'cardinality', 'retention', 'mergeable'])

K.lesson('board', 'Number 160,868 in the world', f'''
<h3>The line-up in the schoolyard</h3>
<p>A teacher lets 30 children stand in a row by height. A new child comes. He walks along the row, finds the gap where he fits, and everybody after him takes a step. If you ask a child for his place, he counts those who are taller. With 30 children all this takes a moment. Now let there be 25 million children, and each of them grows a little every few minutes and asks for his place again.</p>
<p>The row is the leaderboard, height is the number of points, and the question for the place is called the rank. It is hard for the same reason in both worlds. A place is not a property of the child. It depends on all others. If the best player loses points, 25 million places change, though 25 million players did nothing. What does not fit is the walking. A clever structure finds a gap without passing everybody.</p>
<h3>Why the table is slow here</h3>
<p>In Postgres the top ten are easy. An index on the points is sorted, so the database reads ten entries from its end. The place of the boy on the sofa is another question: how many players have more points than he. The index can find where his points stand, but it cannot say how many entries lie before that. It has to count them. For number 160,868 these are 160,867 entries, and for number 20 million it is 20 million entries for one question.</p>
<p>So we want a sorted structure in which every shortcut also knows how many entries it jumps over. Then the place is found by adding a few such numbers on the way down. Redis has this under the name sorted set. Its documentation gives the time for adding a player and for asking his place as proportional to the logarithm of the number of players. For 25 million that is about 25 steps instead of 20 million.</p>
<h3>200,000 players on a real Redis</h3>
<p>The program puts 200,000 players with random points into a sorted set. It reads the top, asks for the place of one player, checks it by counting by hand, and shows his neighbours. Then he wins 5,000 points. At the end it looks at a question of fairness.</p>
{real('board', BOARD, {12: 'Add players with their points, in parcels.', 14: 'The top three, from the highest down.', 16: 'The place, counted from 0.', 18: 'The same place, found by looking at everybody.', 19: 'One before me and one after me.', 27: 'The points in front, the time behind.'},
       why='It compares the place given by Redis with a count by hand.', needs=('redis',))}
<p>The player has 195,244 points and place 160,868, and counting by hand gives the same number. His neighbours have 195,246 and 195,233. This small window is what most players look at, far more than at the top three, since two points are something one can still catch up. After 5,000 more points he is at place 159,900. He passed 968 others with one command, and nobody had to move them.</p>
<p>The last part deserves attention. Two players have 500 points, and Adam had them a minute earlier. Redis orders equal points by the name, and read from the top, zoe stands before adam. A child who loses first place because of his name writes to the newspaper. So we put the time into the number. The points are multiplied by a large factor, and to this we add a rest that is larger the earlier somebody was there. Now adam is first, and the points can be read by dividing again. The numbers in a sorted set are floating point numbers and exact only up to 2<sup>53</sup>. With this factor the points may go up to 4,194,304. If your game gives more, use minutes instead of seconds.</p>
<h3>Points must not come twice</h3>
<p>The phone reports that a round has ended and gets no answer. It reports again. If each report adds 5,000 points, a bad network makes a champion. So the report carries the number of the round, and we use a small script, as in the flash sale: if this round is known, do nothing, else add the points and remember the round. In the call of the second lesson this was the field game_id.</p>
<p>And never let the phone say how many points it has. It says what happened, and the server calculates. The phone belongs to the player, and some players are programmers.</p>
<h3>When one machine is not enough</h3>
<p>Calculate first. 25 million players with about 100 bytes each are 2.5 gigabytes. 25 million players with one round every 10 minutes on a busy evening, when a tenth of them play, are 2,500,000 ÷ 600 = 4,167 changes per second. One Redis takes this easily. So a division is rarely needed, and saying so with these numbers is the strong answer.</p>
<p>If it must be divided, do not divide by the name of the player. Then every question for a place has to ask every machine, how many do you have above 195,244, and the answers are added. It works, with one question to each machine. The better way is to divide by points. The first machine holds everybody above 900,000, the next one from 800,000 on. The place is then my place on my machine plus the number of players on the machines above, and these few counts can be kept ready. The price is that a player who wins moves from one machine to another, and that the ranges must be adjusted, because most players have few points.</p>
<p>And there is a cheaper thought. Whoever is number 19,482,113 does not need the exact place. &ldquo;You are better than 23 percent&rdquo; is even kinder. So keep exact places for the first million and use a histogram of points for the rest. We are back at the boxes of the last lesson.</p>
<h3>Seasons and truth</h3>
<p>Each week the board starts again. Do not empty it. Use a new name for each week, such as board:2026-52, and let the old one disappear after a month. At midnight on Sunday the players of one time zone will still be in the middle of a round, so decide which week counts, the one in which the round began or the one in which it ended, and write it down.</p>
<p>Redis holds the order, and it is not the truth. The truth is a table with all rounds in Postgres or in the log. If Redis loses its memory, we add up the rounds of this week and fill it again. For 25 million players this takes minutes. Meanwhile the game goes on, and the screen says that places come back soon.</p>
{field('leaderboards', [
    ['One player has impossible points', 'Check on the server how many points a round can give at most. Take suspicious ones out of the board, not out of the table of rounds'],
    ['Everybody asks for the top ten', 'It is the same for all. Keep the ready answer for a second on each app server'],
    ['Players want a board of their friends', 'Do not build one for each person. Ask for the points of 50 friends and sort them when the page is opened'],
    ['After a restart the places are wrong', 'Fill the board from the rounds first, then take new points, or remember the place in the log up to which it was filled']])}
<p>The usual wrong belief is that a leaderboard is a matter of sorting. Sorting 25 million numbers is a matter of seconds. The difficulty is to stay sorted, while thousands of numbers change each second and everybody asks for his place in between.</p>
''', kw=['leaderboard', 'sorted set', 'ZADD', 'ZREVRANK', 'rank', 'tie break', 'idempotent score', 'shard by score', 'skip list'])

K.lesson('fail', 'When numbers are wrong, and what you will be asked', f'''
<h3>The most dangerous failure is a plausible number</h3>
<p>If a shop does not open, everybody notices within a minute. If a counter says 1,190 in place of 1,214, nobody notices for months. Counting systems rarely fall over with a loud noise. They go on and are a little wrong. So the last part of this interview is less about machines that die and more about how you would find out that a number is not true. We walk through four cases.</p>
<h3>The summing job falls behind</h3>
<p>Each job reads its part of the log. In the evening of a final match the clicks are three times the plan, and the jobs manage only half of them. The distance between the end of the log and the place of the reader grows. This distance is called lag. The screens show older and older minutes. Nothing is lost, and the money is not in danger, since the bill comes from the files. But one thing is urgent. A campaign has a budget, and the quick sums decide when it is used up. If they are 20 minutes behind, we show advertisements for 20 minutes that nobody pays for.</p>
<p>Work out how long it takes to recover. If a lag of 36 million clicks has grown, the jobs can do 40,000 per second and 20,000 still arrive, then 20,000 per second are left for catching up, and 36,000,000 ÷ 20,000 = 1,800 seconds, half an hour. This is a sum that you should offer without being asked. It also shows why jobs need reserve. A job that is busy to 100 percent in normal times never catches up.</p>
<h3>One advertisement is a sun</h3>
<p>The log is divided by advertisement, so that all clicks of one are added up in one place. The picture in the break of the final gets 30,000 clicks per second, more than one job can read. Others who share this part of the log wait behind it. The cure is the two stages from the lesson on top lists. The collectors spread the clicks of very hot advertisements over ten parts of the log, each job adds up its share, and a small second job adds the ten partial sums once per minute. We need the names of the hot ones for this, and a count-min sketch in each collector finds them within seconds.</p>
<h3>The new version of the job</h3>
<p>On Tuesday somebody improves the rule for repeats. On Friday the baker writes that her clicks have fallen by eight percent. They have not fallen. The new rule was too strict. Because the raw clicks are in files, we can count from Tuesday on again with a repaired rule and write corrections. And we learn something for the next time. A new version first runs beside the old one on the same clicks and writes into its own table. Only when the difference is understood does it take over. Reading a log a second time costs nearly nothing, which is one of the best properties of a log.</p>
<h3>The phones stop talking</h3>
<p>A new version of the app has a mistake, and it no longer sends clicks for one kind of advertisement. For our servers everything is green, there is only a little less to do. This is found only by comparing with what is usual: the number of clicks for each view, by version of the app and by country, against the same hour of last week. An alarm for too few events is as important as one for too many errors.</p>
{field('the numbers to watch', [
    ['Lag of each reader, in seconds and not in lines', 'One slow part of the log is hidden by a good average. Look at the worst one'],
    ['Difference between quick sum and nightly sum', 'Below half a percent is normal. A jump means a mistake in one of the two'],
    ['Share of late clicks', 'It shows trouble in networks, and it tells whether the wait is well chosen'],
    ['Share of repeats', 'If it rises, collectors answer too slowly, and phones send again'],
    ['Clicks for each thousand views, by app version', 'The only alarm for events that never arrive']])}
<h3>Three questions with weak and strong answers</h3>
<p><b>Why do you count everything twice, in the stream and at night.</b> A weak answer is that this is how it is done. A strong answer names the two promises. The screen needs a number within a minute, and the bill needs one that includes late clicks and the rules of the whole day. I would write the rules once and use them in both, and keep the reading apart. If the interviewer objects that two programs are twice the work, I agree. Then one can let the stream job itself read the old files again with a long wait, so that there is one program with two speeds. What I would not give up is the comparison of two results.</p>
<p><b>How many different people saw this advertisement in the last 30 days.</b> A weak answer adds up 30 days. A strong answer sees that people come back, so days cannot be added. I store a sketch of 12 kilobytes for each advertisement and day and join 30 of them, with an error of about one percent. If somebody pays by reach, one percent may be too much, and then the nightly program counts exactly from the files, for the few advertisements that need it.</p>
<p><b>Can the leaderboard live in Postgres.</b> A weak answer is no, because it is too slow. A strong answer asks how many players there are and what they ask. For the top ten an index is perfect. For 50,000 players, counting those above me takes a few milliseconds, and one system less is a real advantage. For 25 million who ask for their place after each round, I take a sorted set in memory and keep the rounds in Postgres as the truth.</p>
<h3>What the levels add</h3>
<p>A beginner puts a log between the clicks and the counter. With experience comes the difference between the time on the phone and the time of arrival, and the ids against repeats. A senior engineer separates the number that steers from the number that pays, stores only what can be joined, and can calculate how long catching up takes. A staff engineer asks who decides what a click is. When five teams count five versions of a click, no technology helps. One written definition with an owner is worth more than a second cluster.</p>
{ladder('Every tap goes into a big diary. Once a minute somebody adds up the new lines and writes the sum on a board. At night a second person counts the whole day again, to be sure.',
 'Write events to a log and aggregate in windows by event time. Save the sums and the position in the log together, and drop repeated ids. Keep raw events, so that every sum can be calculated again.',
 'Store mergeable partial results: counts, sums, histograms, sketches. Partition by the grouping key so that partial top lists are exact, and pre aggregate for hot keys. Correctness for billing comes from an independent recount with a bounded, monitored difference.',
 'Aggregates form commutative monoids, which is what makes them parallel and replayable, and quantiles or distinct counts need sketches because they do not. Exactly once is an atomic commit of state, output and input position. Completeness in event time cannot be decided, a watermark is a heuristic lower bound.', title='Counting events, at four depths')}
<h3>The last four minutes</h3>
<p>Say it calmly. Every click goes into a log and into files, and nothing else is the truth. Jobs add up each minute by the time on the phone, wait 15 seconds, and save sums and place together. The screen shows these sums and says until when they are complete. At night everything is counted again, and this number goes on the bill. Top lists have a home for each name, curves keep only what can be joined, and places on the board come from a sorted set. I would begin with the log, the files and the nightly count alone, since they are right, and add the quick path afterwards.</p>
{see('system-design', 'sd-batch-stream', 'Batch and stream processing', 'Windows, watermarks and checkpoints, step by step.')}
''', kw=['consumer lag', 'catch up time', 'hot key', 'shadow run', 'data quality', 'interview questions', 'lambda and kappa', 'monitoring'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Diary and summaries</b>: every event goes into a log and into files. All other numbers can be made again from them.',
    '<b>Add in memory, write once per window</b>: 120,000 clicks on one advertisement become one row per minute.',
    '<b>Time on the phone</b>: count by when it happened, wait a little, and put late events into a box for the night.',
    '<b>One stroke of the pen</b>: sums and the place in the log are saved together, and repeated ids are dropped.',
    '<b>Two numbers</b>: the quick one steers, the nightly one pays, and their difference is watched.',
    '<b>What can be joined</b>: counts, sums, largest values, histograms and sketches. Never averages, percentiles or partial top lists without a home.',
    '<b>Places</b>: a sorted set finds a rank in a few steps. The rounds in a table stay the truth.'],
    'Next: Distributed key value store, where the store itself is what we design.')}
{files('Two tasks: sum up clicks in windows with late and repeated ones, and join partial results of many servers.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why does a counter with one row for each advertisement fail on a popular one?', ['The number becomes too large', 'All clicks want to change the same row, and they pass one after the other', 'Rows cannot be changed', 'The table has no index'], 1, 'One row, one line of waiting people.', 'With 5 ms for each change only about 200 per second pass. The size of the number is no problem, and an index finds the row quickly without making the line shorter.')
K.quiz('e', 'A click happened at 10:00:58 and reached us at 10:01:09. To which minute does it belong on the screen of the advertiser?', ['10:00, by the time on the phone', '10:01, by the time of arrival', 'To both', 'To none'], 0, 'The stamp on the letter counts.', 'Counting by arrival would describe our network. A wait of 15 seconds keeps the minute 10:00 open until 10:01:15, so this click is even in time.')
K.quiz('e', 'What must be kept so that a wrong sum can be repaired later?', ['The last sum', 'The raw events', 'A second copy of the sum', 'The name of the server'], 1, 'The diary and the summary.', 'From the events any sum can be made again, also with a new rule. A copy of a wrong sum is wrong as well.')
K.quiz('m', 'A job saves its sums, crashes, and had not saved its place in the log. What happens after the restart?', ['The last parcel is added a second time', 'The last parcel is lost', 'Nothing', 'The log is deleted'], 0, 'The clerk without a light.', 'It reads from the old place and adds the same clicks again. The parcel would be lost if the place were saved first and the sums afterwards. Only both together are safe.')
K.quiz('m', 'Sums and place are saved in one transaction. Why were there still 40 clicks too many?', ['Transactions are not exact', 'Those clicks stood in the log twice, because phones had sent them again', 'The job crashed three times', 'Postgres rounds'], 1, 'Two doors lead to double counting.', 'The transaction protects against the restart of the reader. The repeat of the sender is another door, and only the id of the click closes it. The three crashes did no harm any more.')
K.quiz('m', 'Three servers each send their best 10 songs, and songs were divided by chance. What is true about the joined top 10?', ['It is always exact', 'It can miss a song that is number 11 on each server', 'It is exact if the servers are fast', 'It contains 30 songs'], 1, 'The owl in every town.', 'A song can be just below the border everywhere and still lead in total. It becomes exact if all listens of one song go to one server.')
K.quiz('m', 'You store one line for each hour and want both average and worst time of any day later. What do you store?', ['The average of the hour', 'Count, sum and largest value', 'The 99th percentile', 'The first value of the hour'], 1, 'Which numbers can be joined.', 'Counts and sums are added, and of the largest values the larger one stays. The average of 24 averages is wrong when the hours had different load, and percentiles cannot be joined at all.')
K.quiz('m', '100,000 people saw a page on Monday and 100,000 on Tuesday. How many different people were it?', ['200,000', '100,000', 'Between 100,000 and 200,000, and the two numbers cannot tell', '0'], 2, 'Who came back.', 'If all came back, it is 100,000, and if nobody did, 200,000. Joined sketches or full lists can answer it, sums cannot.')
K.quiz('h', 'A count-min sketch says that a word came 9 times. Its limit of error is 200. What do you know?', ['It came exactly 9 times', 'It came at most 9 times, and perhaps never', 'It came at least 9 times', 'It came between 9 and 209 times'], 1, 'In which direction does it err.', 'The sketch never says too little, so 9 is an upper border. Strangers may have made the whole number. The last answer has the direction the wrong way round.')
K.quiz('h', 'The readers lag 60 million events behind. They manage 50,000 per second, and 30,000 arrive. When have they caught up?', ['After 20 minutes', 'After 50 minutes', 'After 33 minutes', 'Never'], 1, 'Only the difference works off the lag.', '50,000 − 30,000 = 20,000 per second are left, and 60,000,000 ÷ 20,000 = 3,000 seconds. Dividing by 50,000 gives 20 minutes and forgets that new events keep coming.')
K.quiz('h', 'Why is a leaderboard divided by ranges of points better for the question of a place than one divided by player?', ['It uses less memory', 'The place is my place on my machine plus the ready counts of the machines above', 'Points never change', 'Redis demands it'], 1, 'Which machines must be asked.', 'Divided by player, everybody above me may be anywhere, so each machine must be asked. The price of ranges is that players move between machines when their points change.')
K.quiz('x', 'The quick sums and the nightly sums have agreed to the last click for a month. What do you think?', ['Perfect, both are right', 'Suspicious, because late clicks should make a small difference, so perhaps both share the same source or the same mistake', 'The nightly count can be removed', 'The phones have stopped'], 1, 'Independent ways should differ a little.', 'Late clicks exist every day. If the night never finds one, it may be reading the output of the quick path. Two witnesses who tell the story with the same words have talked to each other.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A site has 432 million clicks per day. How many per second is that on average?', '5000', 'A day has 86,400 seconds.', ['Divide the clicks by the seconds of a day.', '432,000,000 ÷ 86,400.', eq('5,000 per second')], check=5000)
K.calc('e', 'An advertisement gets 1,500 clicks per second. The job writes one row per minute. How many clicks are in one row?', '90000', 'A minute has 60 seconds.', ['All clicks of the minute become one sum.', '1,500 × 60.', eq('90,000 clicks')], check=90000)
K.calc('m', '200,000 advertisements get at least one click in each minute. How many million rows does a day have? (1,440 minutes)', '288', 'Rows per minute times minutes.', ['One row for each advertisement and minute.', '200,000 × 1,440 = 288,000,000.', eq('288 million rows')], check=288)
K.calc('m', 'Server A had 900 answers with an average of 40 ms, server B 100 answers with an average of 240 ms. What is the true average in ms?', '60', 'Add sums and counts, then divide.', ['Sums: 900 × 40 = 36,000 and 100 × 240 = 24,000.', '60,000 ms for 1,000 answers.', eq('60 ms')], check=60)
K.calc('m', '5,000 machines report 400 measurements every 20 seconds. How many points per second arrive?', '100000', 'All points of one round, divided by its length.', ['One round has 5,000 × 400 = 2,000,000 points.', '2,000,000 ÷ 20.', eq('100,000 points per second')], check=100000)
K.calc('h', 'A lag of 24 million events must be gone within 10 minutes, while 60,000 events per second still arrive. How many events per second must the readers manage?', '100000', 'What arrives plus what is left over.', ['10 minutes are 600 seconds.', '24,000,000 ÷ 600 = 40,000 per second for the lag.', eq('60,000 + 40,000 = 100,000')], check=100000)
K.calc('h', 'A count-min sketch shall be wrong by at most 2,000 for 5 million events. The width is 2.718 ÷ ε. How many counters does one row need? Round up.', '6795', 'ε is the allowed share of all events.', ['ε = 2,000 ÷ 5,000,000 = 0.0004.', '2.718 ÷ 0.0004 = 6,795.', eq('6,795 counters')], check=6795)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('sums', 'm', 'Sums with late and repeated clicks',
         '<p>Write <code>sums(clicks, wait)</code>. clicks is a list of <code>(id, happened, arrived)</code> in seconds, in the order of arrival. A click belongs to the minute happened // 60. A minute m is open as long as arrived is at most (m + 1) × 60 + wait. Count each id only once, at its first arrival. Return the pair <code>(live, late)</code>. live is a dictionary from minute to the clicks that came in time. late is a dictionary with the clicks that came after the closing.</p>',
         '''
def sums(clicks, wait):
    # your code here
    return ({}, {})
''', [('sums([("a", 5, 7), ("b", 50, 66), ("b", 50, 68), ("c", 62, 63), ("d", 58, 95)], 10)', ({0: 2, 1: 1}, {0: 1})), ('sums([("a", 59, 70), ("b", 59, 71)], 10)', ({0: 1}, {0: 1})), ('sums([("a", 1, 200), ("a", 1, 201)], 0)', ({}, {0: 1})), ('sums([], 10)', ({}, {}))],
         '''
def sums(clicks, wait):
    live, late, seen = {}, {}, set()
    for name, happened, arrived in clicks:
        if name in seen:
            continue
        seen.add(name)
        minute = happened // 60
        box = live if arrived <= (minute + 1) * 60 + wait else late
        box[minute] = box.get(minute, 0) + 1
    return (live, late)
''', 'Look at the id first, then choose the box.', '<p>The third test is a click that comes late and twice. The id must be remembered for late clicks too, or the correction of the night would charge for it twice. A real job cannot keep all ids for ever. It keeps those of the last hour, and the nightly count sees the whole day.</p>')
K.assign('join', 'm', 'Join what many servers report',
         '<p>Write <code>join(parts)</code>. Each part is the report of one server: <code>{"count": c, "sum": s, "max": m, "boxes": [..]}</code>. The boxes say how many answers took at most 10, 50, 100, 500 and 1000 ms, so each box contains the smaller ones too, and the last one equals count. Return a tuple <code>(average, largest, p95)</code>. The average is rounded to one decimal. p95 is the border of the first box that holds at least 95 percent of all answers. At least one part has a count above 0.</p>',
         '''
def join(parts):
    # your code here
    return (0, 0, 0)
''', [('join([{"count": 900, "sum": 36000, "max": 90, "boxes": [0, 800, 900, 900, 900]}, {"count": 100, "sum": 24000, "max": 700, "boxes": [0, 0, 0, 90, 100]}])', (60.0, 700, 500)), ('join([{"count": 10, "sum": 50, "max": 9, "boxes": [10, 10, 10, 10, 10]}])', (5.0, 9, 10)), ('join([{"count": 0, "sum": 0, "max": 0, "boxes": [0, 0, 0, 0, 0]}, {"count": 4, "sum": 1000, "max": 400, "boxes": [0, 1, 2, 4, 4]}])', (250.0, 400, 500))],
         '''
def join(parts):
    edges = [10, 50, 100, 500, 1000]
    count = sum(p["count"] for p in parts)
    total = sum(p["sum"] for p in parts)
    boxes = [sum(p["boxes"][i] for p in parts) for i in range(5)]
    p95 = next(e for e, n in zip(edges, boxes) if n * 100 >= 95 * count)
    return (round(total / count, 1), max(p["max"] for p in parts), p95)
''', 'Add everything first, and calculate the average and the percentile only at the end.', '<p>In the first test 900 of 1,000 answers are within 100 ms, which is only 90 percent, so the answer is the next border, 500. The average of the two averages would be 140 and not 60. The third test contains a server without any answer. Whoever calculates an average for each server first divides by zero there.</p>')

K.must('Log first', 'The collector appends and says 202. Everything behind the log can stop, restart and catch up.')
K.must('Event time', 'Count by when it happened. Close a window after a wait, and keep late events for the nightly count.')
K.must('Place and sum together', 'One transaction or checkpoint for result and offset. Ids against repeated messages.')
K.must('Can it be joined', 'Yes: count, sum, max, histogram, sketch. No: average, percentile, number of different people.')
K.must('Top list', 'All counts of one key in one place, then ten from each place are enough.')
K.must('Catch up', 'Time = lag ÷ (what readers manage − what arrives).')

T = K.topic(
    slug='sd-case-analytics', topic='sd-case-analytics', step=(2, 'Case studies: systems behind the products', 'sd-i2', 'Four systems that other systems stand on.', 'Advanced to staff'),
    title='Design ad click counting, top lists, metrics and leaderboards', short='Counting at scale', badge='8.10', minutes=160,
    lead='Adding one to a number is easy, until a billion people do it, some of them twice and some of them late. You let a counting job crash three times on a real Postgres and see 1,340 clicks where 1,000 happened, then exactly 1,000. You find a winner that no server reported, watch a storm disappear in an average, and ask a real Redis for place 160,868.',
    desc='design ad click aggregator, click counting, event time, watermark, late events, exactly once aggregation, reconciliation, top k, heavy hitters, trending, count-min sketch, metrics system design, downsampling, rollup, histogram, HyperLogLog, unique users, leaderboard, Redis sorted set, rank',
    summary='Counting at scale: a log as the truth, sums by minute without double counting, top lists, curves that keep what can be joined, and places on a leaderboard.',
    keywords=['ad click aggregation', 'top k', 'metrics', 'leaderboard', 'exactly once', 'watermark', 'HyperLogLog', 'downsampling'],
    recap='<p>Keep the diary, and make every sum so that it can be joined and made again. The quick number steers, and the slow one pays.</p>',
    added='2026-12-25')
