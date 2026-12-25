# Backend engineering 6.9: testing systems made of several parts. Checked against "Software Engineering at Google",
# chapter 11 (test sizes small, medium and large by the resources they may use, about 80, 15 and 5 percent, a flaky rate
# of about 0.15 percent, tests that lose their value near 1 percent); the Pact documentation (how Pact works: mock
# provider, pact file, provider verification, provider states); Yuan and others, "Simple Testing Can Prevent Most
# Critical Failures", OSDI 2014 (198 failures, 92 percent of the catastrophic ones from wrong handling of errors that
# had been signalled, 35 percent trivial mistakes in the handler, 98 percent on at most 3 nodes, 77 percent reproducible
# by a unit test); principlesofchaos.org; the README of Toxiproxy (Shopify); the documentation of FoundationDB about
# simulation and testing, and the paper on FoundationDB in Communications of the ACM; the README of Jepsen and the
# report on Redis-Raft of 23 June 2020 (21 issues). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, pg, story, field, cfg, setup, lab, tmpl

chapter('sd-testing-systems')
K = Kit()


def at(src, *pairs):
    """Notes for a listing: {line number: note}, found by a piece of the line."""
    lines, out = src.strip('\n').split('\n'), {}
    for piece, text in pairs:
        n = [i + 1 for i, l in enumerate(lines) if piece in l]
        assert n, piece
        out[n[0]] = text
    return out


K.code('fake', r'''
# The same small test against a stand-in that we wrote ourselves, and against a real database.
import sqlite3

class FakeStore:                                   # quick, polite, and only as clever as we were
    def __init__(self):
        self.rows = []
    def add(self, email):
        self.rows.append(email)
    def count(self):
        return len(self.rows)

class SqlStore:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("create table users (email text unique)")
    def add(self, email):
        self.db.execute("insert into users values (?)", (email,))
    def count(self):
        return self.db.execute("select count(*) from users").fetchone()[0]

def register(store, email):                        # the code that we want to test
    store.add(email.strip())
    return "welcome"

def check(make):
    store = make()
    results = []
    for email in ("rao@mail.example", " lee@mail.example ", "rao@mail.example"):
        try:
            results.append(register(store, email))
        except Exception as e:
            results.append(f"crashed: {e}")
    return results, store.count()

for make in (FakeStore, SqlStore):
    print(make.__name__, *check(make), sep="\n   ")
''')

K.code('flaky', r'''
# Tests that fail now and then without a reason. How often is the whole run red although the code is right?
def red(tests, flaky, tries=1):
    """flaky: chance that a healthy test fails once. tries: a test may be repeated."""
    return 1 - (1 - flaky ** tries) ** tests

print("tests    0.15% flaky   1% flaky   1% with a second try")
for tests in (10, 100, 1000, 10_000):
    print(f"{tests:6,d} {red(tests, 0.0015):12.1%} {red(tests, 0.01):10.1%} {red(tests, 0.01, 2):12.1%}")
''')

K.code('contract', r'''
# The shop writes down what it needs by testing itself against a stand-in. The price service then has to pass the list.
contract = []

class StandIn:
    """Answers like the price service and remembers what was asked and what was used."""
    def __init__(self, path, answer):
        self.path, self.answer, self.used = path, answer, set()
    def get(self, path):
        assert path == self.path
        return self
    def __getitem__(self, field):
        self.used.add(field)
        return self.answer[field]
    def write_down(self):
        contract.append({"path": self.path, "needs": {f: type(self.answer[f]).__name__ for f in sorted(self.used)}})

def label(prices, item):                              # the code of the shop
    p = prices.get(f"/price/{item}")
    return f"{p['title']}: {p['cents'] / 100:.2f}"

prices = StandIn("/price/7", {"title": "Atlas", "cents": 1250, "currency": "EUR"})
print("test of the shop:", label(prices, 7))
prices.write_down()
print("contract:", contract)

def verify(service):                                  # runs in the build of the price service
    problems = []
    for c in contract:
        answer = service(c["path"])
        for field, kind in c["needs"].items():
            got = type(answer.get(field)).__name__
            if got != kind:
                problems.append(f"{field} should be {kind}, is {'missing' if got == 'NoneType' else got}")
    return problems or "all fine"

versions = {
    "today": lambda path: {"title": "Atlas", "cents": 1250, "currency": "EUR"},
    "new field weight, currency dropped": lambda path: {"title": "Atlas", "cents": 1250, "weight": 800},
    "cents became text": lambda path: {"title": "Atlas", "cents": "1250", "currency": "EUR"},
    "cents renamed to amount": lambda path: {"title": "Atlas", "amount": 1250, "currency": "EUR"},
}
for name, service in versions.items():
    print(f"{name:36s}", verify(service))
''')

FAULTS = r'''
# A small saboteur between a shop and its stock service. It can delay, answer with an error, or cut in the middle.
import http.client
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))
STOCK, BETWEEN = BASE, BASE + 1
mood = "calm"                                               # what the saboteur does right now


class Stock(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):
        body = json.dumps({"left": 3}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Saboteur(Stock):
    def do_GET(self):
        if mood == "slow":
            time.sleep(1.0)
        if mood == "error":
            return self.send_error(500)
        c = http.client.HTTPConnection("127.0.0.1", STOCK, timeout=5)
        c.request("GET", self.path)
        body = c.getresponse().read()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body[:4] if mood == "cut" else body)
        self.close_connection = True


def ask():
    c = http.client.HTTPConnection("127.0.0.1", BETWEEN, timeout=0.3)
    c.request("GET", "/stock/7")
    r = c.getresponse()
    return r.status, r.read()


def careless():
    try:
        status, body = ask()
        return f"only {json.loads(body)['left']} left"
    except Exception:
        return "sold out"                                   # it will hardly ever happen


def careful():
    try:
        status, body = ask()
        if status != 200:
            return "available, ask us"
        return f"only {json.loads(body)['left']} left"
    except (OSError, http.client.HTTPException):
        return "available, ask us"


for port, handler in ((STOCK, Stock), (BETWEEN, Saboteur)):
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever, daemon=True).start()

print("mood     careless page       careful page")
for mood in ("calm", "slow", "error", "cut", "calm"):
    print(f"{mood:8s} {careless():19s} {careful()}")
'''

K.code('property', r'''
# A small tester for properties. It invents inputs, and when one fails it looks for the simplest one that still fails.
import random

def split(cents, people):                       # the code under test: share a bill
    return [cents // people] * people

def split_fair(cents, people):
    part, rest = divmod(cents, people)
    return [part + 1] * rest + [part] * (people - rest)

def nothing_lost(f, cents, people):             # the property, true for every bill
    parts = f(cents, people)
    return sum(parts) == cents and max(parts) - min(parts) <= 1

def simpler(cents, people):
    for c in (0, cents // 2, cents - 1):
        if 0 <= c < cents:
            yield c, people
    for p in (people // 2, people - 1):
        if 1 <= p < people:
            yield cents, p

def hunt(f, runs=100, seed=1):
    rng = random.Random(seed)
    for i in range(1, runs + 1):
        case = rng.randint(0, 100_000), rng.randint(1, 20)
        if not nothing_lost(f, *case):
            print(f"  try {i}: fails for {case}")
            steps, found = 0, True
            while found:
                found = False
                for s in simpler(*case):
                    if not nothing_lost(f, *s):
                        case, steps, found = s, steps + 1, True
                        break
            return f"simplest case after {steps} steps: {case} gives {f(*case)}"
    return f"{runs} bills, no failure"

print("two examples by hand:", split(100, 4), split(90, 3))
print("split:")
print(" ", hunt(split))
print("split_fair:")
print(" ", hunt(split_fair))
''', long=True)

