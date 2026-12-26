# Distributed systems theory 4.2: time, order and ids. Checked against Cloudflare, "How and why the leap second affected
# Cloudflare DNS" (midnight UTC on 1 January 2017, a negative time difference handed to rand.Int63n, about 0.2 percent of DNS
# queries at the peak, most affected machines patched within 90 minutes, everything by 06:45 UTC), Google Public NTP, "Leap
# smear" (24 hours, linear, noon to noon, about 11.6 ppm), Lamport, "Time, Clocks, and the Ordering of Events in a
# Distributed System", CACM 21(7), July 1978 (happened before, IR1, IR2, any total order of the processes breaks ties),
# Kulkarni, Demirbas, Madeppa, Avva, Leone, "Logical Physical Clocks", Buffalo TR 2014-04 (algorithm of figure 5, 48 and 16
# bits), Corbett and others, "Spanner", OSDI 2012 (TT.now, 1 to 7 ms over a poll interval of 30 s, 200 microseconds per second
# of drift, GPS and atomic clocks, commit wait, bad CPUs six times more likely than bad clocks), RFC 9562, May 2024 (UUIDv4 with
# 122 random bits, UUIDv7 with 48 bits of milliseconds, section 2.1 on index locality, 6.2 on counters, 8 on timestamps), the
# README of Twitter Snowflake (41, 10 and 12 bits, 69 years, refuses when the clock runs backwards) and the PostgreSQL 18
# release notes (uuidv7). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from pykit import chapter, run, files, grow
from coreaikit import recap
from sdkit import see, real, pg, story, field, setup, lab

chapter('sd-clocks-ids')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('ntp', r'''
# How a computer asks for the time. The server is right, our clock is 300 ms behind.
def ask(there, inside, back, our_error=-300):
    """All in ms. Returns what the computer calculates from its four readings."""
    true = 10_000                                  # the true time when we ask
    t1 = true + our_error                          # our clock, when the question leaves
    t2 = true + there                              # clock of the server, when it arrives
    t3 = t2 + inside                               # clock of the server, when the answer leaves
    t4 = t3 + back + our_error                     # our clock, when the answer arrives
    travel = (t4 - t1) - (t3 - t2)
    offset = ((t2 - t1) + (t3 - t4)) / 2
    return t1, t2, t3, t4, travel, offset

print("  there  back      t1     t2     t3     t4   travel   correction   still wrong by")
for there, back in [(20, 20), (100, 100), (20, 100), (10, 210)]:
    t1, t2, t3, t4, travel, offset = ask(there, 5, back)
    print(f"{there:7d}{back:6d}{t1:8d}{t2:7d}{t3:7d}{t4:7d}{travel:9d}{offset:13.0f}{300 - offset:17.0f} ms")

print()
for ppm in (20, 50, 200):
    print(f"a clock that is {ppm:3d} millionths too fast gains {ppm * 86400 / 1000:7.1f} ms a day, "
          f"{ppm * 30 / 1000:4.1f} ms in 30 seconds")
''')

K.code('lww', r'''
# The later timestamp wins. Two servers, and the clock of the second one is a little behind.
import random

class Register:
    def __init__(self):
        self.stamp, self.value = -1, None

    def write(self, stamp, value):
        if stamp > self.stamp:
            self.stamp, self.value = stamp, value
            return True
        return False                            # an older stamp: thrown away, and nobody is told

one = Register()
print("true time 1000, server A stamps 1000:", one.write(1000, "Main Street"))
print("true time 1050, server B stamps  950:", one.write(1050 - 100, "Station Road"))
print("the register says:", one.value)

print()
print("clock error   confirmed writes that vanished although they came later")
for error in (0, 10, 50, 100, 500):
    random.seed(2)
    r, true, lost = Register(), 0, 0
    for n in range(10_000):
        true += random.randint(1, 100)          # about 50 ms between two writes of the same key
        behind = error if random.random() < 0.5 else 0
        if not r.write(true - behind, n):
            lost += 1
    print(f"{error:8d} ms   {lost:5d} of 10000")
''', long=True)

K.code('lamport', r'''
# Lamport clocks. Nobody looks at the wall. Everybody only counts.
story = [
    ("Asha",  "writes the list",   None),
    ("Chen",  "makes tea",         None),
    ("Asha",  "sends the list",    "list"),
    ("Bilal", "gets the list",     "list"),
    ("Bilal", "goes shopping",     None),
    ("Chen",  "washes the cups",   None),
    ("Bilal", "sends the bill",    "bill"),
    ("Chen",  "gets the bill",     "bill"),
]
clock = {"Asha": 0, "Bilal": 0, "Chen": 0}
on_the_way = {}
seen = []
for who, what, letter in story:
    if letter in on_the_way:                       # receive: jump past the number on the letter
        clock[who] = max(clock[who], on_the_way.pop(letter))
    clock[who] += 1                                # every event counts one up
    if what.startswith("sends"):
        on_the_way[letter] = clock[who]            # the letter carries the number
    seen.append((clock[who], who, what))

for number, who, what in seen:
    print(f"{who:6s} {number}  {what}")
print()
print("one order for everybody, ties broken by name:")
print(" / ".join(f"{n}{who[0]}" for n, who, what in sorted(seen)))
''')

K.code('vector', r'''
# Vector clocks: one counter for each participant. Now "neither knew of the other" becomes visible.
def merge(a, b):
    return {k: max(a.get(k, 0), b.get(k, 0)) for k in sorted(a.keys() | b.keys())}

def compare(a, b):
    keys = a.keys() | b.keys()
    less = all(a.get(k, 0) <= b.get(k, 0) for k in keys)
    more = all(a.get(k, 0) >= b.get(k, 0) for k in keys)
    return "the same" if less and more else "before" if less else "after" if more else "concurrent"

class Basket:
    """One key in a store that keeps every version it cannot put in order."""
    def __init__(self):
        self.versions = []

    def read(self):
        seen = {}
        for clock, _ in self.versions:
            seen = merge(seen, clock)
        return seen, [value for _, value in self.versions]

    def write(self, me, seen, value):
        clock = dict(seen)
        clock[me] = clock.get(me, 0) + 1
        self.versions = [(c, v) for c, v in self.versions if compare(c, clock) != "before"]
        self.versions.append((clock, value))
        return clock

b = Basket()
first = b.write("phone", {}, "milk")
print("phone writes milk:            ", b.versions)
seen, _ = b.read()                                # both devices read this version
b.write("phone", seen, "milk, tea")
print("phone adds tea:               ", b.versions)
b.write("laptop", seen, "milk, rice")             # the laptop did not know of the tea
print("laptop adds rice, unaware:")
for clock, value in b.versions:
    print("    ", clock, value)
print("the two are", compare(b.versions[0][0], b.versions[1][0]))
seen, values = b.read()
b.write("phone", seen, "milk, tea, rice")         # a person or a program has put them together
print("after merging:                ", b.versions)
''', long=True)

K.code('hlc', r'''
# A hybrid clock: as close to the wall clock as possible, and never out of order.
class Hybrid:
    def __init__(self, name, error):
        self.name, self.error, self.l, self.c = name, error, 0, 0

    def now(self, true):                              # a local event, or a message leaves
        wall = true + self.error
        if wall > self.l:
            self.l, self.c = wall, 0
        else:
            self.c += 1
        return self.l, self.c

    def receive(self, true, stamp):                   # a message with a stamp comes in
        wall, (ml, mc) = true + self.error, stamp
        new = max(wall, self.l, ml)
        if new == self.l == ml:
            self.c = max(self.c, mc) + 1
        elif new == self.l:
            self.c += 1
        elif new == ml:
            self.c = mc + 1
        else:
            self.c = 0
        self.l = new
        return self.l, self.c

a, b = Hybrid("A", 0), Hybrid("B", -100)              # the clock of B is 100 ms behind
s1 = a.now(1000)
print("true 1000  A writes            wall", 1000, " stamp", s1)
s2 = b.receive(1020, s1)
print("true 1020  B hears of it       wall", 1020 - 100, "  stamp", s2)
s3 = b.now(1050)
print("true 1050  B writes            wall", 1050 - 100, "  stamp", s3)
s4 = b.now(1130)
print("true 1130  B writes again      wall", 1130 - 100, " stamp", s4)
print("in the right order:", s1 < s2 < s3 < s4, "| by the wall clocks it would be:", 1000 < 920 < 950 < 1030)
''')

