# Interviews 8.6: tickets and flash sales. Checked against "Taylor Swift | The Eras Tour Onsale Explained" (Ticketmaster,
# 19 November 2022: 3.5 billion requests, four times the previous peak, 3.5 million registered fans, 1.5 million invited,
# more than 2 million tickets on 15 November, about 15 percent of interactions with issues, sales slowed and moved),
# "Building Waiting Room on Workers and Durable Objects" (Cloudflare, 16 June 2021: slots from the limit minus the people
# inside, ticket in an encrypted cookie, places in the line in groups by minute, estimate from the rate of admission) and
# the PostgreSQL manual on explicit locking (FOR UPDATE, deadlocks, consistent order). All loads of the design are ours.
# The programs ran on Postgres 16 and redis-server 7.0.15. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-case-booking')
K = Kit()

K.code('room', r'''
# A waiting room: two million people come at the opening, and the shop can serve only some of them at a time.
visit = 180                                  # seconds that a visitor stays in the shop
people, tickets, basket = 2_000_000, 60_000, 2.5
share = 0.6                                  # 60 percent of those who enter really buy

buyers = tickets / basket
let_in = buyers / share                      # so many must enter until the tickets are gone
for inside in (3_000, 9_000):                # how many visitors the shop can serve at the same time
    per_second = inside / visit              # Little's law: people inside = arrivals per second x time inside
    print(f"{inside:,} inside: {per_second:.1f} enter each second, sold out after {let_in / per_second / 60:.0f} minutes")
print(f"number {let_in:,.0f} in the line is about the last one with a chance")
print(f"{people - let_in:,.0f} people wait for nothing, so tell them early")
''')

SEAT = r'''
# Fifty people press Buy for the last seat in the same moment. Four ways to sell it, on a real Postgres.
import os
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE seat (id int PRIMARY KEY, state text NOT NULL, version int NOT NULL)")
db.execute("CREATE TABLE ticket (seat int NOT NULL, buyer int NOT NULL)")


def hope(con, buyer):                                          # look, think, write
    state = con.execute("SELECT state FROM seat WHERE id = 1").fetchone()[0]
    time.sleep(0.02)                                           # checking the name, the price, the age
    if state != "free":
        return False
    con.execute("UPDATE seat SET state = 'sold' WHERE id = 1")
    return True


def lock(con, buyer):                                          # pessimistic: hold the row while thinking
    state = con.execute("SELECT state FROM seat WHERE id = 1 FOR UPDATE").fetchone()[0]
    time.sleep(0.02)
    if state != "free":
        return False
    con.execute("UPDATE seat SET state = 'sold' WHERE id = 1")
    return True


def version(con, buyer):                                       # optimistic: think freely, check when writing
    state, seen = con.execute("SELECT state, version FROM seat WHERE id = 1").fetchone()
    time.sleep(0.02)
    if state != "free":
        return False
    return con.execute("UPDATE seat SET state = 'sold', version = version + 1 WHERE id = 1 AND version = %s", (seen,)).rowcount == 1


def one_statement(con, buyer):                                 # think first, then one change with a condition
    time.sleep(0.02)
    return con.execute("UPDATE seat SET state = 'sold' WHERE id = 1 AND state = 'free'").rowcount == 1


def rush(way):
    db.execute("TRUNCATE seat, ticket")
    db.execute("INSERT INTO seat VALUES (1, 'free', 1)")
    ready = threading.Barrier(51)

    def person(n):
        with psycopg.connect(DSN) as con:                      # commits at the end
            con.execute("SELECT 1")
            con.commit()
            ready.wait()
            if way(con, n):
                con.execute("INSERT INTO ticket VALUES (1, %s)", (n,))

    people = [threading.Thread(target=person, args=(n,)) for n in range(50)]
    for p in people:
        p.start()
    ready.wait()
    start = time.perf_counter()
    for p in people:
        p.join()
    took = time.perf_counter() - start
    sold = db.execute("SELECT count(*) FROM ticket").fetchone()[0]
    print(f"{way.__name__:14s} tickets sold for one seat: {sold:2d}   all 50 have an answer after {'more' if took > 0.5 else 'less'} than half a second")


for way in (hope, lock, version, one_statement):
    rush(way)

db.execute("TRUNCATE ticket")
db.execute("ALTER TABLE ticket ADD UNIQUE (seat)")             # the last net below all of them
db.execute("INSERT INTO ticket VALUES (1, 7)")
try:
    db.execute("INSERT INTO ticket VALUES (1, 8)")
except psycopg.errors.UniqueViolation as e:
    print("second ticket for seat 1:", str(e).split("\n")[0])
'''

HOLD = r'''
# A seat is held for some minutes while the buyer pays. We move our own clock, the database is a real Postgres.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("""CREATE TABLE seat (id text PRIMARY KEY, state text NOT NULL DEFAULT 'free',
                                 holder text, until int, CHECK (state = 'free' OR holder IS NOT NULL))""")
db.execute("INSERT INTO seat (id) SELECT 'A' || n FROM generate_series(1, 5) n")


def hold(who, seats, now, seconds=600):
    """All seats or none. A hold that has run out counts as free, nobody has to clean up first."""
    with db.transaction():
        got = db.execute("""
            WITH mine AS (SELECT id FROM seat WHERE id = ANY(%(seats)s)
                          AND (state = 'free' OR (state = 'held' AND until <= %(now)s)) ORDER BY id FOR UPDATE)
            UPDATE seat SET state = 'held', holder = %(who)s, until = %(end)s FROM mine WHERE seat.id = mine.id
            RETURNING seat.id""", {"seats": seats, "now": now, "who": who, "end": now + seconds}).rowcount
        if got < len(seats):
            raise psycopg.Rollback()                          # one seat was gone, so give the others back
        return True


def pay(who, seats, now):
    """The money has arrived. The seats are sold only if they still belong to this buyer."""
    with db.transaction():
        got = db.execute("""UPDATE seat SET state = 'sold', until = NULL
                            WHERE id = ANY(%s) AND holder = %s AND state = 'held' AND until > %s""", (seats, who, now)).rowcount
        if got < len(seats):
            raise psycopg.Rollback()
        return True


def show(now, what, answer):
    row = " ".join(f"{i}:{s if s != 'held' else 'held by ' + h if u > now else 'run out'}"
                   for i, s, h, u in db.execute("SELECT id, state, holder, until FROM seat ORDER BY id"))
    print(f"{now:4d} s  {what:28s} {'yes' if answer else 'no ':3s}   {row}")


show(0, "Asha holds A1 A2", hold("Asha", ["A1", "A2"], 0))
show(60, "Bela wants A2 A3", hold("Bela", ["A2", "A3"], 60))
show(90, "Bela holds A3 A4", hold("Bela", ["A3", "A4"], 90))
show(300, "Asha pays", pay("Asha", ["A1", "A2"], 300))
show(700, "Chen holds A3, Bela is late", hold("Chen", ["A3"], 700))
show(705, "Bela's money arrives", pay("Bela", ["A3", "A4"], 705))
'''

FLASH = r'''
# A flash sale: 5,000 people, 100 phones, one real Redis. First the careless way, then one script that cannot be interrupted.
import os
import threading

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)

TAKE = r.register_script("""
if redis.call('SISMEMBER', KEYS[2], ARGV[1]) == 1 then return 'already' end
if tonumber(redis.call('GET', KEYS[1])) < 1 then return 'sold out' end
redis.call('DECR', KEYS[1])
redis.call('SADD', KEYS[2], ARGV[1])
redis.call('XADD', KEYS[3], '*', 'buyer', ARGV[1])
return 'yes'
""")


def careless(buyer):
    if int(r.get("stock")) > 0:                                # others look at the same moment
        r.decr("stock")
        r.xadd("orders", {"buyer": buyer})
        return "yes"
    return "sold out"


def script(buyer):
    return TAKE(keys=["stock", "buyers", "orders"], args=[buyer])


def sale(way, buyers):
    r.flushall()
    r.set("stock", 100)
    answers, line = [], iter(buyers)
    guard = threading.Lock()

    def worker():
        while True:
            with guard:
                b = next(line, None)
            if b is None:
                return
            answers.append(way(b))

    crowd = [threading.Thread(target=worker) for _ in range(40)]
    for t in crowd:
        t.start()
    for t in crowd:
        t.join()
    return answers


people = [f"p{n}" for n in range(5000)]
answers = sale(careless, people)
print("careless: more than 100 phones sold?", r.xlen("orders") > 100, "  stock below zero?", int(r.get("stock")) < 0)

answers = sale(script, people + people[:300])                  # 300 people press twice
print("script:   sold", r.xlen("orders"), "  stock", r.get("stock"), "  answers:",
      {a: answers.count(a) for a in ("yes", "sold out")}, "  different buyers", r.scard("buyers"))
print("asked again:", TAKE(keys=["stock", "buyers", "orders"], args=[r.srandmember("buyers")]))

first = r.xrange("orders", count=1)[0]
print("the first order waits in the stream:", first[1]["buyer"].startswith("p"), "and", r.xlen("orders"), "orders are ready for the workers")
'''