K.code('simulate', r'''
# A whole small world in one program: a client, a bank, and a network that loses, delays and doubles. One seed rules it.
import heapq
import random

def world(seed, remember_all=False, log=None):
    rng, clock, events, number = random.Random(seed), 0.0, [], 0
    balance, seen, last, confirmed = 100, set(), None, set()

    def send(to, message):
        nonlocal number
        for _ in range(rng.choices((0, 1, 2), (2, 96, 2))[0]):      # lost, delivered, or delivered twice
            number += 1
            heapq.heappush(events, (clock + rng.uniform(0.01, 0.9), number, to, message))

    def later(seconds, message):
        nonlocal number
        number += 1
        heapq.heappush(events, (clock + seconds, number, "client", message))

    for payment in (1, 2, 3):                                      # three payments of 10
        later(payment, ("pay", payment))
    while events and clock < 60:
        clock, _, to, (kind, payment) = heapq.heappop(events)      # the clock jumps to the next event
        if log is not None:
            log.append(f"{clock:6.2f} s  {to:6s} {kind} {payment}")
        if to == "client" and kind == "pay" and payment not in confirmed:
            send("bank", ("take", payment))
            later(2, ("pay", payment))                             # no answer after two seconds: once more
        elif to == "client" and kind == "done":
            confirmed.add(payment)
        elif to == "bank":
            known = payment in seen if remember_all else payment == last
            if not known:
                balance -= 10
            seen.add(payment)
            last = payment
            send("client", ("done", payment))
    return balance

SEEDS = 300
bad = [s for s in range(SEEDS) if world(s) != 70]
print(f"the bank remembers the last payment: {len(bad)} of {SEEDS} worlds are wrong, first seed {bad[0]}")
diary = []
print("seed", bad[0], "again:", world(bad[0], log=diary), "and again:", world(bad[0]))
print("\n".join(d for d in diary if "take" in d))
print("the bank remembers all payments:", sum(world(s, remember_all=True) != 70 for s in range(SEEDS)), "wrong")
''', long=True)

STORE = r'''
# The method of Jepsen in small: a real process, a saboteur with kill -9, a history, and an examiner.
import os
import random
import subprocess
import sys
import tempfile

STORE = """
import sys
path, mode = sys.argv[1:]
waiting = []
f = open(path, "a")
for line in sys.stdin:
    word, _, n = line.strip().partition(" ")
    if word == "read":
        f.write("".join(waiting)); f.flush(); waiting = []
        print(",".join(open(path).read().split()), flush=True)
        continue
    waiting.append(n + "\\n")
    if mode == "late" or len(waiting) == 5:          # late: write first, confirm afterwards
        f.write("".join(waiting)); f.flush(); waiting = []
    print("ok", flush=True)
"""


def start(path, mode):
    return subprocess.Popen([sys.executable, "-c", STORE, path, mode], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, text=True)


def say(p, text):
    p.stdin.write(text + "\n")
    p.stdin.flush()
    return p.stdout.readline().strip()


def test(mode, seed):
    rng = random.Random(seed)
    path = os.path.join(tempfile.mkdtemp(), "store.txt")
    p, history = start(path, mode), []
    for n in range(1, 101):
        if rng.random() < 0.05:                              # the saboteur
            p.stdin.write(f"add {n}\n")
            p.stdin.flush()
            p.kill()                                         # no goodbye, the process is gone
            p.wait()
            history.append((n, "unknown"))                   # we do not know, and we say so
            p = start(path, mode)
        else:
            history.append((n, say(p, f"add {n}")))
    final = {int(x) for x in say(p, "read").split(",")}
    p.stdin.close()
    p.wait()
    return history, final


def examine(history, final):
    ok = {n for n, answer in history if answer == "ok"}
    unknown = {n for n, answer in history if answer == "unknown"}
    return {"confirmed": len(ok), "unknown": len(unknown), "lost": sorted(ok - final),
            "invented": sorted(final - ok - unknown)}


for mode in ("early", "late"):
    print(mode, examine(*test(mode, seed=7)))
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('levels', 'Which test sees which fault', f'''
<h3>Checking a bridge</h3>
<p>Before a bridge is opened, many people have checked it. In the laboratory somebody has pulled on a single screw until it broke. In the factory somebody has put two girders together and looked whether the holes match. On the building site a column of heavy lorries drives onto the bridge while instruments measure how far it bends. And afterwards sensors remain in it for as long as it stands. Nobody would say that the lorries make the test of the screw unnecessary. If the bridge bends too much, the lorries tell you that something is wrong, but not which of the ten thousand screws.</p>
<p>It is the same with software that consists of several parts. There are small tests that are quick and precise and see little, and there are large ones that see much, are slow, and point vaguely in a direction. This lesson is about which one you need for what. In one respect we are better off than the builders of bridges. Our test of a screw costs a thousandth of a second, and we can repeat it at every change.</p>
<h3>Four nets, one behind the other</h3>
<p>A <b>unit test</b> checks a function or a small group of them, within one process, without network and disk. An <b>integration test</b> checks whether our code gets along with a real neighbour, for example a real database that was started only for this test. A <b>contract test</b> checks whether two services still understand each other, without starting both at once. It gets its own lesson. An <b>end to end test</b> starts everything and behaves like a customer: search, basket, pay.</p>
<p>In the animation you hide a fault and look at which net catches it. Take the renamed field first, and then the preset that no net catches.</p>
{viz('sdsvlevels')}
<p>The wrong calculation was caught by the smallest net, within milliseconds, and the message named the function. The renamed field passed through two nets, because we had written the stand-in for the other service ourselves, and it still had the old name. The slow query passed through all of them. With ten rows every query is fast. This last case is important, because it shows the limit of testing before the release as a whole. Some faults only exist under real load with real data, and for these you need the careful releases and the graphs from later chapters.</p>
<h3>A stand-in is only as clever as its author</h3>
<p>In a unit test the database is usually replaced by something simple, a <b>fake</b> that keeps everything in a list, or a <b>mock</b> that gives prepared answers. That makes tests quick. It also means that you test your code against your own idea of the database. The program shows what this can look like. The same three registrations run against a fake and against a real database.</p>
{run('fake')}
<p>With the fake everything is fine. Three people are welcome, among them the same one twice. The real database has a rule that every email exists only once, and there our code crashes, because nobody had thought of what should happen then. The unit test was not wrong. It answered the question that we asked, and the fault was in what we had not asked. If you add the same rule to the fake, both behave alike, until the next rule that you forget. So test the code that speaks with the database against a real one of the same kind and version. With containers this takes seconds.</p>
<h3>How many of each</h3>
<p>The book about software engineering at Google does not sort tests by names but by what they are allowed to use. A small test stays in one process, a medium one on one machine, and a large one may use several. As a rough guide it names 80 percent small ones, 15 percent medium and 5 percent large. This is often drawn as a pyramid. The proportions are no law. A service that hardly calculates anything and mostly passes data between a database and a queue benefits more from medium tests, since that is where its faults are.</p>
{table(['Test', 'Usual time', 'Sees', 'Blind to'], [
    ['Unit', 'Milliseconds', 'Wrong calculations and forgotten cases', 'Wrong ideas about neighbours'],
    ['With a real database', 'A tenth of a second to seconds', 'Wrong SQL, missing rules, transactions', 'Changes in other services'],
    ['Contract', 'Seconds', 'Renamed or missing fields', 'Whether the values make sense'],
    ['End to end', 'Minutes', 'Wrong wiring, missing settings', 'Rare orders of events, and load']])}