K.code('snowflake', r'''
# A maker of ids in the way of Snowflake: 41 bits of time, 10 bits of machine, 12 bits of counter.
EPOCH = 1_700_000_000_000                    # our own year zero, in milliseconds

class Maker:
    def __init__(self, machine):
        self.machine, self.last, self.n = machine, -1, 0

    def make(self, now):
        if now < self.last:
            raise RuntimeError(f"the clock went back by {self.last - now} ms, no id")
        if now == self.last:
            self.n += 1
            if self.n == 4096:
                raise RuntimeError("4096 ids in one millisecond, wait for the next")
        else:
            self.last, self.n = now, 0
        return (now - EPOCH) << 22 | self.machine << 12 | self.n

def read(number):
    return number >> 22, number >> 12 & 1023, number & 4095

m = Maker(machine=7)
t = EPOCH + 5
for now in (t, t, t + 1):
    x = m.make(now)
    print(f"{x:>12}  = time {read(x)[0]}, machine {read(x)[1]}, counter {read(x)[2]}")
other = Maker(machine=8).make(t + 1)
print(f"{other:>12}  = time {read(other)[0]}, machine {read(other)[1]}, counter {read(other)[2]}   from machine 8")
try:
    m.make(t - 20)
except RuntimeError as e:
    print("refused:", e)
print("years until 41 bits are used up:", round(2 ** 41 / 1000 / 86400 / 365.25, 1))
print("ids per second from one machine, at most:", 4096 * 1000)
''')

UUIDS = r'''
# The same 200,000 rows with a random key and with a key that begins with the time.
import os
import random
import uuid

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres user=postgres host=127.0.0.1"), autocommit=True)
random.seed(1)
ROWS = 200_000


def v4():
    return uuid.UUID(int=random.getrandbits(128), version=4)


def v7(ms):
    """RFC 9562: 48 bits of time, 4 bits version, 12 random bits, 2 bits variant, 62 random bits."""
    value = ms << 80 | 7 << 76 | random.getrandbits(12) << 64 | 2 << 62 | random.getrandbits(62)
    return uuid.UUID(int=value)


def one(sql):
    return db.execute(sql).fetchone()[0]


print("example v4:", v4())
print("example v7:", v7(1_765_000_000_000), "and one second later", str(v7(1_765_000_001_000))[:13] + "...")
print()
print("key    index   rows per page   pages touched by the last 1,000 rows   log written")
for name in ("v4", "v7"):
    db.execute(f"CREATE TABLE {name} (id uuid PRIMARY KEY, n int)")
    start = one("SELECT pg_current_wal_lsn()")
    for part in range(0, ROWS, 1000):
        with db.cursor() as cur, cur.copy(f"COPY {name} FROM STDIN") as copy:
            for n in range(part, part + 1000):
                copy.write_row((v4() if name == "v4" else v7(1_765_000_000_000 + n), n))
    log = float(one(f"SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), '{start}')"))
    size = one(f"SELECT pg_relation_size('{name}_pkey')")
    db.execute("CREATE EXTENSION IF NOT EXISTS pageinspect")
    pages = size // 8192
    touched = one(f"""
        WITH leaf AS (SELECT p, (bt_page_stats('{name}_pkey', p)).type AS t FROM generate_series(1, {pages - 1}) p)
        SELECT count(DISTINCT p) FROM leaf, LATERAL bt_page_items('{name}_pkey', p) i
        WHERE t = 'l' AND i.htid IN (SELECT ctid FROM {name} WHERE n >= {ROWS - 1000})""")
    print(f"{name}   {size / 1e6:5.1f} MB  {ROWS / pages:10.0f}   {touched:17d} of {pages:4d}   {log / 1e6:18.0f} MB")
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('clocks', 'Why no two clocks agree', f'''
<h3>The clocks of a small town</h3>
<p>Walk through a small town at noon and compare the clocks. The one on the church says 12:02. The one at the station says 11:59. The baker has not touched his since the summer, and it is an hour off. Each family sets its watch by the clock that is nearest. Nothing bad comes of it. If two people want to meet at noon, one of them waits three minutes.</p>
<p>In the data centre each computer has a watch of its own as well, and it is set by asking another clock. The difference is what we do with the time. People use it to meet. Computers use it to decide which of two changes is the newer one, whether a lease is over and which lines in two logs belong together. For such questions, three minutes are an eternity, and even three milliseconds can be too much. So before we use clocks for decisions, we have to know how wrong they are.</p>
<h3>A small stone that swings</h3>
<p>Inside a computer a tiny piece of quartz swings many thousand times per second when electricity runs through it, and a counter counts the swings. No two stones swing equally fast, and the same stone swings a little differently when it gets warm. The deviation is measured in parts per million, short ppm. A clock that is 50 ppm too fast gains 50 millionths of a second in each second. That sounds like nothing. Over a day of 86,400 seconds it makes 50 × 86,400 = 4,320,000 millionths, or 4.3 seconds.</p>
<p>This slow running apart is called drift. The distance between two clocks at one moment is called skew. Drift is the reason, and skew is what you see. A clock that was set exactly this morning is wrong this evening, and nobody has touched it.</p>
<h3>Asking for the time</h3>
<p>So computers ask. The usual way is the Network Time Protocol, NTP. A machine sends a question to a time server and gets the time back. But the answer has travelled, and while it travelled, time went on. If a friend shouts the time across a wide valley, you have to add the time that the sound needs. You do not know how far away he is, but you can measure how long it takes from your question to his answer. Half of that is a good guess for one way.</p>
<p>In detail there are four readings. T1 is when the question leaves, on your clock. T2 is when it arrives, on the clock of the server. T3 is when the answer leaves, again on the server. T4 is when the answer arrives, on yours. From these four numbers your computer calculates how long the messages travelled and by how much its own clock is wrong. In the animation your clock is 300 ms behind. Play it once with equal ways and once with the second preset.</p>
{viz('sdntp')}
<p>In the first run each way took 100 ms, and the correction of 300 ms was exact. Notice that 100 ms is a slow line. A long way does no harm. In the second run the question took 20 ms and the answer 180. The total was the same 200 ms, and your computer again assumed 100 for each way. Now it is still wrong by 80 ms, and it believes that it is right. That is the point to remember: NTP cannot see a difference between the two ways. The error can be as large as half of the round trip.</p>
{fx('The correction', '<p>offset = ((T2 − T1) + (T3 − T4)) ÷ 2</p>', 'The first bracket contains the error plus the way there, the second one the error minus the way back. If both ways are equal, they cancel out.', key=True)}
<h3>By hand and by program</h3>
<p>Take the third row of the next output by hand. The question leaves at true time 10,000, when our clock shows 9,700. It travels 20 ms and arrives at 10,020. The server answers at 10,025. The answer travels 100 ms and arrives at true time 10,125, and our clock shows 9,825. Now calculate: T2 − T1 = 320, and T3 − T4 = 200. The sum is 520, and half of it is 260. The right value would have been 300.</p>
{run('ntp')}
<p>The first two rows are perfect, although the second line is five times slower. The third is wrong by 40 ms, half of the difference between 20 and 100. The fourth is wrong by 100 ms. Real programs for NTP soften this. They ask several servers many times, prefer the answers with the shortest journey, because a short journey has little room for a difference, and correct the clock slowly.</p>
<p>The last lines show the drift. With 200 ppm a clock can gain 17 seconds in a day, or 6 ms in 30 seconds. Keep this last number in mind. It will come back in the lesson on Google's clocks, where it explains a famous figure.</p>
<h3>Two kinds of clocks in one computer</h3>
<p>When NTP finds that a clock is wrong, it must be corrected. If the clock is behind, it can jump forward. If it is ahead, it would have to jump back, and then the same moment happens twice. For a program that measures how long something took, this is poison. It looks at the clock, does its work, looks again, and the result is minus 30 milliseconds.</p>
<p>For this reason every operating system offers two clocks. The wall clock tells the time of day. In Python it is <code>time.time()</code>. It may jump in both directions. The monotonic clock only counts on, from some arbitrary start such as the last boot. In Python it is <code>time.monotonic()</code>. Its value means nothing by itself, and you cannot compare it with that of another machine. But the difference of two readings on the same machine is always a true duration.</p>
{table(['Question', 'Clock', 'Reason'], [
    ['When did the customer order', 'Wall clock', 'People want a date'],
    ['How long did the query take', 'Monotonic clock', 'It never jumps back'],
    ['Is my timeout or my lease over', 'Monotonic clock', 'An administrator who sets the time must not end it'],
    ['Which of two events on two machines came first', 'Neither', 'The next lessons']])}