NOTES = '''Ticket sale, agreed in the first five minutes

Users          fans who buy, organisers who create events, stewards who scan at the door
Functions      1. see the seats of an event     2. hold seats while paying     3. buy, and get the ticket
Not now        resale, prices that change, search for events, seats next to each other chosen by us
Load, normal   3 million tickets a month over all events
Load, worst    one event, 60,000 seats, 2 million people in the first minute
Speed          the seat map within 1 second, an answer to a hold within 1 second
May be old     the colours on the seat map, by one or two seconds
Never          two valid tickets for one seat, money taken without a ticket or a refund
Fairness       who came first should have the better chance, robots should not win'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('clarify', 'Ten in the morning', f'''
<h3>Two million thumbs</h3>
<p>A famous singer will play in your city for one evening. The sale opens on Friday at ten. At 9:58 you sit with your phone in the kitchen and press reload. So does your cousin, and so do two million others. At ten the page turns white. You press again. A map of the stadium appears, full of green dots. You touch two of them, and they turn grey under your finger. After eleven minutes everything is over. Your cousin has two tickets, you have a headache, and neither of you knows why.</p>
<p>On a normal day the same shop is one of the quietest websites there is. It sells a few hundred tickets per hour for theatres and football. Nobody would give a talk about it. The whole difficulty of this case is packed into a few minutes per month, and it is made of two problems which have little to do with each other. Too many people want to come in. And two people must never get the same chair.</p>
<h3>The village cinema</h3>
<p>Think of an old cinema with one ticket window. The woman behind the glass has a paper with all the seats. You say row F, seat 7. She looks, takes her pencil, crosses the seat out and tears off a ticket. Only then does she look at the next person. Two people can never get the same seat, because there is one paper, one pencil and one pair of eyes. This is the best booking system ever built, and it sells about four tickets per minute.</p>
<p>The paper is our table of seats and the pencil is a write to it. Her looking at one person at a time is what a database calls a lock. We will rebuild all three. The picture breaks where the shop opens a second window. Now two clerks look at the same paper, both see that F7 is free, and both reach for their pencils. A web shop has hundreds of windows from the first day.</p>
<h3>The simple version, and two ways in which it fails</h3>
<p>One server, one table called seat with one row for each chair. A request looks whether the state is free and then sets it to sold. For an evening in the village hall this is fine.</p>
<p>First failure: the crowd. Two million people arrive within a minute, about 33,000 per second. A page asks for about ten things, the text, the pictures, the map, so that is 330,000 requests per second. A good app server may answer a few thousand. All others wait, their browsers give up, and the people press reload, which makes it worse. At this moment the shop may have 60,000 free seats and sell nothing.</p>
<p>Second failure: the pencil. Two requests look at the same free row within the same few milliseconds. On a quiet day this happens once a year. At ten on that Friday the best seats are touched by a hundred people in the same second. We will see on a real database that fifty tickets are printed for one chair if we do not take care.</p>
{story('The day four times the largest crowd came', '15 November 2022, reported on 19 November 2022', '<p>Ticketmaster described its sale for a tour of Taylor Swift. More than 3.5 million people had registered in advance, and about 1.5 million of them were sent a code to take part. The company then counted 3.5 billion requests in total, four times its earlier peak. By its own estimate about 15 percent of the interactions on the site had problems. It slowed some sales down and moved others to a later time to keep the systems stable. More than 2 million tickets were sold on that day.</p>', 'https://business.ticketmaster.com/press-release/taylor-swift-the-eras-tour-onsale-explained/')}
<p>Read this story twice. Even with invitations, a waiting line and years of practice, the crowd was larger than the plan. And look at what helped. They did not add servers in that hour. They let people in more slowly. Hold on to this thought, it will be our third deep dive.</p>
<h3>Clarify</h3>
<p>We follow the method. Ask whether people choose a seat on a map or only a category such as standing room. This changes everything, because numbered seats are 60,000 different things, while standing places are one number that everybody wants to change. The interviewer wants numbered seats and will ask about the other case later. Ask how large the largest event is, 60,000 seats, and how many people come, two million. Ask how payment works. It is done by an outside service and takes from three seconds to some minutes. Ask what must never happen, and write down both parts: no seat sold twice, and no money without a ticket.</p>
<p>Then ask about something many forget, namely fairness. Should the first in line have the best chance, or is it a lottery. Technically a lottery is much easier, because nobody gains by being a millisecond earlier. The answer is a decision of the business, and it changes the design more than the choice of the database.</p>
{tmpl('notes after five minutes', NOTES)}
<h3>What people get wrong at the start</h3>
<p>The most common wrong start is to say: this is a system with a huge load, so I need a database that spreads over many machines. Count first. The event has 60,000 seats, and nobody can sell more than 60,000 seats. The number of successful writes is small and has an upper limit. What is huge is the number of people who will go home without a ticket. The art is to say no to them early, cheaply and politely, and to let the few real purchases happen in peace.</p>
{see('system-design', 'sd-requirements', 'Requirements, availability and scalability', 'How to turn wishes into numbers, and which promises cost most.')}
''', kw=['ticket booking', 'flash sale', 'double booking', 'requirements', 'on sale', 'thundering herd'])

K.lesson('numbers', 'Small data, huge crowd', f'''
<h3>The stadium in a suitcase</h3>
<p>A stadium with 60,000 people is an enormous thing. You hear it from two kilometres away. But the list of who sits where is a stack of paper that fits into a suitcase. The size of an event and the size of its data are not related. Before we fear the load, we should weigh the suitcase.</p>
<h3>Estimate by hand</h3>
<p>One seat needs its number, its price, its state, who holds it and until when. 100 bytes are enough. 60,000 × 100 bytes = 6 megabytes. The complete truth about the largest concert of the year is smaller than one photo from your phone.</p>
<p>Now the purchases. On average a basket holds 2.5 tickets, so 60,000 ÷ 2.5 = 24,000 orders. If they were spread over ten minutes, that is 40 orders per second. Each order makes some three writes, one for the hold, one for the payment and one for the sale, so 120 writes per second. A laptop could do this.</p>
<p>And then the crowd. Two million people in one minute are 33,000 arrivals per second. With ten requests for each page that is 330,000 requests per second. Compare it with the 40 orders. For each order there are more than 8,000 requests that sell nothing.</p>
{table(['What', 'Number', 'So'], [
    ['Data of the event', '6 MB', 'Fits into the memory of any machine, no splitting for the sake of size'],
    ['Orders', '40 per second for 10 minutes', 'One database with transactions is enough'],
    ['Requests at the opening', '330,000 per second', 'Pages from a CDN, and a waiting room before the shop'],
    ['Looks at the seat map', 'perhaps 50,000 per second', 'One copy, renewed each second, given to all'],
    ['Normal month', '3 million tickets, about 1 per second', 'The shop is empty most of the time, so capacity must come and go']])}