<p>Choose from top to bottom. Ask for each risk which is the smallest test that could see it, and write that one. If a fault got through to the customers, first write the smallest test that would have caught it, and then repair it.</p>
<h3>Tests that lie now and then</h3>
<p>Large tests have an enemy of their own. Sometimes they fail although the code is right, because a server started slowly or a clock jumped. Such a test is called <b>flaky</b>. A flaky rate of one percent sounds harmless. Let us calculate.</p>
{run('flaky')}
<p>If each test fails without reason once in a hundred times, then with 100 tests almost two out of three runs are red, 63.4 percent. With 1,000 it is practically every one. Even the rate of 0.15 percent, which Google names for its own tests, makes three out of four runs red with 1,000 tests. Then people do the most human thing. They press the button again without reading, and one day they press it on a real fault. According to the book, tests begin to lose their value as the rate approaches one percent.</p>
<p>The last column shows the usual makeshift, a second try for tests that have failed. It helps a lot, and it hides something: a real fault that only strikes now and then looks exactly like a flaky test. So let the second try happen, but count it, and repair the tests that need it most often. The common causes are fixed waiting times, tests that share data, and the real clock.</p>
<h3>The number that says little</h3>
<p>Many teams demand that 90 percent of the lines are run by tests. A line that was run has not been checked, though. Our crash in the example above lies in a line that the fake test did run. The number is useful the other way round. A line that no test ever reaches is certainly untested, and if it handles an error, it deserves a visit. Remember this, because the lesson after next begins exactly there.</p>
<p>Use many small tests for what you have thought of, a few with real neighbours for what you believe about them, and very few with everything. The rest of this chapter is about the faults that nobody has thought of.</p>
''', kw=['unit test', 'integration test', 'end to end test', 'test pyramid', 'fake', 'mock', 'flaky test', 'coverage', 'test sizes', 'test double'])

K.lesson('contract', 'Contract tests: two services and one list', f'''
<h3>The plug and the socket</h3>
<p>A lamp made in one country fits into a wall that was built in another by people who never met. Nobody brings every lamp to every house in order to try it. There is a drawing that says how thick the pins are and how far apart. The maker of the lamp checks his lamp against the drawing, and the electrician checks his socket against it. If both are right, they fit.</p>
<p>Two services are in the same situation. The shop asks the price service. You could start both and see whether it works, and with two that is easy. With forty services you would need all forty in the right versions before you could test one. That is slow, it is nearly always broken somewhere, and it forces the teams to walk in step, which we wanted to get rid of in the last chapter. A <b>contract test</b> checks both sides separately against the same drawing. The comparison has a flaw that leads us to the best idea of the method. The norm for plugs was written by a committee. Here the users write it.</p>
<h3>The consumer writes the list</h3>
<p>The price service answers with fifteen fields. The shop reads two of them. If the shop writes down exactly these two, the price service knows two valuable things: what it must never break, and what it may change freely. This is called a <b>consumer driven contract</b>, since the list comes from the one who uses the service.</p>
<p>The list is not written by hand. It arises as a by-product of a test. The shop tests its own code against a stand-in, and the stand-in notes what was asked and what was used. This note is the contract. It goes to the price service, and there the second half takes place: the questions from the note are put to the real price service, and the answers are compared. Fields that are not in the list are ignored. The best known tool for this is Pact, and it works in just this way.</p>
{viz('sdsvcontract')}
<p>The renamed field turned the test red on the side of the price service, before the release and without starting the shop. The new fields and even the dropped one did no harm, since nobody read them. This second result is worth as much as the first. Without a list the team would have been afraid of dropping anything. After five years it would have carried forty fields that nobody needs.</p>
<h3>Both halves in a few lines</h3>
{run('contract')}
<p>The shop makes a label out of a title and a price. In doing so it reads title and cents, and the stand-in writes down both with their kinds, a text and a whole number. The currency was in the answer, but it was never read, so it is not in the contract. After that four versions of the price service are checked. The second one adds a weight and drops the currency, and it is fine. In the third the cents have become a text. To the eye that looks nearly the same, 1250 or "1250", but the shop divides by 100 and would have crashed. In the fourth the field is gone.</p>
<p>If you change label so that it also prints p['currency'], the contract grows, and the second version suddenly fails. That is right. A new user of a field has made a promise necessary that was not needed before.</p>
<h3>A state for each question</h3>
<p>In practice there is a difficulty. The contract says, ask for the price of article 7. But the price service in its test has an empty database. So each question gets a short sentence that describes the state that is needed, for example article 7 exists and costs 12.50. In the price service somebody writes a small function for each such sentence that creates this state. In Pact this is called a provider state. In this way you can also check the unpleasant cases: article 7 does not exist. How does the answer look then, and does the shop cope with it?</p>
<h3>Which versions may go out together</h3>
<p>The second useful thing is a table. Every contract carries the version of the shop, and every check carries the version of the price service. If you collect the results in one place, you can ask before each release: I want to put version 41 of the price service into production, where version 88 of the shop is running at the moment. Has this pair been checked? The answer takes a second and replaces a meeting. It works for the way back as well, when you want to return to version 40.</p>
{steps('A field is to be renamed from cents to amount', [
    'The price service sends both fields. All contracts are green.',
    'The shop switches to amount. Its new contract names amount and no longer cents.',
    'As long as an old version of the shop is running, its contract still demands cents. The price service may not drop it.',
    'The last old version of the shop is switched off. No contract contains cents any more.',
    'The price service drops the field. Its test is green, and nobody had to ask around.'])}
