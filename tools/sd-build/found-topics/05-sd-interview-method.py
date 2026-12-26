# Foundations 1.5: the design interview method. Checked against GAO-14-694 (Healthcare.gov, July 2014: task orders issued
# before requirements were settled, the cost of the marketplace system from about 56 million to more than 209 million
# dollars by February 2014), Malte Ubl, "Design Docs at Google" (6 July 2020: context and scope, goals and non goals, the
# design, alternatives considered, cross cutting concerns, lengths) and the PostgreSQL 16 documentation. The time plan and
# the levels are a teaching guide of this course. No company publishes the rubric used here.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-interview-method')
K = Kit()

K.code('estimate', r'''
# Parcel tracking: from parcels a day to the numbers that shape the design.
parcels_a_day = 10_000_000
scans_per_parcel = 12
looks_per_parcel = 4
bytes_per_scan = 200
keep_days = 90
copies = 3
DAY = 86_400

scans = parcels_a_day * scans_per_parcel
looks = parcels_a_day * looks_per_parcel
print(f"scans a day         {scans:>12,}")
print(f"writes a second     {scans / DAY:>12,.0f} on average")
print(f"writes in the peak  {scans / 2 / (4 * 3600):>12,.0f} when half of them come in 4 hours")
print(f"reads a second      {looks / DAY:>12,.0f} on average")
print(f"reads in the peak   {looks / DAY * 5:>12,.0f} at five times the average")
print(f"new data a day      {scans * bytes_per_scan / 1e9:>12,.0f} GB")
print(f"data for {keep_days} days    {scans * bytes_per_scan * keep_days / 1e12:>12,.2f} TB, with {copies} copies "
      f"{scans * bytes_per_scan * keep_days * copies / 1e12:,.1f} TB")
''')

K.code('order', r'''
# Scans of one parcel in the order in which they reach us. One comes twice, and one comes late.
arrivals = [
    ("e1", "08:00", "accepted in Pune"),
    ("e2", "14:10", "left Pune"),
    ("e4", "19:45", "out for delivery"),
    ("e4", "19:45", "out for delivery"),      # the scanner got no answer and sent it again
    ("e5", "20:30", "delivered"),
    ("e3", "18:20", "arrived in Mumbai"),     # this scanner had no network for two hours
]

# The simple way: count every message and let the newest message win.
count, status = 0, None
for event_id, scanned_at, text in arrivals:
    count += 1
    status = text
print("by arrival:  ", count, "scans, status:", status)

# The careful way: one row per event id, and the time of the scan decides.
rows, latest = {}, ("", None)
for event_id, scanned_at, text in arrivals:
    if event_id in rows:
        continue
    rows[event_id] = (scanned_at, text)
    latest = max(latest, (scanned_at, text))
print("by scan time:", len(rows), "scans, status:", latest[1])
''')

K.code('burst', r'''
# A burst of 20,000 scans a second for one minute meets workers that store fewer. The queue holds the rest.
normal, burst_rate, burst_seconds = 4_000, 20_000, 60

for workers in (4_000, 6_000, 10_000):
    longest = (burst_rate - workers) * burst_seconds       # what flows in and does not flow out
    spare = workers - normal                               # what is left to empty the queue afterwards
    end = f"empty after {burst_seconds + longest / spare:.0f} s" if spare > 0 else "never empty again"
    print(f"workers store {workers:>6,}/s: up to {longest:>7,} waiting, "
          f"the last one waits {longest / workers:>3.0f} s, {end}")
''')

SCHEMA = r'''
# The scan table of the parcel service in a real Postgres: a good key, a poor key, and the same scan sent twice.
import json
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres"), autocommit=True)
db.execute("DROP TABLE IF EXISTS scan")
db.execute("""
    CREATE TABLE scan (
        parcel_id  bigint      NOT NULL,
        scanned_at timestamptz NOT NULL,
        event_id   bigint      NOT NULL,
        place      text        NOT NULL,
        status     text        NOT NULL
    )""")
db.execute("""
    INSERT INTO scan
    SELECT p, timestamptz '2026-12-01 08:00+00' + n * interval '3 hours', p * 100 + n, 'depot ' || n, 'moved'
    FROM generate_series(1, 12) n, generate_series(1, 20000) p""")
db.execute("ANALYZE scan")

QUESTION = "SELECT scanned_at, place, status FROM scan WHERE parcel_id = 777 ORDER BY scanned_at DESC"


def look(label):
    plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + QUESTION).fetchone()[0]
    plan = plan if isinstance(plan, list) else json.loads(plan)
    top = plan[0]["Plan"]
    pages = top["Shared Hit Blocks"] + top["Shared Read Blocks"]
    print(f"{label:28s} {top['Actual Rows']:.0f} rows found, {pages:>5,} pages of 8 kB read")


print("rows in the table:", f"{db.execute('SELECT count(*) FROM scan').fetchone()[0]:,}")
look("no key")
db.execute("ALTER TABLE scan ADD PRIMARY KEY (event_id)")
look("key on event_id")
db.execute("ALTER TABLE scan DROP CONSTRAINT scan_pkey")
db.execute("ALTER TABLE scan ADD PRIMARY KEY (parcel_id, scanned_at, event_id)")
look("key starts with parcel_id")

for attempt in (1, 2):
    done = db.execute("""
        INSERT INTO scan VALUES (777, '2026-12-03 09:00+00', 77799, 'depot 13', 'delivered')
        ON CONFLICT DO NOTHING""")
    print(f"attempt {attempt} to store event 77799: {done.rowcount} row added")
'''

CLAR = '''Design interview, first five minutes            system: ______________________

Users          who uses it, how many, from where
Functions      1.                    2.                    3.
Not now        things we agreed to leave out
Load           writes a second (average, peak)      reads a second (average, peak)
Data           size of one item, how long we keep it
Speed          which action must be fast, and how fast at the 95th percentile
Availability   which action must never be down, which one may be
Correctness    what must never happen
               what may be a few seconds old
Assumptions    every number nobody gave me, marked with (a)'''

DOC = '''Title, authors, date, status (draft, agreed, replaced by ...)

1. Context and scope      what exists today and why we touch it, half a page
2. Goals                  three to five, each with a number
   Non goals              things one could expect here, and that we leave out on purpose
3. The design             the picture, then one request walked through it
   API                    only the calls that matter for the decision
   Data                   what is stored, the key, how long
4. Alternatives           each with the reason why it lost
5. Concerns that cut across    security, privacy, monitoring, cost
6. Rollout                steps, how to go back, what we watch
7. Open questions         each with a name and a date'''

