# Data in motion 5.3: work with many steps. Checked against "Sagas" (Garcia-Molina and Salem, Princeton TR-070-87, January
# 1987), the Temporal documentation (events and history limits, deterministic constraints, Continue-As-New, versioning),
# the AWS Step Functions guide (Standard and Express workflows), Netflix Technology Blog "How Temporal Powers Reliable Cloud
# Operations at Netflix" (December 2025) and the Azure Architecture Center pages on event sourcing and CQRS. The programs
# named "real" ran on PostgreSQL 16. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-workflows')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('saga', r'''
class Failed(Exception):
    pass


class Trip:
    """Three companies. Each one has its own records, and there is no transaction across them."""
    def __init__(self, no_car=False, hotel_line_bad=0):
        self.booked, self.no_car, self.bad = {}, no_car, hotel_line_bad

    def book(self, what):
        if what == "car" and self.no_car:
            raise Failed("no car left")
        self.booked[what] = "booked"

    def cancel(self, what):
        if what == "hotel" and self.bad > 0:
            self.bad -= 1
            raise ConnectionError("no answer from the hotel")
        self.booked[what] = "cancelled"               # doing it twice gives the same result


def saga(steps):
    """steps: list of (name, do, undo). Go forward, and on a failure undo what was done, last one first."""
    done = []
    for name, do, undo in steps:
        try:
            do()
            print("  done    ", name)
            done.append((name, undo))
        except Failed as e:
            print("  failed  ", name, "because", e)
            for old, back in reversed(done):
                tries = 1
                while True:                           # an undo may never be given up
                    try:
                        back()
                        break
                    except ConnectionError:
                        tries += 1
                print("  undone  ", old, f"at try {tries}")
            return "nothing booked"
    return "trip booked"


for trip in (Trip(), Trip(no_car=True, hotel_line_bad=2)):
    steps = [(w, lambda w=w: trip.book(w), lambda w=w: trip.cancel(w)) for w in ("flight", "hotel", "car")]
    print(saga(steps))
    print("  records:", trip.booked)
''')

K.code('gaps', r'''
def spend(account, rupees):
    free = account["rupees"] - account["waiting"]
    if free < rupees:
        return "refused"
    account["rupees"] -= rupees
    return "allowed"


def money_seen_too_early():
    a = {"rupees": 100, "waiting": 0}
    a["rupees"] += 700                       # saga 1, step 1: a refund is paid in
    second = spend(a, 500)                   # saga 2 sees the money and spends it
    a["rupees"] -= 700                       # saga 1 fails later and takes the refund back
    return second, a["rupees"]


def old_value_written_back():
    a = {"rupees": 1000, "waiting": 0}
    before = a["rupees"]                     # saga 1 remembers what it found
    a["rupees"] -= 700                       # saga 1, step 1
    spend(a, 100)                            # saga 2 buys something and succeeds
    a["rupees"] = before                     # saga 1 undoes by writing the old value
    return a["rupees"]


def with_a_mark():
    a = {"rupees": 100, "waiting": 0}
    a["rupees"] += 700
    a["waiting"] += 700                      # the money is there, and nobody may use it yet
    second = spend(a, 500)
    a["rupees"] -= 700
    a["waiting"] -= 700
    return second, a["rupees"]


print("seen too early:     saga 2 was", *money_seen_too_early(), "rupees left")
print("old value put back:", old_value_written_back(), "rupees, but 1000 - 100 = 900")
print("with a mark:        saga 2 was", *with_a_mark(), "rupees left")
''')

K.code('twoways', r'''
class Bus:
    def __init__(self):
        self.listeners, self.log = {}, []

    def on(self, event, do):
        self.listeners.setdefault(event, []).append(do)

    def send(self, event):
        self.log.append(event)
        for do in self.listeners.get(event, []):
            do()


def dance(kitchen):
    """Choreography: each team listens for one event and says another. Nobody knows the whole."""
    bus = Bus()
    bus.on("order placed", lambda: bus.send("paid"))                  # payment team
    bus.on("paid", lambda: bus.send(kitchen()))                       # kitchen team
    bus.on("cooked", lambda: bus.send("delivered"))                   # courier team
    bus.on("kitchen closed", lambda: bus.send("money returned"))      # payment team again
    bus.send("order placed")
    return " > ".join(bus.log)


def conductor(kitchen):
    """Orchestration: one program knows the way, calls the others and looks at each answer."""
    state = ["order placed", "paid"]
    answer = kitchen()
    state.append(answer)
    if answer == "cooked":
        state.append("delivered")
    elif answer == "kitchen closed":
        state.append("money returned")
    else:
        state.append(f"STOP, I do not know the answer '{answer}'")
    return " > ".join(state)


for name, kitchen in (("a good day", lambda: "cooked"), ("no gas", lambda: "kitchen closed"),
                      ("the kitchen renames its event", lambda: "meal ready")):
    print(name)
    print("  dance:    ", dance(kitchen))
    print("  conductor:", conductor(kitchen))
''')

DURABLE = r'''
# A small engine for durable execution on Postgres. Workers die, the trip goes on.
import json
import os
import random
import subprocess
import sys
import time

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)


class Asleep(Exception):
    pass


class Flow:
    """Every result goes into the journal. A new run reads what is there and does only what is missing."""
    def __init__(self, name):
        self.name, self.nr = name, 0

    def step(self, what, do):
        self.nr += 1
        row = db.execute("SELECT what, result FROM journal WHERE flow = %s AND nr = %s", (self.name, self.nr)).fetchone()
        if row:
            if row[0] != what:
                raise RuntimeError(f"step {self.nr} was '{row[0]}' in the journal, the code says '{what}'")
            print(f"  {what:12s} from the journal: {row[1]}")
            return row[1]
        result = do(f"{self.name}/{self.nr}")                     # the key for the other company
        if os.environ.get("CRASH_AT") == what:
            print(f"  {what:12s} done, and the worker dies", flush=True)
            os._exit(1)
        db.execute("INSERT INTO journal VALUES (%s, %s, %s, %s)", (self.name, self.nr, what, json.dumps(result)))
        print(f"  {what:12s} done now: {result}")
        return result

    def sleep(self, seconds):
        wake = self.step("timer", lambda key: round(time.time() + seconds))
        if time.time() < wake:
            raise Asleep


def company(what, rupees):
    """Another company. It knows idempotency keys, as every good one does."""
    def call(key):
        db.execute("INSERT INTO booking VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", (key, what, rupees))
        return db.execute("SELECT rupees FROM booking WHERE key = %s", (key,)).fetchone()[0]
    return call


def trip(flow, new_code=False):
    code = flow.step("code", lambda key: random.randint(1000, 9999))    # chance only inside a step
    if new_code:
        flow.step("insurance", company("insurance", 300))
    price = flow.step("flight", company("flight", 5200))
    price += flow.step("hotel", company("hotel", 3100))
    flow.sleep(2)                                                       # in real life: three days before the trip
    flow.step("reminder", lambda key: f"trip {code}, {price} rupees")
    return "finished"


if len(sys.argv) > 1:
    try:
        print("  result:", trip(Flow("trip-7"), new_code=sys.argv[1] == "new"))
    except Asleep:
        print("  nothing to do until the timer rings, the worker ends")
    except RuntimeError as e:
        print("  stopped:", e)
    sys.exit()

db.execute("CREATE TABLE journal (flow text, nr int, what text, result jsonb, PRIMARY KEY (flow, nr))")
db.execute("CREATE TABLE booking (key text PRIMARY KEY, what text, rupees int)")


def worker(title, how="old", **env):
    print(title, flush=True)
    subprocess.run([sys.executable, __file__, how], env=dict(os.environ, **env))


worker("worker 1", CRASH_AT="hotel")
worker("worker 2")
time.sleep(3)
worker("worker 3, with changed code", how="new")
worker("worker 4")
print("bookings:", db.execute("SELECT what, rupees FROM booking ORDER BY key").fetchall())
'''

EVENTS = r'''
# An account that is stored as the list of what happened to it.
import json
import os
import threading
import time

import psycopg
from psycopg.errors import UniqueViolation

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("""CREATE TABLE event (nr bigint GENERATED ALWAYS AS IDENTITY, stream text, version int, type text, data jsonb,
              PRIMARY KEY (stream, version))""")