<p>You have known these steps since the chapter on encoding. What is new is that a machine says when the fourth step has been reached.</p>
<h3>What a contract does not see</h3>
<p>It checks the form and not the meaning. If the price service suddenly sends the price without tax where it used to include it, all fields are there, all are whole numbers, and all is wrong. It does not see how quick the answers are, and it knows only the questions that somebody has put into a test. For messages in a queue the method works in the same way, with the message in place of the answer.</p>
<p>It also costs something. Both teams must take part, somebody has to look after the place where contracts are collected, and a contract that demands too much is a burden. The commonest mistake is to write exact values into it. Then the test fails when the price changes from 12.50 to 13.00, and people learn to ignore it. Demand only what your program really needs.</p>
<p>For an interface that thousands of strangers use, such as a public API, this does not work, because you cannot collect their contracts. There the provider writes the description and keeps to the rule of only adding.</p>
<h3>Do not test the other service</h3>
<p>Whoever writes a contract is tempted to check everything that he knows about the neighbour: that negative numbers are refused, that discounts are calculated correctly. That is the neighbour's job, and it has its own tests for it. The contract answers one question only, whether we still understand each other. A good one is short enough to be read in a minute.</p>
<p>Let each user write down what he reads, and check the list on the side that makes changes. Then nobody has to start forty services in order to change one.</p>
''', kw=['contract test', 'consumer driven contract', 'Pact', 'provider state', 'provider verification', 'mock provider', 'compatibility matrix'])

K.lesson('faults', 'Fault injection and chaos: breaking things on purpose', f'''
<h3>The fire drill</h3>
<p>Every school has a plan for a fire. It hangs in the corridor, and it is correct. Then comes the first drill. The door at the back is locked, because bicycles kept being stolen. Nobody hears the alarm in the gym. A class meets at the old assembly point, where there has been a building site for a year. Not one of these things was in the plan, and all of them were found in ten minutes, on a sunny morning, without any fire.</p>
<p>Your program has such plans too. Each except and each catch is one: if the stock service does not answer, then do this. These lines are hardly ever run, because the stock service nearly always answers. They are the least tested ones in the whole program, and they are needed in the worst minute of the year. <b>Fault injection</b> means causing such failures on purpose in order to see what these lines do. The difference from the drill is that in the school all pupils take part, while in a system you can choose how many are affected.</p>
<h3>A study that should be better known</h3>
{story('Simple tests against great failures', 'OSDI 2014', 'Ding Yuan and colleagues examined 198 failures that users had reported in five widely used systems, among them Cassandra, HBase and Redis. Among those that brought down the whole system for all or most users, 92 percent had the same cause: an error that was not fatal had been signalled correctly, and the code that should have dealt with it was wrong. In 35 percent of these catastrophic failures the mistake was trivial, such as an empty handler or one that contained only the note to do this later. 98 percent of all failures could be produced with at most three machines, and 77 percent of them with a unit test.', 'https://www.usenix.org/conference/osdi14/technical-sessions/presentation/yuan')}
<p>One would expect great failures to need great causes, a rare order of events on a hundred machines. In most cases, however, it was a line that somebody had written on a Friday with the thought that it would never happen. For us this is good news. You do not need a hundred machines to find it. You need somebody who makes the call fail.</p>
<h3>A saboteur between two services</h3>
<p>The simplest way is a small program that sits on the line. It passes everything on, and when we tell it to, it delays, answers with an error, or cuts the answer in the middle. Shopify has published such a tool under the name Toxiproxy. Ours is much smaller. Two versions of a page use it, one written carelessly and one with care. The product is in stock the whole time.</p>
{real('faults', FAULTS, at(FAULTS, ('if mood == "slow"', 'One second late. The page waits only 0.3 seconds.'), ('body[:4] if mood', 'The answer promises eleven bytes, sends four, and hangs up.'), ('return "sold out"', 'One handler for everything, with a comment that has cost many companies money.'), ('except (OSError', 'Only the failures of the network. A mistake in our own code would still be visible.')), needs=('http',), why='It opens two real servers and a saboteur between them.')}
<p>When all is calm, both pages say the same. As soon as something is wrong on the line, the careless page claims that the product is sold out. No error, no alarm, a green light everywhere, and the shop sells nothing. The careful page says what it knows, namely that it does not know. Both lines of code look harmless in a review. Only the saboteur shows the difference, and it takes him two seconds. If you raise the timeout of the page to 2 seconds, the slow case becomes right in both versions, and the other two stay as they were.</p>
<p>Notice how the careful version catches only what the network can do. The careless one catches everything, and a typing error in its own code would also lead to sold out. It is wise to let unexpected errors be seen.</p>
<h3>What the test should ask for</h3>
<p>Look once more at what we compared. It was not the number of exceptions or the state of a breaker. It was the sentence that the customer reads. That is the right place, because everything in between may change. If somebody puts a cache in front of the stock service tomorrow, the same five moods can be played again, and the test needs no change. A test that asks whether a certain internal function was called three times would break at once, although nothing had become worse for anybody.</p>
<p>It is also worth looking at the last line of the output. The mood is calm again, and both pages work as at the beginning. This is a test of its own that is often forgotten. Many services handle the failure well and then do not find their way back, because a connection stays broken in the pool or a breaker never closes. So always end with calm, and check that the system has recovered by itself.</p>
<h3>A list for every neighbour</h3>
<p>You can go through the possible failures systematically, for there are not many. The neighbour is away. It is slow. It answers with an error. It sends half an answer. It sends a correct answer with nonsense in it, such as an empty list. It gets our request twice. It comes back after an hour, and everybody rushes to it. For each of these write one sentence saying what the customer should see, and then a test that produces it. For five neighbours that is an afternoon.</p>
<h3>From the test to the real system</h3>
<p>In 2011 Netflix told the public about a program called Chaos Monkey, which switches off real servers in the real system during working hours. This sounds like madness and follows a sober thought. Servers die anyway. If it happens on a Tuesday at eleven, with everybody at the desk, one learns something. If it only ever happens at night, one learns too little. Out of this grew <b>chaos engineering</b>, which has a method and little to do with chaos.</p>
{steps('An experiment on a Tuesday morning', [
    'Describe the normal state with a number that customers feel: 98 to 102 orders per minute.',
    'Write down what you expect: if the review service is away, the number of orders stays the same.',
    'Choose the smallest harm: 1 percent of the customers, for ten minutes.',
    'Fix the end beforehand: if orders fall below 95, stop at once, by a button that has been tried.',
    'Tell those who should know. Switch the reviews off for that one percent.',
    'Result: orders fell to 97. The page had waited 3 seconds for the reviews. Timeout repaired, experiment repeated.'])}
<p>The experiment in the example failed, and that is why it was worth it. It is just as valuable when everything goes as expected, because then a belief has become knowledge. What you must not do is an experiment whose result you already know to be bad. If you know that the shop cannot do without the reviews, repair that first.</p>
<h3>When it is too early</h3>
<p>Start on your own computer and in the test environment, as with the program above. Do not go into the real system before you can see within a minute whether customers are suffering, and before you can stop the experiment just as quickly. For systems on which lives depend, or where a mistake cannot be undone, the real system stays out of bounds, and one works with a copy. And breaking in without having been asked is not an experiment, even inside your own company. The owner of the service must know and agree.</p>
<h3>Chaos is not random damage</h3>
<p>The name suggests that somebody pulls cables and watches what happens. An experiment without an expectation teaches nothing, though, since afterwards nobody can say whether the result was good. The expectation is the most important part. Often people already find the fault while writing it down, because two colleagues expect different things.</p>
<p>Every line that handles an error is a promise for a bad day. Make bad days on purpose, small and in the morning, so that you learn which promises hold.</p>
''', kw=['fault injection', 'chaos engineering', 'Chaos Monkey', 'Toxiproxy', 'error handling', 'steady state', 'blast radius', 'hypothesis', 'game day', 'Ding Yuan'])

K.lesson('property', 'Property tests: let the machine invent the cases', f'''
<h3>The locksmith and the child</h3>
<p>A locksmith tests a new lock with his key, with a wrong key and with a key that is turned the wrong way. It works. Then he gives it to his four year old daughter for an afternoon. She puts in a biscuit, a hairpin, the key upside down, and the key while the door is open. In the evening the lock is stuck, and the locksmith has learned something that he would never have thought of. He tests what he can imagine. She has no idea of locks, and that is her strength.</p>
<p>So far all our tests were like the locksmith. We chose an input, thought about the right output, and wrote down both. This only finds faults in places where we were suspicious anyway. A <b>property test</b> is the child. The computer invents hundreds of inputs, and each time we check something that must always hold. Unlike the child, the machine can remember exactly what it did, and it can explain it afterwards.</p>
<h3>But what is the right output</h3>
<p>If the inputs are invented, nobody knows the right results. So one asks a different question: what is true for every input? If you sort a list, then afterwards every number is at most as large as the next, and the list contains the same numbers as before. If you pack a file and unpack it again, you get the original. If you take the same payment twice, the account looks as if it had been taken once. Such a statement is called a property or an <b>invariant</b>, and you do not need to know the result to check it.</p>
{table(['Kind of property', 'Example'], [
    ['There and back', 'Write a message and read it again: nothing has changed'],
    ['Nothing is lost', 'The shares of a bill add up to the bill'],
    ['Twice is like once', 'The same request with the same key changes nothing the second time'],
    ['Order does not matter', 'Two events that arrive in either order lead to the same state'],
    ['Compare with a simple version', 'The quick search finds the same as going through everything']])}