K.lesson('clarify', 'Clarify before you draw', f'''
<h3>The architect who asked about the piano</h3>
<p>A family goes to an architect and says that they want a house with four rooms. A poor architect takes a pencil and draws four rooms. A good one puts the pencil away. She asks who will live there, and learns about a grandfather who cannot climb stairs. She asks what happens on a normal Sunday, and learns about a piano and eleven cousins. She asks what they can spend. After ten minutes she knows that it will be a house on one floor with one very large room, and nobody has drawn a line yet.</p>
<p>A design interview is this visit, squeezed into 45 minutes. The interviewer is the family, and the sentence about the four rooms is something like &ldquo;design a system that tracks parcels&rdquo;. It is short on purpose. The first thing being observed is whether you notice how much is missing. The comparison ends at one point. The family really does not know its future house, while the interviewer has seen this problem many times and will steer you. So listen to small hints. When an interviewer says &ldquo;you may assume that this part exists&rdquo;, he is saving you time.</p>
<h3>What this conversation is for</h3>
<p>Many people prepare for it as if it were an exam with right answers. They learn the design of a famous photo app by heart and hope that it will be asked. This fails for a simple reason. There is no single right design, and the interviewer knows the famous one as well as you do. What he wants to find out is how you work when a problem is unclear: whether you ask, whether you can calculate, whether you can explain a choice and whether you change your mind when a fact changes. These are the things a colleague needs in every week of real work.</p>
<p>So we do not learn designs in this chapter. We learn an order of steps that brings you from an unclear sentence to a design you can defend. There are seven of them.</p>
<ol><li><b>Clarify.</b> Find out what is wanted, how much of it, and what is left out.</li>
<li><b>Estimate.</b> Turn users into requests per second and bytes, as far as it changes the design.</li>
<li><b>API.</b> Write the few calls between the clients and the system.</li>
<li><b>Data.</b> Say what is stored and by which key it is found.</li>
<li><b>Sketch.</b> Draw the boxes and walk one request through them.</li>
<li><b>Deep dive.</b> Take the hardest part and solve it properly.</li>
<li><b>Wrap up.</b> Name the risks, what you would watch and what comes next.</li></ol>
<p>The order is not a matter of taste. Each step uses the result of the one before. You cannot estimate before you know what is counted. You cannot choose a key before you know the question that the API asks. If you draw first, you must guess all of this, and each guess can turn out to be wrong after twenty minutes. That is the reason the method exists.</p>
<h3>The questions that change the drawing</h3>
<p>You have about five minutes for this step, so you cannot ask everything. Ask only questions whose answer would change your design. Whether the button is blue does not matter. Whether two people may edit the same thing at the same time matters a great deal.</p>
<p>Five groups cover nearly every system. First the users: who they are, how many, and in how many countries. Then the functions: the two or three things that the system must do. Then the load: how often people read and how often they write. Then the qualities from the last chapter: speed, availability and what must never happen. And at last the border: what we leave out today. Offer an answer with each question. &ldquo;I would leave payment out and concentrate on tracking, is that fine for you&rdquo; is much better than &ldquo;what should I leave out&rdquo;. It shows judgement, and it can be answered with one word.</p>
<h3>Parcels, as a conversation</h3>
<p>We will follow one example through the whole chapter. The task is: design a system that tracks parcels. Here is how the first minutes might go.</p>
<p>You ask who uses it. The answer is that couriers and depots scan parcels, and customers look at the state of their own parcel. So there are two kinds of users with opposite habits. You ask how many. Ten million parcels per day, in one country. You ask how often a parcel is scanned. The interviewer smiles and says that you may assume something. You say that a parcel passes perhaps six buildings and is scanned on the way in and out, so about twelve times. Say it aloud and write it down with a small mark for &ldquo;assumed&rdquo;.</p>
<p>Now the qualities. You ask how old the state may be when a customer looks. Up to a minute is fine. You ask whether a scan may be lost. Never, because the company pays for lost parcels and needs the proof. You ask whether a scanner is always connected. No, in some cellars there is no network. This short answer will become the most interesting part of the design, and we got it only because we asked how the device lives.</p>
<p>At last the border. You propose to leave out the planning of routes, the prices and the messages to the customer. You repeat it in two sentences: ten million parcels per day, twelve scans each, no scan is lost, customers see their parcel within a minute, one country. The interviewer nods. Four minutes have gone.</p>
{tmpl('notes for the first five minutes', CLAR)}
<h3>What happens without this step</h3>
<p>In an interview the damage is a wrong drawing. In real projects it is money. The best documented case in public is the same website that we met in the last chapter.</p>
{story('Building HealthCare.gov before it was decided what to build', 'September 2011 to February 2014, reported in July 2014', '<p>The American accounting office looked into the contracts for the federal health insurance marketplace. It found that work had been ordered in September 2011, before the main requirements were settled, because the time was short. The requirements went on changing while the system was being built, and some design work that was already finished had to be done again. The cost of the central marketplace system rose from about 56 million dollars to more than 209 million by February 2014.</p>', 'https://www.gao.gov/assets/gao-14-694.pdf')}
<p>Nobody there was lazy or stupid. They had a fixed date, and starting early felt like the responsible thing to do. The same feeling will push you in the interview. A silent minute without a drawing feels like a lost minute. It is the cheapest minute of the whole hour.</p>
<h3>Two ways to do it badly</h3>
<p>The first is not to ask at all. The second is to go on asking for twenty minutes, because questions are safer than decisions. If the interviewer answers &ldquo;what do you think&rdquo; for the second time, he is telling you to decide. Then say an assumption, mark it and go on. An assumption that is spoken aloud can be corrected by the other person in two seconds. A silent one is found only when it hurts.</p>
<p>Some people believe that asking makes them look as if they did not know the answer. It is the opposite. A person who has built real systems has been hurt by unclear wishes, and the first question gives that experience away.</p>
<p>If you keep one thing from this lesson: no drawing before you can repeat the task in two sentences, with numbers and with a list of what is left out.</p>
{see('system-design', 'sd-requirements', 'Requirements, availability and scalability', 'How to turn words such as fast and reliable into numbers that can be checked.')}
''', kw=['interview', 'clarify', 'scope', 'requirements', 'assumption', 'method', 'parcel tracking'])

K.lesson('estimate', 'Estimate only what changes the design', f'''
<h3>Packing for a journey</h3>
<p>Someone who packs for a trip does not weigh each sock. She asks two things: how many days, and is it cold there. After that she knows whether she needs a small bag or a large suitcase. The exact weight interests nobody except at the airport, where there is a limit of 23 kilograms. Close to that limit it is worth getting out the scales.</p>
<p>Estimating in a design is the same. The days and the weather are users and habits. The bag is the kind of architecture. The scales are an exact calculation, and you need it only where you come close to a limit, such as the largest load that one database can bear. The difference is that a wrong bag shows itself on the same day, while a wrong guess about storage shows itself after a year. That is why we write our assumptions down.</p>
<h3>Why a calculation at all</h3>
<p>Without numbers every design sounds reasonable. One person says that we need a cache, another that we need twenty servers and a third that we must split the database. Each has read about a company where it was true. Nobody can win such a discussion, because nobody says how big the thing is. One minute of arithmetic ends it.</p>
<p>And without a purpose the arithmetic is worthless too. Many candidates spend ten minutes on exact figures, get 41.67 terabytes, write it on the board and never look at it again. The interviewer waits. So before each calculation, say what you want to learn from it. There are only four things worth learning: whether one machine is enough, whether reads or writes are the problem, whether the data fits on one disk, and whether the peak is far above the average.</p>
<h3>The parcels in round numbers</h3>
<p>Take the numbers from the conversation. Ten million parcels per day and twelve scans each give 120 million scans per day. A day has 86,400 seconds, and for this purpose 100,000 is close enough. 120 million ÷ 100,000 = 1,200 writes per second. The exact value is 1,389, so our quick way is 14 percent too low, and that does not matter for any decision.</p>
<p>But parcels do not arrive evenly. The large depots sort in the evening. Say that half of all scans come within four hours. That is 60 million in 14,400 seconds, about 4,200 per second. This is the number that we design for, and it is three times the average. If we had stopped at the average, the system would fail every evening at the same hour.</p>
<p>Now the reads. A customer looks at a parcel perhaps four times, so 40 million looks per day, or about 460 per second. If the busiest time is five times the average, that is 2,300. So we have more writes than reads. That is unusual. Most of the famous examples, the photo app and the news feed, are read far more than they are written. A person who has learned one of those by heart would now propose a large cache, and it would solve a problem that we do not have.</p>
<p>Last the size. One scan has a parcel number, a time, a place and a state. 200 bytes are generous. 120 million × 200 bytes = 24 gigabytes per day. If we keep them for 90 days, that is 2.16 terabytes, and with three copies 6.5 terabytes. It fits on the disks of ordinary machines.</p>
{run('estimate')}
<p>The program does the same calculation without rounding. The third line is the important one, 4,167 writes per second in the peak, against 2,315 reads. The last line says that the data for three months is a matter of a few terabytes. Now play with an assumption. If scans_per_parcel is 24, the write numbers and the storage double and the reads stay as they are. If keep_days is 3,650, because a law asks for ten years, the data grows to 87.6 terabytes, 263 with copies, and then old scans must move to cheaper storage. This is what an estimate is good for. It shows which assumption the design hangs on, and that is the one to ask about.</p>
<h3>Comparing with what a machine can do</h3>
<p>A number alone says nothing. 4,167 per second becomes a statement only when you know what one machine can do. In the chapter on numbers we measured a small Postgres on a machine with four processor cores. It answered about 90,000 simple reads per second. Our 2,300 reads are a small part of that. So the reads need no cache. We say that aloud, because leaving out a box with a reason is as good as adding one with a reason.</p>
<p>Writes cost more than reads, because each must be safe on the disk before the database says yes. We have not measured them, so we say honestly that 4,200 per second on one strong machine is probably possible if many scans are written in one step, that we would test it, and that a machine at its limit every evening is not a comfortable thought. We mark this place as a candidate for the deep dive.</p>
{note('End each estimate with the word so. 2,300 reads per second, so no cache. 6.5 terabytes, so no splitting for the sake of size. Without this last word the calculation was only an exercise.', 'tip')}
<h3>How far you may be wrong</h3>
<p>Your assumptions can easily be wrong by a factor of two. That sounds terrible and is harmless in most cases. If one machine can do 90,000 reads and you need between 1,000 and 5,000, the decision is the same at both ends. Only if your number is close to a limit does the factor matter, and then you have learned where to measure. So for each result ask yourself whether the decision would change if it were twice as large. If not, go on.</p>
<p>There are two mistakes that no rounding forgives. One is to mix up bits and bytes, a factor of 8. The other is to lose three zeros, a factor of 1,000. Say the units aloud with each step, for example million times bytes is megabytes. If a small company suddenly needs petabytes, it is nearly always one of these two.</p>
{field('estimates at work', [
    ['A new product has no users yet, so nobody has numbers', 'Take a number from a similar product or from paper, say how sure you are, and plan to measure in the first week'],
    ['The estimate says one machine is enough, but the team wants ten', 'Ask what the other nine are for. Survival of a failure is a good reason for two or three'],
    ['The real load is ten times the estimate', 'Look at which assumption was wrong. Often it is a program that asks every second, and not a person'],
    ['Finance asks for the cost of the next year', 'Use the same sheet: bytes stored, bytes sent and machines, each with a price']])}
<h3>The wrong idea that exactness impresses</h3>
<p>People write 1,388.89 because it looks careful. But the twelve scans were a guess, and a result cannot be more exact than its weakest part. Whoever writes 1,388.89 shows that he has not thought about this. Say &ldquo;about 1,400 per second, and three times that in the evening&rdquo;. It is easier to remember, and it is more honest.</p>
<p>What stays: calculate average, peak and size with round numbers, compare each with what one machine can do, and finish with a decision.</p>
{see('system-design', 'sd-numbers', 'Numbers and estimation', 'The latency table, powers of ten, percentiles and what we measured on one machine.')}
''', kw=['estimation', 'peak', 'average', 'QPS', 'storage', 'read heavy', 'write heavy', 'back of the envelope'])