<p>The table says what the design will look like. In the middle sits a small, strict database. Around it lie several rings, and each ring turns people away or answers them cheaply, so that only a trickle reaches the middle.</p>
<h3>The calls</h3>
{cfg('the calls of the ticket shop', """GET  /v1/events/88/seats?area=north          may be one second old, the same answer for everybody
200 OK   {"at": 1800000000, "free": ["N14-3", "N14-4", ...]}

POST /v1/events/88/holds     Idempotency-Key: 7c1e...
{"seats": ["N14-3", "N14-4"]}
201 Created   {"hold": "h-5512", "until": 1800000600}
409 Conflict  {"gone": ["N14-3"]}

POST /v1/holds/h-5512/pay    Idempotency-Key: 90aa...
{"method": "card-token-..."}
202 Accepted  {"order": "o-9001", "state": "paying"}

GET  /v1/orders/o-9001
200 OK   {"state": "sold", "tickets": [...]}      or   {"state": "refunded", "why": "hold ended"}""", None, 'text')}
<p>The map and the hold are different in nature, and the calls show it. The map may be a little wrong. If a seat is shown green and was sold half a second ago, the hold will say 409 and the page paints it grey. The hold must be right. Between them there is no contradiction. We let the cheap answer be cheap because an exact one stands behind it.</p>
<p>Payment answers with 202, which means that the work was taken and is not done yet, because the bank may need a while. The page then asks for the state of the order every two seconds. Both writing calls carry an idempotency key, a random number that the browser makes once for each press. When the connection breaks and the call is repeated, the server finds the key and gives the first answer again. We teach this fully in the next chapter, where money depends on it.</p>
<h3>The data</h3>
<p>Three tables are enough. The table event has one row for each event. The table seat has one row for each chair of each event, with the key made of event and seat, the state, the holder and the time until which it is held. The table orders has one row for each order with its state. The question that matters is: give these seats of this event to this person, if they are free. It asks by the full key, so an ordinary index answers it by touching a few pages.</p>
<p>Look at what is not there. There is no column in event that counts the free seats. It would be practical for the start page. But each sale would have to change this one row, and then 40 orders per second for different seats would stand in one line before it. If the page needs the number, a job counts the free seats once per second.</p>
<h3>Grow the drawing</h3>
<p>Now play the growth of the design. It starts with three boxes and ends with eight, and each new one answers a pain that we can name. Pay attention to which boxes hold the truth and which ones only keep the crowd away. At the end, switch one off.</p>
{viz('sdygrowbook')}
<p>You saw that the database has the same job at the end as at the beginning. Nothing about the seats moved to another place. The copy of the map, the CDN and the waiting room only reduce the number of people who reach it. If you switch off the waiting room, the right plan is to close the door. This surprises many. An open door without a line is worse than a closed one, because a shop that is too full sells to nobody. And if the payment service stops, the holds must be made longer, or thousands lose their seats through no fault of their own.</p>
<h3>One purchase, step by step</h3>
<p>Walk with one fan. At ten the page comes from the CDN, a network of servers in many cities that keep copies of files. The waiting room gives her the number 5,120. After a hundred seconds it lets her in with a signed pass. The app server shows the map from the copy that is one second old. She chooses two seats. The server writes the hold into Postgres, and only now does something exact happen. She has ten minutes. She pays, the bank says yes, the server checks that the hold is still hers and sets the seats to sold. A worker sends the mail with the tickets.</p>
<p>In this whole journey there were perhaps sixty requests, and three of them reached the database for writing. If someone asks you how a small Postgres can serve two million people, this is the answer. It does not. It serves 24,000 orders, and everything else is served by things that may be a little wrong.</p>
<p>A belief that costs companies a lot of money is that they must keep machines for the worst minute all year long. The database is sized for the orders, and it is calm even on that Friday. The outer rings are things that can be rented for a day.</p>
{see('system-design', 'sd-cdn-edge', 'CDNs and the edge', 'How pages are answered near the user, and what may be cached.')}
''', kw=['estimation', 'seat map', 'hold API', 'CDN', 'read path', 'write path', 'data model'])

K.lesson('seat', 'One chair, fifty buyers', f'''
<h3>Two hands on the last loaf</h3>
<p>It is five to six, and one loaf is left on the shelf. Two people see it from different ends of the shop. Both think: good, there is one. Both walk. The one who arrives second finds a hand on the bread. In a bakery this is settled by the fact that a loaf exists only once in space. In a computer nothing exists only once. Both read the word free, and the word free was true for both. So we have to build the hand on the bread ourselves.</p>
<p>The loaf is the row of the seat, seeing is a read, and taking is a write. What makes it dangerous is the walk between them. In a program the walk is short, a few milliseconds in which it checks the price or the name. With one visitor at a time nobody can slip in. With fifty at once somebody always does. The picture is too kind in one point: in the shop both would see the other person coming. Two requests on two servers know nothing about each other.</p>
<h3>Play the unlucky order</h3>
<p>Take two buyers with two actions each, looking and writing. There are only six possible orders. In two of them one buyer finishes before the other one begins, and all is well. In the other four both look before anyone writes. So the bug is not a rare accident. It is the normal case as soon as people act at the same time.</p>
<p>Try all six orders in the animation. Then keep the order A B A B and change the protection.</p>
{viz('sdyseat')}
<p>Without protection, A B A B prints two tickets for seat 14C. With the lock, Bela cannot even look before Asha has finished, and then she sees sold. With the version, Bela looks freely, but her write says: only if the row still has version 1. It has version 2, so nothing is changed. The condition in the last choice does the same with the state itself. In all three cases one ticket is printed and one person hears no. Hearing no at this point is a correct result and not an error.</p>
<h3>Pessimistic and optimistic</h3>
<p>The two families have names. Pessimistic locking expects trouble. It takes the row first and holds it while it thinks. In Postgres this is SELECT with FOR UPDATE. The manual says that the rows are locked as if they were to be updated, and that others who want to change or lock them must wait until the transaction ends. A transaction is a group of steps that counts as a whole or not at all.</p>
<p>Optimistic locking expects peace. It reads without any lock, does its thinking, and checks at the moment of writing whether the row is still as it was. The check uses a version number that grows with each change. If the check fails, somebody else was quicker, and the program decides whether to try again or to give up.</p>
<p>And there is a third form, the shortest. If the decision can be written as a condition, put it into the statement itself: set the state to sold where the state is free. The database locks the row, looks at the condition and changes it, all within one step. The number of changed rows is the answer. One means yes, zero means that someone was first.</p>
<h3>Fifty threads on a real Postgres</h3>
<p>Animations can be made to say anything, so here is a real one. Fifty connections want the same seat in the same instant. Between looking and writing each waits for 20 milliseconds, which stands for the checks that a real shop makes. We count the tickets. We also look at whether all fifty have their answer within half a second. At the end we let the table itself refuse a second ticket.</p>
{real('seat', SEAT, {16: 'The dangerous walk between looking and writing.', 24: 'FOR UPDATE takes the row. The next one waits here until we are done.', 37: 'The change happens only if the version is still the one we saw.', 42: 'The condition is a part of the change, so nobody can come in between.', 74: 'A rule in the table itself. It holds even if the code above it is wrong.'},
       why='It opens fifty connections and lets them fight for one row.', needs=('pg',))}
<p>Without protection 50 tickets were sold for one chair. Not two, but fifty. All of them had seen free before the first one wrote. The other three ways sold exactly one ticket. The lock was the slow one. The fifty waited in a line, each holding the row for 20 milliseconds, so together they needed at least 50 × 0.02 = 1 second. The versions and the single statement gave everyone an answer in less than half a second, since all of them did their thinking at the same time.</p>
<p>The last line is my favourite. We told the table that each seat may appear only once in the list of tickets. This is a unique constraint. Now a second ticket is refused by the database, whatever the program does. Code is changed every week, sometimes by people who have never read this chapter. The constraint stays. Put it below every one of the three methods as a net.</p>
{versus('Three ways to protect a row', ['', 'Lock first', 'Compare the version', 'One statement with a condition'], [
    ['Others while you think', 'wait', 'also think', 'also think'],
    ['Work for nothing', 'none', 'all but one did it in vain', 'all but one did it in vain'],
    ['Good when', 'the thinking must see a fixed state, and few want the same row', 'reading and writing are far apart, for example a form', 'the rule fits into a condition'],
    ['Danger', 'long lines, deadlocks', 'endless retries on a hot row', 'none for simple rules']],
    'For seats take the single statement. Keep the unique constraint below it.')}