<p>When you look for a property, go through this list. For services the first three fit nearly everywhere, and the last one is the strongest if you happen to have a slow and simple version of your code.</p>
<h3>Make the finding small</h3>
<p>A random input that fails is usually ugly. A list with forty numbers does not tell you what is wrong. So a good tester does a second thing after a failure. It takes things away and checks whether it still fails, again and again, until nothing can be taken away any more. This is called <b>shrinking</b>. In the animation a sorting program has a hidden fault. You see how six numbers become a tiny list.</p>
{viz('sdsvshrink')}
<p>In the first preset the list [0, 0] was left. It almost says it in words: the program has trouble with equal numbers. In the second one [21] remained, while 11 worked, so there is something about numbers above 20. Compare that with the lists at the beginning. The fault was in them as well, but who would have seen it?</p>
<h3>Build your own tester</h3>
<p>The code under test shares a bill among friends. Two examples by hand are right. Then the tester gets a hundred random bills, and the property is that nothing gets lost and that nobody pays more than one cent more than somebody else.</p>
{run('property')}
<p>The examples by hand were 100 for four and 90 for three. Both can be divided evenly, and that is no accident, because people like to choose nice numbers. The machine failed on its very first attempt, with 17,611 cents for 19 people. After 17 simplifications one cent for two people was left, for which the program gives 0 and 0. The cent has vanished. In a shop with a million bills a year this would be an unpleasant letter from the accountants.</p>
<p>The corrected version gives the remaining cents to the first few people, one each, and survives a hundred bills. If you write seed=2, something instructive happens. The first failing bill is a different one, and it shrinks only to 57 cents for two people. Our tester tries nothing, the half and one less, that is 0, 28 and 56, and with two people all three of these work, so it believes that nothing simpler exists. The answer is still far easier to read than the original, but it is not the smallest. Real tools try many more ways of making a case simpler, and this is one of the reasons to use one of them.</p>
<h3>Tests for whole stories</h3>
<p>In a backend the interesting faults are rarely in one call. They are in the order of several. The same method works here as well. Let the machine invent stories: put in the basket, remove, pay, remove, pay again. After each step compare the service with a very simple model, for example a dict in memory. If they ever differ, shorten the story as you shorten a list. The result reads like a good bug report: put in, pay, remove, and the stock is wrong by one. This is called stateful or model based testing, and for a service with a state it is the most useful form.</p>
<h3>Tools, and one neighbouring idea</h3>
<p>The idea became known through QuickCheck for the language Haskell, which appeared in 2000. Today there is a version for almost every language, for example Hypothesis for Python, fast-check for JavaScript and jqwik for Java. They bring inputs of all kinds, good shrinking, and they remember the failing cases for the next run. A related method is <b>fuzzing</b>. There a program is fed with random bytes, often guided by which lines were reached, and the property is only that it must not crash. For code that reads foreign data, it is an excellent safety net.</p>
<h3>Where it gets difficult</h3>
<p>It is hard to find good properties, and a weak one is quickly satisfied. Sorted returns a list is a property that an empty list also has. If you calculate the expected result in the test in the same way as in the code, then both have the same mistake. And random inputs may miss exactly what matters. If the fault needs two equal numbers and you draw from a million, you hardly ever get them. So draw from few values, and mix in special ones: 0, 1, empty, very large, equal ones, foreign letters.</p>
<p>Property tests do not replace examples either. An example shows a reader at a glance what the function is for. Keep three good ones, and add one property.</p>
<h3>Random does not mean unrepeatable</h3>
<p>Some teams avoid chance in tests for fear that they become flaky. But the chance in a computer comes from a number with which it begins, the seed. The same seed gives the same inputs. A good tool prints it when something fails, and the failing case is stored as an ordinary example. Then the test is as reliable as any other. This thought carries us into the next lesson, where not only the inputs come from a seed but the whole world.</p>
<p>Say what must always be true, and let the machine search for a day on which it is not. It has more patience than you, and it does not know which questions are silly.</p>
''', kw=['property based testing', 'invariant', 'shrinking', 'QuickCheck', 'Hypothesis', 'stateful testing', 'model based testing', 'fuzzing', 'seed', 'generator'])

K.lesson('simulation', 'Deterministic simulation: a whole world from one number', f'''
<h3>The chess clock and the film</h3>
<p>Two witnesses describe an accident at a crossroads. They disagree on who came first, and nobody can bring the moment back. Now imagine that the whole crossroads were a film that you could rewind, and even more, a film that you could start again with slightly different cars, ten thousand times in one night. After every accident you would have a number on a slip of paper, and whoever types in this number sees the same accident, second by second.</p>
<p>Faults in distributed systems are like that accident. They depend on which message arrived a millisecond earlier. You see the traces in the log, you suspect something, and when you run the test again, it is green. Such a fault can cost weeks. With <b>deterministic simulation</b> you build the film. Its weak point is easily named: what happens in the film is only as true as the cars that you put into it.</p>
<h3>Where chance comes from</h3>
<p>A program is by itself completely predictable. The same input gives the same output. Unpredictable things come in from outside, through few doors: the clock, random numbers, the order in which threads run, the network and the disk. If you can close all of these doors and put something of your own behind each, the program becomes predictable again, even if it consists of twenty machines.</p>
<p>So the whole system runs in one process with a single thread. The machines are objects. The network is a list of messages with a time of arrival, drawn from random numbers with a known seed. The clock is a variable. It does not run. It jumps to the next event. If nothing happens for ten simulated minutes, that takes no time at all. In this way one can play through hours in a second.</p>
<h3>Two cashiers and one account</h3>
<p>The smallest example has two machines that want to take 60 from an account with 100. Each looks at the balance, decides and pays. The seed decides whose turn it is. Run seed 3 first and then seed 1.</p>
{viz('sdsvsim')}
<p>With seed 3 machine B was finished before A had looked. With seed 1 both had looked before either had paid, and 120 went out of an account with 100. You know this fault from the chapter on transactions as a lost update. What is new is the slip of paper. Type 1 tomorrow, or on another computer, and the same thing happens. Then the program is repaired, and seed 1 is played once more. Only that is a proof that exactly this fault has gone.</p>
<h3>A client, a bank and a bad network</h3>
<p>The next program is a little larger. A client sends three payments of 10 to a bank. The network sometimes loses a message and sometimes delivers it twice. If the client has heard nothing after two seconds, it sends again. The bank protects itself against doubles: it remembers the last payment and ignores it when it comes again. That sounds sensible. The balance must be 70 at the end. We try 300 seeds.</p>
{run('simulate')}
<p>In 284 worlds everything was right. If you had tried it ten times by hand, you would probably have seen nothing. In 16 worlds the balance is wrong, and the first of them has the seed 3. The program plays it a second and a third time and gets 60 each time. The diary shows why. Payment 2 arrives at 2.07 seconds. The confirmation is lost on its way back. Meanwhile payment 3 arrives. Then, at 4.75 seconds, payment 2 comes for the second time. The bank only remembers the last one, which is 3, so it takes 2 for new and debits it again.</p>
<p>The repair is to remember all payments and not only the last. Then all 300 worlds are right. If you raise SEEDS to 20,000, the share of wrong worlds stays near four or five percent for the first version and at zero for the second. Zero is no proof in the sense of mathematics. But 20,000 bad networks are more than your service will meet in years.</p>
<h3>Making the world nastier than the real one</h3>
<p>A real network loses a message rarely. In the simulation you decide how often. So you make everything worse: disks that fill up, machines that restart in the middle of a sentence, clocks that differ, half of the messages delayed. Faults that would occur once in five years with a thousand customers now occur every minute. You can even let the program help you, by building in places where the simulation may choose the unlucky path, for example an unusually small buffer or an unusually late answer.</p>
{story('A database that was born in a simulator', 'FoundationDB', 'The team of FoundationDB wrote the simulator first and the database afterwards. A whole cluster with all its machines, disks and networks runs in a single process with a single thread. The simulation pulls cables, restarts machines and lets disks fail, far more often than any real data centre would. The code of the database contains special places at which the simulation may make unusual choices. Each run comes from a seed, and so every fault that is found can be repeated exactly. The team names the limits as well: the simulation says little about speed, and it cannot look into libraries that were written by others.', 'https://apple.github.io/foundationdb/testing.html')}
<h3>What you have to give up for it</h3>
<p>The price is paid at the beginning. All your code must get the time, chance and the network through doors of your own. A single call of the real clock, a single foreign library with threads of its own, and the same seed leads to different worlds. For an existing large program this is very hard to achieve later. For a new part that has to be right, such as a queue, a replication protocol or a payment process, it is a decision for the first day.</p>
<p>There is a small version for everybody. Write the difficult logic as a pure function that gets the state, a message and the time, and returns the new state and the messages to be sent. It never calls anything itself. This function can then be put into a simulated world of a hundred lines like the one above, while the rest of your service remains as it is. The clock that was handed over in the chapter on resilience was the first step in this direction.</p>
<h3>Simulation and reality</h3>
<p>The simulated network does what you have thought of. If you believe that a write to the disk is safe as soon as the call returns, then your simulated disk will be like that, and you will never find the fault that sits in this belief. So the simulation finds the errors in your logic, and not the errors in your picture of the world. For those you need the next lesson, where real programs on real machines are killed.</p>
<h3>More runs of the same test do not do the same</h3>
<p>One might think that it is enough to run an ordinary test a thousand times in a loop. But on a quiet computer the messages arrive in nearly the same order a thousand times. The unlucky order does not come up, and if it does, you cannot call it back. The simulation searches the space of orders on purpose, and it keeps the address of everything that it finds.</p>
<p>Shut the doors through which chance comes in, and let one number take its place. Then a fault that nobody could catch becomes a line in a list that you can play again whenever you like.</p>
''', kw=['deterministic simulation', 'seed', 'FoundationDB', 'simulated clock', 'discrete event simulation', 'buggify', 'reproducible', 'interleaving', 'pure function'])

K.lesson('jepsen', 'The Jepsen method: a diary, a saboteur, an examiner', f'''
<h3>The mystery guest</h3>
<p>A large hotel chain promises that every wish is fulfilled within ten minutes. The managers are convinced of it. So the owner sends somebody who books a room under an ordinary name. He orders tea, an iron, a second pillow, and he writes down for each wish when he asked and what happened. In the middle of it an accomplice switches off the lift. The guest does not know how the kitchen is organised, and he does not care. At the end he sits down at home, compares his diary with the promise, and either every line fits or it does not.</p>
<p>You met Jepsen in the chapter on consistency, where we checked with a small test whether a history can be explained by the strictest model. There the promise was in the foreground. Here we look at the method, because you can use it for your own services, whether or not they are databases. Unlike the guest, our tester sends hundreds of wishes at once, and unlike him, it may switch off the lift as often as it likes.</p>
<h3>Four roles</h3>
<p>The <b>clients</b> send operations to the real system, as real users would. The <b>saboteur</b>, which is called nemesis in Jepsen, meanwhile kills processes, cuts lines and shifts clocks. The <b>history</b> is a diary with every beginning and every end of an operation. And the <b>checker</b>, our examiner, comes when everything is over. It sees nothing but the diary and the promise.</p>
<p>The separation is the core of the method. The clients do not judge, they only take notes. The checker knows nothing of the inside of the system. Therefore the same checker can examine ten different databases, and nobody can excuse a wrong answer with how difficult it was to do better.</p>
<h3>Three answers and not two</h3>
<p>The most important detail of the diary is a word. An operation can succeed, it can fail, and it can remain open. If the server dies while your request is on its way, you do not know whether it was carried out. Whoever writes failed there makes the test wrong, because if the number shows up later, it looks like an invention. Whoever writes ok makes it wrong in the other direction. Honest is <b>unknown</b>, and the checker has to be satisfied with both.</p>
<p>In the animation a store takes in numbers. In the first preset it says ok as soon as a number is in its memory. In the second one it writes first. Let the saboteur strike after number 4.</p>
{viz('sdsvjepsen')}
<p>In the first run number 4 was confirmed and is gone. The 5 is missing as well, but nobody had promised anything about it. In the second run every confirmed number is there. Note how simple the promise was: whatever was confirmed can be found at the end. For this you need no theory, only a set and a comparison.</p>
<h3>Kill a real process</h3>
<p>The program starts a store as a process of its own, adds a hundred numbers, and kills it now and then without any warning. After each kill it is started again. At the end everything is read once, and the examiner compares.</p>
{real('jepsen_small', STORE, at(STORE, ('if mode == "late" or', 'Late: write each number before the ok. Early: collect five first.'), ('if rng.random() < 0.05', 'In five of a hundred cases the saboteur strikes in the middle of a request.'), ('history.append((n, "unknown"))', 'The honest third answer.'), ('"lost": sorted(ok - final)', 'Confirmed and not there. This is the broken promise.'), ('"invented"', 'There, although nobody ever sent it.')), why='It starts and kills real processes.')}
<p>Both modes got the same numbers and the same kills. The early store confirmed 96 numbers, and 6 of them had vanished. The late one confirmed 96, and all of them were there. In both cases four operations remained unknown. If you run it yourself, the list of lost numbers may differ a little, because it depends on whether the last request arrived just before the kill. The verdict does not change. If you replace the 5 in the store by 50, the early mode loses many more, and it becomes faster too, which is why people build such stores.</p>
{deep('What about a power cut', '<p>Our late store calls flush, which hands the data to the operating system. That is enough against the death of the process, since the operating system lives on and writes the data later. It is not enough against the death of the whole machine. For this the store would have to call fsync and wait for the disk, as you saw in the chapter on storage engines. Our test cannot notice the difference, because our saboteur only kills processes. A test says something only about the harm that was really done in it.</p>')}
<h3>What such examinations find</h3>
<p>In June 2020 Jepsen published a report on an early version of Redis-Raft, an extension that was to give Redis strict consistency. The examination found 21 problems, among them lost data, stale answers and crashes. In one example an entry had been confirmed, and more than three seconds later a read did not see it. The version was still in development, the makers themselves had paid for the examination, and 20 of the 21 problems seemed to be solved in the last version that was tested. This is how it should be. The method is not there to embarrass somebody but to find such things before customers rely on it.</p>
<h3>For your own service</h3>
{steps('A small examination of an order service', [
    'Promise: every confirmed order appears exactly once in the list of orders and lowers the stock by exactly its quantity.',
    'Clients: five threads that order random quantities, each order with its own key. If there is no answer, they ask again with the same key.',
    'Diary: for each order the key, the quantity, the beginning, the end, and ok, refused or unknown.',
    'Saboteur: every few seconds he kills one of the two copies, and once he stops the database for five seconds.',
    'At the end: let everything come to rest, start all parts, and read the list and the stock.',
    'Examiner: every ok key is there exactly once. Refused ones are not there. Unknown ones at most once. Stock at the beginning minus the sum of the listed orders is the stock at the end.'])}