K.lesson('apidata', 'The API and the data', f'''
<h3>The counter and the shelves</h3>
<p>An old hardware shop has a counter, and behind it a room full of shelves. Customers never see the shelves. They say &ldquo;six screws of this size&rdquo;, and the shopkeeper brings them. Two things decide whether the shop is quick. At the counter there must be a small number of clear requests. And the shelves must be sorted in the way in which people ask. If customers ask by size and the shelves are sorted by the date of delivery, the shopkeeper walks past every box for every customer.</p>
<p>The counter is the API, the list of calls that the outside world may make. The shelves are the data model, that is, what is stored and how it is found. The way in which people ask is called an access pattern. The image shows why both belong in one lesson. You cannot sort the shelves before you know the questions at the counter. It fails in one respect. A shopkeeper can carry the boxes to new places on a quiet Sunday. A table with ten billion rows is moved over weeks, while the shop stays open.</p>
<h3>Three calls are enough</h3>
<p>Go back to the functions and turn each of them into a call. A scanner reports a scan. A customer reads the story of a parcel. That is all for our task. Write the calls down with their most important fields.</p>
{cfg('the calls of the parcel service', """POST /v1/scans
{"scans": [{"event_id": "9f1c...", "parcel_id": 777, "scanned_at": "2026-12-01T18:20:00Z",
            "depot": "Mumbai 3", "status": "arrived"}]}
202 Accepted

GET /v1/parcels/777
200 OK
{"parcel_id": 777, "status": "arrived", "updated_at": "2026-12-01T18:20:00Z"}

GET /v1/parcels/777/scans?limit=20&before=2026-12-01T18:20:00Z
200 OK
{"scans": [...], "next_before": "2026-12-01T08:00:00Z"}""", None, 'text')}
<p>Each small detail here is an answer to something we heard. The first call takes a list of scans, because a device that was in a cellar has thirty of them to send, and thirty connections would be a waste. Each scan has its own event_id, made by the scanner. When the answer gets lost and the device sends the scan again, we can recognise it. And it carries scanned_at, the time on the device, because the time at which the message arrives may be two hours later.</p>
<p>The answer is 202 Accepted and not 201 Created. The status 202 means that the request has been taken and will be processed. We promise that the scan is safe, and we do not promise that customers can see it already. They have agreed to wait up to a minute, so we may use that freedom. The last call returns only 20 scans and says how to get more. A parcel has twelve scans, but one day someone will test with a parcel that has a hundred thousand, and a call without a limit would bring the server down.</p>
<h3>What to leave out</h3>
<p>Candidates like to spend time on names, on versions, on error codes and on the choice between REST and gRPC. Two or three calls in five minutes are enough. Mention in one sentence who may call. A scanner proves itself with a key of the company, and a customer needs the parcel number and perhaps the postal code, because otherwise anyone could try numbers in order and read where strangers live. That sentence shows more experience than ten well formed calls.</p>
<h3>From the questions to the key</h3>
<p>Now the shelves. We write down the access patterns first. One: store a scan. Two: give me the scans of one parcel, the newest first. Three: once per day, delete everything older than 90 days. There is no question such as &ldquo;all parcels in Mumbai&rdquo;. If somebody needs it, we add it later in another place.</p>
<p>Each scan becomes a row. The most important decision is the key, because a database keeps an index sorted by it, and a sorted index can jump to a place. If the key begins with the parcel number, all scans of one parcel are neighbours in the index, and within them we sort by time. If the key is only the event_id, then the scans of one parcel are scattered, and the question of the customer does not fit the order at all.</p>
<p>We can count what this means. The next program creates a table with 240,000 scans of 20,000 parcels in a real Postgres. Then it asks for the twelve scans of parcel 777 three times: without a key, with a key on event_id, and with a key that starts with parcel_id. It does not measure time, which would be different on each machine. It counts how many pages of 8 kilobytes the database had to look at. Finally it stores the same event twice.</p>
{real('schema', SCHEMA, {9: 'One row for each scan. No row is ever changed.', 26: 'Postgres tells us how it found the rows and how many pages it touched.', 36: 'A key that is unique, but does not help with our question.', 39: 'Parcel first, then the time, then the event to tell two scans apart.', 45: 'If the key exists already, do nothing and do not fail.'},
       why='It counts the pages that a real Postgres reads for one question under three different keys.', needs=('pg',))}
<p>Look at the first two results. They are the same, 2,057 pages, which is the whole table. The key on event_id is a perfectly good key and does nothing for this question, because we do not ask by event. The third line needs 18 pages. The twelve scans were written at different times, so they lie on twelve different pages, and the rest are pages of the index and a little bookkeeping. With ten times as many parcels, the first two numbers would be ten times larger and the third would hardly move. This is the difference between a system that slows down as it grows and one that does not.</p>
<p>The last two lines are as valuable. The first attempt added one row and the second none. The repeated message did no harm, because the same scan has the same key. An operation that can be repeated without a further effect is called idempotent. We got it for free by choosing the key well.</p>
<h3>Which database</h3>
<p>Only now do we speak about products. Our rows are simple, they are only added, and they are found by one key. Many databases can do that. A relational one such as Postgres is enough for 2 terabytes, and most teams know it. A wide column store such as Cassandra is made for very many writes that are found by one key, and it spreads them over machines by itself. We take Postgres, since our numbers do not force us to anything else. We say at which point we would change our mind: if the writes grew ten times.</p>
{table(['If the main question is', 'Think first of', 'Because'], [
    ['Changes that touch several things and must be exact', 'A relational database', 'Transactions and constraints'],
    ['Very many writes, found by one key', 'A wide column or key value store', 'It spreads the keys over machines'],
    ['Words inside texts', 'A search index beside the main database', 'It stores for each word where it occurs'],
    ['Large files', 'Object storage', 'Cheap, and the database stays small'],
    ['Sums over millions of rows', 'A column store', 'It reads only the columns it needs']])}
<p>To choose in words: begin with a relational database and look for a reason to leave it. The reason must be one of your numbers or one of your questions. &ldquo;It scales&rdquo; is not a reason as long as you have not said how far you need to go.</p>
<h3>Deleting is part of the model</h3>
<p>We promised to delete after 90 days. That is 120 million rows each day. Deleting them one by one is as much work as writing them, at the same time as new ones arrive. So we divide the table into one part per day, which is called partitioning by time. Throwing away the part for the oldest day takes a moment, however many rows it has. There is a price. In Postgres the key must contain the column by which we divide, and a question for one parcel must look into several days. Parcels rarely live longer than a week, so the app asks for the last few parts first.</p>
<p>People often believe that the data model is a detail for later, and that the boxes are the design. It is the other way round. You can replace a cache in a week. The key of a table with ten billion rows stays with you for years.</p>
<p>In short: write the few calls, list the questions they ask, and choose the key so that each question reads only what it needs.</p>
{see('system-design', 'sd-data-models', 'Choosing a data model', 'Relational, document, wide column and graph stores, and what each is good at.')}
''', kw=['API', 'access pattern', 'primary key', 'idempotent', 'event id', 'pagination', 'partitioning', 'Postgres', '202 Accepted'])