<p>To choose: a duration needs the monotonic clock, a date for people needs the wall clock, and an order between machines needs neither of them.</p>
{story('The minute with 61 seconds', 'Midnight UTC, 1 January 2017, Cloudflare', '<p>The Earth does not turn quite evenly, and therefore a second is sometimes added to the official time. This leap second came at the end of 2016. The DNS software of Cloudflare measured how long other servers took to answer, by subtracting two readings of the wall clock. During the leap second, one of these differences was negative. The number was handed to a function that draws a random number and that does not accept a negative value, and the program panicked. At the peak about 0.2 percent of the DNS queries failed, and less than 1 percent of the web requests. The most affected machines were repaired within 90 minutes, and by 06:45 the repair was everywhere. The authors had assumed that time cannot run backwards.</p>', 'https://blog.cloudflare.com/how-and-why-the-leap-second-affected-cloudflare-dns/')}
<p>Large operators avoid the extra second today by hiding it. Google makes all clocks run a tiny bit slower for 24 hours, from noon to noon, by about 11.6 ppm. This is called a leap smear. It works well as long as all your servers ask the same kind of clock. If half of them ask one that smears and half ask one that does not, they differ by up to half a second in the middle.</p>
{field('clocks', [
    ['A chart shows a request that took a negative time', 'Two readings of the wall clock were subtracted. Use the monotonic clock'],
    ['Logs of two services seem to show the answer before the question', 'The clocks differ. Pass a request id along and order by it, and not by the time'],
    ['A new machine has the wrong time for minutes after its start', 'Take it into service only after the first correction. Watch the offset like any other number'],
    ['Certificates are refused on one server only', 'Its clock is days or years off, often after the battery or the virtual machine was reset']])}
<h3>But our servers use NTP</h3>
<p>People say this and mean that the clocks are equal. They are close. In one data centre, with good servers, the difference is usually a few milliseconds or less, and over the internet some tens of milliseconds. That is usual, and it is not promised. A wall in the network stops the questions, a service was never started, a virtual machine was paused, and the clock wanders off without an error message. So the time of another machine is an estimate with an unknown error. Use it for people and for charts. For decisions we will look for something better.</p>
''', kw=['clock drift', 'clock skew', 'NTP', 'ppm', 'wall clock', 'monotonic clock', 'leap second', 'leap smear', 'offset', 'Cloudflare 2017'])

K.lesson('wins', 'The last write wins, and the others vanish', f'''
<h3>Two notes on the fridge</h3>
<p>A family shares a shopping list on the fridge. Mother writes: buy six eggs, ten past nine. Later the son looks at the note, changes his mind and hangs up a new one: buy twelve eggs, five past nine. His watch is seven minutes slow. In the evening father comes to the fridge and finds two notes. He is a man of rules, and the rule says that the newer note counts. He takes six eggs, and throws the note of the son away.</p>
<p>Everybody has behaved sensibly. The rule is clear, the notes had times, and yet the wrong note won. The fridge is a data store with several copies, the notes are writes, and the times on them are timestamps. The rule is called last write wins, often shortened to LWW. In one way the family is better off than a data store. At dinner the son will complain. In a data store nobody complains, because nobody is told.</p>
<h3>Why the rule is so popular</h3>
<p>In the chapter on replication we met stores that accept writes in several places. Sooner or later two copies contain different values for the same key, and somebody has to decide. Asking a person is not possible for a million keys. Last write wins needs nothing but one number next to each value. It works without asking other machines, it is quick, and all copies end with the same value whatever order the writes arrive in. In Cassandra it is the normal way to decide.</p>
<p>So the rule does what it promises. All copies agree. What it does not promise is that they agree on the right thing. Its name is misleading, because the word last hides a question: last by whose clock?</p>
<h3>Watch a change disappear</h3>
<p>Asha changes her address three times, 50 ms apart, perhaps because a program does it for her. The changes go through server A, then B, then A. The clock of server B is 100 ms behind. That is not unusual. Watch the red arrow.</p>
{viz('sdlww')}
<p>The second change came later in truth and carried the stamp 950, while the store already had 1,000. So it was dropped. Asha got her friendly ok all the same. Now choose the second preset. The clock is as wrong as before, but the changes are 150 ms apart, and nothing is lost. You see the condition: the rule is right as long as two changes of the same key are further apart than the clocks. With the third preset the clock of B is ahead, and the victim is the change that comes after it. In this case the last change of all may be the one that is lost, and then the wrong address stays for good.</p>
<h3>How often does it happen</h3>
<p>One could say that nobody changes his address twice in 50 ms. That is true for addresses. It is not true for the position of a car, for a counter of stock, or for a document that is saved while you type. The program below writes 10,000 times to one key, on average about 50 ms apart. Half of the writes go through a server whose clock is behind.</p>
{run('lww')}
<p>The first three lines repeat the animation in numbers. Then comes the table. Without a clock error nothing is lost. With 10 ms, which many would call very good, 265 of 10,000 confirmed writes vanished. With 50 ms it is 1,398, and with 500 ms it is 5,029, about half. That makes sense: with such an error, almost every write through the slow server arrives with a stamp that is too old, and half of all writes go through this server. If you change 100 to 1,000 in the line that moves the true time on, the writes are ten times further apart, and the losses fall to about a tenth: 33, 145 and 284 for the errors of 10, 50 and 100 ms. So a store can look perfect for years and begin to lose writes only when it becomes popular.</p>
<h3>Even perfect clocks do not save it</h3>
<p>Suppose for a moment that all clocks were exact. Two people open the same shopping basket. One adds tea, and one second later the other adds rice. Each writes the whole basket back. The second basket contains no tea, because its writer had never seen it. Last write wins keeps the second basket. The order was right, and the tea is still gone.</p>
<p>So there are two different faults. The first one is about clocks: the older value may win. The second is about knowledge: the later writer did not know what he was replacing. The first can be reduced with better clocks. The second cannot be repaired by any clock at all. For it we need to know who knew of what, and that is the subject of the next two lessons.</p>
<h3>What to do in practice</h3>
{steps('Five questions before you accept last write wins', [
    'Is the value written only once and never changed, such as a photograph under a fresh name? Then there is nothing to lose, and the rule is fine.',
    'Is each new value complete and does the old one not matter, such as the current temperature? Then losing one of two close values does no harm.',
    'Is the value a sum, a list or a document? Then the rule destroys work. Send the change itself (add rice) and not the whole result, or use data that can be merged, as in the chapter on replication.',
    'Is there a single place through which all writes of this key can go? Then let it give out numbers: version 7, version 8. One counter in one place has no clock error.',
    'Does the writer know which version he has read? Then let the store accept the write only if this version is still the current one. This is a compare and set, and the loser is told.'])}
<p>The last two questions lead to the same idea. A number that is counted in one place is better than a time that is read in many. You know it already from the version number in the chapter on database basics.</p>
{field('last write wins', [
    ['A user says that his change came back to the old value', 'Look at the stamps of both writes and at the clocks of the two servers'],
    ['A deleted item returns', 'The deletion carries a stamp too, and it was older than the item. The same disease'],
    ['One record cannot be changed at all', 'Some server once wrote it with a stamp from the future. All later writes lose until that time has come'],
    ['Losses only during load', 'Writes come closer together, so the clock error matters more often']])}