<p>That is a day of work with the tools of this chapter, and it examines your timeouts, your keys, your transactions and your restart all at once. Let it run every night, not at each change, because it takes minutes. And store the seed and the diary of every failed run.</p>
<h3>Which method for which fear</h3>
{table(['Fear', 'Method', 'Repeatable', 'Real parts'], [
    ['I have miscalculated', 'Unit and property tests', 'Yes', 'Only my function'],
    ['The neighbour changes its answers', 'Contract test', 'Yes', 'Each side by itself'],
    ['The neighbour dies or is slow', 'Fault injection', 'Mostly', 'My service'],
    ['An unlucky order of messages', 'Deterministic simulation', 'Yes, by seed', 'My logic, in an artificial world'],
    ['Something confirmed gets lost', 'The Jepsen method', 'Seldom exactly', 'Everything'],
    ['Something that I have not thought of', 'Experiments in the real system', 'No', 'Everything, with real customers']])}
<p>From top to bottom the methods become more real, slower and less repeatable. Start at the top, and go down as far as an outage would hurt. A blog can stop after the third line, while a payment system should reach the last.</p>
<h3>A green result is not a certificate</h3>
<p>If the examiner finds nothing, then nothing was found under these operations, with this harm, in this hour. The reports of Jepsen say so themselves: the method can show the presence of faults but not their absence. This is no weakness of this method alone. It holds for every test in this chapter. That is why one combines them, and why one keeps watching afterwards, like the sensors in the bridge.</p>
<p>Write down a promise that customers understand, do harm while it is being kept, and let somebody judge who has seen only the diary. If you can do that for your own service, you know it better than any drawing could show it.</p>
{ladder(
    '<p>If you build a tower of blocks, shake the table a little before you show it to your friends.</p>',
    '<p>Write small tests for your functions, a few with a real database, and make each neighbour fail once.</p>',
    '<p>Use contracts between services, properties in place of single examples, and a saboteur on the line. Keep flaky tests far below one percent.</p>',
    '<p>Control time, chance and network, and simulate thousands of worlds from seeds. Examine the finished system with a history and a checker, and state precisely what was not tested.</p>')}
{grow('Take a function of your own, find one property, and test it with a thousand random inputs.', 'Put a saboteur between two of your services, and list what the customer sees for each kind of failure.', 'Build a nightly examination for a real service, with clients, kills, a diary and a checker, and present what it found.')}
{lab('Examine a store', '<p>Use jepsen_small.py from this chapter. 1. Run early with ten seeds, and write down how many confirmed numbers are lost on average. Then change the 5 in the store to 2 and to 20, and compare. 2. Add a mode that writes first but puts each number into the file twice when it was restarted, and extend the examiner so that it notices doubles. 3. Let the client repeat an unknown number after the restart, and teach the store to ignore what it already has. 4. Write down what your examination does not test. You need nothing but Python 3 on Windows, macOS or Linux.</p>')}
''', kw=['Jepsen', 'nemesis', 'history', 'checker', 'unknown result', 'kill -9', 'durability', 'Redis-Raft', 'indeterminate', 'fsync'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Levels</b>: use the smallest test that can see the fault. A stand-in only knows what its author knew.',
    '<b>Flaky tests</b>: at one percent, 100 tests turn 63 percent of the runs red. Count them and repair them.',
    '<b>Contract tests</b>: the user writes down what he reads, and the provider checks it in its own build.',
    '<b>Fault injection</b>: most catastrophic failures come from code that handles errors badly. Make each neighbour fail.',
    '<b>Property tests</b>: state what is always true, let the machine invent cases, and shrink the finding.',
    '<b>Deterministic simulation</b>: clock, chance and network come from one seed, so each fault can be repeated.',
    '<b>Jepsen method</b>: clients, saboteur, diary and examiner, with unknown as an honest third answer.'],
    'Next: the part on running a system, beginning with how to see what it is doing.')}
{files('Two tasks: shrink a failing list, and examine a diary.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a small, quick test good at?', ['Finding faults between two services', 'Showing exactly which function calculates wrongly', 'Measuring the behaviour under load', 'Checking the settings of the real system'], 1, 'The screw in the laboratory.', 'It sees little, but it sees that precisely and at once. Between services it is blind, since it replaces the other one by a stand-in.')
K.quiz('e', 'Who writes the list in a consumer driven contract?', ['The service that answers', 'The service that asks', 'The customer in the shop', 'The operating system'], 1, 'Who knows which fields are read?', 'The consumer is the service that uses the answer. It notes what it really reads. The word consumer tempts one to think of the customer in the shop.')
K.quiz('e', 'What is an invariant or property?', ['An example with its result', 'A statement that must be true for every input', 'A random number', 'A setting that nobody changes'], 1, 'The shares of a bill add up to the bill.', 'You can check it without knowing the right result. That is why it goes together with inputs that a machine has invented.')
K.quiz('e', 'Why does a simulation begin with a seed?', ['It makes the program faster', 'The same number always creates the same world, so that a fault can be repeated', 'It protects against attackers', 'It sorts the messages'], 1, 'The slip of paper with the number.', 'All chance comes from this one number. Whoever types it in again sees the same fault. The seed has nothing to do with speed.')
K.quiz('m', 'A price service drops a field that is in no contract. What happens?', ['The contract test turns red', 'The test stays green, and the field may go', 'The shop crashes', 'The test must be started again'], 1, 'Who reads it?', 'Nobody has written down that he needs it, so nobody will miss it, provided that all users take part. To demand red here would mean that nothing could ever be removed.')
K.quiz('m', '100 tests each fail without reason in 1 of 100 runs. How often is the whole run red although the code is right?', ['1 percent', 'about 10 percent', 'about 63 percent', '100 percent'], 2, '1 − 0.99 multiplied a hundred times.', '0.99 to the power of 100 is about 0.37, so 63 percent are red. The answer 1 percent forgets that one failing test is enough. 100 percent comes from adding, which would count runs with two failures twice.')
K.quiz('m', 'The process died while a request was on its way. What belongs into the diary?', ['ok', 'failed', 'unknown', 'nothing, because it is better to leave it out'], 2, 'What do we really know?', 'It may have been carried out or not. With failed, a number that shows up later would look like an invention. If it is left out, the examiner cannot explain it either.')
K.quiz('m', 'What did the study of 198 failures find about those that brought down whole systems?', ['Most needed more than 20 machines', 'Most came from code that dealt wrongly with errors that had been signalled', 'Most came from faulty hardware', 'Most were attacks'], 1, 'Empty handlers.', '92 percent of the catastrophic failures had this cause. Nearly all failures could be produced with at most three machines, so large clusters were seldom needed.')
K.quiz('h', 'A property test of a sorting function only checks that the result is sorted. Which faulty function passes it?', ['One that returns the list backwards', 'One that always returns an empty list', 'One that swaps two numbers at the end', 'None'], 1, 'What did nobody ask for?', 'An empty list is sorted. The second property is missing, that the same numbers are in it as before. The two other faulty functions would be noticed at once.')
K.quiz('h', 'A simulated world finds no fault, and yet the real store loses data in a power cut. How is this possible?', ['The seeds were too small', 'The simulated disk behaved as the authors believed, and this belief was wrong', 'Simulations never find anything', 'The clock ran too fast'], 1, 'Who built the disk in the film?', 'A simulation tests the logic within your picture of the world. If the picture says that a write is safe after flush, the fault does not occur there. More seeds do not change the picture.')
K.quiz('h', 'What should be fixed before an experiment in the real system?', ['Only which server will be killed', 'What you expect, how small the harm is, and when you will stop', 'That nobody knows about it', 'That it takes place at night'], 1, 'The Tuesday morning.', 'Without an expectation you cannot judge the result, and without an end it can become an outage. Secrecy and night hours make it more dangerous and teach less.')
K.quiz('x', 'A bank ignores a payment if it is the same as the last one. When does this fail?', ['Never', 'When the repeated payment arrives after another one has come in between', 'When the network is fast', 'When all payments have different amounts'], 1, 'Read the diary of seed 3.', 'Payment 2, payment 3, payment 2 again: the last one is 3, so 2 looks new. A test in which the repetition comes immediately would be green. The bank has to remember all keys within a certain time.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The shares [33, 33, 33] are to add up to 100. How many cents have been lost?', '1', 'Add them up.', ['33 + 33 + 33 = 99.', 'The bill was 100.', eq('100 − 99 = 1')], check=1)
K.calc('e', 'A test run lasts 12 minutes and is started 25 times a day. Flaky tests force 8 additional runs. How many minutes a day do these cost?', '96', 'Only the additional runs count.', ['Additional runs: 8.', 'Each lasts 12 minutes.', eq('8 × 12 = 96')], check=96)
K.calc('m', 'Two tests are flaky in 10 percent of the runs each. In how many percent of the runs is at least one of them red?', '19', 'First the chance that both are green.', ['Both green: 0.9 × 0.9 = 0.81.', 'At least one red: 1 − 0.81.', eq('0.19 = 19 percent')], check=19)
K.calc('m', 'The diary has 200 operations: 188 ok, 5 unknown, 7 refused. At the end 191 are found, and nothing is lost or invented. How many of the unknown ones were carried out?', '3', 'All ok ones are there. Who are the others?', ['Found: 191.', 'Of these ok: 188.', eq('191 − 188 = 3')], check=3)
K.calc('m', 'A fault occurs in 2 percent of the simulated worlds. How many worlds do you expect to be wrong among 5,000?', '100', 'Two of a hundred.', ['2 percent = 0.02.', '0.02 × 5,000.', eq('100')], check=100)
K.calc('h', 'Two machines each take three steps in their fixed order. In how many different orders can the six steps happen?', '20', 'Choose which three of the six places belong to the first machine.', ['Places for the first machine: 6 × 5 × 4 = 120 with order.', 'Its own order is fixed, so divide by 3 × 2 × 1 = 6.', eq('120 ÷ 6 = 20')], check=20)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('shrink', 'm', 'Make the finding small',
         '<p>Write <code>shrink(numbers, fails)</code>. fails is a function that takes a list and returns True if the program under test is wrong for it. Go through the list from left to right and try to leave out one number at a time. If the shorter list still fails, keep it and look at the number that has moved to the same place. If not, go to the next one. Return the list that remains.</p>',
         '''