db.execute("CREATE TABLE snapshot (stream text PRIMARY KEY, version int, state jsonb)")


def apply(state, kind, data):
    """The only place that knows what an event means."""
    if kind in ("Opened", "PaidIn"):
        return {**state, "rupees": state.get("rupees", 0) + data["rupees"]}
    if kind == "PaidOut":
        return {**state, "rupees": state["rupees"] - data["rupees"]}
    return state                                             # a type we do not know changes nothing


def load(conn, stream, use_snapshot=True):
    state, version = {}, 0
    row = conn.execute("SELECT version, state FROM snapshot WHERE stream = %s", (stream,)).fetchone()
    if row and use_snapshot:
        version, state = row
    for version, kind, data in conn.execute(
            "SELECT version, type, data FROM event WHERE stream = %s AND version > %s ORDER BY version", (stream, version)).fetchall():
        state = apply(state, kind, data)
    return state, version


def append(conn, stream, expected, kind, rupees):
    conn.execute("INSERT INTO event (stream, version, type, data) VALUES (%s, %s, %s, %s)",
                 (stream, expected + 1, kind, json.dumps({"rupees": rupees})))


append(db, "acc-1", 0, "Opened", 1000)
append(db, "acc-1", 1, "PaidIn", 500)
append(db, "acc-1", 2, "PaidOut", 300)
print("now:", load(db, "acc-1"))
barrier, notes = threading.Barrier(2), []


def pay_out(rupees):
    """Load, decide, write. If somebody else was quicker, begin again."""
    with psycopg.connect(DSN, autocommit=True) as conn:
        for attempt in (1, 2, 3):
            state, version = load(conn, "acc-1")
            if attempt == 1:
                barrier.wait()                               # both have read the same state
            if state["rupees"] < rupees:
                return notes.append(f"refused at try {attempt}, only {state['rupees']} left")
            try:
                append(conn, "acc-1", version, "PaidOut", rupees)
                return notes.append(f"paid at try {attempt}")
            except UniqueViolation:
                pass                                         # version is taken


two = [threading.Thread(target=pay_out, args=(700,)) for _ in range(2)]
for t in two:
    t.start()
for t in two:
    t.join()
print("two want 700 at once:", sorted(notes))
print("now:", load(db, "acc-1"))
for version, kind, data in db.execute("SELECT version, type, data FROM event WHERE stream = 'acc-1' ORDER BY version"):
    print("  ", version, kind, data["rupees"])
past = {}
for kind, data in db.execute("SELECT type, data FROM event WHERE stream = 'acc-1' AND version <= 2 ORDER BY version"):
    past = apply(past, kind, data)
print("after event 2 it was:", past)

db.execute("""INSERT INTO event (stream, version, type, data) SELECT 'acc-2', n, CASE WHEN n = 1 THEN 'Opened' ELSE 'PaidIn' END, '{"rupees": 1}'
              FROM generate_series(1, 50000) n""")


def clock(**how):
    start = time.perf_counter()
    state = load(db, "acc-2", **how)
    return state, (time.perf_counter() - start) * 1000


(state, version), slow = clock(use_snapshot=False)
db.execute("INSERT INTO snapshot VALUES ('acc-2', %s, %s)", (version, json.dumps(state)))
append(db, "acc-2", version, "PaidIn", 5)
(state2, version2), quick = clock()
print(f"50,000 events: {state['rupees']} rupees, with a snapshot one event more: {state2['rupees']} at version {version2}")
print("the snapshot is more than 10 times quicker:", slow > 10 * quick)
'''

CQRS = r'''
# One list of events, two pictures made from it. One is late, one is wrong and is painted again.
import json
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE event (nr bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, type text, data jsonb)")
db.execute("CREATE TABLE place (reader text PRIMARY KEY, nr bigint)")


def happened(kind, **data):
    return db.execute("INSERT INTO event (type, data) VALUES (%s, %s) RETURNING nr", (kind, json.dumps(data))).fetchone()[0]


class Picture:
    """Reads the events in order and keeps one table. Table and place change in one transaction."""
    def __init__(self, table, count_cancelled):
        self.table, self.count_cancelled = table, count_cancelled
        db.execute(f"CREATE TABLE {table} (dish text PRIMARY KEY, sold int)")
        db.execute("INSERT INTO place VALUES (%s, 0)", (table,))

    def place(self):
        return db.execute("SELECT nr FROM place WHERE reader = %s", (self.table,)).fetchone()[0]

    def catch_up(self, at_most=1000):
        with db.transaction():
            rows = db.execute("SELECT nr, type, data FROM event WHERE nr > %s ORDER BY nr LIMIT %s", (self.place(), at_most)).fetchall()
            for nr, kind, data in rows:
                change = {"Ordered": 1, "Cancelled": 0 if self.count_cancelled else -1}[kind]
                db.execute(f"INSERT INTO {self.table} VALUES (%s, %s) ON CONFLICT (dish) DO UPDATE SET sold = {self.table}.sold + %s",
                           (data["dish"], change, change))
            if rows:
                db.execute("UPDATE place SET nr = %s WHERE reader = %s", (rows[-1][0], self.table))
        return len(rows)

    def show(self):
        return dict(db.execute(f"SELECT dish, sold FROM {self.table} ORDER BY dish").fetchall())


sales = Picture("sales", count_cancelled=True)              # the programmer forgot that orders can be cancelled
for dish in ("dosa", "idli", "dosa", "vada", "dosa"):
    happened("Ordered", dish=dish)
happened("Cancelled", dish="dosa")
sales.catch_up()
print("picture:", sales.show())

mine = happened("Ordered", dish="idli")
print(f"my order is event {mine}, the picture is at {sales.place()}:", sales.show())
while sales.place() < mine:                                  # wait until the picture has seen my own change
    sales.catch_up(at_most=1)
print(f"after waiting, the picture is at {sales.place()}:", sales.show())

better = Picture("sales_v2", count_cancelled=False)          # a new table beside the old one
rounds = 0
while better.catch_up(at_most=3):
    rounds += 1