<p>In words: ask first whether your rule fits into a condition. For a seat it does, so nothing else is needed. If a person edits a long form for ten minutes, a lock would block everyone during a coffee break, so compare versions. If you must read several rows, calculate something and write the result, a lock is the honest tool, and you keep it as short as you can.</p>
<h3>Several seats, and the deadly embrace</h3>
<p>A family wants N14-3 and N14-4. Another one wants N14-4 and N14-3. The first locks seat 3, the second locks seat 4, and now each waits for the seat of the other. This is a deadlock. Postgres notices it after a while and ends one of the two transactions, and we cannot know which. The manual gives the cure in one sentence: take locks on several things always in the same order. So we sort the seats before we lock them. Then both families begin with seat 3, one gets it, and the other waits a moment and hears no.</p>
<p>There is also a rule of the product in here. A family of four does not want three seats. So the hold must be all or nothing, and the next lesson builds it that way.</p>
<h3>A wrong comfort</h3>
<p>&ldquo;We use transactions, so this cannot happen.&rdquo; Many believe this, and the first line of our output is the answer. Each of the fifty ran in a transaction. At the level that Postgres uses when you do not choose one, called read committed, two transactions may read the same row and both write it. A transaction promises that your steps count together. It does not promise that nobody else acts between them. For that you need one of the three ways above, or the strictest level, serializable, together with the readiness to try again.</p>
<p>The sentence to keep: never decide on what you have seen, decide on what is true at the moment of the write.</p>
{see('system-design', 'sd-transactions', 'Isolation and transactions', 'What each isolation level forbids, shown on a real Postgres.')}
''', kw=['optimistic locking', 'pessimistic locking', 'FOR UPDATE', 'version column', 'unique constraint', 'deadlock', 'race condition', 'double booking'])

K.lesson('hold', 'Ten minutes that belong to you', f'''
<h3>The coat on the chair</h3>
<p>In a full café you put your coat on a chair and go to the counter. Nobody sits down there, although the chair is empty. Everyone knows the rule, and everyone knows its limit. If you do not come back after a quarter of an hour, somebody will move your coat, and rightly so. Without coats people would carry their tray around and find all chairs taken. With coats that stay forever the café would be full of coats.</p>
<p>In the shop the coat is called a hold. It has an owner and an end. Between choosing a seat and the arrival of the money lie minutes, because people look for their card and banks send codes to phones. If we sold the seat only after the payment, forty people would pay for the same chair, and 39 would be angry. If we locked the row in the database for all these minutes, one open transaction for each shopper would hang around, and a closed laptop would keep the seat forever. So the hold is ordinary data: a state, a name and a time.</p>
<h3>No clock needs to ring</h3>
<p>The first idea of most people is a job that runs each minute and frees the seats whose time is over. It works, and it has a hole. If the job stops, all seats stay blocked. If it runs once a minute, a seat may be free for 59 seconds without anyone knowing.</p>
<p>There is a better way. Write down until when the hold is valid, and let everyone who looks compare it with the clock. A seat is available if it is free, or if it is held and its time is over. Then the hold ends by itself, exactly on time, and nothing has to run. A cleaning job may still come by later to make the table tidy, but nothing depends on it. In a café this would be a coat that becomes invisible after ten minutes.</p>
<h3>The difficult minute</h3>
<p>Work through a small example by hand. Asha holds seat 14C at minute 0 for ten minutes. She goes to her bank. Her phone has no signal, and the code arrives late. At minute 10 the hold ends. At minute 11 Bela sees a free seat and buys it at once. At minute 12 the bank tells us that Asha&rsquo;s money has arrived. We now have the money of both and one chair.</p>
<p>What we do at this minute decides whether the design is good. If the code says &ldquo;the bank said yes, so sell&rdquo;, two people have paid for one seat. If it first looks at whether the hold still belongs to Asha, it finds Bela there and sends the money back. Change the minutes in the animation and see how the four possible endings come about.</p>
{viz('sdyhold')}
<p>In the first example the shop trusted an old promise and sold the seat twice. In the second it checked, and Asha got her money back. The fourth example has the kindest ending: the money was late, but nobody had taken the seat, so it was taken again for her. All of this is one question to the database at the moment when the money arrives. The word of the bank tells us that money is there. It does not tell us that the seat is.</p>
<h3>Holds in a real database</h3>
<p>The program does the same in Postgres with five seats and three people. It uses its own clock, so that we need not wait. Watch two things: a hold for two seats is all or nothing, and no job cleans up between the steps.</p>
{real('hold', HOLD, {8: 'A rule of the table: whoever is not free has an owner.', 17: 'A seat can be taken if it is free, or if its hold has run out. Sorted, so that no deadlock can arise.', 21: 'One seat of the group was gone. Undo everything.', 29: 'Four conditions: these seats, this person, still held, and the time not over.'},
       why='Its clock is a number that we choose, so ten minutes pass at once.', needs=('pg',))}
<p>At second 60 Bela wants A2 and A3. A2 belongs to Asha, so she gets nothing, and A3 stays free in the list. This is the all or nothing rule at work. At 90 she gets A3 and A4. At 300 Asha pays in time, and her seats are sold. Bela&rsquo;s hold ends at second 690. At 700 Chen takes A3 without waiting for any cleaning. A4 is marked as run out, and anybody may take it. At 705 the money of Bela arrives. One of her two seats is gone, so the answer is no for both, and the shop must return the money. If Chen had asked for A5, Bela would still hear no, because our pay function insists on the time. You could add a second attempt that takes the seats again if both are free, as in the fourth example of the animation.</p>
<h3>Paying is a conversation with a stranger</h3>
<p>The payment service is another company. A call to it can take thirty seconds, can fail, and can succeed without our hearing about it. So never keep a database transaction open during this call. The order goes through states of its own: created, paying, sold, refunded. We write paying before we call, and we write the result after it. If our server dies in between, a worker finds orders that have been in the state paying for more than two minutes and asks the bank what became of them. The next chapter builds this in detail.</p>
<p>A practical trick reduces the difficult minute. Many payment services split a card payment into two parts. First the amount is only reserved on the card, and later it is really taken. If we reserve first, check the seat, and take the money only when the seat is ours, then a late buyer never sees a payment and a refund on the bill, but only a reservation that vanishes.</p>
<h3>How long should a hold last</h3>
<p>Look at both sides. A long hold is kind to the slow, and it hides seats that nobody will buy. If 40 percent of the holds end without a purchase and each lasts ten minutes, then during the sale a large part of the stadium looks grey and is not sold. A short hold makes the sale quick and throws out the grandmother who looks for her glasses. Measure how long people need for the payment, take the time within which 95 of 100 have finished, and add a little. The time on our server is what counts, and the page shows a clock that ends some seconds earlier, so that nobody loses in the last second.</p>
{field('holds', [
    ['One person holds 200 seats with 50 browsers', 'Limit the number of held seats for each account, card and device, and count them inside the same transaction'],
    ['Seats flicker between green and grey', 'Many short holds. Show a seat as free again only some seconds after a hold has ended'],
    ['The payment service becomes slow', 'Make running holds longer with one update, and let fewer new people in'],
    ['An organiser wants seats back that are held', 'Do not touch holds. Block free seats first, and wait ten minutes for the others']])}