<p>The third row deserves a second look. A machine with a wrong year writes a value with a time in 2031. From this moment on, every honest write is older and is thrown away, for years. Therefore a good store refuses stamps that lie far in the future.</p>
<h3>The word last is a promise about clocks</h3>
<p>Many programmers use such a store and have never chosen the rule. It was the default. They believe that a write which was confirmed is stored, as in a database on one machine. Here a confirmation means only that the write has entered the competition. Whether it survives is decided by a comparison of clocks.</p>
<p>Use last write wins for values that nobody will miss, and never for work that a person has done. Where changes matter, count versions in one place, or keep both and let somebody merge them.</p>
''', kw=['last write wins', 'LWW', 'timestamp', 'clock skew', 'lost update', 'conflict resolution', 'Cassandra', 'compare and set', 'version number'])

K.lesson('lamport', 'Order without a clock', f'''
<h3>Letters from a journey</h3>
<p>You find a box of old letters without dates. Your grandmother travelled, and your grandfather stayed at home. One of her letters says: thank you for the photograph. So it was written after he had sent a photograph, and therefore after his letter that begins with: here is a picture for you. Another letter from her describes a storm. A letter from him describes the birth of a calf. Neither mentions anything from the other. You can put the first two in order with complete certainty, without a single date. For the last two you cannot, and it does not matter, because neither had any influence on the other.</p>
<p>This box contains the central idea of this chapter. What counts between machines is not the time on the wall. What counts is whether one event could have influenced another. The letters are messages, your grandparents are two processes, and a process is simply a running program. The comparison is even stricter than usual, since here nothing in it is wrong. People also know of each other only through what reaches them.</p>
<h3>Happened before</h3>
<p>In July 1978 Leslie Lamport published a short paper that begins with this thought. He defined what it means that an event a happened before an event b. There are only three cases. First, both are in the same process, and a comes first there. Second, a is the sending of a message and b is the receiving of the same message. Third, there is a chain: a happened before some c, and c happened before b.</p>
<p>If none of this leads from a to b, and none from b to a, we call the two concurrent. As in the chapter on replication, this word does not mean that they took place at the same second. The storm and the calf may be weeks apart. It means that no information went from one to the other. Two concurrent events can be put into either order, and nobody in the system could tell the difference.</p>
<h3>Numbers that respect the order</h3>
<p>We would like to give each event a number so that an event which happened before another has the smaller number. Then we could sort. A wall clock almost does this, but not quite, since the clock of the receiver may be behind. Then a message is received before it was sent, on paper.</p>
<p>Lamport's solution is to stop asking what time it is. Each process keeps a counter. For every event it adds one. When it sends a message, it writes the number on it. And here comes the trick. When a process receives a message with a number that is larger than its own, it first jumps to that number and then adds one. So the receiving always has a larger number than the sending. It is as if you got a letter dated the 14th while your calendar shows the 9th. You conclude that your calendar is behind, and turn it to the 15th.</p>
{fx('Lamport clock', '<p>own event: L = L + 1</p><p>receiving a message with stamp m: L = max(L, m) + 1</p>', 'L is the counter of the process. The stamp of a message is the counter of the sender when it was sent.', key=True)}
<h3>Your own story</h3>
<p>In the animation you can type a story. The letter A means that A does something alone. A>B is a message from A to B. The default is a small household: A writes a shopping list and sends it to B, who goes shopping and sends the bill to C. In the meantime C makes tea and washes the cups.</p>
{viz('sdlamport')}
<p>Follow B. Its counter stood at 0, then the message with the number 2 arrived, and B jumped to 3. Later the bill with the number 5 reached C, whose counter stood at 2, and C jumped to 6. The jumps carry the order from one process to another. Now choose the third preset, without any message. A has the numbers 1 and 2, and C has 1, 2 and 3. They say nothing about each other, because nobody has told anybody anything.</p>
<h3>The same with names</h3>
<p>The program tells the household story with real names. Before you look at the output, cover it and calculate the numbers on paper. You need only the two rules.</p>
{run('lamport')}
<p>Asha has 1 and 2. Chen makes tea and gets 1, although he may have done it before or after Asha's list. Bilal gets the list with the number 2 and has 3 for this event. Shopping is 4, and sending the bill is 5. Chen had only reached 2 with the cups, and the bill takes him to 6.</p>
<p>The last line sorts everything. Where two events have the same number, the name decides, so 1A comes before 1C. Lamport's paper says that any fixed order of the processes is good enough for that. The result is a list that everybody can calculate alone and that is the same for all. It never puts an effect before its cause. If Chen washed the cups three more times before the bill arrived, he would reach 5, the bill would make it 6 again, and the order of the others would not change.</p>
<h3>What one can do with such a list</h3>
<p>An order on which everybody agrees is worth a lot. Suppose that each of three machines holds a copy of the same account, and all changes are sent to all machines. If every machine carries out the changes in the order of these numbers, all of them end with the same balance, even if the messages arrive in different orders. To do this, a machine must know that no message with a smaller number is still on its way. It waits until it has heard something with a larger number from each of the others. If one of the others is silent, it waits for ever, and we are back in the last chapter. The consensus chapter solves this with majorities.</p>
<h3>One direction only</h3>
<p>Now comes the limit, and it is the most frequent mistake in exams and in code. If a happened before b, then the number of a is smaller. That is guaranteed. The reverse is not. Chen washed the cups with the number 2, and Bilal went shopping with the number 4. That does not mean that the cups came first. The two are concurrent. A smaller number means only that the event did not come after the other.</p>
<p>So Lamport clocks can give you an order, and they cannot tell you whether this order is real or only agreed upon. If a store sorts two changes in this way and throws one away, it still may throw away work that somebody did without knowing of the other. The numbers are better than wall clocks, because a change that was made after reading the other one always wins. But two people working past each other remain invisible.</p>
{table(['', 'Wall clock', 'Lamport clock'], [
    ['Tells the time of day', 'Yes, roughly', 'No'],
    ['Effect always after its cause', 'No, clocks may differ', 'Yes'],
    ['Same order for everybody', 'Only with a rule for equal times', 'Yes, with a rule for equal numbers'],
    ['Shows that two events were concurrent', 'No', 'No'],
    ['Cost', 'A time server', 'One number on each message']])}
<p>In words: use the Lamport clock when all machines must agree on some order that respects cause and effect. If you need to know whether two changes knew of each other, you need more, and that is the next lesson.</p>
{field('logical order', [
    ['Events from several services arrive in the wrong order', 'Send a counter with each event and sort by it for one object, for example order 17, step 4'],
    ['A program processes an old event after a newer one', 'Keep the highest number seen for each object and ignore smaller ones'],
    ['The numbers of two services are compared as if they were times', 'They are only related if messages with stamps flowed between the services']])}
<h3>This is not only theory</h3>
<p>Some people read this and think that nobody uses such clocks. They are everywhere, under other names. The version number of a row is one, if a writer has to send back the number that he read. The term of a leader, which you will meet in the chapter on consensus, is a Lamport clock. A server that hears of a higher term jumps to it. Whenever you see max(mine, yours) in a protocol, somebody has read this paper.</p>
<p>So the calendar on the wall can go. A counter, a jump on receiving and a rule for equal numbers are enough for an order that never turns cause and effect around.</p>
''', kw=['Lamport clock', 'logical clock', 'happened before', 'concurrent', 'causality', 'total order', 'partial order'])

K.lesson('vector', 'Knowing that nobody knew', f'''
<h3>The recipe with two authors</h3>
<p>Two sisters look after an old family recipe. Each has a copy at home, and each writes a small line at the bottom when she changes something: Rosa 3, Tara 2 means that this copy contains Rosa's first three changes and Tara's first two. One Sunday they put their copies next to each other. If one says Rosa 3, Tara 2 and the other Rosa 4, Tara 2, all is simple. The second one contains everything of the first and a bit more. It is newer, and the first can be thrown away.</p>
<p>But if one says Rosa 4, Tara 2 and the other Rosa 3, Tara 3, then each has something that the other lacks. Neither is newer. Rosa put in cinnamon, Tara replaced the butter, and neither knew of it. Now they have to sit down together and decide.</p>
<p>The line at the bottom is a vector clock, also called a version vector when it belongs to a stored value. It contains one counter for each person who may change something. The recipe is a value in a store, and the sisters are its replicas or devices. The sisters have an advantage that stores do not have: they are only two. We will come to the price for many.</p>
<h3>Why one number was not enough</h3>
<p>With a Lamport clock Rosa's copy might carry the number 6 and Tara's the number 5. Six is larger than five, and we would keep Rosa's cinnamon and lose the new butter without noticing anything. The single number has mixed two things into one: how much I have done and how much I know of the others. The vector keeps them apart, one place for each.</p>
<p>The rules are almost the same as before. For an event of my own I count up my own place. A message carries my whole vector. When I receive one, I take the larger number in each place, because now I know what the other one knew, and then I count up my own place.</p>
{fx('Comparing two vectors', '<p>V happened before W if every number of V is ≤ the one of W, and the two are not equal.</p><p>If some numbers are smaller and some are larger, V and W are concurrent.</p>', 'A missing name counts as 0.', key=True)}
<h3>Compare by hand</h3>
<p>Take V = 2, 0, 0 and W = 2, 1, 0. Place by place: 2 ≤ 2, 0 ≤ 1, 0 ≤ 0. All are smaller or equal and they are not the same, so V happened before W. Now take V = 2, 0, 0 and U = 0, 0, 1. In the first place 2 is larger than 0, in the last one 0 is smaller than 1. It goes in both directions. They are concurrent.</p>
<p>The animation uses the same kind of story as in the last lesson, and each event now has a number in the story and three counters. At the end two events are compared. In the default, A does something and sends a message to B, while C works alone and writes to B later.</p>
{viz('sdvector')}
<p>Event 2 carries 2, 0, 0 and event 4 carries 0, 0, 1. The verdict is concurrent, and this is something no wall clock and no Lamport number could have said. Look at event 7, where B hears of C. It has 2, 3, 2. B now knows two things of A, three of its own and two of C. Everything that anybody has done up to there is contained in it. Then try the second preset: event 1 reached event 5 through a message, and the comparison finds it.</p>
<h3>A store that keeps both</h3>
<p>With this knowledge a store can behave better than last write wins. When a device reads, it receives the value together with its vector. When it writes, it sends this vector back, which means: I have seen all this. The store counts up the place of the writer. Then it throws away the versions that are really older, and keeps those that are concurrent. Two versions that are kept side by side are called siblings.</p>
{run('vector')}
<p>Go through it slowly. The phone writes milk, and the version is phone 1. Both devices read it. The phone adds tea and gets phone 2. The old version is before the new one, so it is thrown away. Then the laptop writes. It had read phone 1 and did not know of the tea, so its version is phone 1, laptop 1. The store compares phone 2 with phone 1, laptop 1. The first place says larger, the second says smaller. They are concurrent, and both stay.</p>
<p>The next reader receives two baskets and the merged vector phone 2, laptop 1. It puts them together, writes milk, tea, rice, and its version is phone 3, laptop 1. This one is after both others, and they disappear. If the laptop had read again before writing, its vector would have been phone 2, laptop 1, and there would never have been a conflict. The store has not guessed. It has noticed that somebody must decide.</p>
<h3>Who decides, and what it costs</h3>
<p>The decision has moved from the store to the application, and that is work. For a basket, putting things together is a good rule, with the small flaw that a deleted item may come back, as you saw with the sets in the chapter on replication. For the text of an email, one would show both to the user. For a bank balance neither helps, and one should not have written in two places at all.</p>
<p>The second cost is size. The vector has a place for everybody who writes. With three replicas this is nothing. With ten thousand telephones that write directly, each value would carry a list that is longer than the value itself. That is why the counters are usually given to the few servers that accept the writes, and not to the users. Old entries can be cut off, with the danger that two versions look concurrent although they are not. That creates needless questions, and it does not lose data.</p>
{table(['', 'Lamport clock', 'Vector clock'], [
    ['Size', 'One number', 'One number for each writer'],
    ['Cause before effect', 'Yes', 'Yes'],
    ['Recognises concurrent events', 'No', 'Yes'],
    ['Gives one order for all', 'Yes, with a rule for equal numbers', 'No, some pairs have no order'],
    ['Typical use', 'Terms, versions, one order for all', 'Finding conflicts between replicas']])}