def shrink(numbers, fails):
    # your code here
    return numbers
''', [('shrink([17, 4, 23, 9, 4, 12], lambda l: len(l) != len(set(l)))', [4, 4]), ('shrink([1, 30, 2, 40], lambda l: any(x > 20 for x in l))', [40]), ('shrink([5, 6], lambda l: sum(l) == 11)', [5, 6]), ('shrink([1, 2, 3], lambda l: True)', [])],
         '''
def shrink(numbers, fails):
    now, i = list(numbers), 0
    while i < len(now):
        shorter = now[:i] + now[i + 1:]
        if fails(shorter):
            now = shorter
        else:
            i += 1
    return now
''', 'Only move on when leaving out the number did not work.', '<p>Six numbers became two equal ones, and the fault is as good as explained. Real tools do more, they also make the numbers themselves smaller and leave out whole blocks at first, but the thought is this one.</p>')
K.assign('examine', 'm', 'The examiner',
         '<p>Write <code>examine(history, final)</code>. history is a list of pairs of a key and an answer, <code>"ok"</code>, <code>"refused"</code> or <code>"unknown"</code>. final is the list of the keys that were found at the end. Return a dict with three sorted lists: <code>"lost"</code>, confirmed and not there. <code>"invented"</code>, there although it was refused or never sent. <code>"double"</code>, there more than once.</p>',
         '''