<h3>Why not simply Redis with an expiry</h3>
<p>Redis can delete a key by itself after some minutes, and many designs use such keys as holds. It is quick, and it moves load away from the database. But now the truth is in two places. The hold is in Redis, the sale is in Postgres, and each of them may fail or restart alone. For 40 holds per second we do not need this. If the numbers were a hundred times larger, I would use Redis as a first gate and still let Postgres decide with the same condition. A gate may be wrong. The last check may not.</p>
<p>What this lesson leaves with you: a hold is data with an end, everyone compares it with the clock, and it is checked once more in the moment when the money comes.</p>
''', kw=['seat hold', 'reservation', 'TTL', 'expiry', 'payment timeout', 'refund', 'all or nothing', 'authorization and capture'])

K.lesson('hot', 'When everybody wants the same row', f'''
<h3>A hundred phones at half the price</h3>
<p>Now the interviewer changes the task. There is no stadium any more. An online shop sells 100 phones at half the price, today at noon. The phones are all equal, and nobody chooses a particular one. It sounds easier. In fact something new becomes hard.</p>
<p>In the stadium the crowd spreads over 60,000 rows. Two people fight only when they touch the same chair. Here there is one number, the stock, and every buyer wants to change it. Picture a bank with a hundred open windows, and all customers need the signature of the same manager. The windows are of no use. Everybody stands before one door. Such a piece of data is called a hot row or a hot key. The comparison is kind to the manager, who may at least go faster when he sees the line. A database row takes the same time for each one.</p>
<h3>How many can pass the door</h3>
<p>Work it out. A change of the stock in Postgres locks the row until the transaction is finished, and finishing means that the disk has confirmed it. Say that this takes 5 milliseconds. Then 1 ÷ 0.005 = 200 changes per second go through, one after the other. More processors do not help, since there is one row. If 20,000 people press the button in the first second, the last of them would wait 100 seconds. Long before that, all connections of the database are taken by waiting people, and the rest of the shop, which has nothing to do with the phones, stops as well.</p>
{fx('Limit of a hot row', '<p>changes per second ≤ 1 ÷ time for which the lock is held</p>', 'Shorten the time under the lock, or have more than one row.', key=True)}
<p>From this formula follow the ways out. Make the time shorter: do everything else before the lock, and touch the hot row as the last step. Or ask somebody quicker: a store in memory needs microseconds and not milliseconds. Or cut the number in several parts. Or let nobody through who cannot win.</p>
<h3>The quick guard at the door</h3>
<p>Redis keeps its data in memory and carries out one command after the other. That is exactly the cinema window, only that it serves many thousands of people per second. But the old mistake can be made here as well. If the program first reads the stock and then lowers it, these are two commands, and others come in between.</p>
<p>Redis offers a cure. We can send a small program, a script in the language Lua, and Redis runs it from beginning to end without letting anyone else in. Our script checks whether this person has bought already, checks the stock, lowers it, remembers the buyer and puts the order into a stream, which is a list that workers read. The next program lets 5,000 people rush at 100 phones, first in the careless way and then with the script.</p>
{real('flash', FLASH, {10: 'One phone for each person, also when somebody presses twice.', 11: 'Look at the stock.', 12: 'Lower it. Nobody can have come between these two lines.', 14: 'The order is safe in the stream before the buyer hears yes.', 20: 'The careless way: two commands, and a gap between them.'},
       why='Forty threads act as the crowd.', needs=('redis',))}
<p>In the careless way more than 100 phones were sold and the stock fell below zero. The exact number changes with each run, so the program only prints that it happened. Forty workers saw the last phone together. With the script exactly 100 were sold and the stock is 0. We sent 5,300 requests, because 300 people pressed twice. 5,100 times the answer was sold out, and the other 100 answers told a buyer that he already has his phone. The last lines ask once more as a buyer and get the word already, and they show that 100 orders are waiting in the stream.</p>
<p>Behind the stream workers now write the 100 orders into Postgres, calmly, one after the other. The crowd never touched the database. And since a buyer can appear in the set only once, it does not matter that a worker may process an order twice, if the table has the buyer and the sale as a unique key.</p>
<h3>What if Redis forgets</h3>
<p>Redis lives in memory. If it crashes in the middle of the sale and has no copy, the stock and the list of buyers are gone. If its copy takes over, the last moments may be missing, because copies are sent without waiting. Then a few phones could be sold twice. Ask what this costs. For phones the shop writes a kind letter to three people and sends them a phone at the normal cost. For a chair with a number the same mistake puts two people in front of one seat in the stadium. So the same tool is fine for one and wrong for the other. In both cases the final word belongs to Postgres, which refuses order number 101, and the workers then apologise to its buyer.</p>
<h3>Several smaller piles</h3>
<p>Without Redis one can cut the pile. The 100 phones are stored as ten rows with ten phones each. A buyer is sent to one of the rows by chance, and ten people can buy at the same time. This is called splitting a counter. It is a cheap trick, and it has a tail that you should see for yourself. Play the second example, and then the third.</p>
{viz('sdyhot')}
<p>With one part, eight buyers need eight rounds. With four parts, two rounds. In the third example chance sends four of six buyers to part 1, which holds only 2 phones. Two of them find it empty and must look in the next part, and one walks through all of them before he gets the last phone. So the split is quick at the beginning and becomes slow at the end, just when people are most nervous. The usual answer is to join the parts again when little is left, or to look at all of them in one go.</p>
<p>Splitting is excellent for numbers that only grow, such as likes, since nobody needs to know whether there is one left. For stock it is a compromise. Use it when the count is large, and use the guard at the door when it is small.</p>
<h3>Say no before the counter</h3>
<p>The best idea is again the simplest. 100 phones and 200,000 people. Whoever is number 5,000 in the line has no chance, whatever our database can do. So the outer servers let the first 500 or so through and tell all others within a millisecond that it is over. Once the stock is 0, a small sign &ldquo;sold out&rdquo; is copied to all app servers, and from then on nobody asks Redis any more. A person who gets a quick no is sad for a minute. One who sees a turning wheel for ten minutes and then an error writes about it.</p>
<h3>Which way when</h3>
{table(['Situation', 'Take', 'Because'], [
    ['Numbered seats', 'One row for each seat, one statement with a condition', 'The crowd spreads by itself'],
    ['Many equal things, up to some hundred orders per second', 'One counter in Postgres, touched last', 'Simple and exact'],
    ['Few equal things, huge crowd', 'A script in Redis, then a stream, then Postgres', 'The crowd never meets the database'],
    ['Huge stock, many orders', 'The counter in parts', 'Work side by side, some care at the end']])}