<p>To choose between them, ask what you want to do with the answer. If you must have one order, take the single number. If you want to avoid losing work without noticing, take the vector and be ready to handle two values.</p>
{field('version vectors', [
    ['The number of siblings of one key grows and grows', 'Clients write without reading first, so nothing is ever replaced. Send the vector of the read with every write'],
    ['Users see the same question about a conflict again and again', 'The merged value was not written back with the merged vector'],
    ['Vectors become very long', 'Count per server and not per user, and drop places that have not been used for a long time']])}
<h3>Concurrent is not an error</h3>
<p>Newcomers read concurrent as a warning. It is a neutral statement: two things happened independently. If two people like the same picture, the likes are concurrent, and all is well. It becomes a conflict only when both changed the same value in a way that cannot stand side by side. The vector tells you the first. Your knowledge of the data tells you the second.</p>
<p>Remember the line at the bottom of the recipe. It does not say when something was changed. It says what the writer knew. That is the information a store needs in order to throw away only what is really old.</p>
''', kw=['vector clock', 'version vector', 'siblings', 'concurrent', 'conflict detection', 'Dynamo', 'merge', 'causality'])

K.lesson('bounded', 'Clocks that know their own error', f'''
<h3>The honest watch</h3>
<p>Ask somebody for the time and he says: ten past four. Ask an astronomer and he may say: between nine minutes and fifty seconds past four and ten minutes and ten seconds past. The second answer sounds pedantic. But it can do something that the first one cannot. If your train left at nine minutes past, the astronomer can tell you with certainty that it is gone. The first person can only suppose it.</p>
<p>A clock that gives an interval in place of a point is honest about its error. If the interval is right, that is, if the true time always lies within it, you can build proofs on it. The usual clock of a computer is the first person. In this lesson we first improve that one a little, and then we look at a company that built the second kind. The comparison is good in one more respect: honesty costs money. The astronomer has a better instrument, and somebody has to pay for it and look after it.</p>
<h3>First improvement: a wall clock that never contradicts a message</h3>
<p>Lamport numbers respect cause and effect and say nothing about the time of day. Wall clocks tell the time of day and may turn cause and effect around. Four letters stand for the attempt to have both: HLC, the hybrid logical clock, described in 2014 by Sandeep Kulkarni, Murat Demirbas and three colleagues.</p>
<p>A stamp has two parts, l and c. The part l is the largest wall clock time that this machine has seen so far, on its own clock or on a message. The part c is a small counter for events in which l did not move. Normally the wall clock runs ahead, l follows it, and c is 0. If a message arrives from a machine whose clock is ahead, l jumps to its value, and as long as the own wall clock has not caught up, c counts. You compare first l and then c.</p>
{run('hlc')}
<p>The clock of machine B is 100 ms behind. At true time 1020 it receives a message with the stamp 1000, 0, and its own wall clock shows 920. It does not give the event the time 920, which would lie before the cause. It takes 1000 and counts 1. At true time 1050 its wall clock shows 950, still less than 1000, so it gives 1000, 2. At 1130 the wall clock shows 1030. That is larger than anything seen, so l follows it again, and the counter returns to 0. The last line compares: with hybrid stamps the order is right, and with the wall clocks alone it would have been wrong.</p>
<p>So the stamps look like normal times, they are never far from them, and they never contradict a message. The paper shows that l is ahead of the true time by no more than the largest error of any clock. And the pair fits into 64 bits, 48 for l and 16 for c, so it can replace an ordinary timestamp in a database. What a hybrid clock still cannot do is order two events that have no message between them, for example when a customer finishes something at one server, picks up the telephone, and somebody else begins something at another server.</p>
<h3>The telephone problem</h3>
<p>Think about this case, because databases that span the world have to solve it. Transaction 1 is committed in Delhi. A person sees the result and calls a friend. The friend starts transaction 2 in London. The database has not seen the call. If the clock in London is behind, transaction 2 gets a smaller stamp than transaction 1. Somebody who reads all data as of a time between the two then sees the second change and not the first. The reaction exists, and its cause is missing.</p>
<p>No message with a stamp went from Delhi to London, so logical clocks are helpless. Only real time connects the two events. And real time is known only with an error. But an honest error will do.</p>
<h3>Google's TrueTime and the wait</h3>
<p>Google built such an honest clock for its database Spanner and described it in 2012. The function is called TT.now, and it returns an interval, earliest and latest. The true time is guaranteed to lie within it. In each data centre there are time servers with GPS receivers and others with atomic clocks. Both kinds can fail, and they fail for different reasons.</p>
<p>How large is the interval? Every machine asks the time servers every 30 seconds. In between it has only its own quartz, and it assumes the worst case, a drift of 200 microseconds per second. After 30 seconds that makes 6 ms, exactly the last number in the output of our first program. With about 1 ms for the journey to the time server, the uncertainty climbs from 1 to 7 ms, falls back with the next answer, and climbs again, like the teeth of a saw. That is what the paper reports.</p>
<p>Now the clever part. A transaction that commits takes the latest possible time as its stamp. Then the server waits until even the earliest possible time is past this stamp. Only then does it show the result to anybody. This is called commit wait. In the animation time is counted in milliseconds, and the error e is 4. Clock 1 is ahead by 4 and clock 2 is behind by 4, the worst case.</p>
{viz('sdtruetime')}
<p>Server 1 chose the stamp 16 at the true time 8. It waited for 8 ms, which is twice the error, and at the true time 16 it showed the change. Whoever starts something after seeing it starts after the true time 16, and the latest possible time on any clock is then at least 16 as well. So the next stamp has to be larger. Now play the second preset without the wait. The change was visible at 9, the friend committed at 11, and his stamp was 11, smaller than 16. The order is turned around.</p>
<p>Notice what was bought with what. Nobody sent a message from Delhi to London, and still the order is guaranteed. The price is a pause of twice the uncertainty for every commit. That is why Google works so hard on small intervals. With e = 1 ms the pause is 2 ms, and with ordinary clocks and an honest e of 100 ms it would be a fifth of a second.</p>
{fx('Commit wait', '<p>stamp = TT.now().latest</p><p>wait until TT.now().earliest &gt; stamp</p><p>length of the wait ≈ 2 × e</p>', 'e is the uncertainty of the clock. In a real database the wait overlaps with the messages of the commit, so part of it costs nothing extra.')}
<h3>If the promise is broken</h3>
<p>The whole construction stands on one sentence: the true time lies within the interval. If a clock runs away faster than assumed, the proof is void, and stamps may be wrong without an error message. The authors of Spanner looked at this risk in their own statistics. Broken processors turned out to be six times more likely than broken clocks. So they consider the hardware of the clock as trustworthy as the rest of the computer. Machines whose clock behaves strangely are taken out of service.</p>
<p>You can rent such clocks today. The large cloud companies offer time services with GPS and atomic clocks to their customers, and some of them also report the size of the error. Before you build on it, read what exactly is promised, and check how your software reacts if the error grows.</p>
{table(['Clock', 'What it guarantees', 'What it needs', 'Use'], [
    ['Wall clock with NTP', 'Nothing, usually close', 'A time server', 'Dates for people, charts'],
    ['Hybrid clock', 'Effect after cause along messages, near the wall time', 'Two fields in each stamp', 'Stamps in databases on many machines'],
    ['Interval clock with a wait', 'A later transaction has a later stamp, even without a message', 'Good hardware, and a pause at each commit', 'Databases that span the world and promise strict order']])}