print(f"painted again in {rounds} rounds:", better.show())
db.execute("BEGIN")
db.execute("DROP TABLE sales")
db.execute("ALTER TABLE sales_v2 RENAME TO sales")
db.execute("COMMIT")
print("readers now see:", dict(db.execute("SELECT dish, sold FROM sales ORDER BY dish").fetchall()))
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('saga', 'The saga: forward, and back again', f'''
<h3>Planning a wedding</h3>
<p>Anil plans his sister's wedding. On Monday he books the hall, on Tuesday the band, on Wednesday the cook. Each of them has a calendar of his own, and each says yes at once and writes it down. On Thursday the only priest who may lead the ceremony says that he is away on that day. Nobody can turn back the week. Anil has to call the cook, then the band, then the hall, and cancel one after another. The hall gives the money back and keeps a small fee. In the calendar of the band the day is free again, with a crossed out line that shows what had been there.</p>
<p>This is the shape of much work in software. A trip needs a flight, a hotel and a car from three companies. An order needs a payment, a parcel and an invoice from three services. The people with the calendars are the services, each with a database of its own. Saying yes is a local transaction, final as soon as it is made. The calls on Thursday are the compensations, new actions that make up for the old ones. The comparison has a limit. Anil will not forget in the middle whom he has already called. A program that crashes does, and a later lesson will deal with that.</p>
<h3>Why one big transaction is no way out</h3>
<p>Inside a single database we would open a transaction, make all bookings and roll back if the last one fails. Across several databases there is a protocol for the same, the two phase commit from the chapter on transactions. Everybody first promises to be able to commit, and then all commit. Between the promise and the end, each participant holds its locks and waits.</p>
<p>For steps of a few thousandths of a second this can work. But a hotel in another company needs 2 seconds for an answer, and a manager who must approve needs a day. Suppose a popular product row is locked for 2 seconds by each order. Then at most 30 orders per minute can pass, however strong the machine is. And no airline will let a stranger hold locks in its database. So for long work with many owners we give up the one great transaction.</p>
<p>In 1987 Hector Garcia-Molina and Kenneth Salem described the alternative and gave it the name saga. A saga is a long piece of work that is cut into a sequence of small transactions, which may be mixed with the work of others. The system promises that either all of them are completed, or that compensating transactions amend a partial run. The word amend is chosen well. It does not say undo.</p>
<h3>Amend, and not erase</h3>
<p>A rollback makes it look as if nothing ever happened. A compensation is a second fact after the first. The money was taken and then given back, and both lines stand in the bank statement. Sometimes a trace remains, such as a fee, or an email with the subject please ignore the last message. And some things cannot be compensated at all. A parcel that was handed over, a mail that was read, a rocket that has left.</p>
<p>So for each step you need its counterpart, and you must decide where in the chain the steps without a counterpart stand. In the player the word mail! with an exclamation mark is such a step. Play the first example and watch in which order things are taken back. Then play the third, where the mail goes out first.</p>
{viz('sdmsaga')}
<p>In the first run the car failed, and first the hotel and then the flight were taken back. The reverse order matters, because a later step often builds on an earlier one. Between the failure and the end others could see a flight that belonged to no trip. In the second run the hotel did not answer when it should cancel, and the saga tried again, since it had no other choice. In the third run the mail was already out when the car failed. All bookings were cancelled, and the customer still has a mail that says your trip is booked. The fourth run is the good case, and there the order of the steps did not matter. That is why wrong orders live for so long.</p>
<h3>The rule in forty lines</h3>
<p>The program has a company for trips and a function <code>saga</code> that gets a list of steps with their undo. It runs a trip without trouble and then one where no car is left and the hotel does not answer twice. It will show the two paths, forward and back, and the records that remain.</p>
{run('saga')}
<p>The first trip prints three lines with done. In the second, flight and hotel are done and the car fails. Then come the undos, hotel first, which worked at try 3, and the flight at try 1. Look at the last line. The records are not empty. They say cancelled for the flight and for the hotel. If you make the failure happen at the flight, no undo runs at all, because the list of finished steps is empty.</p>
<h3>Three demands on an undo</h3>
<p>First, an undo must be repeatable. We do not know whether the hotel heard the first try, so we ask again, and cancelling twice must give the same result as cancelling once. This is the idempotency of the last chapter. Second, an undo must not fail for a reason of business. A hotel that answers you may not cancel any more has no compensation, and you must know this before you begin. If it fails for technical reasons, it is tried until it works, and after a day a person gets a message. Third, an undo must work even if the step itself never arrived. If the booking got lost and the cancellation arrives, the hotel must answer good, nothing to do. It should also remember the cancellation, because the lost booking may still turn up later.</p>
<h3>Where the hard step belongs</h3>
<p>Sort the steps into three groups. Steps with a good undo come first: reserve, hold, prepare. Then comes one step that decides, often the payment. After it, there should only be steps that cannot fail for good and only need to be repeated, such as sending the mail. The deciding step is called the pivot. Before it the saga can go back, after it the saga only goes forward.</p>
<p>A good trick turns hard steps into soft ones. Do not take the money, reserve it. Card companies offer exactly this, first an authorisation and later the capture, and a reservation that is not used ends by itself. Do the same with your stock. Set pieces aside for 15 minutes, and sell them when all is ready.</p>
<p>Many people first hear of sagas as the way to have transactions between services. They are not that. They give up something important, namely that nobody sees the middle. If all your tables are in one database, use a transaction, which is simpler and stronger. The next lesson shows what the middle can do to you.</p>
''', kw=['saga', 'compensation', 'two phase commit', 'pivot', 'reservation', 'authorisation', 'Garcia-Molina', 'undo', 'long running transaction', 'distributed transaction'])

K.lesson('gaps', 'What others see in the middle', f'''
<h3>The painter's wet door</h3>
<p>A painter works on a front door. He has sanded it and put on the first coat, and he needs an hour before the second. The house is in use meanwhile. A child leans against the door and has a green sleeve. A neighbour sees the pale colour and tells the street that the new door is ugly. The painter did nothing wrong. His work has a middle, and others live in this middle. What helps is a sheet of paper: wet paint. It does not make the work shorter. It tells everybody what kind of state they are looking at.</p>
<p>A saga is work with a middle. Each of its steps is committed at once, so others can read it, use it and build on it before the whole is certain. In the words of databases a saga keeps three of the four promises known as ACID, and the missing one is isolation. The sheet on the door is a mark in the data. In real life the paint dries by itself. In a program the mark must be removed on every path, on the way forward and on the way back.</p>
<h3>Three accidents</h3>
<p>We start with small numbers. An account holds 100 rupees. A first saga pays in a refund of 700 and has two more steps to go. Now it holds 800. A second saga wants to pay 500 for shoes, sees 800 and does it. Then the first saga fails and takes its 700 back. The account is at 800 − 500 − 700 = −400. Both sagas did what they should. The second one has used money that never really was there. This is a dirty read.</p>
<p>The second accident happens while going back. The account holds 1,000. A saga notes the number 1,000, takes 700 and later fails. Its undo writes 1,000 back. In between somebody bought bread for 100. After the undo the account shows 1,000 and should show 900. The bread was free. This is a lost update, and the cause is an undo that restores an old value and does not reverse its own change.</p>
<p>The third is quieter. A saga reads a price at the start and uses it again at the end, and somebody has changed it between. The first page of the invoice says 40 and the last one 45. This is an unrepeatable read. Within one database the isolation levels protect us from these three. Here there is no such level, so we must build the protection by hand, and only where it matters.</p>
<h3>The first two in a program</h3>
<p>The program plays the first two accidents with exactly these numbers and then the first one again with a mark. The mark is a second number in the account, the amount that is there but may not be used yet.</p>
{run('gaps')}
<p>In the first line saga 2 was allowed, and the account ends at −400. In the second line the old value came back, and the 100 rupees for the bread are gone. In the third line the 700 were on the account and marked as waiting. Saga 2 saw 800 − 700 = 100 free rupees and was refused, and in the end the account shows 100, as it should. If saga 1 had succeeded, it would only have lowered the number of waiting rupees, and the 500 could have been spent a moment later.</p>
<h3>Five tools, from cheap to dear</h3>
<p>The first tool is the order of steps, and it costs nothing. If the refund is the very last step of the saga, nobody can see it before the whole is certain. Put steps that give something to others at the end, and steps that take something away at the beginning. An account that is too low for a minute annoys somebody. An account that is too high for a minute costs money.</p>
<p>The second is to reverse the change and not to restore the value. Say add 700 and never say set to 1,000. Adding and subtracting do not mind what others do in between.</p>
<p>The third is the mark, which is also called a semantic lock. An order is not simply there, it has a state: in work, confirmed, cancelled. Every reader must decide what in work means for him. The page for the customer shows it with a small clock, the report of sales leaves it out, and a second change of the same order is refused with the words please wait. The word lock is a little strong, since nobody is stopped by force.</p>
<p>The fourth is to look again. Before the deciding step the saga reads the important values once more and compares the versions. If the price has changed, it stops or asks the customer. The fifth is the most careful and the slowest: take real locks for the critical part, or put the critical data together into one service, so that a normal transaction can guard them.</p>
{table(['Accident', 'Example', 'Cheapest tool'], [
    ['Dirty read', 'Spent a refund that was taken back', 'Give last, or mark as waiting'],
    ['Lost update', 'An undo wrote an old balance', 'Reverse the change, do not restore the value'],
    ['Unrepeatable read', 'Two prices on one invoice', 'Copy the price into the order at the start, or look again']])}
<p>Go through your saga with this table once per step. Ask who can read what this step has written, and what that reader could do with it before the end. For most steps the answer is nothing bad, and then you leave them alone.</p>
<h3>Where the marks go wrong</h3>
<p>A mark that nobody removes is the typical failure in production. The saga dies, and the order stays in work for ever. Then stock is set aside for customers who left a week ago. So a mark carries a time, and a cleaning program lists all marks that are older than the longest normal run. If your sagas take at most ten minutes and there are 40 orders in work since yesterday, you do not have 40 slow orders. You have 40 dead ones.</p>
<p>The second failure is a reader who does not know the mark. A new report is written by a colleague who sums up all rows. A good defence is a view that shows only what is certain, and the raw table is only for the service itself.</p>
<h3>A middle that people can live with</h3>
<p>Some teams conclude that a business can never accept such states. But business has always worked this way. A hotel is overbooked and offers another room. A shop writes that the article is unfortunately sold out, and gives a voucher. A cheque is credited with a reservation. Before you build expensive protection, ask the people who run the business what they did about this case with paper. They usually have an answer, and it is often one sentence and a small gift.</p>
<p>So a saga lets the world look into its workshop. Give last, reverse and never restore, and hang a sign on what is not dry yet.</p>
''', kw=['isolation', 'dirty read', 'lost update', 'semantic lock', 'unrepeatable read', 'ACID', 'pending', 'countermeasure', 'saga isolation', 'overbooking'])