K.lesson('sketch', 'The sketch and one request through it', f'''
<h3>Drawing the way to the station</h3>
<p>A stranger asks you for the way to the station, and you draw a small map on a napkin. You draw the church, the bridge and the station. You leave out forty side streets. Then you do the thing that really helps. You put your finger on the map and say: you are here, now you go to the church, there you turn left, and then you see the bridge. While your finger moves, you notice that you forgot the river.</p>
<p>The sketch of a system is such a napkin. The landmarks are the boxes, the streets are the arrows, and your finger is one request on its way. The forty side streets are the logs, the tests and the name service. They exist, and they do not belong on the first drawing. One thing is different from the napkin. The stranger only has to arrive. Your listener will ask what happens when the bridge is closed, and we come to that in the deep dive.</p>
<h3>Why a drawing alone is not enough</h3>
<p>Many candidates draw quickly. After three minutes there are fifteen boxes with the names of products, connected by lines without direction. It looks like a real architecture. Then the interviewer asks what happens when a customer opens the page, and the candidate needs a long time to find a way through his own drawing. The boxes were collected and not derived.</p>
<p>So we work the other way round. We begin with the smallest thing that can do the job: a client, one server and one database. Then we look at our requirements one by one, and we add a box only when a requirement is not met without it. Each box thus has a birth certificate, a number or a sentence from the first five minutes.</p>
<h3>Letting the parcel system grow</h3>
<p>Client, app server, database. First requirement: customers must always be able to look. With one app server each crash is an outage. So we take three servers behind a load balancer. They keep nothing in their memory, as we have learned in the last chapter.</p>
<p>Second requirement: no scan may be lost. If the database is being restarted for a minute, the scanners cannot store anything. The devices could keep the scans, but some are switched off at the end of the shift. So we put a queue between them. A queue is a store that accepts messages quickly, keeps them safely on several machines and hands them on in its own time. The app server writes the scan into the queue and only then says 202. A group of workers takes scans from the queue, a few hundred at a time, and writes them into the database in one step. This also solves the question of the many writes that we marked in the estimate. A few hundred rows in one step cost much less than a few hundred separate steps.</p>
<p>Third requirement: the database holds the proof, so it must survive a broken machine. We add a second copy, called a replica, that follows the first and can take over. It can also answer the customers who look, since up to a minute of delay is allowed.</p>
<p>Now we stop. We go through the list and see that each requirement is covered. There is no cache, because 2,300 reads per second do not need one. There is no CDN, because we serve small private answers and not pictures. We say both aloud.</p>
{cfg('the sketch of the parcel service', """scanner  --POST /v1/scans-->  load balancer --> app servers (3, stateless)
                                                     |
                                                     v
                                               queue (kept on 3 machines)
                                                     |
                                                     v
                                               workers (write in groups)
                                                     |
                                                     v
                                               database, one part per day
                                                     |  copies
                                                     v
customer --GET /v1/parcels-->  load balancer --> app servers --> replica""", None, 'text')}
<h3>The finger on the map</h3>
<p>Now walk through it, first with a scan. A courier in Mumbai scans parcel 777. The device gives the scan the number e3 and the time 18:20. It has no network and keeps the scan. At 20:35 it is connected again and sends a list with one scan. The load balancer picks a server. The server checks the key of the device and the form of the message and puts it into the queue. The queue confirms that two more machines have it. The server answers 202, and the device may forget the scan. A worker takes it with 300 others and writes them. The row for 18:20 lands between its neighbours, because the key is sorted by the time of the scan. The replica follows a moment later.</p>
<p>Then with a customer. She opens the app at nine in the evening and asks for parcel 777. The server asks the replica for the newest row in the order of scan time and gets &ldquo;delivered&rdquo;, from the scan of 20:30. The answer is there after a few milliseconds of work. She does not notice that any of this exists.</p>
<p>While you tell this, you check yourself. In our case the finger finds two weak points. A message may come twice, when the 202 gets lost. And it may come late. The first was solved by the key, and the second we will examine in the next lesson.</p>
<h3>Under the drawing</h3>
<p>An arrow hides many decisions. You should be able to say three things about each one: who begins the conversation, whether the sender waits for the answer, and what happens if no answer comes. For the arrow into the queue: the app begins, it waits, and if there is no confirmation it tells the device to try again. For the arrow out of the queue: the worker begins and takes as much as it can carry. If it dies after writing and before confirming, the queue gives the same scans to another worker, and they are written twice. Again the key saves us. If you see that each arrow with a repeat meets a receiver that can bear repeats, the system is sound.</p>
<p>Look for boxes that exist once. In our drawing the load balancer, the queue and the first database look like single boxes. In truth each stands for a small group with its own way to take over. Say so, or the listener must assume that you forgot it.</p>
<h3>What a box costs</h3>
<p>Every box is something that can fail, that must be updated, watched and paid for, and that somebody must understand at three in the morning. The queue is worth it here, because losing scans costs money. In a small shop with twenty orders per hour it would be nonsense. There the app writes directly into the database, and if this fails the customer presses the button again. You can recognise too many boxes by a simple test. Cover one with your hand and ask which requirement is now broken. If none is, take it away.</p>
{field('drawings that others must read', [
    ['The picture shows only names of products', 'Write what each box does, with the product in small letters below'],
    ['Lines without arrows', 'Draw the direction of the request, and mark where the sender does not wait'],
    ['One box is called the backend', 'Split it only as far as different parts scale or fail in different ways'],
    ['The picture on the wiki is two years old', 'Keep it beside the code and change it in the same step as the system']])}
<h3>More boxes do not mean more experience</h3>
<p>Beginners add boxes in order to show what they know. Experienced people take pride in the boxes they could leave out, because they have been called at night for each of them. If you know a technology and do not need it, one sentence is enough: &ldquo;we could put a cache here, and at this load I would not&rdquo;. That shows the knowledge and the judgement together.</p>
<p>The heart of it: start with three boxes, add one only when a requirement forces you, and let one request walk through the finished drawing.</p>
{see('system-design', 'sd-queues', 'Queues and async work', 'What a queue promises, what happens to messages that fail again and again, and when not to use one.')}
''', kw=['high level design', 'sketch', 'queue', 'replica', 'load balancer', 'worker', 'request flow', 'boxes and arrows'])