def examine(history, final):
    # your code here
    return {}
''', [('examine([(1, "ok"), (2, "unknown"), (3, "ok")], [1, 3])', {'lost': [], 'invented': [], 'double': []}), ('examine([(1, "ok"), (2, "unknown"), (3, "ok")], [1, 2])', {'lost': [3], 'invented': [], 'double': []}), ('examine([(1, "refused"), (2, "ok")], [1, 2, 2, 9])', {'lost': [], 'invented': [1, 9], 'double': [2]}), ('examine([], [])', {'lost': [], 'invented': [], 'double': []})],
         '''
def examine(history, final):
    answer, there = dict(history), set(final)
    return {
        "lost": sorted(k for k, a in answer.items() if a == "ok" and k not in there),
        "invented": sorted(k for k in there if answer.get(k) not in ("ok", "unknown")),
        "double": sorted(k for k in there if final.count(k) > 1),
    }
''', 'What may an unknown key do? It may be there or not.', '<p>The examiner knows only the diary and the end. It accepts unknown keys in both cases, since both are honest. The third list catches the opposite of a loss, the order that was carried out twice.</p>')

K.must('Test levels', 'Take the smallest test that can see the fault. Test code that speaks to a database against a real one.')
K.must('Flaky', 'Red run without a reason = 1 − (1 − p) to the power of n. 100 tests at 1 percent: 63 percent.')
K.must('Contract', 'The user notes what he reads, the provider checks it in its own build. It checks the form and not the meaning.')
K.must('Seed', 'Clock, chance, network and order come from one number. Each fault has an address and can be played again.')
K.must('Jepsen method', 'Clients, saboteur, diary, examiner. Answers are ok, failed or unknown. Green means: nothing found under this harm.')

T = K.topic(
    slug='sd-testing-systems', topic='sd-testing-systems', step=(2, 'Services that hold', 'sd-e2', 'What is inside a service, how it survives the trouble of its neighbours, when to split it, and how to test the whole.', 'Advanced'),
    title='Testing distributed systems', short='Testing systems', badge='6.9', minutes=140,
    lead='How to find the fault before your customers do: which test sees what, contracts between services, a saboteur on the line, inputs invented by a machine, whole worlds from one number, and the method with which Jepsen examines databases.',
    desc='testing, unit test, integration test, end to end test, contract test, consumer driven contract, Pact, flaky test, fault injection, chaos engineering, Toxiproxy, property based testing, shrinking, Hypothesis, fuzzing, deterministic simulation, FoundationDB, seed, Jepsen, nemesis, history, checker',
    summary='Test levels, contract tests, fault injection, property tests with shrinking, deterministic simulation and the Jepsen method, each built in small and tried on real processes.',
    keywords=['testing', 'contract test', 'chaos engineering', 'property test', 'deterministic simulation', 'Jepsen', 'fault injection'],
    recap='<p>State what must always be true, do harm on purpose, and keep the number with which you can repeat it.</p>',
    added='2026-12-25')