K.lesson('lead', 'A dance or a conductor', f'''
<h3>The village band and the orchestra</h3>
<p>In a village five friends play at every feast. Nobody leads. When the drum gets faster, the flute follows, and when the flute ends its part, the singer knows that it is her turn. They have played together for years. Then a sixth joins, and an eighth, and one evening the singer waits for a sign that the flute has forgotten to give. There is silence, and everybody looks at everybody. A large orchestra solves this with a person who plays no instrument. The conductor has the whole score, gives each group its entry, and knows at any moment in which bar they are.</p>
<p>The village band is choreography. Services react to events of other services, and the whole comes out of many small reactions. The orchestra is orchestration. One program, the orchestrator, calls one service after another. The score is the workflow, written down in one place. The picture is unfair in one respect. A conductor who falls ill ends the concert. A good orchestrator writes down each bar, and another one can take the baton at the same bar. How this works is the next lesson.</p>
<h3>The same dinner in two ways</h3>
<p>An order for dinner needs three teams: payment, kitchen and courier. With events, the shop says only order placed. The payment team listens for this, takes the money and says paid. The kitchen listens for paid, cooks and says cooked. The courier listens for cooked. Nobody was told what comes after him. A new team, for example one that gives points to loyal customers, can listen for paid as well, and none of the others has to change a line. This is the great strength of events.</p>
<p>With a conductor there is a program with the lines take the money, cook, deliver, and an if for the closed kitchen. It sends commands and waits for answers. A command says do this and has one receiver. An event says this happened and does not know its readers.</p>
<p>In the player, compare the first two examples and count the messages. Then look at what happens when the courier program is dead, once in each way, and ask which program could raise an alarm.</p>
{viz('sdmorch')}
<p>On the good day the dance needed 4 messages and the conductor 6, because every command has an answer. With the closed kitchen both returned the money. But look at who had to know what. In the dance the payment team listened for a word from the kitchen, so it had to learn what a closed kitchen means. With the dead courier the difference is largest. In the dance every team had finished its part correctly, and no program knew that something was missing. The conductor was waiting for an answer, and the silence itself was a signal.</p>
<h3>A word that was changed</h3>
<p>The program below has both ways in a few lines. It plays a good day, a day without gas and a day on which the kitchen has renamed its event from cooked to meal ready, without telling anyone. This last case happens in real companies more often than a crash.</p>
{run('twoways')}
<p>On the first two days both ways take the same path. On the third, the line of the dance simply ends with meal ready. There is no error, since an event that nobody listens for is allowed. The conductor also receives an answer it does not know, and it stops with a clear message at the place where the misunderstanding is. If the kitchen went on sending both words for some weeks, the old one and the new one, the dance would work as well. That is the right way to change an event that others read.</p>
<h3>Where is order 12</h3>
<p>The question that decides most often comes from the telephone. A customer asks where the order is. With a conductor you open one row: order 12, step 3, waits for the courier since 19:42. With a dance the answer is spread over the records of three teams, and somebody has to collect the events with the number 12 and put them in order. It can be done, with a program that listens to everything and keeps a table, or with tracing. But it must be built, while the conductor has it from the first day.</p>
<p>The second question comes from a new colleague: what happens after a payment. With a conductor he reads one file. With a dance he searches the code of all teams for listeners of paid, and finds six, two of which nobody remembers. A chain of events can even close into a circle. Paid causes points, points cause a new price, and a new price causes a new payment. No single team can see the circle.</p>
<h3>What the conductor costs</h3>
<p>The conductor is one more system that must run and be guarded, and all steps pass through it. It attracts rules. After a year it knows how to pack a parcel and which customers get free delivery, and the services have become dull tables that do what they are told. Then every team waits for the team of the conductor. Keep it narrow: it knows the order of steps, the waiting times and the ways back. What packing means is known only by the service that packs.</p>
{versus('Dance or conductor', ['', 'Choreography', 'Orchestration'], [
    ['Who knows the whole way', 'nobody', 'one program'],
    ['Adding a listener', 'no change elsewhere', 'a change in the workflow'],
    ['Changing the order of steps', 'several teams', 'one file'],
    ['A step that never answers', 'unnoticed without extra work', 'noticed by a clock'],
    ['Way back after a failure', 'spread over the teams', 'in one place'],
    ['Danger', 'chains nobody understands', 'a conductor that knows too much']],
    'For announcements to many readers, events. For one piece of work that must be finished, a conductor.')}
<p>To choose, ask whether somebody is waiting for the whole to be done. If a customer waits for a trip or a dinner, there is a beginning, an end and a way back, and a conductor is worth its cost from about the third or fourth step on. If you only want to let others know that something happened, use events and do not care who listens. Most companies end up with both: a conductor inside one area, and events between the areas. When the dinner is delivered, the conductor says delivered to the world, and the points, the statistics and the thank you letter follow as a dance.</p>
<h3>Loose in the wrong place</h3>
<p>It is often said that events make services independent and that this is always good. But the teams of our dinner are not independent, however they talk. The courier needs a cooked meal. Events only hide this bond, so that it is no longer visible in any program. If two things really depend on each other, write it down where people can read it.</p>
<p>So let others listen when you only have news to tell. When a promise must be kept to the end, give one program the score.</p>
''', kw=['orchestration', 'choreography', 'event driven', 'command', 'orchestrator', 'process manager', 'coupling', 'timeout', 'workflow'])