<p>In words: look first at whether the row is really hot. 200 changes per second are a lot for most shops, and then the plain counter wins. Only when you have a number above this limit does the extra machinery pay for the night in which it breaks.</p>
<p>It is often said that a queue solves such a rush. A queue changes when the work is done, and the answer with it. If you put 200,000 wishes into a queue and answer &ldquo;we will tell you later&rdquo;, you must look at 199,900 of them only to say no. Decide at the door, and put only the 100 winners into the queue.</p>
''', kw=['hot row', 'inventory', 'oversell', 'Lua script', 'Redis stream', 'sharded counter', 'flash sale', 'stock'])

K.lesson('room', 'The waiting room', f'''
<h3>The number machine at the office</h3>
<p>You enter a public office, and by the door stands a small machine. You take a number, 214. A sign on the wall shows 187. You sit down and read. Nobody pushes, nobody has to guard his place, and the people behind the counters work at the same calm speed whether ten or two hundred are waiting. Now imagine the same office without the machine. Two hundred people stand at three counters and speak at the same time. The clerks spend the day saying &ldquo;not now&rdquo;, and at noon nobody has a passport.</p>
<p>A waiting room for a website is this machine. The number is a ticket in your browser, the sign is a line of text that is renewed every few seconds, and the counters are our shop. One thing is much harder for us. In the office you can see who has left. On the web people simply close the page, and nobody tells us.</p>
<h3>Why a full shop sells nothing</h3>
<p>One could think that a server under too much load does what it can and the rest waits. It is worse. A server that gets 25 times too many requests works on all of them a little. Each takes 25 times as long. After ten seconds the browsers give up and ask again. The server finishes work for people who have left already. All its strength goes into answers that nobody reads. In the chapter on resilience we called this a system that stays broken even though its machines are healthy.</p>
<p>Watch it happen first without a waiting room and then with one. The people, the tickets and the shop are the same in both.</p>
{viz('sdyroom')}
<p>With open doors all 100,000 people are inside at once, 25 times more than the shop can serve. After six minutes 500 of 10,000 tickets are sold. With the waiting room 4,000 are inside, about 2,000 leave each minute, and just as many enter. All tickets are gone after 5 minutes. No server was added. The model in this animation is simple, and the numbers of a real shop differ, but the direction is the one that every overloaded system shows.</p>
<h3>How many to let in</h3>
<p>We need the number of people who may enter per second. A law from the chapter on numbers gives it, Little&rsquo;s law: the number of people inside equals the number who enter per second times the time each one stays. If the shop can serve 9,000 at the same time and each stays for 180 seconds, then 9,000 ÷ 180 = 50 may enter per second.</p>
<p>Now we can also calculate who still has a chance. 60,000 tickets at 2.5 for each basket need 24,000 buyers. If 60 percent of those who enter really buy, 40,000 must enter. So number 40,000 in the line is about the last one with a real chance, and everybody behind it should be told.</p>
{run('room')}
<p>The first two lines compare two sizes of the shop. With room for 3,000 the sale lasts 40 minutes, and with room for 9,000 it lasts 13. The last chance is number 40,000 in both cases, because it depends only on the tickets. Of two million people 1,960,000 wait for nothing. This is the most important sentence for the organiser, and it is not a technical one. Tell them after the first minute. If you change visit to 120, because the page has fewer steps, more people enter per second and the sale ends earlier. So a shorter checkout is worth as much as more servers.</p>
<h3>How the machine is built</h3>
<p>The waiting room itself will be hit by two million people, so it must be the simplest thing in the whole system. It lives at the edge, near the users, in front of everything else. It gives each new visitor a ticket: a random name, the time of arrival, and a signature that only we can make. The browser keeps it in a cookie. We store nothing for each person. When the browser asks again, the edge checks the signature, compares the arrival with the sign on the wall, and either opens the door or answers with a small page of a few kilobytes.</p>
<p>The sign on the wall is one single value: everyone who arrived before 10:00:07 may enter. A small program in the middle moves it forward. It counts who is inside, compares with the limit, and lets the next seconds in. The edge servers read this value every second or two. So the central part has a handful of requests per second, though millions look at its result.</p>
<p>After the door the visitor gets a second signed pass, valid for perhaps 15 minutes. The app servers accept nobody without it. This is essential. Without the check, robots go straight to the address of the shop and laugh about the line.</p>
{story('A waiting room for many customers', '16 June 2021, Cloudflare', '<p>The team describes how it built a waiting room that runs in many data centres at once. The customer sets how many people may be active on the site. Free places are this limit minus the people who have been let in, and each data centre gets a share of them that follows its share of the traffic two minutes earlier. The ticket of a visitor is an encrypted cookie. People who arrive in the same minute share one place in the line, so the system counts groups and not single persons. The waiting time is estimated from the people in front divided by those who are let in per minute, for example 60 people at 30 per minute give 2 minutes. The post also names the price: with old numbers a data centre can let in a few too many for a short time.</p>', 'https://blog.cloudflare.com/building-waiting-room-on-workers-and-durable-objects')}
<p>Two ideas in it deserve to be copied. Counting groups of one minute makes the bookkeeping tiny. And accepting a small error in the number of people inside allows data centres to decide alone. The shop can bear 9,100 people as well as 9,000. This is where being exact would cost a lot and bring nothing.</p>
<h3>First come, or a lottery</h3>
<p>If the first to arrive wins, everybody presses reload at 9:59:59, and robots win by milliseconds. A common way is to open the waiting room half an hour early. Everyone who is there at ten gets a random place, and those who come later are put behind them in order. Then being quick does not help any more, and the terrible peak in the first second disappears, because people come during half an hour. A rule that is fair to people turned out to be good for machines as well.</p>
<p>Against robots you add several modest things: an account with a verified phone number, limits for each card, invitations that are sent out before. Each can be beaten alone. Together they make it expensive. It would be wrong to promise the interviewer that robots can be kept out completely.</p>
<h3>What the line costs</h3>
<p>A waiting room is honest, and it is still a wall in front of your shop. If the limit is set too low, you turn customers away while the servers sleep. So the limit follows the health of the shop: if the answers are quick, let in more, and if they become slow, let in fewer. Practise the opening with artificial visitors before the real day. And the room must be able to fail in a safe way. If it does not know the sign, it keeps the door closed for new people and lets those with a valid pass go on.</p>
<p>Some product owners fear that a line drives buyers away. The choice is never between a line and no line. The line exists as soon as more people come than fit in. We only decide whether it stands before the door in good order or inside the database.</p>
{see('system-design', 'sd-rate-limiting', 'Rate limiting and load shedding', 'Other ways to refuse work early, and why it saves the rest.')}
''', kw=['waiting room', 'admission control', 'Little\'s law', 'load shedding', 'virtual queue', 'fairness', 'bots', 'signed cookie'])

K.lesson('fail', 'When it goes wrong, and the next questions', f'''
<h3>The dress rehearsal</h3>
<p>Before a premiere a theatre plays the whole piece once for nobody. A lamp falls down, a door jams, the king forgets his crown. Everyone is glad that it happened on Thursday. A sale that happens once and lasts eleven minutes needs such a Thursday more than any other system, because there is no second evening. In an interview the rehearsal takes place in your head. You walk through the sale and let one thing break after the other.</p>
<h3>The database fails at 10:04</h3>
<p>12,000 seats are sold, 9,000 are held, and the machine with Postgres dies. A replica, a second server that receives all changes, takes over after perhaps thirty seconds. The question is whether it has everything. If the main server said yes to a buyer before the replica had the change, a sold seat may turn green again. For this table we therefore choose synchronous replication, taught in the chapter on replication: a change counts only when the second server has it as well. Each write becomes a few milliseconds slower. We have 120 writes per second, so nobody notices. This is a good example of a promise that is cheap because the load is small.</p>
<p>During the thirty seconds the waiting room lets nobody in, and the page says &ldquo;one moment please&rdquo;. All running holds are extended by a minute with one single update when the database is back. It costs one line, and nobody loses a seat because of our accident.</p>
<h3>The bank says yes, and we do not hear it</h3>
<p>The answer of the payment service gets lost. The order stays in the state paying. The buyer sees a turning wheel and pays again with another card. If each attempt has its own number and is tied to the same order, we can see both. A worker asks the bank about every order that has been waiting for longer than two minutes. If both payments went through, one is returned at once. The buyer may be nervous for some minutes, and at the end there is one ticket and one payment. The next chapter works all this out.</p>
<h3>The mail with the ticket is sent twice, or never</h3>
<p>The worker that sends mails may crash after sending and before noting it. Then the mail goes out twice. This does no harm, because the ticket has a number, and the gate of the stadium accepts each number once. The opposite would be bad, a sold seat without a mail. That is why the task &ldquo;send the ticket&rdquo; is written into a table in the same transaction that sells the seat. This pattern is called an outbox, and we built it in the chapter on delivery. A sold seat without a mail task cannot exist.</p>
<h3>At the gate</h3>
<p>60,000 people enter within two hours, about 8 per second on average and perhaps 40 at the worst moment. The scanners in a stadium often lose the network, because 60,000 phones use it as well. So each scanner has the list of valid tickets on board and works alone if it must. Then the same ticket could be shown at two gates that do not hear of each other. We accept this for a short time, compare the lists as soon as there is a connection, and give each block of seats to one gate, so that a copy usually shows up at the same scanner. Here we choose to stay open and to be a little less strict. For the sale we chose the opposite. The harm decides, not the taste.</p>
{field('the numbers on the wall during a sale', [
    ['Seats sold for each minute', 'The heart of the evening. If it falls while seats are free, find out where people are stuck'],
    ['People inside and the time for an answer', 'Steers how many are let in'],
    ['Share of holds that end without a sale', 'If it rises suddenly, the payment is ill, although our own servers are green'],
    ['Orders in the state paying for more than two minutes', 'Each of them is a person who has paid or not and does not know it'],
    ['Seats with more than one valid ticket', 'Must be 0. Count it each minute with a query, although the constraint forbids it']])}