K.lesson('deep', 'The deep dive', f'''
<h3>The doctor and the one organ</h3>
<p>A person comes to a doctor and says that he is always tired. The doctor asks a few questions, listens to the heart, looks at the skin and measures the blood pressure. This takes ten minutes, and it touches everything a little. Then she stops being general. The blood values point at the thyroid, so she examines that one organ thoroughly. She does not examine all organs in the same depth. There is no time, and it would not help the patient.</p>
<p>The sketch was the general examination. The deep dive is the organ. You choose one part of the design, sometimes two, and treat it as if you had to build it on Monday. Choosing is the greater part of the art. The picture has a gap, though. The doctor is led by a complaint. In a design nothing hurts yet, and you must find out yourself where it would.</p>
<h3>Why depth is asked for</h3>
<p>Until now a well read person could have done everything without ever running a system. Boxes can be learned from books. The questions that come next cannot: what happens if this machine dies between these two steps, which of the two messages wins, how long until the queue is empty again. That is why this part gets the most time in most interviews, and why in real reviews the same half page of a document gets most of the comments.</p>
<h3>Finding the place</h3>
<p>There are three good ways to choose. The first is load. Compare each box with what one machine can do, and take the one that is furthest beyond it. The second is damage. Ask which mistake would hurt the company the most. The third is what you were told. If the interviewer has asked twice about scanners without a network, that is where he wants to go.</p>
<p>The animation does the first way for you. It compares app servers, cache and database with one machine of each kind. Start with the news feed, a system with 60,000 reads and 2,000 writes per second, and watch which bar crosses the dashed line. Then choose the chat with its 30,000 writes. After that, set the share of the cache to 0 for the feed.</p>
{viz('sdivdeep')}
<p>In the feed the app servers carry 62,000 requests and need 21 machines. That looks dramatic and is easy, because stateless servers can simply be added. The database gets only 6,000 reads that missed the cache and 2,000 writes, 0.4 of what one can do. In the chat it gets 3,000 reads and 30,000 writes, which is 1.65 times one machine. No cache can take writes away, so there the splitting of the data is the subject. And the feed without a cache puts 62,000 on the database, 3.1 times one machine. So for a feed the honest deep dive is the cache, and what happens on the day it is empty.</p>
<p>Now type in our parcels: 2,300 reads, 4,200 writes and a cache share of 0. Nothing is even close to one machine except the app servers, which need three. So load is not the subject here, and we use the second way. The greatest damage is a wrong or lost scan. We dive into late and repeated messages, and into the evening burst.</p>
<h3>Late and twice</h3>
<p>A scan is written down on a device and travels to us. On the way two things can go wrong. The answer can get lost, and the device sends the scan again. Or the device has no network, and the scan comes hours later, after others that happened afterwards. So the order in which messages arrive is not the order in which things happened.</p>
<p>Think of postcards from a friend who is travelling. The card from Goa was posted on Monday and arrives on Friday. The card from Delhi was posted on Wednesday and arrives on Thursday. If you believe the latest card in your letter box, your friend is in Goa. If you read the date that he wrote on it, he is in Delhi.</p>
<p>Do it by hand with parcel 777. Five things happened: accepted at 08:00, left Pune at 14:10, arrived in Mumbai at 18:20, out for delivery at 19:45, delivered at 20:30. The scan from Mumbai comes last, because that depot had no network. And the scan of 19:45 comes twice. A simple program that counts messages and believes the last one says: 6 scans, arrived in Mumbai. The customer has the parcel in her hands and reads that it is in a depot.</p>
{run('order')}
<p>The first line of the output is exactly this wrong answer. The second comes from two small rules. An event id that is known already is skipped, so there are 5 scans. And the state is taken from the latest time of scanning and not from the latest message, so it is delivered. Try to move the line with e3 to the top. The first answer changes to delivered with 6 scans, the second stays as it was. That is what we want: a result that does not depend on the luck of the network.</p>
<p>A senior listener will ask one more thing here. The time comes from the clock of the device, and clocks can be wrong. A device that is a day ahead would win against all others. There are several answers. The server can refuse times that lie in the future. It can store both times, the one of the device and the one of arrival, and mark rows where they are far apart. And a parcel that was delivered should not go back to a depot without a person looking at it, so the steps themselves have an order that we can check. You need not build all of it. You should know that it exists.</p>
<h3>The evening burst</h3>
<p>The second subject is the queue. In the peak we have about 4,000 scans per second. Now a large region was without network, and when it comes back, all devices send at once: 20,000 per second for one minute. The queue takes them. The question is how long customers see old data.</p>
<p>It is the calculation of a bathtub. What flows in faster than it flows out stays in the tub. If the workers can store 6,000 per second, the tub fills by 14,000 per second, and after 60 seconds 840,000 scans are waiting. The last of them must wait 840,000 ÷ 6,000 = 140 seconds. We had promised one minute. After the burst the normal 4,000 go on arriving, so only 2,000 per second are left for emptying the tub. That takes 840,000 ÷ 2,000 = 420 seconds more.</p>
{run('burst')}
<p>The three lines show three sizes of the worker group. With 4,000 per second there is just enough for a normal evening, and nothing left over. 960,000 scans are waiting after the burst, and the number does not fall as long as the evening lasts. That is an important lesson. A system that is just big enough never recovers from a burst. With 6,000 the last scan waits 140 seconds, too long for our promise, and after 480 seconds in all it is over. With 10,000 the longest wait is 60 seconds and all is calm after 160. So we need 10,000 per second for a short time, two and a half times the normal peak, or we go back to the customer and agree on three minutes for such days. Both are good answers. A design without this calculation has none.</p>
{fx('Emptying a queue', '<p>time to empty = waiting messages ÷ (rate of the workers − rate of new messages). If the two rates are equal, the queue never becomes empty.</p>')}
<h3>How to tell it</h3>
<p>Go through it in five moves. Name the problem with a small example. Name two or three ways to solve it. Choose one and say why, with a number. Say what your choice costs. Say how you would notice that it goes wrong. For our burst: the signal is the age of the oldest message in the queue. When it passes 30 seconds, somebody should know. This is better than the number of messages, since 100,000 waiting messages may be ten seconds or ten minutes of work.</p>
<p>If you do not know something, say it and reason from what you do know. &ldquo;I have not run this database, but any store that keeps its index sorted must do more work for random keys than for growing ones, so I would measure this&rdquo; is a strong answer. An invented fact is easy to recognise, and after it nothing else you say is believed.</p>
<h3>Depth is not the same as detail</h3>
<p>Some people take the deep dive for a list of settings. They recite the parameters of a message system for ten minutes. That is detail without a question. Depth means following one question down until you meet a hard limit or a real decision: we cannot be both as fresh and as cheap as we want, so we choose. If your deep dive has no choice in it, you are probably reciting.</p>
<p>Keep this: go deep where the load or the damage is greatest, use a small example with numbers, and end with a choice, its price and the signal that tells you when it fails.</p>
{see('system-design', 'sd-delivery', 'Delivery guarantees', 'At least once, exactly once effects, the outbox and inbox patterns.')}
''', kw=['deep dive', 'bottleneck', 'out of order', 'duplicate', 'event time', 'queue', 'backlog', 'burst', 'trade off'])