K.lesson('durable', 'Programs that survive their own death', f'''
<h3>The knitting pattern</h3>
<p>A grandmother knits a sweater with a difficult pattern of 300 rows. She is often interrupted, so she keeps a small book. After each row she writes the number and what she decided: row 41, blue, 12 stitches more. One day she has to go to hospital, and her granddaughter goes on. She does not guess. She opens the pattern at row 1 and the book beside it. For every row in the book she takes over what is written and knits nothing. At row 42 the book is empty, and there she takes up the needles.</p>
<p>This is durable execution. The pattern is an ordinary program. The book is the journal, a list in a database with the result of each finished step. The granddaughter is another machine that takes over after a crash. She runs the same program again from the first line, and for finished steps she gets the result from the journal. This is called a replay. The picture breaks at one point. Reading 41 rows takes the granddaughter some time, and a computer does it in a few thousandths of a second.</p>
<h3>What people write without it</h3>
<p>Without such an engine, you save the state yourself. The table of trips gets a column status with the values new, flight booked, hotel booked, paid. A program looks every minute for rows in each state and does the next step. For three steps this is fine. Then come a second try after an error, a waiting time of three days, a way back for each state, and a branch for customers who want no car. With 8 steps, each with the states started, done, failed and undone, you have up to 32 values, and the simple story of the trip is spread over a dozen small programs.</p>
<p>The wish is easy to say. We want to write the story from top to bottom as one function, with normal variables, an if and a loop, and we want it to survive the death of the machine. The state of a running function lives in memory, in its variables and in the line where it stands. Saving the memory itself is hard. But there is another way to get back to the same line with the same variables: run the function again, and give it the same answers as before.</p>
<h3>Watch the replay</h3>
<p>The player shows a program with five steps, the journal and the calls that arrive at the other companies. The worker dies in step 3. First there is no journal. Then there is one. In the third example the death comes at the worst moment, between the work and the note about it. Follow the right column.</p>
{viz('sdmreplay')}
<p>Without the journal the price and the flight were called twice, so there were two flights. With the journal the second worker read the first two results and called nobody until step 3. In the third example the hotel had already booked and the journal did not know. So the hotel was called twice, and no engine can avoid this, because the call and the note are in two different systems. We know this gap from the last chapter, and we know the cure. The call carries a key that is made from the name of the flow and the number of the step. It is the same in the replay, and the hotel recognises it.</p>
<h3>An engine in one page</h3>
<p>The next program is a complete small engine on Postgres, with a class <code>Flow</code> that has two abilities. <code>step</code> looks into the journal, does the work if there is no entry, and writes the result. <code>sleep</code> writes down the time at which the timer rings, and ends the worker if it is too early. The trip then is a normal function. Four workers run it, each in a process of its own. The first one dies after booking the hotel. The third has changed code.</p>
{real('engine', DURABLE, at(DURABLE, ('def step(self, what, do)', 'The heart of the engine.'), ('if row[0] != what', 'The journal and the program must tell the same story.'), ('result = do(f', 'The key is made from the flow and the number of the step, so it is the same in every run.'), ('os._exit(1)', 'The worst moment: booked, and not noted.'), ('raise Asleep', 'No process waits. The trip exists only as rows until the timer rings.'), ('ON CONFLICT DO NOTHING', 'The other company recognises the key.'), ('chance only inside a step', 'A random number must be the same in the replay, so it goes through the journal.'), ('in real life: three days', 'Two seconds here. For the engine there is no difference.'), ('subprocess.run([sys.executable', 'Each worker is a new process with an empty memory.')),
       needs=('pg',), why='It needs a database.')}
<p>Worker 1 draws a random trip code, books the flight for 5200 and dies after booking the hotel. Worker 2 gets the code and the flight from the journal. For the hotel there is no entry, so it calls again, and the output says done now with 3100. Then it writes the timer and ends. During the sleep no process of ours exists at all. Worker 3 runs a version of the program in which somebody has put an insurance before the flight. The engine compares, finds flight as step 2 in the journal and insurance in the code, and stops. Worker 4 has the old code, reads four results, finds that the timer has rung, and sends the reminder with 8300 rupees, which is 5200 + 3100. The code of the trip is the same as in the first line. And the last line counts the bookings: one flight, one hotel, although the hotel was called twice.</p>
<h3>The law of the replay</h3>
<p>The replay works only if the program asks for the same steps in the same order when it gets the same answers. Such a program is called deterministic. So the function itself may not look at the clock, draw a random number, read a file or call another service. All this must go through a step, so that its result is in the journal. The steps can do anything they like.</p>
<p>The second consequence surprises every team once. You may not simply change the code while flows are running. A trip that was started last week has a journal written by the old code. Engines offer two ways out. Either old flows are finished by old workers and new ones start on the new version, or the code contains a branch that asks the journal which version began. Flows that live for months make this a daily matter, and flows that live for a minute hardly notice it.</p>
<h3>Engines you can use</h3>
<p>Temporal is an open source engine of this kind with libraries for several languages. It calls the function a workflow and the steps activities. It keeps the journal, which it calls the event history, in a database and gives the work to your own workers. The history has a limit. Temporal warns after 10,240 events and ends a flow that goes beyond 51,200. A flow that never ends must therefore start itself anew from time to time with its current state, which is called Continue-As-New.</p>
<p>AWS Step Functions takes the other road. You describe the workflow as data, a graph of states, and Amazon runs it. The kind named Standard may run for up to one year and has exactly-once workflow execution. The kind named Express runs for at most five minutes and is meant for high rates, and when it is started asynchronously, it works at least once, so its steps must bear repetition.</p>
{story('Four percent, and then almost none', 'December 2025, Netflix', '<p>At Netflix a service called Clouddriver carries out changes in the cloud, such as starting a new version of a program on many machines. It kept the state of each running operation in its own memory and had a home made system for repeating and undoing. When an instance died, the operation was lost or left half done. About 4 percent of the deployments failed because of short disturbances in the cloud. The team moved these operations to Temporal, where each one is a workflow and each call to the cloud an activity that can be repeated safely. According to their report the share of deployments that fail for this reason fell to 0.0001 percent. Within two quarters all applications had been moved.</p>', 'https://netflixtechblog.com/how-temporal-powers-reliable-cloud-operations-at-netflix-73c69ccb5953')}
<p>Look at what the engine replaced. It was not one bug. It was the habit of keeping the state of important work in the memory of a machine, and a private engine that each team builds once and that never becomes quite right.</p>
<h3>The price of the journal</h3>
<p>Each step costs at least one safe write, in practice several, and often a few milliseconds up to some tens of them. For a trip this is nothing. For a function that adds two numbers it is absurd. Do not put loops over a million rows into a flow. Let one step handle a whole block. Do not put large files into results either, since every result lies in the journal and is read at each replay. Store the file and keep its address.</p>
<p>A widespread belief says that a workflow engine makes all steps run exactly once. We have just seen the opposite with our own eyes. It makes the flow go on exactly where it was. The steps may be called twice, and the key that makes this harmless is still your work.</p>
<p>In the end a crash is only a change of hands. Write down each answer, and any machine can read its way back to the line where the last one stopped.</p>
''', kw=['durable execution', 'Temporal', 'journal', 'replay', 'deterministic', 'activity', 'workflow engine', 'Step Functions', 'Continue-As-New', 'event history', 'Netflix', 'durable timer', 'versioning'])

K.lesson('events', 'Event sourcing: keep what happened', f'''
<h3>The chessboard and the score sheet</h3>
<p>Two people have been playing chess for an hour. A photo of the board shows where each piece stands. It does not show how the pieces got there, who made the clever sacrifice, or whether the king has moved, which matters for one of the rules. Beside the board lies a score sheet. Each move is one line, e4, e5, knight to f3. From the sheet anybody can build the board again, at the end or after move 12. From the board nobody can build the sheet.</p>
<p>Most programs keep the photo. A row in a table says that the account has 700 rupees, and each change overwrites the old number. Event sourcing keeps the score sheet. The moves are events, such as paid in 500. The board is the state, and it is worked out by playing all moves from the beginning. One difference is important. In chess an illegal move can be taken back. An event is a fact that has happened. If it was a mistake, you add another event that corrects it, just as an accountant never uses an eraser.</p>
<h3>What the photo cannot answer</h3>
<p>A customer calls. Her account shows 700 rupees, and she expected 1,000. With a single number you can only say that the computer says 700. With the list you read it to her: opened with 1,000, paid in 500, paid out 300, paid in 200, paid out 700, and two small ones. The 700 on Tuesday is the one she had forgotten.</p>
<p>Three kinds of question need the list. Why is the state as it is. What was it at an earlier time, for example at the end of the year for the tax office. And questions that nobody had thought of when the program was written, like how many people take something out of the basket right before they pay. If you store only the last state of the basket, the answer for the past is lost for ever.</p>
<h3>From a list to a number</h3>
<p>The state is made by a small function that takes the old state and one event and returns the new state. Call it once for each event, starting with an empty state. In programming this is known as a fold. All meaning is in this function. The events themselves are only data.</p>
<p>An account with 50,000 events would be slow to work out at every visit. Therefore one saves the state from time to time together with the number of the last event in it. This is a snapshot. To load the account, take the newest snapshot and apply only the events behind it. A snapshot is a help and never the truth. You may delete all of them at any time and make them again.</p>
{viz('sdmevents')}
<p>The seven events led to 700. Then we stopped after event 3 and saw 1,200, the state of an earlier day, without having stored it. With a snapshot after every three events the newest one was at event 6 and said 750, and a single event had to be read. The result was the same 700. Try your own list with a wrong amount in the middle, and then add one more event that corrects it. The old states stay as they were seen on those days, and this is what an inspector wants.</p>
<h3>Two hands on one account</h3>
<p>The balance must not fall below zero. To check this, a program loads the events, works out the state, decides, and writes a new event. If two programs do this at the same time, both see 1,200, both allow 700, and the account is overdrawn. So each event of an account gets a number, 1, 2, 3, and the pair of account and number is unique in the table. Whoever has read up to number 3 tries to write number 4. If somebody else was quicker, the database refuses, and the program loads again and decides anew. This is optimistic locking with an expected version, which we know from the chapter on transactions.</p>
{real('events', EVENTS, at(EVENTS, ('PRIMARY KEY (stream, version))', 'Only one event can be number 4 of an account.'), ('def apply(state', 'All knowledge about the meaning of events is here.'), ('a type we do not know', 'Old programs must survive new kinds of events.'), ('version, state = row', 'Begin at the snapshot in place of an empty state.'), ('(stream, expected + 1, kind', 'I have seen everything up to expected, so mine is the next number.'), ('barrier.wait()', 'For the demonstration both read before anybody writes.'), ('except UniqueViolation', 'Somebody else wrote this number. Load again and decide again.'), ('past = {}', 'Play only the first two events.'), ('generate_series(1, 50000)', 'A second account with 50,000 events.')),
       needs=('pg',), why='It needs a database.')}
<p>After three events the state is 1,200 at version 3. Two threads want 700 each, at the same moment. One paid at its first try. The other was refused by the database, loaded again, saw 500 and said no at its second try. The list shows four events with the numbers 1 to 4. After event 2 the account had 1,500. In the second account 50,000 events of one rupee give 50,000. With the snapshot and one more payment of 5, the state is 50,005 at version 50,001, and the loading was more than 10 times quicker, because one event was read in place of 50,000.</p>
<h3>The past in old words</h3>
<p>Events live for years, and programs change. In 2023 an event said name, in 2025 it says first name and last name. The old events are still there and must still be understood. There are some ways to live with this. A reader can be generous and give missing fields a sensible value. An event can carry a version number of its form. A small function can turn old events into the new form while they are read, which is called upcasting. Rewriting the stored events is the last resort, because it gives up the promise that the past does not change.</p>
<p>Another hard point is a person's right to be forgotten. A list that never changes and a law that demands deletion do not fit together. Common ways are to keep personal data outside the events and store only a number, or to encrypt it with a key per person and throw the key away.</p>
<h3>Not a log of changes, and not Kafka</h3>
<p>Good events are named after what happened in the business: AddressCorrected, CustomerMoved. An event called CustomerUpdated with all fields in it is just the photo in another folder. And although the word log appears here as well, a Kafka topic is usually a poor home for the events of single accounts. You would need to load just the events of account 1, and to write only if nobody else has written. A table with the right key does both, as our program shows. Kafka is good for passing the events on.</p>
<h3>When the photo is enough</h3>
<p>Microsoft's own page on this pattern says it plainly: for most systems, and for most parts of a system, traditional data management is sufficient. Event sourcing costs a lot. Each question needs a prepared table, since you cannot simply ask which accounts are below 100. That is the subject of the next lesson. New colleagues need weeks. A mistake in an event stays for ever. It pays where the history is the business, as with accounts, stock, bookings, insurance cases and medical records, and even there only in the core.</p>
<p>Many teams want only an answer to who changed this and when. For this a history table that is filled by a trigger, or the outbox from the last chapter, is enough. The belief that event sourcing is the modern form of every database has led to many hard to change systems for simple lists of addresses.</p>
<p>If you remember one picture, let it be the sheet beside the board. It is worth keeping where the way matters as much as the place.</p>
''', kw=['event sourcing', 'event store', 'snapshot', 'fold', 'optimistic locking', 'expected version', 'upcasting', 'history', 'audit', 'append only', 'right to be forgotten'])