<h3>Three questions with weak and strong answers</h3>
<p><b>Would you lock the row or use a version number.</b> A weak answer is optimistic, because locks are slow. A strong answer asks how many people want the same row. For different seats both are fine. For one seat that fifty people touch, optimistic means that 49 have worked for nothing, and that is all right, since we tell them no and do not let them try again. If they had to try again, as with a counter, versions would be the worst choice, because in each round only one succeeds. For the seat I use a single statement with the condition, and a unique constraint below it.</p>
<p><b>How do you find four seats next to each other.</b> A weak answer searches in the browser. A strong answer sees that this is a search plus a hold. The map copy proposes groups of four from data that is one second old. The hold then tries to take exactly these four, all or nothing. If one is gone, the server takes the next proposal, up to three times. We never lock a whole row of the stadium while we search. And I would mention that groups leave single empty seats behind, which organisers dislike, so the proposal should prefer groups that leave no gap.</p>
<p><b>What if two countries sell seats of the same stadium.</b> A weak answer places a copy of the database in both countries and lets both write. Then two people buy the same seat in the same second, and the conflict is found later. A strong answer keeps one place of truth for each event, near the stadium. Reading the map works from copies everywhere. The hold travels around the world once, perhaps 200 ms, and people do not notice this in a step that ends with typing a card number. If somebody insists on local writes, give each country its own block of seats and move blocks between them when one is empty.</p>
<h3>What the levels add</h3>
<p>A beginner finds the double sale and one cure for it. With experience comes the hold with its end and the late payment. A senior engineer sees that the crowd and the chair are two separate problems, calculates that the database has little to do, and spends the time on the waiting room and on the failures. A staff engineer talks to the business: a lottery takes away the peak, invitations make the crowd known in advance, and several dates on one morning should not open at the same minute. The cheapest scaling is often a change of the rules.</p>
{ladder('Only one person can sit on a chair. So the shop puts your name on it for ten minutes while you pay. If you do not pay, the name disappears.',
 'Reading a free seat and then writing it are two steps, and others can act in between. Use one UPDATE with the condition that the seat is still free, and count the changed rows. A hold is a state with an owner and an end time.',
 'Separate the crowd from the conflict. Admission control follows Little&rsquo;s law. Conflict is handled by a conditional write and a unique constraint. A hot counter is limited by one over the time under the lock, so decide in memory or split it, and let a transactional store have the last word.',
 'Selling the last unit needs agreement, so it cannot be done by several copies that accept writes without talking to each other. Escrow methods give each copy a share of the stock that it may sell alone, and talking is needed only when a share is used up. That is the theory behind the counter in parts and the block of seats for each country.', title='One chair, one person, at four depths')}
<h3>The last four minutes</h3>
<p>Say it calmly. Seats are rows in one Postgres with a second server that confirms each write. A seat is taken by one statement with a condition, held for ten minutes, and checked again when the money comes. A waiting room lets in 50 people per second, so that the shop always works at its best speed. The weak point is the payment service, which we do not own, and against it we have longer holds and a worker that asks. I would open the first sale with a small event and artificial visitors, and watch the seats sold for each minute.</p>
{see('system-design', 'sd-delivery', 'Delivery guarantees', 'The outbox, repeated messages, and how one effect is reached.')}
''', kw=['failure modes', 'synchronous replication', 'outbox', 'scanner', 'interview questions', 'adjacent seats', 'monitoring'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Two problems</b>: a crowd that is too large and a chair that exists once. Solve them in different places.',
    '<b>The suitcase</b>: 60,000 seats are 6 MB and 40 orders per second. The database is small, the rings around it are large.',
    '<b>Look and write</b>: between the two the world may change. One statement with a condition closes the gap, a unique constraint is the net.',
    '<b>Hold</b>: a state with an owner and an end. Everybody compares it with the clock, and it is checked again when the money arrives.',
    '<b>Hot row</b>: at most one change for each time that the lock is held. Decide in memory, split the counter, or say no at the door.',
    '<b>Waiting room</b>: let in as many as leave. A full shop sells nothing, and people without a chance should hear it early.'],
    'Next: Payments, wallet and stock exchange, where every number must add up.')}
{files('Two tasks: decide who may take a seat while holds run out, and find out who in the line still has a chance.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Two buyers both see that a seat is free, and both buy it. What went wrong?', ['The database was too slow', 'Looking and writing were two steps, and the other one acted in between', 'The seat map was too old', 'One of them cheated'], 1, 'Two hands on the last loaf.', 'Both saw the truth of that moment. A faster database makes the gap smaller but does not close it. An old map alone does no harm, since the exact check happens when the seat is taken.')
K.quiz('e', 'What is a hold?', ['A lock in the database that stays open for ten minutes', 'A state with an owner and an end time', 'A copy of the seat map', 'A place in the waiting room'], 1, 'The coat on the chair.', 'It is ordinary data that everybody can read and compare with the clock. An open transaction for ten minutes would keep connections busy and could stay forever. The place in the waiting room comes earlier and says nothing about a seat.')
K.quiz('e', 'The largest event has 60,000 seats of 100 bytes. What follows for the database?', ['It must be split over many machines', 'It is small, so one machine with transactions is enough for the data', 'It must be a column store', 'It cannot hold the images'], 1, 'The stadium in a suitcase.', '6 MB fit into the memory of any machine. Splitting would add work and take away simple transactions. The images do not belong into the database at all, they come from the CDN.')
K.quiz('m', 'Fifty people want one seat. Each needs 20 ms for checks. Why was the way with FOR UPDATE slower for the crowd?', ['Because FOR UPDATE sells the seat twice', 'Because each one holds the row while thinking, and the others wait in a line', 'Because it reads the whole table', 'Because versions need no database'], 1, '50 × 0.02 seconds.', 'The lock was correct and sold one ticket. It only forces the fifty to think one after the other. With versions or a single statement they think at the same time, and only the write is in order.')
K.quiz('m', 'The bank confirms a payment two minutes after the hold has ended. What is right?', ['Sell the seat, since money has arrived', 'Check whether the seat still belongs to this person or is free, and refund if it is not', 'Refund always', 'Wait for the next hold to end'], 1, 'The word of the bank is about money.', 'If the seat is still free, it can be taken again, and everybody is happy. If somebody else has it, only the refund is left. Selling without looking gives two people one chair. Always refunding would send away people whose seat is still there.')
K.quiz('m', 'Why does the hold not depend on a cleaning job?', ['Cleaning jobs are forbidden', 'Everybody who looks compares the end time with the clock, so the hold ends by itself', 'Because Redis deletes it', 'Because holds never end'], 1, 'The coat becomes invisible.', 'If a job had to free the seats, a stopped job would block the stadium. With the comparison the end is exact. A job may still tidy up the table. Our program has no Redis for the holds.')
K.quiz('m', 'Two families want the seats 3 and 4, one asks for 4 and 3. How do you avoid a deadlock?', ['Lock the seats always in the same order', 'Lock the whole stadium', 'Use a larger timeout', 'Let only one family buy per minute'], 0, 'Sort before you lock.', 'Then both begin with seat 3, one waits and nobody holds what the other needs. Locking the stadium would also avoid it and bring the sale to a stop. A timeout only ends the embrace after it has happened.')
K.quiz('m', 'The shop can serve 6,000 people at once, and each stays 120 seconds. How many may enter per second?', ['720,000', '50', '20', '6,000'], 1, 'People inside = arrivals per second × time inside.', 'Little&rsquo;s law gives 6,000 ÷ 120 = 50. Multiplying gives 720,000, a number without a meaning here. Letting in 6,000 every second would fill the shop 120 times over.')
K.quiz('h', 'A stock counter is locked for 4 ms for each order. 1,000 orders per second arrive. What happens?', ['It works, because databases are fast', 'At most 250 per second pass, the line grows, and it can take all connections', 'Four processors solve it', 'The counter becomes negative'], 1, '1 ÷ 0.004.', 'One row is changed by one transaction at a time. More processors do not change that. The counter stays right, so a negative number is not the problem. The danger is that waiting orders use up the connections and stop the rest of the shop.')
K.quiz('h', 'In the careless flash sale more than 100 phones were sold, though Redis runs one command after the other. Why?', ['Redis lost data', 'GET and DECR are two commands, and others came between them', 'The threads used different Redis servers', 'DECR is not exact'], 1, 'Each command alone is safe, the pair is not.', 'Forty workers read that 1 is left, and all of them lowered it. Each DECR was exact, which is why the stock fell below zero. A script joins the look and the change into one step.')
K.quiz('h', 'The waiting room does not know how many people are inside, because its central part does not answer. What should it do?', ['Open the door fully', 'Keep the door closed for new people and let those with a valid pass continue', 'Send everybody home', 'Delete all tickets'], 1, 'Closed is better than open.', 'An open door brings the crowd into the shop, and then nobody buys. The passes are signed, so they can be checked without the central part. Sending everybody home would give up places in the line that people have waited for.')
K.quiz('x', 'Which change takes away the largest part of the peak at ten?', ['A faster programming language', 'Opening the waiting room at 9:30 and giving random places at ten', 'A second database', 'Larger pictures'], 1, 'Change the rules.', 'If a millisecond of advantage is worth nothing, people come during half an hour and not in one second. A faster language or a second database makes the wall a bit higher and leaves the wave as it is.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An event has 45,000 seats, and an average order has 3 tickets. How many orders are needed to sell it out?', '15000', 'Seats divided by tickets for each order.', ['Each order takes 3 seats.', '45,000 ÷ 3.', eq('15,000 orders')], check=15000)
K.calc('e', '900,000 people arrive within 60 seconds. How many per second is that?', '15000', 'Divide by the seconds.', ['One minute has 60 seconds.', '900,000 ÷ 60.', eq('15,000 people per second')], check=15000)
K.calc('m', 'Changing the stock holds the lock for 8 ms. How many changes per second are possible at most?', '125', 'One second has 1,000 ms.', ['Only one transaction at a time can change the row.', '1,000 ÷ 8.', eq('125 changes per second')], check=125)
K.calc('m', 'The shop has room for 12,000 people, and each stays 4 minutes. How many may enter per second?', '50', 'Little&rsquo;s law, with the time in seconds.', ['4 minutes are 240 seconds.', '12,000 ÷ 240.', eq('50 people per second')], check=50)
K.calc('m', '30,000 tickets are for sale. A buyer takes 2 on average, and half of the people who enter buy. What is the number in the line of the last person with a chance?', '30000', 'First the buyers, then the people who must enter.', ['Buyers: 30,000 ÷ 2 = 15,000.', 'Only half buy, so 15,000 ÷ 0.5 must enter.', eq('about number 30,000')], check=30000)
K.calc('h', 'A stock is split into 8 rows. Each change holds its row for 5 ms, and the buyers spread evenly. How many orders per second can pass, and how many seconds do 4,000 orders need? Give the seconds.', '2.5', 'Limit of one row, times 8.', ['One row: 1,000 ÷ 5 = 200 per second.', '8 rows: 1,600 per second.', eq('4,000 ÷ 1,600 = 2.5 seconds')], check=2.5)
K.calc('h', 'During a sale 30 holds begin per second, for 2.5 seats each, and each lasts 600 seconds if it is not paid. 40 percent are never paid. How many seats are blocked in vain at any moment?', '18000', 'Little&rsquo;s law for the holds that nobody pays.', ['Unpaid holds: 30 × 0.4 = 12 per second.', 'Each blocks for 600 seconds, so 12 × 600 = 7,200 holds at a time.', eq('7,200 × 2.5 = 18,000 seats')], check=18000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('seats', 'm', 'Holds that end by themselves',
         '<p>Write <code>seats(events, length)</code>. There is one seat. events is a list of <code>(minute, kind, who)</code> in the order of time. kind is "hold" or "pay". A hold succeeds if the seat is free or if the last hold has ended. A hold made at minute m is valid until minute m + length, and at that minute it has ended. A pay succeeds if the seat is held by this person and the hold has not ended. A sold seat stays sold. Return the list of answers, True or False, one for each event.</p>',
         '''