K.lesson('wrap', 'Wrap up, and the same method at work', f'''
<h3>Handing over the ward</h3>
<p>When a nurse finishes the night, she does not simply go home. She stands at the board with the colleague who takes over and says three things. This is the state of each patient. This one worries me, and here is why. Look at his temperature at nine. It takes four minutes, and it is often the most important talk of the day.</p>
<p>The end of a design is such a handover. The state is your summary, the worry is the risk you know about, and the temperature is what must be watched. The interviewer is the colleague who will have to live with your design. A difference is that the nurse can be asked again tomorrow. In the interview your last three minutes are what remains in the notes.</p>
<h3>Why the end is so often lost</h3>
<p>Most people run out of time. They are deep in an interesting detail when the interviewer says that there are two minutes left, and they end in the middle of a sentence. Everything they did well is now twenty minutes old. And one question stays open: whether they know the weak points of their own design or have not seen them. So keep an eye on the clock and stop the deep dive about four minutes before the end, even if it is just getting interesting.</p>
<h3>Four minutes for the parcels</h3>
<p>The first part is one sentence for each promise. Scans go through a queue that is kept on three machines, so none is lost. Repeated and late scans do no harm, because of the key and the time of the scan. Customers read from a replica and see a change within a minute, also after a burst, if the workers can store 10,000 per second.</p>
<p>The second part is the honest one. The first database is the place through which every write goes. Up to a few times today&rsquo;s load it can be made larger, and after that we would split it by parcel number. Clocks of the devices may be wrong, and we have only a simple protection. And we have not measured how many rows per second our workers really store.</p>
<p>The third part is what we would watch. Three signals are enough: the age of the oldest message in the queue, the share of customer requests that are answered well within 300 ms, and the delay of the replica. For each say at which value a person should be woken.</p>
<p>The last part is the way into production. We do not switch over ten million parcels in one night. For some weeks the old system and the new one both receive the scans of a single region, and a program compares the results every night. When they agree, the next region follows. If something breaks, we go back to the old one, which was never switched off. This part is often left out by people who have built only on paper, and it is the first thing asked by those who have built for real.</p>
{note('You do not become weaker by naming the weak points of your design. The listener has seen them already and is waiting to learn whether you have.', 'tip')}
<h3>The document that does the same work</h3>
<p>Outside of interviews nobody designs a system in 45 minutes at a whiteboard. But the method stays the same, and it has a written form, the design document. It is a text of a few pages that is written before the code. Others read it and write their objections in the margin while a change costs only a sentence.</p>
<p>Malte Ubl has described how it is done at Google. The document begins with the context and the scope. Then come the goals and the non goals. A non goal is a thing that could well have been a goal and was left out on purpose. &ldquo;The system should not crash&rdquo; is not a non goal, since nobody would want the opposite. Then comes the design itself, with a picture of the system among its neighbours, the main interfaces and the data. After that the alternatives that were considered, each with the reason why it was not chosen. And at the end the concerns that touch everything, such as security, privacy and observation.</p>
{story('Design documents at Google', '6 July 2020, by Malte Ubl', '<p>He calls the alternatives one of the most important parts, since they show why the chosen way fits the goals best and answer the question that every reader will have. For a larger project he names 10 to 20 pages as a good length, and for a small change a mini document of one to three pages. And he says clearly when not to write one. If the solution is obvious and there is nothing to weigh, the document would only be a manual for the code, and it is better to write the code.</p>', 'https://www.industrialempathy.com/posts/design-docs-at-google/')}
<p>Compare the parts with our seven steps. Clarify became context, goals and non goals. Estimate, API, data and sketch became the design. The deep dive became the part on alternatives. The wrap up became the concerns, the rollout and the open questions. If you practise the method for interviews, you practise a part of your real work. The reverse is true as well. Someone who writes design documents regularly needs little preparation.</p>
{tmpl('a design document', DOC)}
<h3>A filled in line and an empty line</h3>
<p>The part about alternatives is where most documents are weak. Here is an empty one: we also looked at Cassandra, but Postgres fits better. Nobody can object to it, and nobody can learn from it. And here is a useful one: Cassandra would spread the writes over many machines without our help. We expect 4,200 writes per second, which one Postgres should be able to store in groups, and nobody in the team has run Cassandra before. If the load goes beyond 20,000 per second, we will look at this again. Now a reader can disagree with a number, and in two years somebody will know when to open the question once more.</p>
<h3>What it costs and when to leave it</h3>
<p>A good document takes several days and the attention of five readers. It is worth it when a decision is hard to change later, when several teams are affected, or when people disagree. For a small feature that can be removed in an hour it is a waste. It fails when it is written after the code in order to satisfy a rule, and when readers begin to discuss commas. You notice a dead process by the fact that no document ever changes in the review.</p>
{field('reviews of a design', [
    ['A reader proposes a completely different design', 'Go back to the goals. Either a goal is missing, or the proposal does not meet one of them'],
    ['Nobody writes a comment', 'Ask two people by name, each about one risky part'],
    ['The discussion goes round in circles', 'Name the one person who decides, and write down the reason and the date'],
    ['The system looks different from the document after a year', 'Add a short note on what changed and why, and leave the old text as history']])}
<h3>The end is not a repetition</h3>
<p>Many people take the wrap up for a politeness, a short repetition of what was said. But a repetition adds nothing. The value lies in the new view from above. You step back, look at your own design as a stranger would, and say what you would attack. That is hard after forty minutes of building, and that is why it is worth something.</p>
<p>So remember: close with the promises, the weak points, the signals and the way into production, and at work write the same things down before the code.</p>
{see('system-design', 'sd-staff', 'Staff level craft', 'Design documents, reviews, decisions across teams and migrations that take years.')}
''', kw=['wrap up', 'design document', 'non goals', 'alternatives considered', 'rollout', 'monitoring', 'review', 'risk'])