K.lesson('cqrs', 'CQRS: one side to write, another to read', f'''
<h3>The library and its catalogues</h3>
<p>In a large library the books stand on the shelves in the order in which they were bought, each with a number. For the staff this is ideal. A new book goes to the end, and nothing ever has to be moved. For a reader it is useless. Nobody asks for the 41,207th book. So there are catalogues: one by author, one by title, one by subject. They contain nothing new. If the catalogue by subject burned down, two people could write it again from the shelves. And everybody knows that a book that arrived this morning is not in the catalogue yet.</p>
<p>The shelves are the write model, the catalogues are read models, and the work of the staff who carry one into the other is called a projection. To separate the two on purpose is called CQRS, command query responsibility segregation. A command changes something and a query asks for something, and each side gets the form that suits it. In a library the delay is a day, and people accept it. In a program it is often some milliseconds, and people do not know that it exists. That is where the trouble starts.</p>
<h3>Two wishes that pull at one table</h3>
<p>An order in a shop has rules. The total must fit the lines, a sent order cannot be changed, the stock must be enough. For this the data should be split into clean tables without repetition, so that each fact is changed in one place. The page my orders, on the other hand, wants the name, the picture, the price and the state of the parcel of the last twenty orders, in one go. With clean tables this is a join over six tables. If the page is opened 200 times for each new order, the database does the same join 200 times to show the same thing.</p>
<p>You can add indexes and a cache, and for a long time this is right. At some point every change of the page needs a change of the tables, and every new rule makes the page slower. Then you stop looking for one form that suits both. When something is written, a program works out the finished answer for the page once and stores it in a table of its own. Reading is then a single row by its key.</p>
<h3>The steps between the two</h3>
<p>CQRS comes in sizes. The smallest is only a matter of code: one class that changes orders with all rules, another one that reads with plain queries, and the same tables below. This costs nothing and is often all that is needed. The next size has its own tables for reading in the same database, filled in the same transaction. There is no delay, and writing gets a little slower. The largest has another store, for example a search index, filled from events or by the CDC of the last chapter. It is free to grow, and it is always a little behind.</p>
<p>The delay is the subject of the player. Each letter is an order for a dish, and the picture on the read side counts how many of each dish were ordered. You order the last one and look at once.</p>
{viz('sdmcqrs')}
<p>In the first example your order was event 6, and the picture was at event 4. The order was safe, and to you it looked lost. Many people now press the button again. In the second example you kept the number 6 that the write side had returned, and you asked for a picture that has seen event 6. You waited two steps and saw your order. Without delay the first way worked by luck. This is the promise read your own writes, which we met with replicas that lag behind, and the cure is the same.</p>
<h3>A picture that was wrong</h3>
<p>The program keeps orders for dishes as events and paints a table with the number sold. It shows the delay and the waiting. It also contains a mistake on purpose: the programmer forgot that an order can be cancelled. We will repair the table without stopping the shop.</p>
{real('cqrs', CQRS, at(CQRS, ('CREATE TABLE place', 'How far each picture has read.'), ('with db.transaction():', 'The table and the place change together, so nothing is counted twice after a crash.'), ('change = {"Ordered"', 'With count_cancelled the cancellation is ignored. This is the mistake.'), ('UPDATE place SET nr', 'The same transaction as the counts.'), ('mine = happened', 'The write side returns the number of the new event.'), ('while sales.place() < mine', 'Wait for the picture, not for a fixed time.'), ('better = Picture("sales_v2"', 'A second picture, painted from event 1.'), ('ALTER TABLE sales_v2 RENAME', 'Both changes become visible in one moment.')),
       needs=('pg',), why='It needs a database.')}
<p>After six events the picture shows dosa 3, idli 1 and vada 1. Three dosas were ordered and one was cancelled, so 2 would be right. Then I order an idli. It is event 7, the picture stands at 6 and still shows idli 1. After waiting it stands at 7 and shows idli 2. Then the repair. A second table is painted from the beginning with the right rule, in 3 rounds of at most 3 events, since there are 7 events. It says dosa 2. At the end the names are exchanged in one transaction, and from this moment readers see the right numbers.</p>
<p>Compare this with a normal table that had counted wrongly for a year. The cancellations would have left no trace in it. Here the events were right the whole time, and only the picture was wrong. That a picture can be thrown away and painted again is the best reason for the whole effort.</p>
<h3>How to live with the delay</h3>
<p>There are four honest ways, and you choose per page. Show the user what he has just sent without asking the server, with a small sign that it is being saved. Or carry the number of the event and wait for it, for at most a second. Or read this one page from the write side. Or say when the picture was painted: as of 14:05. What does not work is to wait for a fixed time of 200 milliseconds. On a quiet day it is wasted, on a busy day it is too short.</p>
<p>For the operation there are two numbers to watch, the same as for each reader of a log. How many events is the picture behind, and how old is the oldest one that it has not seen. And before you need it, measure how long a new painting takes. With 200 million events and 20,000 per second it takes 10,000 seconds, almost three hours. That is fine if the old picture stands meanwhile, and bad if you had deleted it first.</p>
<h3>Where these ideas meet, and where they need not</h3>
<p>Event sourcing and CQRS are often mentioned in one breath. A list of events needs pictures for reading, so event sourcing brings CQRS along. The other way round it is not true. You can have an ordinary table for writing and a search index for reading, and no event store at all. This is the most common form, and many teams have it without using the name.</p>
<p>Nor does every system need two models. For an address book, one table is written and read in the same form, and a second one would only be able to contradict it. The page of Microsoft on CQRS warns of the same: for simple domains and plain forms for creating and changing data, it is not worth the complexity. Begin with one table. Add a picture for the one page that suffers, and leave the rest as it is.</p>
{field('long work', [
    ['Orders stand in work since yesterday', 'Dead sagas. List marks by age, and start each saga again from its journal'],
    ['An undo has been tried for a day', 'It fails for a reason of business. Call a person, and add a rule before the pivot'],
    ['Non-determinism error after a release', 'The code changed under running flows. Pin old flows to old workers, or branch by version'],
    ['The history of a flow gets very long', 'Handle blocks and not rows, and let the flow start itself anew'],
    ['Customers send a form twice', 'The picture is late. Show the sent order at once, and use idempotency keys']])}
{ladder(
    '<p>If one part of a plan fails, cancel the other parts, the last one first. And write down each finished part, so that somebody else can go on if you are ill.</p>',
    '<p>A saga is a row of small transactions with an undo for each. A journal of results lets another machine run the same program again up to the line where the first one died.</p>',
    '<p>Order steps as reserve, decide, finish. Mark what is not certain, make steps and undos repeatable, use an engine from a handful of steps on, and give slow pages their own table.</p>',
    '<p>Decide where a transaction is still possible before you cut data apart. Keep conductors narrow and events between areas. Plan for versions of flows and events that live longer than any program, and measure how long a read model takes to paint anew.</p>')}
{setup('What you need for this chapter', [
    ('PostgreSQL 16', 'macOS: <code>brew install postgresql@16</code>. Debian, Ubuntu or WSL: <code>sudo apt install postgresql</code>. Any empty database will do.'),
    ('Python', '<code>pip install "psycopg[binary]"</code> in a virtual environment.'),
    ('Temporal, to try it', 'Install the command line tool as its documentation says, then <code>temporal server start-dev</code> starts a server with a web page on your own machine.'),
    ('Its Python library', '<code>pip install temporalio</code>.')])}
{lab('A trip that cannot be stopped', 'Take the small engine of this chapter and add a saga to it: each finished step puts its undo on a list, and when a step fails for good, the undos run in reverse as steps of their own, so that they are in the journal, too. Then write a script that starts 50 trips, lets every fifth have no car, and kills the workers with kill -9 at random moments while a loop starts new ones. At the end each trip must have either three bookings or three cancelled ones, or none, and no company may have two bookings with the same key. Then paint a table with the number of open trips from the journal, and check it against a count by hand.')}
{grow('Write down for one process at your work which steps have an undo and which do not, and reorder them on paper.', 'Move one process with a status column and a cron job to an engine, and compare the number of lines.', 'Paint one read model of a running system anew beside the old one, compare both row by row, and explain each difference.')}
<p>Write in the form that keeps the rules, read in the form that answers the question, and never forget that the second is a copy.</p>
''', kw=['CQRS', 'projection', 'read model', 'write model', 'read your own writes', 'eventual consistency', 'rebuild', 'materialized view', 'lag', 'command', 'query'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Saga</b>: small transactions with an undo for each, run backwards after a failure. Reserve first, decide once, then only steps that can be repeated.',
    '<b>The middle</b>: others can see it. Give last, reverse and never restore old values, and mark what is not certain.',
    '<b>Dance or conductor</b>: events for news, one program with the score for work that must be finished.',
    '<b>Durable execution</b>: results in a journal, and after a crash the same deterministic program runs again and reads them.',
    '<b>Event sourcing</b>: store what happened and work out the state. Versions stop two writers, snapshots save time.',
    '<b>CQRS</b>: a form for writing and pictures for reading. They are late, and they can be painted anew.'],
    'Next: questions over billions of records, in one great run or while they arrive.')}
{files('Two tasks: run a saga with undos that need several tries, and replay a journal.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Flight and hotel are booked, then the car fails. In which order are they taken back?', ['Flight, then hotel', 'Hotel, then flight', 'Both at once, in one transaction', 'Nothing is taken back'], 1, 'The last one first.', 'Later steps may build on earlier ones, so the way back is reversed. One transaction for both is not possible, because they belong to two companies.')
K.quiz('e', 'How does a compensation differ from a rollback?', ['It is quicker', 'It is a new action, and the first one stays in the records', 'It works only in one database', 'It cannot fail'], 1, 'Think of a bank statement.', 'A rollback leaves no trace. A compensation adds a second fact. It may well fail for technical reasons and is then tried again.')
K.quiz('e', 'What does a workflow engine write into its journal?', ['The memory of the process', 'The result of every finished step', 'Only the errors', 'The source code'], 1, 'The small book beside the knitting.', 'With the results the same program can be run up to the same line. Saving the whole memory would be another method, and it is much harder.')
K.quiz('e', 'What is the state in event sourcing?', ['The newest event', 'The result of applying all events in order', 'The snapshot', 'The number of events'], 1, 'From the score sheet to the board.', 'A snapshot is only a saved intermediate result. The newest event alone says what changed last and not what is there.')
K.quiz('m', 'A saga sends the mail your trip is booked, then books hotel and car, and the car fails. What is the best repair of the design?', ['Send the mail twice', 'Move the mail behind the last step that can fail', 'Use a faster mail server', 'Give the mail step more tries'], 1, 'Which step has no undo.', 'A mail cannot be called back, so it belongs behind the pivot. More tries help when the mail itself fails, and that was not the problem.')
K.quiz('m', 'An undo writes back the balance that it noted at the start. What can go wrong?', ['Nothing', 'Changes that others made in between are lost', 'The saga runs twice', 'The balance becomes negative'], 1, 'Somebody bought bread.', 'It must reverse its own change, for example add 700, and not restore the old value. A negative balance is the danger of the other accident, the dirty read.')
K.quiz('m', 'The courier program is dead. In a system with events only, who notices first?', ['The kitchen', 'The payment team', 'The customer', 'The event log'], 2, 'Who knows that something should come next.', 'Each team has done its part. The log holds the event cooked and has no opinion about it. Only a program that waits for an answer can miss it.')
K.quiz('m', 'Why may workflow code not call the random function directly?', ['It is slow', 'In the replay it would give another value and lead to other steps', 'Random numbers are not safe', 'Engines have no random numbers'], 1, 'The same answers must lead to the same steps.', 'Inside a step it is fine, because the value goes into the journal. Speed and safety are not the reason.')
K.quiz('h', 'Two programs load an account at version 8 and both want to write. What happens with a unique key on account and version?', ['Both events get version 9', 'One writes version 9, the other is refused and must load and decide again', 'The second one gets version 10 automatically', 'Both are refused'], 1, 'Expected version.', 'Giving the second one version 10 looks practical, and it would skip the check, since its decision was based on version 8.')
K.quiz('h', 'A worker books a hotel and dies before the journal is written. What prevents a second booking?', ['The engine, since it runs each step exactly once', 'The key that is made from the flow and the step, checked by the hotel', 'The timer', 'The lock of the first worker'], 1, 'The call and the note are in two systems.', 'The engine will call again, it cannot know better. The belief that it guarantees one call is very common and wrong.')
K.quiz('h', 'A read model has counted wrongly for months. The write side stores events. What is the best repair?', ['Correct the numbers by hand', 'Paint a new table from the first event and switch over', 'Delete the wrong events', 'Wait until it corrects itself'], 1, 'Two people can write the catalogue again.', 'The events are right, only the picture is wrong. Correcting by hand repairs the numbers of today and not the rule.')
K.quiz('x', 'A flow lives for 90 days and polls a service once per minute, two events for each poll. When does it pass a limit of 51,200 events, and what is the cure?', ['After about 18 days, let it start itself anew with its state', 'Never', 'After 90 days, use more workers', 'After about 1 day, make the steps quicker'], 0, '2,880 events per day.', '1,440 minutes × 2 = 2,880 events a day, and 51,200 ÷ 2,880 is about 17.8 days. More or quicker workers do not make the history shorter. Fewer polls would also help.')

# ------------------------------------------------------------------------------------------------ calc
K.calc('e', 'Each order locks the same product row for 1.5 seconds. How many orders per minute can pass at most?', '40', 'One after another.', ['The lock lets one order through at a time.', '60 ÷ 1.5 = 40.', eq('40 orders per minute')], check=40)
K.calc('e', 'An account has 1,200 rupees at version 3. Events 4 to 6 are +300, −450 and +50. What is the state?', '1100', 'Apply them in order.', ['1,200 + 300 = 1,500.', '1,500 − 450 = 1,050.', '1,050 + 50.', eq('1,100 rupees')], check=1100)
K.calc('m', 'A trip has 5 steps, and each succeeds with 98 percent. What percentage of trips needs a way back? (one digit after the point)', '9.6', 'First the chance that all succeed.', ['0.98<sup>5</sup> = 0.9039.', '1 − 0.9039 = 0.0961.', eq('9.6 percent')], check=9.6, tol=0.05)
K.calc('m', 'An event store has 60,000 events for one account and makes a snapshot every 500. How many events must be read on average behind the newest snapshot? Take the middle of 0 and 499.', '249.5', 'Anything between nothing and almost 500.', ['Best case: 0.', 'Worst case: 499.', eq('499 ÷ 2 = 249.5')], check=249.5)
K.calc('m', 'A read model must be painted anew from 90 million events at 25,000 per second. How many minutes does it take?', '60', 'Seconds first.', ['90,000,000 ÷ 25,000 = 3,600 seconds.', '3,600 ÷ 60 = 60.', eq('60 minutes')], check=60)
K.calc('h', 'The events of a rebuild arrive at 5,000 per second while it reads 25,000 per second. 90 million are already there. After how many minutes has it caught up with the running system?', '75', 'Only the difference counts.', ['Spare: 25,000 − 5,000 = 20,000 per second.', '90,000,000 ÷ 20,000 = 4,500 seconds.', eq('75 minutes')], check=75)
K.calc('h', 'A conductor needs a command and an answer for each step, and 2 journal writes for each step. How many messages and writes does an order with 6 steps cause together?', '24', 'Per step first.', ['Messages: 6 × 2 = 12.', 'Writes: 6 × 2 = 12.', eq('24')], check=24)

# ------------------------------------------------------------------------------------------------ tasks
K.assign('saga', 'm', 'A saga that reports every call',
         '<p>Write <code>saga(steps)</code>. Each step is a tuple <code>(name, ok, tries)</code>. <code>ok</code> says whether the step succeeds. <code>tries</code> is the number of calls its undo needs until it works, and <code>None</code> means that there is no undo. Return a list with all calls in order: <code>"do x"</code> for each step that is tried, including the failing one, then for the way back <code>"undo x"</code> once for each call, the last finished step first. For a finished step without an undo write <code>"person x"</code>. After a failing step no further step is tried.</p>',
         '''
def saga(steps):
    # your code here
    return []
''', [('saga([("flight", True, 1), ("hotel", True, 1)])', ['do flight', 'do hotel']), ('saga([("flight", True, 1), ("hotel", True, 2), ("car", False, 1)])', ['do flight', 'do hotel', 'do car', 'undo hotel', 'undo hotel', 'undo flight']),
      ('saga([("mail", True, None), ("car", False, 1)])', ['do mail', 'do car', 'person mail']), ('saga([("flight", False, 3), ("hotel", True, 1)])', ['do flight']), ('saga([])', []),
      ('saga([("a", True, 1), ("b", True, None), ("c", True, 1), ("d", False, None)])', ['do a', 'do b', 'do c', 'do d', 'undo c', 'person b', 'undo a'])],
         '''
def saga(steps):
    calls, done = [], []
    for name, ok, tries in steps:
        calls.append(f"do {name}")
        if not ok:
            for old, times in reversed(done):
                calls += [f"person {old}"] if times is None else [f"undo {old}"] * times
            return calls
        done.append((name, tries))
    return calls
''', 'Keep a list of finished steps. The failing step does not belong to it.', '<p>The fourth test catches a common mistake. The flight failed, so it was never booked, and its undo must not be called. In real life there is a third case, a step that gave no answer at all. Then you do not know whether it was done, and you must call its undo to be safe. That is why an undo has to accept that there is nothing to undo.</p>')
K.assign('replay', 'm', 'Replay a journal',
         '<p>Write <code>run(program, journal, crash)</code>. <code>program</code> is a list of step names, <code>journal</code> a dictionary from step number, starting with 1, to the name of the finished step. A worker goes through the program from the beginning. If the journal has an entry for the number and the name is the same, the step is skipped. If the name differs, the worker stops at once. If there is no entry, it calls the step. If the step is the one with the number <code>crash</code>, it dies after the call and before the note. Otherwise it notes it. Return <code>(calls, journal, end)</code> where <code>calls</code> is the list of called names, <code>journal</code> the new journal as a new dictionary, and <code>end</code> is <code>"done"</code>, <code>"dead"</code> or <code>"mismatch"</code>.</p>',
         '''
def run(program, journal, crash=None):
    # your code here
    return [], dict(journal), "done"
''', [('run(["a", "b"], {})', (['a', 'b'], {1: 'a', 2: 'b'}, 'done')), ('run(["a", "b", "c"], {}, 2)', (['a', 'b'], {1: 'a'}, 'dead')), ('run(["a", "b", "c"], {1: "a"})', (['b', 'c'], {1: 'a', 2: 'b', 3: 'c'}, 'done')),
      ('run(["x", "a", "b"], {1: "a"})', ([], {1: 'a'}, 'mismatch')), ('run(["a", "b"], {1: "a", 2: "b"}, 1)', ([], {1: 'a', 2: 'b'}, 'done'))],
         '''
def run(program, journal, crash=None):
    journal, calls = dict(journal), []
    for nr, name in enumerate(program, 1):
        if nr in journal:
            if journal[nr] != name:
                return calls, journal, "mismatch"
            continue
        calls.append(name)
        if nr == crash:
            return calls, journal, "dead"
        journal[nr] = name
    return calls, journal, "done"
''', 'Three cases for each step: known and equal, known and different, unknown.', '<p>Take the second and the third test together, and you have a crash and its repair. Step b appears in both lists of calls. This is the one double call that no engine can avoid, and the reason why b needs a key. The fourth test is the case of new code on an old journal. A worker that ignored the difference would take the result of a for the result of x, and everything after it would be nonsense without any error.</p>')

K.must('Saga', 'Local transactions with an undo for each. After a failure undo in reverse. An undo is repeatable and never given up.')
K.must('Order of steps', 'Reservable steps first, one step that decides (the pivot), then only steps that can be repeated.')
K.must('No isolation', 'Others see the middle. Give last, reverse the change, mark as pending with a time.')
K.must('Durable execution', 'Journal of results + deterministic code + replay. Steps may run twice, so give them keys.')
K.must('Event sourcing', 'State = fold over events. Unique (stream, version) stops two writers. Correct with a new event.')
K.must('CQRS', 'Write model with rules, read models for pages. They lag. Carry the event number to read your own write.')

T = K.topic(
    slug='sd-workflows', topic='sd-workflows', step=(2, 'Long work and large work', 'sd-m2', 'Work with many steps that must end well, and questions over billions of records.', 'Advanced'),
    title='Sagas, durable execution, event sourcing and CQRS', short='Workflows and events', badge='5.3', minutes=140,
    lead='Some work takes minutes or weeks and crosses many systems, and no transaction can hold it together. You build a saga that goes back after a failure, a small engine that survives the death of its workers, an account that is stored as a list of events, and a page with its own table that can be painted anew.',
    desc='saga, compensation, pivot, semantic lock, dirty read, orchestration, choreography, durable execution, Temporal, journal, replay, deterministic, Step Functions, event sourcing, snapshot, expected version, upcasting, CQRS, projection, read model',
    summary='Sagas with undos, dance or conductor, a durable execution engine on Postgres, event sourcing with versions and snapshots, and CQRS read models.',
    keywords=['saga', 'compensation', 'orchestration', 'choreography', 'Temporal', 'durable execution', 'event sourcing', 'CQRS', 'projection'],
    recap='<p>Cut long work into small steps, write down each result, know the way back, and keep what happened where the history matters.</p>',
    added='2026-12-25')