<p>To choose: the hybrid clock costs nearly nothing and is a good standard for a system in which machines talk to each other. The wait is worth its price only if events outside the system, such as a telephone call, must be respected as well.</p>
<h3>More exact is not the same as honest</h3>
<p>It is easy to think that Google solved the problem with better clocks. Better clocks alone would only make mistakes rarer. An error of one millisecond that nobody knows of is worse than an error of seven that is announced, because against the second one you can wait. The achievement is the interval, and the good hardware only makes the waiting short.</p>
<p>When you read that a system relies on synchronised clocks, ask two things. How large can the error be, and what does the system do with this number? If the answer to the second question is nothing, then it relies on luck.</p>
''', kw=['hybrid logical clock', 'HLC', 'TrueTime', 'Spanner', 'commit wait', 'uncertainty interval', 'external consistency', 'atomic clock', 'GPS'])

K.lesson('ids', 'Numbers for everybody without asking', f'''
<h3>The ticket machine and the tenth counter</h3>
<p>In a post office there is a machine by the door, and it gives each customer a number: 41, 42, 43. No two people get the same number, and the smaller number came first. It could not be better. Now the post opens a second entrance and a third, and in the end ten branches in the town. If all of them use the one machine, people queue for a number, and when it breaks, the post is closed. If each branch has a machine of its own, there will be ten customers with the number 41.</p>
<p>An id is a name for a thing that no other thing has: an order, a message, a photograph. The machine by the door is the counter in a database. The branches are your servers. What the comparison does not show is the speed. A branch serves a customer in a minute, and a server may need a hundred thousand ids in a second.</p>
<h3>The counter in the database</h3>
<p>One database that counts is a good solution, and for most products it is the best. The numbers are small, they never repeat, and they grow. Its limits are clear. Every new thing needs a visit to this database. If you divide the data over several databases, as in the chapter on partitioning, each of them counts for itself, and the numbers repeat. You can let database 1 give out odd numbers and database 2 even ones. But then try to add a third.</p>
<p>A counter also tells strangers something. If your order today has the number 5,012 and a week later the next one has 5,712, everybody knows that the shop takes 100 orders a day. And if the address of a page ends in /invoice/5012, somebody will try 5013. That page must be protected in any case, whatever the id looks like. But there is no need to hand out the map.</p>
<h3>Throw dice, many of them</h3>
<p>The second idea needs no agreement at all. Everybody takes a random number that is so long that no two are ever equal in practice. This is a UUID of version 4. It has 128 bits, and 122 of them are random. The others say which version it is.</p>
<p>Is it safe to rely on luck? With n numbers there are about n × n ÷ 2 pairs, and each pair is equal with a chance of 1 in 2<sup>122</sup>. Let us take a trillion ids, which is 10<sup>12</sup>. The pairs are 5 × 10<sup>23</sup>. And 2<sup>122</sup> is about 5.3 × 10<sup>36</sup>. So the chance that even one pair is equal is about 10<sup>−13</sup>. You can forget about it, if the dice are good. The danger comes from bad dice, for example from virtual machines that were all copied from the same image and start with the same state of their random generator.</p>
<p>The real price of random ids lies elsewhere, and you can guess it from the chapter on storage engines. A B-tree index is sorted. New numbers from a counter all go to the last page. Random ids go to all pages, and every insert needs another page in memory. The standard for UUIDs says it plainly: versions that are not ordered by time have poor locality in a database index.</p>
<h3>Put the time in front</h3>
<p>So we want ids that anybody can make alone and that still grow with time. The answer is to put the time in front and the uniqueness behind it. Twitter did this with a service named Snowflake when it moved from MySQL to Cassandra, which has no counter that gives out numbers in order. A Snowflake id is a number of 64 bits. 41 bits hold the time in milliseconds since a start that you choose yourself. 10 bits hold the number of the machine, so there can be 1,024 of them. 12 bits are a counter for ids within the same millisecond, which gives 4,096.</p>
<p>The animation uses fewer bits, so that you can check the sum by hand: 8 for the time, 3 for the machine and 4 for the counter. To write the parts next to each other means to multiply. The time is moved 7 places to the left, so it is multiplied by 128, and the machine 4 places, so by 16. Watch what happens at the last request, for which the clock went back.</p>
{viz('sdsnow')}
<p>Time 20, machine 5, counter 0 gives 20 × 128 + 5 × 16 + 0 = 2,640. The second id in the same millisecond is 2,641. When the clock went from 25 back to 24, the maker refused. It had to. It does not remember which ids it gave out in millisecond 24, so it might repeat one. The documentation of Snowflake describes the same behaviour: it refuses to work until the time is past the last one used. Here the first lesson of this chapter comes back. The uniqueness rests on the clock of a single machine, and only on the promise that it does not run backwards. It does not matter that the clocks of different machines disagree, because the machine number keeps them apart.</p>
<h3>The real layout</h3>
{run('snowflake')}
<p>The numbers of the first lines are small because our year zero is only 5 ms old. Two ids in the same millisecond differ by one. The id of machine 8 in the next millisecond is 4,096 larger than the one of machine 7, since one step in the machine number is worth 2<sup>12</sup>. Then the clock goes back by 21 ms, and the maker refuses. The time field lasts 69.7 years, and one machine can make up to 4,096,000 ids per second. If you gave the machine field two bits more and took them from the counter, you could have 4,096 machines with a quarter of the speed each.</p>
<p>The weak spot of this design is the machine number. Somebody has to make sure that no two running machines have the same one. If two containers both start as machine 7, they will sooner or later produce equal ids. Usually a small coordination service gives out the numbers, and a machine has to hold a lease on its number.</p>
<h3>The standard form: UUID version 7</h3>
<p>If 128 bits are acceptable, you can have the time in front and need no machine number at all. In May 2024 the standard RFC 9562 defined UUID version 7. The first 48 bits are the milliseconds since 1970. After the marks for version and variant, 74 random bits follow. Within one millisecond the order is random, unless the maker uses part of these bits as a counter, for which the standard describes several ways.</p>
<p>Does the order in the index really matter so much? Let us measure on a real Postgres. The program fills two tables with 200,000 rows each, one with version 4 and one with version 7, and looks into the index of the primary key.</p>
{pg('uuids', UUIDS, at(UUIDS, ('value = ms << 80', 'The layout from the standard: time, version, 12 random bits, variant, 62 random bits.'), ('COPY {name} FROM STDIN', 'COPY is the quickest way to bring rows into Postgres.'), ('CREATE EXTENSION IF NOT EXISTS pageinspect', 'An official extension that lets us look into the pages of an index.'), ('bt_page_items', 'All entries of one page. We count the pages in which one of the last 1,000 rows is found.')), why='It needs the extension pageinspect, which belongs to Postgres.')}
<p>Start with the two examples. The second UUID begins with 019af232, and the one that was made a second later begins with the same digits, because the time is in front. Now the table. With version 7 the last 1,000 rows went into 5 pages of the index. With version 4 they were spread over 641 of 1,071 pages. The index of the random keys is also larger, 8.8 MB in place of 6.3, because its pages split in the middle and stay partly empty: 187 entries per page against 259.</p>
<p>In this small test all pages fit into memory, so you would feel little of it. Imagine a table with a billion rows, whose index is larger than the memory. With version 7 the few pages at the end stay in memory. With version 4 almost every insert needs a page that has to be fetched from the disk first. This is the point where a table that has been quick for years becomes slow within a month. If you change ROWS to 2,000,000, the last 1,000 rows of version 4 touch nearly 1,000 pages, and those of version 7 still only a handful. Postgres 18 has a function uuidv7() built in. In older versions the program makes the ids, as here.</p>
<h3>What an id with a time gives away</h3>
<p>Whoever holds such an id can read when it was made. For an order this is harmless. For the id of a user account it says when the person joined, and for a medical record it may say too much. The standard calls the risk very small and still mentions it. If it matters, show a random id to the outside and keep the ordered one inside. And never use an id as a secret. A UUID of version 7 has fewer unknown bits than it seems, and any id ends up in logs and in browser histories.</p>
<p>There is also a danger of the opposite kind. If the newest rows are all at the end, then in a database that is divided by ranges of the key, all new rows go to the same machine. You met this hot spot in the chapter on partitioning. There one divides by a hash of the id, or puts something else in front.</p>
{table(['Way', 'Size', 'Needs agreement', 'Grows with time', 'Choose it when'], [
    ['Counter in one database', '8 bytes', 'Yes, with every id', 'Yes, exactly', 'You have one database that writes'],
    ['UUID version 4', '16 bytes', 'No', 'No', 'The id must say nothing, or the table is small'],
    ['UUID version 7', '16 bytes', 'No', 'To the millisecond', 'Many makers, and ids are keys in a database'],
    ['Snowflake', '8 bytes', 'Once, for the machine number', 'To the millisecond', 'Very many ids, and size matters']])}