K.lesson('levels', 'The clock, the levels and how to practise', f'''
<h3>Four people cook the same soup</h3>
<p>Ask four people to cook a vegetable soup in 45 minutes. The learner follows a recipe, and in the end there is a soup you can eat. The cook knows why the onions go first and can say it. The head cook tastes in the middle, notices that the tomatoes are sour today and changes the plan. The owner of the restaurant asks first who the guests are, and perhaps he says that on such a hot day it should be a cold soup.</p>
<p>All four had the same task and the same time. What differs is how much of the situation each of them takes into account. The learner is a junior engineer, the cook a mid level engineer, the head cook a senior and the owner a staff engineer. The dish is the same interview question. The picture is too neat in one point. Real people are not at one level in everything, and nobody goes through a day only as a head cook.</p>
<h3>Without a plan the time runs away</h3>
<p>45 minutes are short. Take away five for greetings and for your own questions at the end, and it is closer to 40. Suppose you spend 15 minutes on questions, because they are pleasant, and 10 on an estimate, because a number did not come out right. Now 25 are gone and there is no box on the board. You draw in a hurry, and the deep dive, which would have shown your experience, gets three minutes. Nothing you said was wrong. It was only given in the wrong amounts.</p>
<p>A plan prevents this. The animation divides a round among the seven steps. It is a suggestion of this course. No company publishes such a table, and an interviewer may lead you elsewhere. Play a senior round of 45 minutes first and look at the length of the sixth piece. Then change to junior and compare.</p>
{viz('sdivclock')}
<p>For a senior person the plan gives about 4 or 5 minutes to the questions, 3 to the estimate, 4 to the API, 4 or 5 to the data, 9 to the sketch, 17 to the deep dive and 4 to the end. So after about 16 minutes you begin to draw. That is a good mark to remember. For a junior the sketch gets 13 or 14 minutes and the deep dive about 8, because a clear and complete simple design is worth more there than one deep corner. For staff the end grows, since the way into production and the effect on other teams belong to the answer.</p>
<p>Do not follow it like a train timetable. If the interviewer wants to speak about the data for ten minutes, that is now the deep dive. The plan is there so that you know what you are giving up.</p>
<h3>The same parcels at four levels</h3>
<p>Let four people answer the parcel question and listen to what changes.</p>
<p>The junior engineer asks for the functions, writes two calls, makes a table of scans and draws a server and a database. When asked what happens if the server dies, she adds a second one with a load balancer. She can explain every box. That is a good result. Nobody expects her to know about clocks on devices.</p>
<p>The mid level engineer calculates the peak without being asked and gives a reason for each choice. He takes a queue and can say why, and he knows that messages can come twice. In his deep dive he solves this with the event id. When a requirement changes, he needs a moment and then finds the place in the drawing that must change.</p>
<p>The senior engineer leads the conversation. She says that load is not the problem here and that wrong scans are, and she proposes to go deep there. She brings up the late messages before anybody asks. She calculates the burst, sees that one minute cannot be kept with 6,000 per second, and offers two ways out with their price. She names the weak points herself.</p>
<p>The staff engineer begins further out. He asks what happens today, and learns that three regional companies each have their own system. So the hard part is not a new database. It is an event format that all three can send, and a way to move them over one by one. He still draws the design, and he can go as deep as the senior. But he spends more words on order, risk and people: which region first, who runs it, what it costs per parcel, and what we will wish we had decided differently in three years.</p>
{table(['Level', 'What is added', 'A sentence you might hear'], [
    ['Junior', 'A complete simple design, each box explained', 'The scan is stored here, and the customer reads it there'],
    ['Mid level', 'A reason and a number for each choice', 'I take a queue, because the database may be restarted and no scan may be lost'],
    ['Senior', 'Leads, finds the real problem, weighs prices', 'Load is fine with one database. Late scans are our problem, so let me go deep there'],
    ['Staff', 'Questions the task, plans the way and the organisation', 'Before we build, we need one event format for all three companies']])}
<p>The levels build on each other. A staff answer without a sound design below it is only talk. So if you do not know which level you are at, do the junior part cleanly first. Then add a reason to each choice. Then lead. In this order nothing is wasted.</p>
<h3>When you are stuck</h3>
<p>It happens to everyone. You draw a blank, or the interviewer asks something you have never heard of. Go back one step in the method. If you cannot choose a database, look at the questions of the API again. If you do not know what to draw next, read the list of requirements and look for the first that is not met. If you do not know a word, ask what it means. And think aloud. A silent minute gives the other person nothing to help you with.</p>
<p>If you are told that something will not work, do not defend it at once. Say what you heard: you mean that the two workers could write at the same time. Then check it with a small example. Either you find that he is right, and you repair it, or you can show why it holds. Both are good. Only defending without checking is bad, and so is giving in without understanding.</p>
<h3>How to practise</h3>
<p>Reading solutions feels like learning and is mostly recognising. You learn by producing. Take a question, set a clock to 45 minutes, and speak aloud while you draw on paper. Then compare with a chapter of this course and write down the one thing you missed that hurt the most. In the next round pay attention only to that. Two such rounds per week for two months teach more than fifty solutions read in bed.</p>
<p>Record yourself once. It is unpleasant and helpful. You will hear that you said &ldquo;scalable&rdquo; nine times and named a number twice. Best of all, practise with a person who asks why. A friend without any knowledge of the field can do it.</p>
{field('habits that carry over from work', [
    ['You read about an outage of another company', 'Ask at which step of the method it could have been seen'],
    ['Your team uses a system you did not build', 'Draw it from memory, then ask someone what is missing'],
    ['You add a feature', 'Estimate its load in one minute, and look at the real number after a month'],
    ['A colleague proposes a design', 'Ask which requirement each box serves, in a friendly way']])}
<h3>There is no secret list</h3>
<p>On the internet you find tables that claim to show how a certain company gives points. We looked for official ones and found none, so treat such tables as the opinion of their authors. And a design cannot be given points like a sum. Two good people can solve the same task in opposite ways, and both can be right, if their reasons fit their numbers. That is good news. You do not have to guess what someone wants to hear. You have to make your reasons visible.</p>
<p>To take along: give the greatest share of time to the hardest part, add reasons before you add boxes, and practise by speaking and drawing.</p>
{ladder(
    '<p>Before you build something, ask what is needed, count how much, draw it simply, and then look closely at the hardest part.</p>',
    '<p>Seven steps: clarify, estimate, API, data, sketch, deep dive, wrap up. Every box needs a requirement as its reason, and every estimate ends in a decision.</p>',
    '<p>Choose the deep dive by load or by damage. Reason about duplicates, order and bursts with numbers, name the price of your choice and the signal that shows its failure. Watch the clock.</p>',
    '<p>At the highest level the problem itself is open. Shape the scope, compare whole approaches, plan the migration and the organisation around it, and record decisions so that they can be revisited when their assumptions change.</p>')}
{grow('Do the parcel example again from memory, with paper and a clock.', 'Take a system from your work and write its one page document with two alternatives.', 'Lead a design review, and make sure that every objection ends in a goal, a number or a decision.')}
{setup('Paper, a clock and Postgres', [
    ('For practice', 'A sheet of paper or a free drawing tool such as <code>excalidraw.com</code>, and a clock set to 45 minutes.'),
    ('Windows', 'Install Ubuntu in WSL with <code>wsl --install</code>, then follow the Linux line inside it.'),
    ('macOS', '<code>brew install postgresql@16</code>, then <code>brew services start postgresql@16</code>.'),
    ('Linux', '<code>sudo apt install postgresql</code>, then <code>sudo -u postgres createuser -s $USER</code> so that you may create tables.'),
    ('Python client', '<code>python3 -m venv sd</code>, activate it, then <code>pip install "psycopg[binary]"</code>.')])}
{lab('A full round with the clock', 'Set a clock to 45 minutes and design a system for a city library: people search for books, reserve one and are told when it is ready. Use the notes for the first five minutes and speak aloud. Stop when the clock rings. Then download schema.py, change the table to reservations, and check with the count of pages that your key fits the question which book is reserved by whom. Write down the one thing that cost you the most time.')}
''', kw=['timing', 'junior', 'senior', 'staff', 'levels', 'practice', 'interview clock', 'communication'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Clarify</b>: ask only what changes the drawing, offer an answer with each question, and repeat the task in two sentences with numbers.',
    '<b>Estimate</b>: average, peak and size in round numbers, compared with one machine, and each ends in a decision.',
    '<b>API and data</b>: a few calls, the questions they ask, and a key that fits these questions. A good key also makes repeats harmless.',
    '<b>Sketch</b>: start with three boxes, add one only for a requirement, and walk one request through.',
    '<b>Deep dive</b>: go where load or damage is greatest. Show the problem small, choose, name the price and the signal.',
    '<b>Wrap up and levels</b>: promises, weak points, signals, rollout. Higher levels add reasons, then lead, then shape the task itself.'],
    'Next: Load balancing, the first box that nearly every sketch needs.')}
{files('Two tasks: find the state of a parcel from late and repeated scans, and compute how long a queue needs to become empty.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What do you do first when you are asked to design a system?', ['Draw the load balancer', 'Ask who uses it, what it must do and what is left out', 'Choose a database', 'Calculate the storage'], 1, 'The architect put the pencil away.', 'Every later step needs these answers. Drawing first feels productive, but each box is then a guess. Storage cannot be calculated before you know what is stored, and the database depends on the questions it must answer.')
K.quiz('e', 'What should each estimate end with?', ['Two digits after the point', 'A decision about the design', 'A larger safety margin', 'A new box'], 1, 'The word so.', 'A number is useful when it changes or confirms a choice, for example 2,300 reads per second, so no cache. Exact digits pretend to a knowledge that your assumptions do not have, and a new box is only one of the possible decisions.')
K.quiz('e', 'What is a non goal in a design document?', ['A goal that was missed', 'Something one could reasonably expect, left out on purpose', 'A bug', 'A thing nobody would want'], 1, 'The mountains next year.', 'It draws the border of the project, so nobody waits for it in silence. A thing that nobody wants, such as a system that crashes, tells the reader nothing. A missed goal belongs into a review after the project.')
K.quiz('e', 'Which part of a senior round usually deserves the most time?', ['The greeting', 'The estimate', 'The deep dive', 'The API'], 2, 'The sixth piece on the clock.', 'It shows how you think when things get hard. The estimate and the API are needed, but they are short, and long ones eat the time for the part that shows experience.')
K.quiz('m', 'The peak is 2,300 reads per second, and one database was measured at far more than that. Someone proposes a cache. What is the best answer?', ['Yes, every system needs a cache', 'Not now, since the database can carry the reads and a cache adds stale data and one more part', 'Yes, because caches are free', 'No, caches never help'], 1, 'Cover the box with your hand.', 'No requirement breaks without it, so it only adds work. It is wrong that a cache is always needed or free, and it is just as wrong that it never helps. With thirty times as many reads the answer would be different.')
K.quiz('m', 'A table is always asked for all scans of one parcel, the newest first. Which key fits?', ['event_id', 'parcel_id, then scanned_at', 'scanned_at only', 'status'], 1, 'Sort the shelves as people ask.', 'All scans of the parcel are neighbours in the index, already sorted by time. event_id is unique and does not help to find a parcel, as the program showed. scanned_at alone mixes all parcels of the same minute.')
K.quiz('m', 'Why does the server answer 202 and not wait until the scan is in the main database?', ['202 is faster to type', 'The scan is already safe in the queue, and customers may see it up to a minute later', 'Because the scan may be lost', 'Because 201 is not allowed for POST'], 1, 'Safe, and not yet visible.', 'The promise is that the scan is not lost, and the queue on several machines keeps it. 202 says that the work was taken and will be done. If the scan were not yet safe anywhere, 202 would be a false promise.')
K.quiz('m', 'You have spent 15 of 45 minutes on questions. What is the best next step?', ['Ask five more', 'State your assumptions, write them down and move on', 'Begin again', 'Skip the deep dive'], 1, 'Assumptions can be corrected in seconds.', 'A spoken assumption lets the other person correct you while you make progress. More questions take time from the deep dive, and skipping it gives away the part that counts most.')
K.quiz('h', 'A scan made at 18:20 arrives after one made at 20:30. How do you find the state of the parcel?', ['Take the message that came last', 'Take the scan with the latest scan time', 'Take the first message', 'Refuse late messages'], 1, 'The date on the postcard.', 'The order of arrival depends on the network, the scan time tells what happened. Believing the last message would send the parcel back to a depot. Refusing late messages loses a scan, and that was forbidden.')
K.quiz('h', 'Workers store exactly as many messages per second as normally arrive. After a burst the queue holds 600,000. What happens?', ['It is empty after ten minutes', 'It stays at 600,000 until the inflow falls or workers are added', 'It grows without end', 'The queue deletes them'], 1, 'Water in, water out.', 'The rate of emptying is the rate of the workers minus the rate of arrival, here zero. It does not grow either, since both rates are equal. That is why workers need spare capacity beyond the normal peak.')
K.quiz('h', 'A design needs 21 app servers and 0.4 of one database. What does this say about the deep dive?', ['The app servers are the hard part', 'Stateless app servers are easy to add, so look at the cache and at damage, not at the largest count', 'The database must be split', 'Nothing needs thought'], 1, 'Easy to grow is not hard.', 'The number of machines is not the difficulty. A stateless tier grows by adding more of the same. The database is quiet only because the cache takes 90 percent of the reads, so the interesting question is what happens when the cache fails.')
K.quiz('x', 'What most clearly separates a staff answer from a senior answer?', ['More boxes', 'It questions the task and plans the path across teams, with a sound design below it', 'More product names', 'It skips the estimate'], 1, 'The owner of the restaurant.', 'A staff engineer looks at the problem around the system: whether it is the right one, who is affected and how to get there safely. More boxes and names show knowledge at best. And without the sound design below, the large view is only talk.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A service gets 8.64 million writes per day. How many is that per second on average?', '100', 'A day has 86,400 seconds.', ['A day has 24 × 3,600 = 86,400 seconds.', '8,640,000 ÷ 86,400.', eq('100 writes per second')], check=100)
K.calc('e', 'One item has 500 bytes, and 20 million are added per day. How many gigabytes is that per day?', '10', 'Million × bytes = megabytes.', ['20,000,000 × 500 = 10,000,000,000 bytes.', 'One gigabyte is 1,000,000,000 bytes.', eq('10 GB per day')], check=10)
K.calc('m', 'Half of 60 million daily requests come within 5 hours. How many per second is that in this time, rounded to a whole number?', '1667', '5 hours have 18,000 seconds.', ['60,000,000 ÷ 2 = 30,000,000.', '5 × 3,600 = 18,000 seconds.', eq('30,000,000 ÷ 18,000 ≈ 1,667 per second')], check=1667, tol=1)
K.calc('m', 'A design gets 40,000 reads and 3,000 writes per second, and a cache answers 85 percent of the reads. How many queries per second reach the database?', '9000', 'Missed reads and all writes.', ['40,000 × 0.15 = 6,000 missed reads.', '6,000 + 3,000.', eq('9,000 queries per second')], check=9000)
K.calc('m', 'In a round of 60 minutes the deep dive gets 40 percent and the wrap up 12 percent. How many minutes are left for the other five steps?', '28.8', 'What is left of 100 percent.', ['Deep dive and wrap up together take 40 + 12 = 52 percent.', '100 − 52 = 48 percent.', eq('60 × 0.48 = 28.8 minutes')], check=28.8)
K.calc('h', 'For 90 seconds 15,000 messages per second arrive, and the workers store 5,000 per second. After that 3,000 per second arrive. How many seconds after the burst is the queue empty?', '450', 'First the backlog, then the spare rate.', ['Backlog: (15,000 − 5,000) × 90 = 900,000.', 'Spare rate: 5,000 − 3,000 = 2,000 per second.', eq('900,000 ÷ 2,000 = 450 seconds')], check=450)
K.calc('h', 'A burst leaves 720,000 messages. Normally 4,000 per second arrive. How many per second must the workers store to empty the queue within 120 seconds?', '10000', 'The backlog and the new ones.', ['720,000 ÷ 120 = 6,000 per second for the backlog.', 'Plus the 4,000 new ones.', eq('10,000 per second')], check=10000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('state', 'e', 'The state of a parcel',
         '<p>Write <code>state(scans)</code>. scans is a list of <code>(event_id, scanned_at, status)</code> in the order of arrival. scanned_at is a number. The same event_id can come more than once and counts once. Return a tuple of the number of different scans and the status with the latest scanned_at. For an empty list return <code>(0, None)</code>. All scan times of different events are different.</p>',
         '''
def state(scans):
    # your code here
    return (0, None)
''', [('state([("a", 1, "in"), ("b", 5, "done"), ("c", 3, "moving")])', (3, 'done')), ('state([("a", 1, "in"), ("a", 1, "in")])', (1, 'in')), ('state([])', (0, None)), ('state([("z", 9, "done"), ("y", 2, "in"), ("z", 9, "done")])', (2, 'done'))],
         '''
def state(scans):
    rows = {}
    for event_id, scanned_at, status in scans:
        rows[event_id] = (scanned_at, status)
    if not rows:
        return (0, None)
    return (len(rows), max(rows.values())[1])
''', 'Keep one entry for each event id, then look for the largest time.', '<p>The dictionary removes repeats and the maximum removes the effect of late arrival. Taking scans[-1] looks right in a quick test, because messages mostly come in order. It fails in the first and in the last test, just as it would fail on the first evening without a network.</p>')
K.assign('drain', 'm', 'How long until the queue is empty',
         '<p>Write <code>drain(burst_rate, burst_seconds, normal_rate, worker_rate)</code>. During the burst messages arrive at burst_rate, afterwards at normal_rate. The workers store worker_rate per second. Return the seconds after the end of the burst until the queue is empty, rounded to 1 decimal. Return 0.0 if nothing was left over, and <code>None</code> if the queue never becomes empty.</p>',
         '''
def drain(burst_rate, burst_seconds, normal_rate, worker_rate):
    # your code here
    return 0.0
''', [('drain(20000, 60, 4000, 6000)', 420.0), ('drain(20000, 60, 4000, 4000)', None), ('drain(3000, 60, 1000, 5000)', 0.0), ('drain(20000, 60, 4000, 10000)', 100.0)],
         '''
def drain(burst_rate, burst_seconds, normal_rate, worker_rate):
    backlog = max(0, (burst_rate - worker_rate) * burst_seconds)
    if backlog == 0:
        return 0.0
    spare = worker_rate - normal_rate
    if spare <= 0:
        return None
    return round(backlog / spare, 1)
''', 'Only the spare rate empties the queue.', '<p>Check for an empty backlog first. A common mistake is to divide the backlog by worker_rate and forget that new messages go on arriving. For the first test that gives 140, which is how long the last message waits, and not how long the queue needs. With no spare rate the division would even give a negative or an endless time.</p>')

K.must('The seven steps', 'Clarify, estimate, API, data, sketch, deep dive, wrap up. Each uses the result of the one before.')
K.must('Estimates', 'Round numbers for average, peak and size. Compare with one machine and end with a decision.')
K.must('Key follows question', 'List the access patterns first. The key starts with what you search by, then how you sort. It also makes repeats harmless.')
K.must('Emptying a queue', 'time = waiting ÷ (worker rate − arrival rate). No spare rate means that it never recovers.')
K.must('Deep dive', 'Choose by load or by damage. Problem in small, options, choice, price, and the signal that shows failure.')

T = K.topic(
    slug='sd-interview-method', topic='sd-interview-method', step=(1, 'How the web works', 'sd-f1', 'Servers, the path of a request, the networking under it and the numbers every design starts from.', 'Beginner'),
    title='The design interview method', short='The interview method', badge='1.5', minutes=110,
    lead='Seven steps from an unclear sentence to a design you can defend: clarify, estimate, API, data, sketch, deep dive and wrap up. One example, a parcel tracking service, goes through all of them, with real programs, the time for each step, what each level adds, and the design document that does the same work in a real job.',
    desc='system design interview, clarify requirements, back of the envelope estimate, API design, data model, access patterns, primary key, high level design, deep dive, bottleneck, duplicate and late messages, queue backlog, design document, interview levels, timing',
    summary='Seven steps from an unclear task to a defended design, shown on one parcel tracking service, with the clock, the levels and the design document used at work.',
    keywords=['interview', 'method', 'clarify', 'deep dive', 'design document', 'estimation', 'levels'],
    recap='<p>Ask before you draw, end each estimate with a decision, let the key follow the question, give each box a reason, and go deep where it hurts most.</p>',
    added='2026-12-25')