def seats(events, length):
    # your code here
    return []
''', [('seats([(0, "hold", "A"), (5, "hold", "B"), (8, "pay", "A"), (20, "hold", "B")], 10)', [True, False, True, False]), ('seats([(0, "hold", "A"), (10, "hold", "B"), (12, "pay", "A"), (13, "pay", "B")], 10)', [True, True, False, True]), ('seats([(0, "hold", "A"), (12, "pay", "A")], 10)', [True, False]), ('seats([], 10)', [])],
         '''
def seats(events, length):
    state, holder, until, answers = "free", None, 0, []
    for minute, kind, who in events:
        ok = False
        if kind == "hold" and (state == "free" or (state == "held" and minute >= until)):
            state, holder, until, ok = "held", who, minute + length, True
        elif kind == "pay" and state == "held" and holder == who and minute < until:
            state, ok = "sold", True
        answers.append(ok)
    return answers
''', 'Never change the state only because time has passed. Compare the end with the minute of the event.', '<p>The second test is the difficult minute of the lesson. A pays after the end, and B already has the seat. Code that only looks at whether the seat is held, and forgets by whom, sells the seat of B to A. In the third test nobody else wants the seat, and a kinder shop could take it again. The task asks for the strict version.</p>')
K.assign('line', 'm', 'Who still has a chance',
         '<p>Write <code>line(tickets, basket, share, number, per_minute)</code>. basket is the average number of tickets in an order, share is the part of the visitors who buy, between 0 and 1. number is the place of a person in the line, beginning with 1. per_minute people are let in each minute. Return <code>(True, minutes)</code> if the person is let in before the tickets are gone, with the waiting time in whole minutes rounded up, else <code>(False, 0)</code>. Someone has a chance if number is at most tickets ÷ basket ÷ share.</p>',
         '''
def line(tickets, basket, share, number, per_minute):
    # your code here
    return (True, 0)
''', [('line(60000, 2.5, 0.6, 5120, 3000)', (True, 2)), ('line(60000, 2.5, 0.6, 40001, 3000)', (False, 0)), ('line(100, 1, 0.5, 200, 50)', (True, 4)), ('line(100, 1, 0.5, 201, 50)', (False, 0))],
         '''
import math

def line(tickets, basket, share, number, per_minute):
    last = tickets / basket / share
    if number > last:
        return (False, 0)
    return (True, math.ceil(number / per_minute))
''', 'First find the last number with a chance, then the time.', '<p>The first test is the fan from the lesson with number 5,120. With 3,000 people per minute she waits up to 2 minutes. The second one is a single place too late and should hear it at once. In a real shop share is a guess that is corrected during the sale, so leave some room before you tell people to go home.</p>')

K.must('Conditional write', 'UPDATE seat SET state = sold WHERE id = ... AND state = free. One changed row means yes, zero means somebody was first.')
K.must('Unique constraint', 'One ticket for each seat, enforced by the table. It holds even if the code above it is wrong.')
K.must('Hold', 'Owner and end time as data. Available means free or run out. Check again when the money arrives.')
K.must('Hot row', 'Changes per second ≤ 1 ÷ time under the lock. Decide in memory with one script, split the counter, or say no early.')
K.must('Waiting room', 'People per second = room in the shop ÷ time of a visit. If in doubt, closed.')
K.must('Same order', 'Lock several rows always in the same order, all or nothing.')

T = K.topic(
    slug='sd-case-booking', topic='sd-case-booking', step=(1, 'Case studies: products people use', 'sd-i1', 'Eight products designed from the first question to the last failure.', 'Advanced to staff'),
    title='Design ticket booking and flash sales', short='Tickets and flash sales', badge='8.6', minutes=150,
    lead='Two million people press a button at ten in the morning, and there are 60,000 chairs. You let fifty buyers fight for one seat on a real Postgres and see fifty tickets come out, then exactly one. You build holds that end by themselves, sell a hundred phones to five thousand people with a script in Redis, and calculate how many people a waiting room should let in.',
    desc='design Ticketmaster, design BookMyShow, seat reservation, double booking, optimistic locking, pessimistic locking, SELECT FOR UPDATE, seat hold with expiry, flash sale, oversell, hot row, Redis Lua script, sharded counter, virtual waiting room, admission control',
    summary='Ticket booking and flash sales: one seat for one person, holds that end by themselves, a hot counter, and a waiting room that keeps the crowd outside.',
    keywords=['ticket booking', 'flash sale', 'double booking', 'locking', 'seat hold', 'inventory', 'waiting room', 'hot row'],
    recap='<p>Keep the crowd outside and the truth in one small table. Decide in the moment of the write, and check once more when the money comes.</p>',
    added='2026-12-25')