<p>In words: begin with the counter of your database. When ids must be made in many places, or by the client before the row is saved, take version 7. Snowflake is for the scale at which eight bytes per id are worth a coordination service. Version 4 stays right for ids that must not reveal anything.</p>
<h3>Sorted by id is not sorted by truth</h3>
<p>It is tempting to use the time in the id for decisions, such as which of two orders was first. Within one machine that is right. Between two machines it is only as good as their clocks, and you know now what that means. The designers of Snowflake promised only that ids are roughly sorted, within a second, and aimed for some tens of milliseconds. Use the order for lists and for the index. When money depends on who was first, let one place count.</p>
{ladder(
    '<p>Every clock is a little wrong. To know what came first, look at who knew of what: a reply always comes after its question. For names that nobody else has, put the time in front and something of your own behind it.</p>',
    '<p>NTP halves the round trip and errs by up to half of the difference between both ways. Lamport clocks count and jump on receiving. Vector clocks find concurrent events. UUIDv7 and Snowflake are unique and ordered by time.</p>',
    '<p>Use monotonic clocks for durations, versions from one place for decisions, and vectors where replicas accept writes on their own. Hybrid clocks give stamps near wall time that respect messages. Watch the offset of every machine and refuse stamps from the future.</p>',
    '<p>Happened before is a partial order. Lamport stamps extend it to a total one, and vector clocks characterise it exactly, at a size that grows with the number of processes. External consistency needs bounds on real time, which TrueTime exposes as an interval and pays for with commit wait.</p>')}
{grow('Look at the ids in the addresses of three websites and guess for each one how it is made.', 'Write a function that reads the time out of a UUIDv7, and test it on ids that you make yourself in two time zones.', 'Take a table of your own with random keys, measure the share of index pages that are read from the disk during inserts, and plan the change to ordered keys without stopping the service.')}
{setup('Tools for this chapter', [
    ('Postgres 16', '<code>brew install postgresql@16</code> on macOS, <code>sudo apt install postgresql postgresql-contrib</code> on Debian, Ubuntu and WSL, the installer from postgresql.org on Windows. The contrib part contains pageinspect.'),
    ('The driver', '<code>pip install "psycopg[binary]"</code> in a virtual environment.'),
    ('See your own offset', '<code>chronyc tracking</code> or <code>timedatectl timesync-status</code> on Linux, <code>sntp time.apple.com</code> on macOS, <code>w32tm /query /status</code> on Windows.')])}
{lab('How wrong is your clock', 'Measure the offset of your computer once an hour for a day with one of the commands above and draw it by hand. Then find out how your system corrects the clock, by jumping or by running slower. Next, write a small program that prints time.time() minus time.monotonic() every ten seconds and leave it running overnight. If the two clocks were equal in speed, the difference would never change. Explain each jump that you find. At last take the program lww.py, put in the largest offset that you measured, and note down how many writes a store with your clock would lose at one write per second and at one hundred per second.')}
<p>Time gave us no reliable order, so we built one from messages and counters. In the next chapter we look at the same question from the side of the reader: what may I expect to see when data lies on several machines?</p>
''', kw=['unique id', 'UUID', 'UUIDv4', 'UUIDv7', 'RFC 9562', 'Snowflake', 'auto increment', 'index locality', 'B-tree', 'birthday problem', 'hot spot'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Clocks</b>: they drift, and NTP brings them back with an error of up to half the difference between both ways. Use the monotonic clock for durations.',
    '<b>Last write wins</b>: all copies agree, and confirmed work vanishes silently when clocks differ or writers did not know of each other.',
    '<b>Lamport clocks</b>: count, and on receiving jump to the larger number. Cause always gets the smaller number. The reverse does not hold.',
    '<b>Vector clocks</b>: one counter for each writer. They show whether two changes knew of each other, so a store can keep both.',
    '<b>Honest clocks</b>: a hybrid clock stays near the wall time and respects messages. An interval and a wait of twice the error give a true order even without messages.',
    '<b>Ids</b>: a counter for one database, UUIDv7 for many makers, Snowflake for very many short ids, UUIDv4 when the id must say nothing.'],
    'Next: Consistency, what a reader may expect when the data lies on several machines.')}
{files('Two tasks: compare vector clocks and clean up versions, and an id maker that survives a clock that goes back.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which clock do you use to measure how long a query took?', ['The wall clock', 'The monotonic clock', 'The clock of the database server', 'A Lamport clock'], 1, 'Which one never jumps back.', 'It only counts on, so a difference is always a true duration. The wall clock looks natural, but it can be corrected between the two readings, and then the duration may even be negative.')
K.quiz('e', 'What does a UUID of version 7 have at the front?', ['The number of the machine', 'Random bits', 'The time in milliseconds', 'A counter'], 2, 'Why it is kind to an index.', 'The first 48 bits are the milliseconds since 1970, so new ids sort to the end. Version 4 has random bits there, and the machine number belongs to Snowflake.')
K.quiz('e', 'NTP measures the round trip and halves it. When is the result exact?', ['When the network is fast', 'When both ways take equally long', 'When the server is in the same country', 'Always'], 1, 'The valley and the shout.', 'If both ways are equal, the travel times cancel out, even when they are long. A fast network only makes the possible error smaller.')
K.quiz('m', 'A process with Lamport counter 4 receives a message with stamp 9. What is its counter afterwards?', ['5', '9', '10', '13'], 2, 'Jump, then count.', 'max(4, 9) = 9, and the receiving itself is an event, so 10. With 9 the receiving would have the same number as the sending, and the order would be lost.')
K.quiz('m', 'Event a has Lamport number 3 and event b has 7. What can you conclude?', ['a happened before b', 'b did not happen before a', 'a and b are concurrent', 'b was caused by a'], 1, 'The rule works in one direction.', 'If b had happened before a, its number would be smaller. Whether a came before b or the two are concurrent stays open. The first answer is the classic mistake.')
K.quiz('m', 'Compare the vectors (3, 1, 0) and (2, 1, 4).', ['The first is before the second', 'The second is before the first', 'They are concurrent', 'They are equal'], 2, 'Place by place.', '3 is larger than 2, and 0 is smaller than 4. It goes in both directions, so neither knew everything of the other. Adding up the numbers, 4 and 7, is tempting and means nothing.')
K.quiz('m', 'A store uses last write wins. A write was confirmed and is gone. What is a possible reason?', ['The disk lost it', 'Another write had a higher stamp, perhaps from a clock that runs ahead', 'The confirmation was a mistake', 'Stores never lose confirmed writes'], 1, 'What does the confirmation mean here.', 'The write took part in the comparison and lost. That is normal behaviour for this rule. A disk failure is possible too, but copies protect against it, and not against the rule.')
K.quiz('m', 'Why did random primary keys make the index in the measurement larger?', ['Random ids have more bytes', 'Pages split in the middle and stay partly empty', 'Postgres stores them twice', 'They cannot be sorted'], 1, 'How many entries were on a page.', 'Both kinds have 16 bytes. New keys in the middle of full pages split them into two halves, so there were 187 entries per page against 259. New keys at the end leave the old pages full.')
K.quiz('h', 'An id maker in the style of Snowflake sees that the clock has gone back by 20 ms. What is right?', ['Go on, the machine number keeps ids apart', 'Refuse or wait until the time of the last id is passed', 'Use the counter from the last millisecond', 'Take a new random machine number'], 1, 'Which ids were given out in those 20 ms.', 'It does not remember them, so it could repeat one. The machine number protects only against other machines. A random machine number may belong to somebody else.')
K.quiz('h', 'Why does commit wait last about twice the uncertainty e?', ['Because the message travels there and back', 'The stamp may be up to 2e ahead of the true time, in the worst case, and the earliest possible now must pass it', 'Because two servers wait one after the other', 'It is a safety margin without a reason'], 1, 'The stamp is the latest possible time.', 'The stamp is the reading plus e, and waiting ends when the reading minus e has passed it. So the reading must move on by 2e. No message to another server is involved.')
K.quiz('h', 'What can a hybrid logical clock not order correctly?', ['Two events on the same machine', 'Sending and receiving of one message', 'Two events that are connected only by a telephone call outside the system', 'Events within one millisecond'], 2, 'What does it learn from.', 'It learns from stamps on messages. The call carries none. For this case one needs bounds on real time and a wait. Events in the same millisecond are what the counter is for.')
K.quiz('x', 'Vector clocks tell exactly whether one event happened before another. What is the unavoidable price?', ['They need synchronised clocks', 'The size grows with the number of processes that write', 'They need a leader', 'They lose concurrent writes'], 1, 'One place for each.', 'To describe the order exactly, a place for each writer is needed. That is why places are given to servers and not to millions of devices. They keep concurrent writes, and they need neither clocks nor a leader.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A clock runs 30 ppm too fast. By how many milliseconds is it wrong after one hour?', '108', 'Millionths of a second, times seconds.', ['One hour has 3,600 seconds.', '30 × 3,600 = 108,000 microseconds.', eq('108,000 ÷ 1,000 = 108 ms')], check=108)
K.calc('m', 'T1 = 500, T2 = 640, T3 = 650, T4 = 560. What is the offset in ms by NTP?', '115', 'Two brackets and a half.', ['T2 − T1 = 140.', 'T3 − T4 = 90.', eq('(140 + 90) ÷ 2 = 115 ms')], check=115)
K.calc('m', 'The question travels 15 ms and the answer 75 ms. By how many ms is the corrected clock still wrong?', '30', 'Half of the difference.', ['The difference between the ways is 75 − 15 = 60 ms.', 'Half of it stays in the clock.', eq('60 ÷ 2 = 30 ms')], check=30)
K.calc('m', 'Process P has the Lamport counter 6. It does two things alone, then receives a message with stamp 12, then sends a message. Which stamp does the message carry?', '14', 'Four events in a row.', ['Two own events: 7 and 8.', 'Receiving: max(8, 12) + 1 = 13.', eq('sending: 13 + 1 = 14')], check=14)
K.calc('m', 'A time server is asked every 20 seconds, the assumed drift is 200 microseconds per second, and 1 ms is added for the journey. What is the largest uncertainty e in ms?', '5', 'Drift between two questions, plus the journey.', ['20 × 200 = 4,000 microseconds.', 'That is 4 ms.', eq('4 + 1 = 5 ms')], check=5)
K.calc('h', 'An id has 8 bits of time, 3 bits of machine and 4 bits of counter. What is the id for time 33, machine 2, counter 5?', '4261', 'Time × 128, machine × 16.', ['33 × 128 = 4,224.', '2 × 16 = 32.', eq('4,224 + 32 + 5 = 4,261')], check=33 * 128 + 2 * 16 + 5)
K.calc('h', 'You want 39 bits of time in units of 10 ms. How many years does the field last? Use 365.25 days for a year, one digit after the point.', '174.2', 'How many units, how many seconds.', ['2<sup>39</sup> = 549,755,813,888 units.', 'Times 0.01 s = 5,497,558,139 seconds.', eq('÷ 86,400 ÷ 365.25 = 174.2 years')], check=2 ** 39 / 100 / 86400 / 365.25, tol=0.05)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('siblings', 'm', 'Throw away only what is really old',
         '<p>A vector clock is a dictionary from a name to a number, and a missing name counts as 0. Write <code>relation(a, b)</code>, which returns <code>"equal"</code>, <code>"before"</code>, <code>"after"</code> or <code>"concurrent"</code>, seen from <code>a</code>. Then write <code>keep(versions)</code>. It gets a list of pairs <code>(clock, value)</code> and returns the list of values that are not older than any other version, in the order of the input. If two versions have equal clocks, keep only the first of them.</p>',
         '''
def relation(a, b):
    # your code here
    return "equal"


def keep(versions):
    # your code here
    return [value for clock, value in versions]
''', [('relation({"p": 1}, {"p": 2})', 'before'), ('relation({"p": 2}, {"p": 1, "l": 1})', 'concurrent'), ('relation({"p": 1, "l": 0}, {"p": 1})', 'equal'),
      ('keep([({"p": 1}, "milk"), ({"p": 2}, "tea"), ({"p": 1, "l": 1}, "rice")])', ['tea', 'rice']),
      ('keep([({"p": 2, "l": 1}, "all"), ({"p": 2}, "tea"), ({"p": 1, "l": 1}, "rice")])', ['all']),
      ('keep([({"p": 1}, "a"), ({"p": 1}, "b")])', ['a'])],
         '''
def relation(a, b):
    names = a.keys() | b.keys()
    less = all(a.get(n, 0) <= b.get(n, 0) for n in names)
    more = all(a.get(n, 0) >= b.get(n, 0) for n in names)
    if less and more:
        return "equal"
    return "before" if less else "after" if more else "concurrent"


def keep(versions):
    good = []
    for i, (clock, value) in enumerate(versions):
        older = any(relation(clock, other) == "before" for other, _ in versions)
        twin = any(relation(clock, other) == "equal" for other, _ in versions[:i])
        if not older and not twin:
            good.append(value)
    return good
''', 'Ask two questions about all names: is a never larger, and is a never smaller.', '<p>The third test is the trap. A name with the number 0 and a missing name mean the same, so comparing the dictionaries directly would call them different. In the fifth test one version knows both others and replaces them. That is the version that somebody wrote after merging.</p>')
K.assign('maker', 'h', 'An id maker for a clock that goes back',
         '<p>Write <code>make_ids(times, machine, patience)</code>. <code>times</code> are the readings of the clock in milliseconds, one for each request. The id is <code>time * 1024 + machine * 16 + counter</code>, so there are 64 machines and 16 ids for each millisecond. If the clock went back by at most <code>patience</code> ms since the last id, pretend that it still shows the time of the last id and go on counting. If it went back further, add <code>None</code> to the result and do not change anything. If the counter would become 16, use the next millisecond with the counter 0. Return the list of ids.</p>',
         '''
def make_ids(times, machine, patience):
    # your code here
    return []
''', [('make_ids([5, 5, 6], 3, 0)', [5 * 1024 + 48, 5 * 1024 + 49, 6 * 1024 + 48]),
      ('make_ids([10, 8, 10], 0, 5)', [10240, 10241, 10242]),
      ('make_ids([10, 2, 11], 0, 5)', [10240, None, 11264]),
      ('make_ids([1] * 18, 1, 1)[-3:]', [1024 + 16 + 15, 2048 + 16, 2048 + 17]),
      ('len(set(make_ids([1] * 100, 1, 99)))', 100)],
         '''
def make_ids(times, machine, patience):
    last, counter, out = -1, 0, []
    for now in times:
        if last - now > patience:
            out.append(None)
            continue
        if now > last:
            last, counter = now, 0
        else:
            counter += 1
            if counter == 16:
                last, counter = last + 1, 0
        out.append(last * 1024 + machine * 16 + counter)
    return out
''', 'Keep the time of the last id, and never let it become smaller.', '<p>In the fourth test the counter is full, and the maker borrows the next millisecond from the future. After that its own time is ahead of the clock, and the next request with time 1 looks like a clock that went back. The patience of 1 ms covers this. With a patience of 0 the same request would get <code>None</code>, although the clock did nothing wrong. So a maker that borrows from the future needs at least a little patience.</p>')

K.must('Drift and skew', 'Quartz clocks run apart. NTP errs by up to half the difference between both ways, and nobody tells you.')
K.must('Two clocks', 'time.monotonic for durations and leases, time.time for dates that people read.')
K.must('Last write wins', 'Copies agree, and confirmed writes vanish silently. Good for values that nobody will miss.')
K.must('Lamport clock', 'L = max(L, m) + 1 on receiving. Cause has the smaller number. A smaller number does not prove a cause.')
K.must('Vector clock', 'One counter for each writer. Larger in one place and smaller in another means concurrent.')
K.must('Interval and wait', 'Stamp = latest possible now, then wait about 2e. The order holds even without a message.')
K.must('Ids', 'Time in front for the index, something unique behind it. Never go back in time, and never use an id as a secret.')

T = K.topic(
    slug='sd-clocks-ids', topic='sd-clocks-ids', step=(1, 'What you cannot trust', 'sd-t1', 'Machines that fail halfway, messages without an answer, clocks that disagree and programs that sleep: the facts of life every distributed design has to accept.', 'Intermediate'),
    title='Time, order and unique ids', short='Clocks and ids', badge='4.2', minutes=130,
    lead='No two computers agree on the time, and many designs quietly assume that they do. You will calculate how wrong a clock stays after it was corrected, lose confirmed writes to a slow watch, build an order from counters alone, see how Google waits out its own uncertainty, and measure on a real Postgres why the time belongs in front of an id.',
    desc='clock drift, clock skew, NTP, monotonic clock, leap second, last write wins, Lamport clock, happened before, vector clock, version vector, hybrid logical clock, HLC, TrueTime, commit wait, Spanner, UUID, UUIDv7, RFC 9562, Snowflake, unique id, index locality',
    summary='Drifting clocks, last write wins, Lamport, vector and hybrid clocks, TrueTime, and ids from UUIDv4 to Snowflake.',
    keywords=['clock skew', 'NTP', 'Lamport clock', 'vector clock', 'TrueTime', 'UUIDv7', 'Snowflake'],
    recap='<p>Do not ask what time it was. Ask who knew of what, count in one place where you can, and if you need real time, use a clock that tells you its error.</p>',
    added='2026-12-25')
