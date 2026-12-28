# Backend engineering 6.6: the inside of one production service. Checked against 12factor.net (Config: everything that is
# likely to vary between deploys, stored in environment variables, the open source test), the Kubernetes documentation
# (Liveness, Readiness and Startup Probes: liveness decides on restarts, readiness on traffic, periodSeconds 10 by
# default, the warning that wrong liveness probes can lead to cascading failures; Pod termination: SIGTERM, 30 seconds
# of grace by default, preStop hook, endpoints are updated at the same time, SIGKILL at the end), the HikariCP wiki
# About Pool Sizing (connections = core count * 2 + effective spindles as a start from the PostgreSQL project, the 9
# connection example, pool size against deadlock Tn * (Cm - 1) + 1), "Summary of the Amazon Kinesis Event in the
# Northern Virginia (US-EAST-1) Region", 25 November 2020 (small capacity addition, thread limit of the operating
# system, root cause confirmed 9:39 AM, recovered 10:23 PM PST, a few hundred servers per hour), and "Implementing
# health checks" (Amazon Builders' Library: liveness, local and dependency checks, blank error pages, fail open).
# The database programs ran on Postgres 16. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, pg, story, field, cfg, setup, lab, tmpl

chapter('sd-backend-anatomy')
K = Kit()


def at(src, *pairs):
    """Notes for a listing: {line number: note}, found by a piece of the line."""
    lines, out = src.strip('\n').split('\n'), {}
    for piece, text in pairs:
        n = [i + 1 for i, l in enumerate(lines) if piece in l]
        assert n, piece
        out[n[0]] = text
    return out


K.code('layers', r'''
# One order through three layers. Each layer has its own words for what goes wrong.
class SoldOut(Exception): pass
class StorageDown(Exception): pass

class Repository:                              # knows how tickets are stored
    def __init__(self, left, broken=False):
        self.left, self.broken = left, broken
    def tickets_left(self):
        if self.broken:
            raise StorageDown("no answer from the database")
        return self.left
    def save_order(self, quantity):
        self.left -= quantity

class TicketService:                           # knows the rules of the business
    def __init__(self, repo):
        self.repo = repo
    def order(self, quantity):
        left = self.repo.tickets_left()
        if quantity > left:
            raise SoldOut(f"wanted {quantity}, left {left}")
        self.repo.save_order(quantity)
        return left - quantity

def handler(service, form):                    # knows HTTP, and nothing else
    if not str(form.get("quantity", "")).isdigit():
        return 400, "quantity is missing or not a number"
    try:
        left = service.order(int(form["quantity"]))
    except SoldOut as e:
        return 409, f"not enough tickets: {e}"
    except StorageDown:
        return 503, "please try again later"
    return 201, f"order accepted, {left} left"

service = TicketService(Repository(left=3))
for form in ({"quantity": "2"}, {"quantity": "2"}, {}, {"quantity": "1"}):
    print(form, "->", *handler(service, form))
print("database down ->", *handler(TicketService(Repository(3, broken=True)), {"quantity": "1"}))
''')

K.code('container', r'''
# Dependency injection by hand and by a container of a few lines.
import inspect

class Config:
    def __init__(self): self.db = "db.internal"
class Pool:
    def __init__(self, config: Config): self.name = "pool to " + config.db
class Clock:
    def today(self): return "Monday"
class Orders:
    def __init__(self, pool: Pool, clock: Clock): self.pool, self.clock = pool, clock
    def place(self): return f"saved with {self.pool.name} on {self.clock.today()}"

# by hand: one place that builds everything
by_hand = Orders(Pool(Config()), Clock())
print("by hand  :", by_hand.place())

# by a container: it reads the parameters of each class and builds what is needed first
def get(cls, ready):
    if cls not in ready:
        needs = [p.annotation for p in inspect.signature(cls.__init__).parameters.values() if inspect.isclass(p.annotation) and p.annotation is not p.empty]
        ready[cls] = cls(*[get(n, ready) for n in needs])
        print("built    :", cls.__name__, "from", [n.__name__ for n in needs])
    return ready[cls]

ready = {}
print("container:", get(Orders, ready).place())

# in a test: the same class, handed a false clock
class Sunday:
    def today(self): return "Sunday"
print("in a test:", Orders(Pool(Config()), Sunday()).place())
''')

K.code('settings', r'''
# Read the settings once, at the start, and refuse to start when they are wrong.
def load(env):
    problems, out = [], {}
    def take(name, kind=str, default=None, ok=lambda v: True):
        raw = env.get(name, default)
        if raw is None:
            problems.append(f"{name} is missing")
            return
        try:
            value = kind(raw)
        except ValueError:
            problems.append(f"{name} should be {kind.__name__}, got {raw!r}")
            return
        if not ok(value):
            problems.append(f"{name} has the impossible value {value}")
        out[name] = value
    take("DATABASE_URL")
    take("POOL_SIZE", int, "10", lambda v: 1 <= v <= 100)
    take("PAYMENT_TIMEOUT_MS", int, "800", lambda v: v > 0)
    return out, problems

for env in ({"DATABASE_URL": "postgres://app:secret@db/shop", "POOL_SIZE": "20"},
            {"POOL_SIZE": "2O", "PAYMENT_TIMEOUT_MS": "0"}):
    settings, problems = load(env)
    if problems:
        print("refuse to start:")
        for p in problems:
            print("  -", p)
    else:
        shown = {k: ("***" if "URL" in k else v) for k, v in settings.items()}
        print("start with", shown)
''')

POOL = r'''
# What a connection costs, and what the size of a pool really decides. On a real Postgres.
import os
import queue
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")


class Pool:
    def __init__(self, size):
        self.free = queue.LifoQueue()
        for _ in range(size):
            self.free.put(psycopg.connect(DSN, autocommit=True))

    def run(self, work, wait=5.0):
        conn = self.free.get(timeout=wait)            # stand in line, but not for ever
        try:
            return work(conn)
        finally:
            self.free.put(conn)                       # give it back, also after an error

    def close(self):
        while not self.free.empty():
            self.free.get().close()


start = time.perf_counter()
for _ in range(100):
    with psycopg.connect(DSN) as c:
        c.execute("SELECT 1")
fresh = time.perf_counter() - start
pool = Pool(1)
start = time.perf_counter()
for _ in range(100):
    pool.run(lambda c: c.execute("SELECT 1"))
kept = time.perf_counter() - start
pool.close()
print("100 queries, each with a new connection, are more than 10 times slower:", fresh > 10 * kept)


def crowd(size, job):
    """60 requests arrive together. How long until the last one is done, and how many connections were open?"""
    pool = Pool(size)
    start = time.perf_counter()
    people = [threading.Thread(target=job, args=(pool,)) for _ in range(60)]
    for p in people:
        p.start()
    for p in people:
        p.join()
    took = time.perf_counter() - start
    pool.close()
    return round(took, 1)


def query(conn):
    conn.execute("SELECT pg_sleep(0.02)")             # a query of 20 ms


def tidy(pool):
    pool.run(query)
    time.sleep(0.08)                                  # talk to another service, without a connection


def greedy(pool):
    def both(conn):
        query(conn)
        time.sleep(0.08)                              # the same talk, with the connection in the hand
    pool.run(both)


for size in (2, 6, 20):
    print(f"pool of {size:2d}: tidy {crowd(size, tidy):.1f} s, greedy {crowd(size, greedy):.1f} s")
'''

LIMITS = r'''
# Three limits that Postgres offers, tried on a real server.
import os
import threading
import time

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
setup = psycopg.connect(DSN, autocommit=True)
setup.execute("CREATE TABLE seat (id int PRIMARY KEY, guest text)")
setup.execute("INSERT INTO seat VALUES (1, NULL), (2, NULL)")


def attempt(name, conn, sql):
    start = time.perf_counter()
    try:
        conn.execute(sql)
        result = "done"
    except psycopg.Error as e:
        result = str(e).split("\n")[0]
        if not conn.closed:
            conn.rollback()
    print(f"{name:22s} {time.perf_counter() - start:.1f} s  {result}")


app = psycopg.connect(DSN)
app.execute("SET statement_timeout = '300ms'")
app.commit()
attempt("a slow query", app, "SELECT pg_sleep(10)")

forgetful = psycopg.connect(DSN)                              # opens a transaction and never ends it
forgetful.execute("SET idle_in_transaction_session_timeout = '1s'")
forgetful.commit()
forgetful.execute("UPDATE seat SET guest = 'Asha' WHERE id = 1")

app.execute("SET statement_timeout = '5s'")
app.execute("SET lock_timeout = '200ms'")
app.commit()
attempt("a row that is locked", app, "UPDATE seat SET guest = 'Ben' WHERE id = 1")
attempt("another row", app, "UPDATE seat SET guest = 'Ben' WHERE id = 2")
app.commit()

time.sleep(1.2)                                               # Postgres loses patience with the forgetful one
attempt("the forgetful session", forgetful, "SELECT 1")
attempt("the row, once more", app, "UPDATE seat SET guest = 'Ben' WHERE id = 1")
app.commit()
print("seat 1 belongs to", setup.execute("SELECT guest FROM seat WHERE id = 1").fetchone()[0])
'''

DRAIN = r'''
# A real server process gets a real SIGTERM while requests arrive. A second copy takes over.
# The client plays the load balancer, and hears of the stop only half a second later.
import http.client
import os
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))


class Work(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):
        time.sleep(0.2)                                       # every request takes 0.2 s
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


def serve(port, how):
    server = ThreadingHTTPServer(("127.0.0.1", port), Work)
    server.daemon_threads = False                             # threads may finish what they began

    def stop(signum, frame):
        if how == "at once":
            os._exit(1)                                       # gone, in the middle of everything
        time.sleep(0 if how == "finish" else 0)               # nothing to do here, see the thread below
        threading.Thread(target=leave).start()

    def leave():
        if how == "wait and finish":
            time.sleep(0.8)                                   # the news needs time to spread
        server.shutdown()                                     # no new requests from now on

    signal.signal(signal.SIGTERM, stop)
    server.serve_forever()
    server.server_close()                                     # waits for the running threads


if len(sys.argv) > 1:
    serve(int(sys.argv[1]), sys.argv[2])
    sys.exit()


def ask(port, results):
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        c.request("GET", "/")
        c.getresponse().read()
        results.append("served")
    except ConnectionRefusedError:
        results.append("refused")
    except (ConnectionResetError, http.client.HTTPException, TimeoutError):
        results.append("cut off")


for how in ("at once", "finish", "wait and finish"):
    old, new = (subprocess.Popen([sys.executable, __file__, str(p), how]) for p in (PORT, PORT + 3))
    time.sleep(0.7)
    results, people, start, told = [], [], time.perf_counter(), False
    while time.perf_counter() - start < 1.5:
        now = time.perf_counter() - start
        if now > 0.4 and not told:
            old.send_signal(signal.SIGTERM)
            told = True
        target = PORT if now < 0.9 else PORT + 3               # the balancer knows it 0.5 s after the signal
        t = threading.Thread(target=ask, args=(target, results))
        t.start()
        people.append(t)
        time.sleep(0.05)
    for t in people:
        t.join()
    old.wait(timeout=5)
    new.kill()
    new.wait()
    lost = len(results) - results.count("served")
    print(f"{how:16s} refused: {'some' if results.count('refused') else 'none'}, cut off: "
          f"{'some' if results.count('cut off') else 'none'}, all requests served: {lost == 0}")
'''
DRAIN = DRAIN.replace('''        time.sleep(0 if how == "finish" else 0)               # nothing to do here, see the thread below
''', '')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('layers', 'What is inside one service', f'''
<h3>The post office counter</h3>
<p>You bring a parcel to the post office. The woman at the counter reads your form, notices that the postcode is missing, and hands it back to you before the parcel has moved an inch. When the form is complete, she passes it to a colleague behind her who knows the rules: what may be sent abroad, how heavy a parcel may be, what it costs. He in turn does not walk into the cellar himself. He tells the storekeeper to put the parcel on a shelf, and only the storekeeper knows how the shelves are numbered. If the cellar is rebuilt next year, neither you nor the woman at the counter will notice.</p>
<p>A well built backend service is organised in exactly this way. Until now this course has drawn each service as one box with an arrow in front and a database behind it. In this chapter we open the box. The counter is the part that speaks to the outside world, usually called the <b>handler</b> or controller. The colleague with the rules is the <b>service layer</b>, where the business logic lives. The storekeeper is the <b>repository</b>, the only part that knows how things are stored. The comparison stops being true in one respect: in the post office these are three people who work at the same time, while in a program they are three pieces of code that run one after the other, in the same thread, for the same request.</p>
<h3>What happens without the walls</h3>
<p>Nobody begins with layers. You begin with one function that reads the request, asks the database and writes the answer, and for a small program this is perfectly fine. The trouble comes slowly. After a year the rule that nobody may buy more tickets than are left stands in the function for the website. The mobile app got its own function, into which somebody copied the rule. The nightly import of orders from partners has a third copy, and in that one the comparison is written the wrong way round. When the rule changes, you have to find all three. And if you want to test the rule, you must start a web server and a database, because the rule cannot be reached in any other way.</p>
<p>So we want the rule in one place that needs neither HTTP nor SQL. That is the whole idea, and everything else follows from it. If the rule may not know about HTTP, then somebody in front of it must translate the request into plain values and the result into a status code. If it may not know about SQL, then somebody behind it must translate its questions into queries. The rule in the middle is what your company is about. The two translators around it are technique, and technique changes more often than you think.</p>
<h3>Errors need translating too</h3>
<p>Beginners often get the way in right and forget the way back. Suppose that the database is unreachable. The driver raises an error with a name that only makes sense to people who know this driver. If that error travels all the way up to the customer, he reads a page of technical words, which helps attackers more than him. If the service layer catches it and returns the status code 503, then the rules suddenly know HTTP, and the nightly import, which has no status codes, is confused.</p>
<p>The clean way is that every layer speaks its own language about failure. The repository says that the storage is down. The service says that the tickets are sold out. Only the handler, which knows that it is talking to a browser, turns these words into 503 and 409. In the animation you can choose what goes wrong and follow the error from the layer that notices it to the layer that explains it.</p>
{viz('sdsvlayers')}
<p>Did you see that the order with the missing quantity never reached the service? The handler checks the form, which means whether the request can be understood at all, and it does so without disturbing anybody. Whether two tickets may be bought is a question about the meaning, and only the service can answer it. When people argue about where a check belongs, this difference settles most of the cases. If you could decide it from the text of the request alone, it belongs into the handler. If you need to know the state of the world, it belongs into the service.</p>
<h3>The same in code</h3>
<p>The next program has all three layers in about thirty lines. It sends four orders to a show with three tickets left and then one to a service whose database is down. It should prove two things: that the class with the rule contains no trace of HTTP or SQL, and that each kind of trouble comes out with its own status code.</p>
{run('layers')}
<p>The first order takes two of the three tickets and is answered with 201, which means created. The second asks for two again, one is left, and the service raises SoldOut. The handler turns this into 409, conflict, and adds the numbers. The third order has no quantity and gets 400 without any other layer having run. The fourth is content with one ticket and succeeds, so the failed attempts before it did no damage. The last line comes from a second service whose repository reports a broken database, and the customer reads a friendly sentence and the code 503.</p>
<p>Look at how the program broke the database. It simply handed the service a repository that pretends to be broken. No server had to be stopped. If the service had opened the connection itself, this test would have been impossible, and the next lesson is about this small trick, which turns out to be a large one.</p>
<h3>Where the walls go in real programs</h3>
<p>Layers may only talk downwards. The handler knows the service, the service knows the repository, and never the other way round. When a repository suddenly needs to know which user is logged in, the walls are beginning to crumble, and it is better to hand the user's number down as a plain value. Many teams go one step further and say that the service should not even know the class of the repository, only a description of what it can do, an interface. Then the arrows of knowledge all point to the rules in the middle. You will hear the names hexagonal architecture or ports and adapters for this. The description is the port, and Postgres is one adapter that fits into it.</p>
<p>Things that every request needs, whoever it is for, do not belong into any of the three. Checking who is calling, writing a line into the log, measuring the time and adding a request number are done by <b>middleware</b>, small functions that are wrapped around the handler like the layers of an onion. A request passes them on its way in and once more on its way out, and that is how one of them can measure how long everything inside took.</p>
<h3>What the walls cost, and when to do without</h3>
<p>Each layer adds files, names and a little copying of values from one shape into another. For a program with five pages and no rules this is ballast. You recognise it when most functions in the service layer consist of one line that calls the repository. Then leave the layer out, and add it on the day when the first real rule appears. There is no measurable cost in speed, because a function call takes some billionths of a second, and a single query takes about a million times as long.</p>
<p>A common misunderstanding is that layers must be separate programs. They are not machines and they do not talk over a network. They are folders and classes in one process, and pulling them apart into three services gives you all the trouble of the network and none of the benefits, as the chapter on microservices will show.</p>
<p>What to keep: the handler knows the language of the outside, the service knows the rules, the repository knows the storage, and every error is translated by the layer that understands both sides.</p>
''', kw=['layers', 'handler', 'controller', 'service layer', 'repository', 'middleware', 'hexagonal architecture', 'ports and adapters', 'status code', 'validation'])

K.lesson('inject', 'Hand me my tools: dependency injection', f'''
<h3>The surgeon does not run to the cupboard</h3>
<p>In an operating theatre the surgeon holds out her hand, and somebody puts the right instrument into it. She does not walk to the cupboard, does not know in which drawer the scalpels lie, and does not order new ones. That has been prepared by others before the operation began. One consequence is easily overlooked: a student can practise the same movements with a wooden scalpel on a dummy, because the surgeon only cares that what she is given has the shape she expects.</p>
<p>A piece of code that opens its own database connection, reads its own settings and asks the computer for the time is a surgeon who runs to the cupboard. <b>Dependency injection</b> is the grand name for not doing that. A class says in its constructor which tools it needs, and whoever builds the class hands them over. A dependency is simply such a tool, something that the class cannot work without. The comparison limps a little, since the instruments of a surgeon are handed over during the operation, while a class usually gets its tools once, when it is built, and keeps them.</p>
<h3>The hidden cupboard</h3>
<p>Take a class for orders that contains the line <code>pool = connect("db.internal")</code>. It looks harmless, and it creates three problems. You cannot test the class without a database that is called db.internal. You cannot see from the outside that the class needs a database, so you find out at night when it fails. And if ten classes contain this line, your program opens ten pools where one would do, which matters more than it seems, as the lesson on pools will show.</p>
<p>The same is true of quieter tools. A class that asks the computer for today's date cannot be tested on the 29th of February unless you wait for it. A class that rolls dice cannot be tested twice with the same result. Time and chance are tools as well, and a careful programmer lets somebody hand them over.</p>
<h3>Somebody must build it all</h3>
<p>If no class builds its own tools, all building moves to one place, which is usually the beginning of the main function. Its name in books is the <b>composition root</b>. There the settings are read first, then the pool is made from the settings, then the repository from the pool, then the service, then the handler. The order is not a matter of taste. A thing can only be built when everything it needs exists already, so you begin with what needs nothing.</p>
<p>In the animation you write down who needs whom, and the parts are built one by one. Watch the numbers above the boxes, and then try the third preset, in which orders and invoices need one another.</p>
{viz('sdsvwire')}
<p>In the first preset the clock and the settings were built first and the handler last, against the direction of the arrows. In the third one nothing could be built at all. Such a circle is no weakness of the technique. It is an honest message about the design: two classes that cannot live without each other are in truth one class, or they share something that belongs into a third one. A program that lets each class run to the cupboard hides such circles until they bite.</p>
<h3>By hand, and by a container</h3>
<p>For a service with ten classes, building by hand is about ten lines, and you can read them. When there are two hundred, people let a program do it. Such a program is called a <b>container</b>. It looks at the constructor of each class, sees what is needed, builds that first, and remembers what it has built. That sounds like magic, so the next listing contains a complete container, and it is seven lines long. The program first builds an order service by hand, then lets the container do it, and in the end it hands over a false clock.</p>
{run('container')}
<p>The first line is the result of building by hand. Then the container reports its work. We only asked for Orders, and it found out by itself that a pool and a clock are needed, that the pool needs the settings, and that it must therefore begin with Config. The sentence that comes out is the same in both cases, since the container does nothing that you could not do yourself. In the last line the same class runs on a Sunday, because we handed it a clock that always says Sunday. If you add a class Mail that needs the clock and ask the container for it as well, you will see that no second clock is built. It is found in the dictionary of finished things.</p>
<h3>How long does a tool live</h3>
<p>This dictionary raises a question that causes real accidents: who shares what with whom. Most tools exist once for the whole program, for example the pool and the settings. This is called a singleton. Others must exist once per request, such as the transaction or the identity of the caller. If a tool that lives for one request is kept by mistake inside a tool that lives for ever, then the second customer gets the identity of the first. No test with a single user will ever find this. So whenever you store something in a field of a shared object, ask yourself whether it belongs to the program or to this one customer, and hand over the second kind as an argument of the function.</p>
<p>Shared tools also have to be safe when many threads use them at once. A pool is made for this. A single database connection is not, and neither is a plain counter in most languages.</p>
<h3>The price of the magic</h3>
<p>A container moves errors from the time of writing to the time of starting. If nobody has registered a clock, the program begins and dies after two seconds with a long message about something you did not write. Starting gets slower as well, because hundreds of classes have to be examined. In Go and Rust most teams therefore build by hand and are happy with it, while in Java the container is so well made that nearly everybody uses it. Both are dependency injection. The idea is that tools are handed over, and the container is only one way to do the handing.</p>
{versus('Two ways to put a program together', ['', 'By hand in main', 'With a container'], [
    ['You can read the order of building', 'Yes, line by line', 'Only in a log'],
    ['A missing tool shows up', 'When you compile, or in your editor', 'At the start of the program'],
    ['Work for each new class', 'One more line', 'None, or one mark on the class'],
    ['Feels right for', 'Small and middle sized services', 'Large programs with hundreds of classes']],
    'Begin by hand. Take the container if your framework brings one, or when the building code itself becomes hard to read.')}
<p>Put into words, the choice is mostly made by your framework, and you should follow its habit, since the other people who read your code will expect it. What you should never do is to mix them by asking the container for a tool in the middle of a rule. Then the class runs to the cupboard again, only the cupboard has become larger.</p>
<h3>It is not about swapping the database</h3>
<p>Many explanations say that you inject a repository so that you can replace Postgres by another database later. In truth this happens perhaps once in the life of a service, and it is never as easy as the picture promises. The daily benefit is a different one. You can see what a class needs by reading one line, you can test a rule in a thousandth of a second, and you can make the database fail on command. The program in the last lesson did exactly that.</p>
<p>So let every class say what it needs, build everything in one place from the bottom up, and be suspicious of anything that fetches its own tools.</p>
''', kw=['dependency injection', 'constructor', 'composition root', 'container', 'singleton', 'request scope', 'circular dependency', 'testability', 'inversion of control'])

K.lesson('config', 'Settings: the same program in every place', f'''
<h3>One recipe, many kitchens</h3>
<p>A chain of bakeries uses one recipe for its bread. In the mountains the oven must be a little hotter, in one town the flour comes from another mill, and each shop has its own key for the back door. Nobody prints a separate recipe for each shop. The recipe is the same everywhere, and next to every oven hangs a card with the few things that differ here. The key, of course, does not hang on the card. It is in the pocket of the person who opens the shop.</p>
<p>The recipe is your code, and the card is the <b>configuration</b>, everything that is likely to differ from one place to another: the address of the database, the size of the pool, how long to wait for the payment service. The places are your own laptop, the test environment and production. The key is a <b>secret</b>, such as a password, and it needs special care. In one point software is stricter than bread. A baker can taste that something is wrong. A service with the wrong address in its settings may run for hours and write the orders of real customers into the test database.</p>
<h3>Why it must not be in the code</h3>
<p>The simplest way is to write the address into the code. Then the program that you tested is not the program that you release, because somebody changes a line in between, and that line was never tested. The next idea is a file for each place, test.json and production.json, both kept with the code. That is better, until somebody writes the password into it. Code is copied to every laptop, to the build machine and to the backup, and it keeps its history for ever, so a password that was in there for one minute must be treated as stolen.</p>
<p>A widely used text from the people at Heroku, the twelve factor app, offers a simple test: could you publish your code this very moment without giving away any password? If yes, the settings are properly separated. Their advice is to put them into <b>environment variables</b>, which are named values that the operating system hands to a program when it starts. Every language can read them, and nobody checks them into the code by accident.</p>
<p>The same text warns against bundling settings into groups with names. You begin with test and production, then comes staging, then Ben's own copy for a demonstration, and each needs a full set of values. If each value is set on its own, a new place is just another set of values and needs no change in the code. This is also why a line such as <code>if environment == "production"</code> should make you suspicious. It means that the branch for production has never run anywhere else.</p>
<h3>Fail at the door, not at midnight</h3>
<p>Settings come as text, and people make typing errors. If the program reads the timeout of the payment service only when the first customer pays, a typing error in it becomes an accident at an hour that you did not choose. So read all settings once, at the very beginning, turn them into proper values, check them, and refuse to start if anything is wrong. A service that does not start is a small problem, since the old version is still running and the release simply stops.</p>
<p>The program loads the settings of two places. In the second one, somebody has typed the letter O in place of a zero, forgot the address of the database and set a timeout of 0. Before you run it, think about which of the three mistakes you would like to be told about.</p>
{run('settings')}
<p>The first place starts, and it prints the settings it is using, with the address hidden, because it contains the password. Printing them at the start has saved many hours of searching, as the most common question in a strange situation is which values the service is really running with. PAYMENT_TIMEOUT_MS was not set at all, so the default of 800 is used.</p>
<p>The second place does not start, and it reports all three mistakes in one go. A loader that stops at the first one would make you release three times. Look at the second message with its quotation marks. Without them you would read 20 and wonder what is wrong with it. If you replace the letter by a zero, only two messages remain.</p>
<h3>Which value wins</h3>
<p>Most frameworks read settings from several sources and have a fixed order in which one beats the other. Typically a default in the code is beaten by a file, the file by an environment variable, and the variable by an argument on the command line. The rule behind it is that the closer a source is to the running program, the stronger it is. Learn the order of your framework by heart, because a forgotten variable that silently beats your carefully edited file is a classic among the lost afternoons.</p>
{cfg('A pod gets its settings from outside (Kubernetes)', '''
apiVersion: v1
kind: Pod
metadata:
  name: orders
spec:
  containers:
    - name: orders
      image: registry.example/orders:4f2a9c1
      env:
        - name: POOL_SIZE
          value: "10"
        - name: PAYMENT_TIMEOUT_MS
          value: "800"
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: orders-db
              key: url
''', {9: 'The same image runs in every place. Its name contains the version of the code and nothing about the place.', 11: 'Ordinary settings may be read by everybody in the team.', 15: 'The secret is only named here. Its value is stored elsewhere and handed in at the start.'}, lang='yaml')}
<h3>Secrets, and settings that change while you run</h3>
<p>An environment variable is visible to everyone who may look into the running process, and crash reports like to print all of them. For passwords many companies therefore use a secret store, a separate service that hands out the value to the right program and writes down who asked. The better ones hand out passwords that expire after some hours, and then the program must be able to fetch a new one without a restart.</p>
<p>That leads to the last kind. Some switches should work while the program runs, for example turning off a feature that causes trouble. These come from a service that the program asks every few seconds. They are powerful and dangerous for the same reason: a changed value reaches every machine at once and has usually not been tested by anybody. A change of settings is a release, and it should go out in small steps like one. A later chapter on safe releases tells of several large outages that began precisely here.</p>
{field('settings', [
    ['It works on my computer and not in the test environment', 'Print the settings in both places, with the secrets hidden, and compare the two texts'],
    ['A password was committed to the code', 'Change the password first. Removing it from the history comes second and does not help alone'],
    ['A new setting is missing in one of nine places', 'The service refuses to start there, and the release stops. That is the good case'],
    ['A flag that nobody remembers', 'Give every switch an owner and a date on which it will be removed']])}
<h3>More settings do not make a program more flexible</h3>
<p>It is tempting to make everything adjustable, to be prepared. But each switch doubles the number of programs that you own, since every combination may behave differently, and nobody tests them all. Ten switches with two positions make 1,024 programs. Make adjustable what really differs between two places today, and leave the rest in the code, where it is tested and has a history.</p>
<p>The short version: one program for all places, the differences outside, the secrets apart, and everything checked before the first customer comes in.</p>
''', kw=['configuration', 'twelve factor', 'environment variables', 'secrets', 'secret store', 'validation at startup', 'feature flags', 'defaults', 'precedence'])

K.lesson('pools', 'Connection pools: a few telephones for everybody', f'''
<h3>Two telephones in the office</h3>
<p>An office has forty people and two telephones. That sounds like too few, until you notice that each call lasts two minutes and that most people are writing letters. Then a clerk buys a coffee, takes a telephone with him, and holds it under his arm while he waits in the queue of the canteen. Suddenly half of the office cannot call anybody. The boss considers buying ten more telephones. It would be cheaper to ask the man to put it back while he drinks his coffee.</p>
<p>The telephones are connections to the database, and the shelf on which they lie is the <b>connection pool</b>. A request takes a connection, asks its question, and puts it back for the next one. The coffee is anything slow that a request does while it still holds a connection. The comparison hides one thing. A telephone that lies on the shelf costs nothing, while an open connection costs the database memory even when nobody speaks.</p>
<h3>Why connections are kept</h3>
<p>Opening a connection is a surprising amount of work. There is a round trip for TCP, then several more for encryption and the password, and then Postgres starts a whole new process of the operating system for this one guest. The question itself, a lookup with an index, may need less time than all this politeness. So we open some connections at the start and use them again and again.</p>
<p>That answers why there is a pool. The harder question is how large it should be, and here intuition leads almost everybody astray.</p>
<h3>Count the hands, not the guests</h3>
<p>Remember Little's law from the chapter on numbers: the number of things in progress is the number that arrive per second, multiplied by the time that each one stays. A service answers 200 requests per second, and each holds a connection for 20 ms. Then 200 × 0.02 = 4 connections are busy on average. Not 200, but 4. Give it some room for uneven arrivals and take 10.</p>
{fx('Connections in use', '<p>connections busy = requests per second × seconds that each one holds a connection</p>', 'You can halve the result in two ways: with half of the traffic, or by holding each connection half as long. Only the second one is in your hands.', key=True)}
<p>From the side of the database the number is limited as well. A database with 4 processor cores can truly work on about 4 questions at a time, plus a few more that wait for the disk. The people behind the PostgreSQL project give a rule for the beginning: twice the number of cores, plus the number of disks that really turn. For 4 cores and one disk this is 9. Beyond that, further connections do not add work. They add switching between tasks, and everything gets slower. The authors of the well known Java pool HikariCP put it in a sentence that is worth remembering: you want a small pool that is full, with threads waiting in front of it.</p>
<h3>Play with the shelf</h3>
<p>In the animation eight requests arrive, and each needs a connection for 40 ms. Begin with two connections and look at the orange bars, which show who waits. Then compare the two cures, twice as many connections in the second preset and a shorter hold in the third.</p>
{viz('sdsvpool')}
<p>With two connections and 40 ms, two requests lost their patience and gave up. Four connections brought the longest wait down to 20 ms. But with the old number of connections and a hold of only 10 ms nobody waited at all. That third preset is the one to remember. The time that a connection is held counts just as much as the number of connections, and it is usually full of coffee.</p>
<h3>Measure it on a real Postgres</h3>
<p>The next program first compares 100 queries over new connections with 100 over a kept one. Then it lets 60 requests arrive at the same moment. Each does a query of 20 ms and talks to another service for 80 ms. The tidy version gives the connection back before the talk, and the greedy one keeps it until the end.</p>
{real('pool', POOL, at(POOL, ('self.free.get(timeout', 'Whoever finds the shelf empty waits here. Without a limit it would wait for ever.'), ('finally:', 'The connection must go back, whatever happened. A connection that never returns is called a leak.'), ('pool.run(query)', 'Tidy: the query, then the connection goes back.'), ('# talk to another service', 'The slow talk happens without a connection.'), ('def both(conn)', 'Greedy: query and talk both happen while the connection is held.')), needs=('pg',), why='It opens some dozens of connections to a real Postgres.')}
<p>The first line says that new connections made the job more than ten times slower, on a machine where the database sits next door and no encryption is used. Across a network the difference is greater. In the rows below, look at the pool of 6. The tidy requests are all done after 0.3 seconds, the greedy ones after 1.0. The greedy version needs a pool of 20 to be as fast as the tidy one is with 6. A team that only sees the slow service would raise the number to 20, and the database would have to carry it.</p>
<p>You can check the figures by hand. A greedy request holds its connection for 100 ms, so 6 connections finish 60 requests in 60 ÷ 6 × 0.1 = 1.0 seconds. A tidy one holds it for 20 ms, which gives 60 ÷ 6 × 0.02 = 0.2 seconds, plus the talk of the last one, 0.08. If you change the talk to 200 ms, the tidy column grows by about a tenth of a second, and the greedy one more than doubles.</p>
<h3>Three ways to hurt yourself</h3>
<p>The first is a leak. A function takes a connection, an error occurs, and the line that gives it back is never reached. After ten such errors the pool of ten is empty for ever, and the service stands still although the database is idle. The cure is a construct that always gives back, such as finally or with.</p>
<p>The second is more subtle. A request holds one connection and asks for a second one, perhaps because a helper function opens its own transaction. If ten requests do this at the same time with a pool of ten, each holds one and waits for another that will never come free. This is a deadlock inside your own pool. HikariCP gives a formula for the smallest pool in which it cannot happen: threads × (connections for each − 1) + 1. With 8 threads and 3 connections each, that is 8 × 2 + 1 = 17. The better cure is to need only one.</p>
<p>The third appears when the service grows. Each copy of the service has a pool of its own. Ten connections are modest, and with 40 copies they are 400 on the database. Every time you add copies because of heavy traffic, you add connections as well, and one day the database refuses. We met the answer, a shared pool such as PgBouncer in front of the database, in the chapter on databases at scale.</p>
<h3>The same law for threads: Kinesis, November 2020</h3>
<p>Connections are not the only things of which there is a limited number. Every operating system has a limit for threads, for open files and for ports, and such limits stay invisible until the day on which one is reached.</p>
{story('Amazon Kinesis stops in Northern Virginia', '25 November 2020', 'The front servers of Kinesis each kept one thread for every other front server. Early in the morning, engineers added a small amount of capacity. With the new servers, every single machine in the fleet needed more threads than the operating system was configured to allow. From then on they could not build the map that tells them where data belongs. It took until 9:39 in the morning to confirm the cause, and since servers could only be brought back at a rate of a few hundred per hour, full recovery took until 10:23 in the evening. Many other AWS services that rely on Kinesis suffered with it. Among the measures afterwards were larger and fewer servers, alarms for the use of threads, and a division of the fleet into cells.', 'https://aws.amazon.com/message/11201/')}
<p>The lesson is in the shape of the number. If every machine holds something for every other machine, then adding one machine raises the need of all of them. So put a graph on every limited thing in your service, how many are used and how many there may be, and let it warn you at 80 percent. For a pool there is an even better signal, the time that requests wait for a connection. It rises long before anything fails.</p>
{note('When the pool is empty, first ask how long the connections are held, and by whom. Only then ask whether the number is too small.', 'tip')}
<p>A pool is not made faster by making it larger. It protects the database by letting the crowd wait outside, and it serves you best when everybody holds what he takes for as short a time as possible.</p>
''', kw=['connection pool', 'Little\u2019s law', 'HikariCP', 'pool size', 'connection leak', 'deadlock', 'PgBouncer', 'thread limit', 'Kinesis', 'saturation'])

K.lesson('limits', 'Nothing may wait for ever', f'''
<h3>The key in the lock</h3>
<p>In a house with ten flats there is one laundry room. Somebody goes in, locks the door from the inside, sits down, and falls asleep. Nine families stand in front of the door with their baskets. The first one waits, because the washing will surely be done in a minute. The second waits because the first one waits. If the door had a timer that opened it after an hour, there would be some annoyance and no disaster.</p>
<p>In a service many things are such rooms: an answer from the network, a connection from the pool, a row in the database that somebody has locked. For each of them there must be a timer. You know from the chapter on partial failure why the waiting time for a remote answer has to be a guess based on measurements. Here we look at the practical side, namely that a single request passes at least five different places where it can wait, and that each place needs a limit of its own. The picture is imperfect only in that the sleeper in the laundry is a person whom you could wake by knocking.</p>
<h3>Five waits in one request</h3>
<p>Follow one order. It needs a connection from the pool, and there may be none, so the first limit is the time to wait for the pool. The query reaches the database, and a row that it wants to change may be locked by another transaction, which calls for a limit on waiting for locks. Then the query itself may be slow because an index is missing, and that needs a limit on the statement. Then the service calls the payment provider. Reaching the other computer is one wait, usually over in a few thousandths of a second, and waiting for the answer is another one that takes much longer. They deserve different limits. If you cannot reach a machine within 300 ms, it is almost certainly not there, while an answer may well take a second.</p>
<p>What makes this dangerous is that the defaults are of no use. Many libraries wait for ever unless you say otherwise. Postgres sets neither a limit for statements nor one for locks. So the healthy looking service that you wrote last week has perhaps five places where it can stand still for ever, and you find out on the day when another system has a bad hour.</p>
<h3>Try the limits of Postgres</h3>
<p>The program sets three limits and then breaks each rule on purpose. First comes a query that would run for ten seconds. Then a forgetful colleague opens a transaction, changes the row of seat 1, and never finishes, while we try to change the same row. At the end we see what becomes of the forgetful one.</p>
{pg('limits', LIMITS, at(LIMITS, ("SET statement_timeout = '300ms'", 'No statement of this connection may run longer than 0.3 seconds.'), ('SET idle_in_transaction_session_timeout', 'Whoever begins a transaction and then does nothing for a second is thrown out.'), ("UPDATE seat SET guest = 'Asha'", 'The row is locked from here on, and no commit follows.'), ("SET lock_timeout", 'We are willing to wait 0.2 seconds for a lock, and no longer.'), ('the forgetful session', 'The sleeper wakes up and wants to go on.')), why='It needs a Postgres in which it may create a table.')}
<p>The slow query was stopped after 0.3 seconds, and the message says why. The change of seat 1 waited 0.2 seconds for the lock and then gave up. Notice how different this is from a failure of the database. The next line shows that seat 2 can be changed at once. Then Postgres lost patience with the forgetful session and closed it, which also undid its unfinished change. After that the row is free, our update goes through, and the seat belongs to Ben. If you remove the line with idle_in_transaction_session_timeout, the last attempt fails again after 0.2 seconds, and it would do so all night.</p>
<h3>The order of the limits</h3>
<p>The limits must fit into each other like boxes. Think of the outermost one first, how long the customer waits, and let everything inside be shorter. If the web server gives up on a request after 2 seconds, a statement timeout of 5 seconds means that the database works for three seconds for somebody who has already read an error page.</p>
{steps('Limits for an order that must be answered in 2 seconds', [
    'The browser or the gateway waits 2,000 ms. That is the outer box.',
    'The service gives itself 1,800 ms in all, so that it can still send a proper error message.',
    'Waiting for a connection from the pool: 200 ms. If none is free by then, the service is overloaded, and it is better to say so.',
    'Waiting for a lock: 200 ms. A single statement: 500 ms. A normal one needs 5.',
    'Reaching the payment service: 300 ms. Waiting for its answer: 800 ms, because measurements show that 99.9 percent of its answers arrive within 600.',
    'Added up in the worst case these are 200 + 200 + 500 + 300 + 800 = 2,000 ms, which is more than 1,800. That is why a good service also keeps an eye on the time that is left, and the next chapter shows how.'])}
<h3>What to do when the time is up</h3>
<p>A limit without a plan is only half of the work. When it strikes, there are three honest answers. If the thing was not essential, leave it out and show the page without the recommendations. If it is safe to repeat, try once more, but remember that a request that changes something needs a key for that, as the chapter on delivery explains. Otherwise tell the caller clearly that it did not work, with the status code 503 or 504, and do it quickly. What you must not do is to treat a silent payment service as a refusal, since the money may have moved.</p>
<p>And write down which limit it was. A log line that says timeout is nearly worthless. A line that says no free connection after 200 ms, 10 of 10 in use, tells you where to look.</p>
{table(['Where a request waits', 'What usually stands behind a long wait', 'A first value'], [
    ['For a connection from the pool', 'Connections are held too long', '100 to 500 ms'],
    ['For a lock in the database', 'Another transaction is long or forgotten', '100 to 500 ms'],
    ['For a statement', 'A missing index, too many rows', 'Ten times the usual time'],
    ['To reach another service', 'The machine or the network is gone', '100 to 500 ms'],
    ['For the answer of another service', 'The other service is busy', 'A little above its 99.9th percentile']])}
<p>These numbers are starting points of ours and no laws. In words: be strict where a normal wait is almost zero, so with pools, locks and connecting, and be patient only where real work is being done. After a week, look at the graphs and correct them.</p>
<h3>The other direction</h3>
<p>Waiting is not only something that you do. Others can make you wait as well. A client that sends its request one byte per second holds a place in your server for hours, and a few thousand of them close your shop without any effort. So a server also needs limits for the time in which a request must have arrived, for the size of a body, and for how long an idle connection may stay open. In most setups the proxy in front takes care of this, but check that it really does.</p>
<h3>Does a limit not lose good work</h3>
<p>People hesitate to set limits because a slow query might have finished after all. Ask who would have been there to read the answer. A report that needs ten minutes has its place, but this place is a queue with its own workers, its own connections and its own generous limits, and not the path on which customers are standing. When each kind of work has limits that fit it, nothing useful is lost.</p>
<p>Give every wait an end, let the inner ends come before the outer ones, and say in the log which one it was.</p>
''', kw=['timeout', 'statement_timeout', 'lock_timeout', 'idle in transaction', 'connect timeout', 'read timeout', 'pool timeout', 'slow client', 'locks', 'limits'])

K.lesson('life', 'Being born, being examined and leaving politely', f'''
<h3>A shop opens and closes</h3>
<p>In the morning the baker is in the shop an hour before the first customer. The light is on, but the door is still locked, because the oven is not hot yet. In the evening he does not throw out the people who are still inside. He turns the sign on the door, serves those who are in the shop, and only then switches off the light. In between, an inspector passes by and looks through the window to see whether somebody is there at all.</p>
<p>A copy of a service lives in the same way, only that it is born and buried many times a day, with every release, every move to another machine and every change in the traffic. Three questions follow from this. When may it get its first customer, how does anybody notice that it is ill, and how does it leave without hurting anyone? The baker decides all this himself. For a service it is decided by a program that runs many services, in most companies Kubernetes, and this program can only ask questions from outside. A later chapter explains it properly. For now it is enough that it starts copies of your program, asks them how they are, and stops them.</p>
<h3>Three questions that are easily confused</h3>
<p>These questions are called <b>probes</b>, and usually they are small web requests that your service answers. The <b>startup</b> probe asks whether you have finished starting. The <b>readiness</b> probe asks whether you can serve customers at this moment. If the answer is no, no new customers are sent, and nothing else happens. The <b>liveness</b> probe asks whether you are still alive, and a repeated no has a drastic consequence: your process is killed and started again.</p>
<p>So the difference is not in the question but in what follows from it. Readiness means please leave me in peace for a moment. Liveness means only a restart can help me. That is true for a program that is caught in an endless loop or in a deadlock. It is not true for a program whose database is away. And with this we come to a mistake that has turned many small disturbances into large ones.</p>
<h3>The zealous doctor</h3>
<p>It seems natural to let the liveness probe check everything that matters, and the database matters. In the animation the database is away for 30 seconds. Play it first with the probe that asks the database as well, and count the seconds without orders. Then take the hook away.</p>
{viz('sdsvprobe')}
<p>In both runs the database was away for the same 30 seconds. With the careful looking probe the service was unable to take orders for 50 seconds, since all copies were restarted at the same time and had to start from nothing, after the database had long been healthy. In real life it is worse. Copies that have just started have empty caches and all open their connections at the same moment, so the weak database gets the largest crowd of the day. The documentation of Kubernetes warns with good reason that wrongly built liveness probes can lead to cascading failures.</p>
<p>The rule is simple. The liveness probe answers with a plain yes and looks at nothing outside its own process. The readiness probe may check things that belong to this copy alone, for example whether its start is complete. Be careful even there with things that are shared by all. If the database is away and all copies report that they are not ready, then nobody is left to show the customers a friendly page. Many load balancers know this trap and send traffic to everybody when nobody seems healthy, which is called failing open.</p>
<p>There is an opposite mistake as well. An engineer at Amazon tells how one of his web servers had a fault that made it answer every request with an empty error page. It did so very quickly, much faster than its healthy neighbours, and therefore the load balancer sent it more and more customers. The simple check said that all was well. So besides the probes you need somebody who compares the copies with one another and notices when one of them behaves differently. The chapter on load balancing called this outlier detection.</p>
<h3>Leaving without breaking anything</h3>
<p>When a copy has to go, it receives a signal that is called SIGTERM. It means: please come to an end. After a period of grace, 30 seconds unless you say otherwise, a second signal follows that no program can ignore, and the process is gone. What your program does in between is up to you. Many programs do nothing special and end at once. The requests they were working on are torn in two.</p>
<p>So a good program stops accepting new requests, finishes the ones it has, and ends then. That sounds complete, and yet something is missing. The news that this copy is leaving has to travel to all load balancers, and this happens at the same time as the signal and not before it. For a moment there are still customers on their way to a door that has just been closed. The animation shows this moment with exaggerated length.</p>
{viz('sdsvdrain')}
<p>In the second preset the program did what most instructions recommend. It finished everything it had begun, and still three customers were refused, because they were sent by somebody who had not heard the news. Only the third preset loses nobody. The copy goes on serving for some seconds as if nothing had happened, then it closes the door, and then it finishes. It looks paradoxical that the right reaction to the signal is to ignore it for a while.</p>
<h3>With real processes and real signals</h3>
<p>The program starts two copies of a real server and sends 20 requests per second, each of which takes 0.2 seconds. After 0.4 seconds the first copy gets a real SIGTERM. Our load balancer hears of it half a second later. We do this with the three behaviours.</p>
{real('drain', DRAIN, at(DRAIN, ('os._exit(1)', 'The careless way: the process ends in the middle of its sentences.'), ('def leave', 'Leaving happens in a thread of its own, so that the server can go on meanwhile.'), ('time.sleep(0.8)', 'Keep serving until the news has reached everyone.'), ('server.shutdown()', 'The door closes. Requests that are inside go on.'), ('server.server_close()', 'Waits for the threads that still work, and then the program ends.'), ('target = PORT if now < 0.9', 'The balancer sends to the old copy until 0.9 seconds, although the signal came at 0.4.')), needs=('http',), why='It starts server processes and sends them signals, which works like this on Linux and macOS.')}
<p>The first behaviour causes both kinds of damage. Requests in progress are cut off, and those that arrive later are refused. The second finishes the requests that its threads have begun, and still some are refused in the half second in which the balancer does not know. Now and then one is even cut off, which surprises most people. It needs a request that arrives at the very moment the door closes, so your own run may show none. When a client connects, the operating system lets it into the backlog, the waiting line that you know from the first chapter, before the program has seen it. When the program closes its door, everybody who stands in that line is sent away. The third one served every request. If you reduce its pause from 0.8 to 0.2 seconds, refusals appear again, because the pause must be longer than the news needs.</p>
<p>In Kubernetes you write this pause as a preStop hook, a small command that runs before the signal is sent. A pause of 5 to 10 seconds is common. Then add the time of your longest request and make sure that the sum fits into the period of grace.</p>
{cfg('Probes and a polite end (Kubernetes)', '''
spec:
  terminationGracePeriodSeconds: 40
  containers:
    - name: orders
      image: registry.example/orders:4f2a9c1
      startupProbe:
        httpGet: {path: /started, port: 8080}
        periodSeconds: 2
        failureThreshold: 60
      livenessProbe:
        httpGet: {path: /alive, port: 8080}
        periodSeconds: 10
        failureThreshold: 3
      readinessProbe:
        httpGet: {path: /ready, port: 8080}
        periodSeconds: 5
      lifecycle:
        preStop:
          exec: {command: ["sleep", "8"]}
''', {2: '8 seconds of pause, up to 25 for the last requests, and a little room.', 9: '60 tries, 2 seconds apart: the start may take up to two minutes, and only then does the liveness probe begin.', 11: 'Answers yes without looking at anything else.', 14: 'Answers no while the copy is not able to serve.', 19: 'The pause in which the news spreads.'}, lang='yaml')}
<h3>What to do at the end besides requests</h3>
<p>Web requests are not everything that a service has in its hands. A worker that reads from a queue should stop taking new messages, finish the current one, and leave the others to its colleagues, which works because a message without confirmation comes back. Data that waits in memory to be sent, for example the last log lines, has to be sent. The connections to the database are closed last, since everything before may still need them. The order is the opposite of the one in which things were built, which you know from the lesson on dependency injection.</p>
<h3>You cannot rely on politeness</h3>
<p>All this is for planned ends. Machines also lose their power, and then there is no signal and no grace. Therefore nothing important may depend on the polite farewell. A program that only saves its data when it is told to stop will lose data one day. If you design it so that a sudden death is safe, then a polite end is only a kindness towards the customers who are just being served. Some teams test this by killing a copy every day, and the last chapter of this part returns to that idea.</p>
<p>So look only at yourself when you are asked whether you are alive, keep serving until nobody is sent any more, and be ready to die without a warning all the same.</p>
''', kw=['liveness probe', 'readiness probe', 'startup probe', 'graceful shutdown', 'SIGTERM', 'SIGKILL', 'preStop', 'connection draining', 'fail open', 'cascading failure'])

K.lesson('map', 'The same parts in your framework', f'''
<h3>Every car has a brake</h3>
<p>If you have learned to drive in one car, you can drive another. You look for the light switch for a minute, and you know that there must be one. A web framework is like the cockpit of a car. The instruments are the ones of this chapter, and only their places and names differ. Somebody who learns a framework without this map learns where the levers are and not what they do. You now know what they do, so this last lesson tells you where to find them.</p>
<p>The comparison has a limit that matters when you choose. Cars differ little in what they do for you. Frameworks differ a lot in how much they decide. Some bring a finished answer to nearly every question of this chapter, and others give you a router and wish you good luck. Neither is better in itself. In the first kind you must learn the answers of the framework, in the second you must know the questions yourself.</p>
<h3>Five families</h3>
<p><b>Java with Spring Boot</b> decides the most. Classes are marked as controller, service or repository, and a container builds them and hands them to one another. Settings, a connection pool, health pages and a graceful end are there from the first day, and your work consists of adjusting them. The danger is that things happen which nobody in the team can explain any more. When you read those chapters, look for the parts of this one and ask of every annotation which of the jobs it does.</p>
<p><b>JavaScript</b> offers both extremes. Express gives you routes and middleware and nothing else, so layers, wiring, settings and the polite end are your own work. NestJS builds on top of such a server and adds modules and a container that resembles the one of Spring. One thing is special to the whole family. A Node process runs your code in a single thread, so a pool protects the database, while the thread itself is protected only by never keeping it busy for long.</p>
<p><b>Python</b> has FastAPI, which hands over tools per request with a function named Depends and has one place, the lifespan, for what happens at the start and at the end. Django comes from another tradition. It brings its own way to the database, its own administration pages and its own settings file, and it puts much of the logic close to the models. There the layer with the rules is something that you add on purpose when the project grows.</p>
<p><b>Go with Gin</b> and <b>Rust with Axum</b> stand on the side of few decisions. Both give you routing and middleware, and both leave the putting together to your main function, which is the way by hand from the second lesson. Limits and a graceful end are a few lines that you write yourself. In exchange you can read the whole life of the service from top to bottom in one file.</p>
<h3>Where each job is done</h3>
<p>The table lists the jobs of this chapter and, for each language, the chapter on this site that shows how it is done there. These chapters are in the subjects of their languages, in the parts about backend frameworks, and some of them are being added step by step. You do not need them to go on with system design. Read those of the one language that you use at work.</p>
{table(['Job', 'Java: Spring Boot', 'JavaScript: Express, NestJS', 'Python: FastAPI, Django', 'Go: Gin', 'Rust: Axum'], [
    ['Handlers and checking the form', 'REST controllers. Validation and errors', 'Express 5 properly. Request lifecycle', 'A real FastAPI project', 'Gin: routing, binding, validation', 'Extractors, state, errors, layers'],
    ['Handing over the tools', 'Beans, DI and proxies', 'Modules, controllers, providers', 'A real FastAPI project', 'By hand in main', 'State, in the same chapter'],
    ['Settings', 'Config and telemetry', 'Contracts and config', 'A real FastAPI project. Django 6 in production', 'Operate', 'Ship'],
    ['Database and pool', 'Data with JPA and JdbcClient. Ship and tune', 'Express with Postgres. Data', 'SQLAlchemy 2.1 and Alembic', 'The data layer', 'sqlx with Postgres'],
    ['Limits for calls to others', 'Calling others safely', 'By hand, with the rules of this chapter', 'By hand, with the rules of this chapter', 'By hand, with a context', 'Extractors, state, errors, layers'],
    ['Health and a polite end', 'Config and telemetry. Ship and tune', 'Production Express. Operate and upgrade', 'Logs, metrics, traces. Serve and tune', 'Operate', 'Ship'],
    ['Tests', 'Testing', 'Testing', 'Tests on a real database', 'Testing services', 'Testing']])}
<p>In words: for the handler and the tools, open the first or second chapter of your track. For settings, health and the polite end, go to its last chapters, because all five tracks treat them as part of shipping. The row about limits is the thinnest one, and this is typical. Hardly any framework protects your outgoing calls unless you ask for it, so take the five waits of the lesson before last with you, whatever you use.</p>
{see('java', 'java-spring-di', 'Spring Boot: beans, dependency injection and proxies', 'What the container of Spring does with the ideas of this chapter.')}
{see('javascript', 'js-express', 'Express 5 properly', 'Middleware, routers and errors in the smallest of the frameworks.')}
{see('python', 'py-fastapi', 'FastAPI', 'Typed handlers, checked input and tools that are handed over with Depends.')}
{see('golang', 'go-gin', 'Gin', 'Routing, binding and errors in Go, with the wiring done by hand.')}
{see('rust', 'rs-axum-app', 'A production Axum app', 'Extractors, shared state and layers in Rust.')}
<h3>An inspection for any service</h3>
<p>Because the parts are the same everywhere, one list of questions fits every service, also one that you have never seen, in a language that you hardly know. Try it on a service at your work. It takes an hour, and it is a good way to make an impression in the first week of a new job.</p>
{tmpl('One hour with an unknown service', '''
SERVICE:                         LANGUAGE AND FRAMEWORK:

LAYERS     Where is the most important rule of the business? Can it be tested without HTTP and SQL?
TOOLS      Where is everything put together? Does any class open its own connection?
SETTINGS   Which settings are there? Does the service refuse to start with a wrong one? Where are the secrets?
POOLS      How many connections for each copy, times how many copies? What does the database allow?
           Is a connection held while another service is called?
LIMITS     Pool ... ms, lock ... ms, statement ... ms, connect ... ms, answer ... ms, whole request ... ms
           Do the inner ones end before the outer one?
PROBES     What does the liveness probe check? Would a restart really help in each case?
LEAVING    What happens after SIGTERM? How long is the pause? Is the longest request shorter than the grace?
SUDDEN END What would be lost if the power failed now?
''')}
{lab('Inspect the server from chapter 1', '<p>Take the hello server of the first chapter and turn it into a small production service. 1. Read the port from a setting and refuse to start when it is not a number. 2. Add the pages /alive and /ready, and let /ready answer 503 during the first five seconds. 3. Catch SIGTERM, go on for three seconds, then close the door and finish. 4. In one terminal run <code>while true; do curl -s -o /dev/null -w "%{{http_code}}\\n" http://127.0.0.1:8080/; done</code>, and in another send the signal with <code>kill &lt;number of the process&gt;</code>. Count what is not 200. On Windows use WSL for the last step, because its processes know the signals of Linux.</p>')}
<h3>A framework does not make a service ready for production</h3>
<p>It is easy to believe that a well known framework takes care of all this by itself. It gives you the instruments, but it cannot know how long your payment service usually needs, how many connections your database can bear, or whether a restart would help. Those numbers and decisions are yours. Two services on the same framework can differ like day and night, and the difference lies in the answers to the questions above.</p>
<p>Learn the jobs once, and look up the levers whenever you change the car.</p>
{ladder(
    '<p>A service is like a post office. One person speaks with the customer, one knows the rules, one knows the shelves.</p>',
    '<p>Handler, service and repository are separate, tools are handed over in the constructor, settings come from the environment, and a pool keeps some connections open.</p>',
    '<p>Pool sizes follow from Little\u2019s law and the cores of the database. Every wait has a limit that fits into the next larger one. Liveness looks only at the process, and leaving takes three steps: go on, close, finish.</p>',
    '<p>All limited things are graphed, needs that grow with the size of the fleet are treated as a danger, shared failures never trigger restarts, and the design survives a sudden death, so that politeness is only a courtesy.</p>')}
{grow('Name the three layers of a small program you know.', 'Work out the pool size of a service from its traffic and check the hold time.', 'Do the one hour inspection on a real service and fix the most dangerous finding.')}
''', kw=['framework', 'Spring Boot', 'NestJS', 'Express', 'FastAPI', 'Django', 'Gin', 'Axum', 'checklist', 'production readiness'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Layers</b>: the handler speaks HTTP, the service knows the rules, the repository knows the storage. Each translates errors into its own words.',
    '<b>Dependency injection</b>: a class says what it needs, and one place builds everything from the bottom up, by hand or with a container.',
    '<b>Settings</b> live outside the code, are checked before the first request, and secrets are kept apart.',
    '<b>Pools</b>: busy connections = requests per second × time held. Shorten the hold before you enlarge the pool.',
    '<b>Limits</b>: pool, lock, statement, connecting and answering each need one, and the inner ones end first.',
    '<b>Life</b>: liveness asks only whether a restart would help. On SIGTERM go on serving, then close, then finish.'],
    'Next: resilience, what one service does so that the trouble of its neighbours does not become its own.')}
{files('Two tasks: find the order in which the parts of a service must be built, and decide what a copy should answer to its probes.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which layer should decide that a customer may not buy more tickets than are left?', ['The handler', 'The service', 'The repository', 'The browser'], 1, 'Who knows the rules of the business?', 'It is a rule about the state of the business, so it belongs into the service, where every kind of caller meets it. The handler is tempting because it sees the number first, but then the mobile app and the nightly import need copies of the rule. The browser can be bypassed by anyone.')
K.quiz('e', 'What does a class do that uses dependency injection?', ['It opens its own database connection', 'It says in its constructor what it needs and is handed it', 'It reads its settings from a file when it needs them', 'It runs in a container of Docker'], 1, 'The surgeon holds out her hand.', 'The tools are handed over by whoever builds the class. Opening or reading things itself is the opposite. The word container also exists for Docker, but there it means something entirely different.')
K.quiz('e', 'Where does the password of the production database belong?', ['Into a file next to the code', 'Into the code, but encoded', 'Outside the code, handed in at the start or fetched from a secret store', 'Into the wiki of the team'], 2, 'Could you publish the code right now?', 'Code is copied everywhere and keeps its history, so nothing secret may be in it. An encoded password can be decoded by everyone who has the code. A wiki has far too many readers.')
K.quiz('e', 'A copy of a service fails its readiness probe. What happens?', ['It is restarted', 'It gets no new requests until it succeeds again', 'Its machine is switched off', 'All copies are restarted'], 1, 'Leave me in peace for a moment.', 'Readiness only decides about traffic. A restart is the consequence of the liveness probe, and mixing the two up is the most common mistake with probes.')
K.quiz('m', 'A service gets 300 requests per second, and each holds a connection for 30 ms. About how many connections are busy on average?', ['3', '9', '30', '300'], 1, 'Little\u2019s law.', '300 × 0.03 = 9. The answer 300 counts requests and forgets that each one stays only briefly. A pool of about 15 leaves room for uneven arrivals.')
K.quiz('m', 'The pool is empty and customers wait, while the database is almost idle. What is the most likely reason?', ['The pool is too small for the database', 'Requests hold connections while they do something else', 'The queries are too slow', 'The database needs more memory'], 1, 'Who took the telephone to the canteen?', 'If the database is idle, the connections are taken but not used. Somebody calls another service while holding one, or forgets to give it back. Slow queries would make the database busy. A larger pool would hide the fault for a while.')
K.quiz('m', 'The liveness probe of a service also checks the database. The database is away for a minute. What happens?', ['Nothing', 'All copies are restarted at the same time, and the outage gets longer', 'The database is restarted', 'The customers get the old data'], 1, 'Would a restart help?', 'Every copy fails for the same reason, so every copy is restarted, although none is broken. They come back with cold caches and rush to the database together.')
K.quiz('m', 'Why should a program check all its settings at the start?', ['Because reading them is slow', 'So that a mistake stops the release and does not surprise a customer later', 'Because they cannot be read later', 'To save memory'], 1, 'At the door or at midnight?', 'A service that refuses to start leaves the old version running and the release stops by itself. Speed is not the reason, because reading a variable takes almost no time.')
K.quiz('h', 'On SIGTERM a service stops accepting requests at once and finishes the running ones. During each release some customers see a refused connection. Why?', ['The period of grace is too short', 'The load balancers still send requests for a moment, because the news travels at the same time as the signal', 'The new version is broken', 'The running requests are too slow'], 1, 'The door is closed, but the sign on the road still points to it.', 'The copy must go on serving until the balancers have heard of it. A longer period of grace does not help, because the refused customers came after the door had closed, not at the end.')
K.quiz('h', 'Each of 40 copies of a service has a pool of 20. The database allows 500 connections. What will happen?', ['Nothing, 20 is less than 500', 'The database refuses connections when all pools fill up, because 40 × 20 = 800', 'The pools share their connections', 'The database gets faster'], 1, 'Multiply by the copies.', 'Each copy has its own shelf. In quiet hours nothing happens, and that is what makes it dangerous. In the busy hour 800 are wanted. A smaller pool or a shared pool in front of the database solves it.')
K.quiz('h', 'A web request may take 2 seconds. The statement timeout of the database is 10 seconds. What is wrong?', ['Nothing, more patience is safer', 'The database goes on working for customers who have already given up', 'The web request should wait 10 seconds as well', 'Statements must never be stopped'], 1, 'The inner box has to be smaller.', 'After 2 seconds nobody reads the answer any more, and still the query occupies the database for 8 more seconds, just when it is slow. The inner limit has to end first.')
K.quiz('x', 'Ten threads share a pool of ten. Each request takes one connection and then, inside a helper, a second one. Under load everything stands still, although the database is idle. Which change removes the cause?', ['Restart the service every night', 'Hand the first connection down to the helper, so that each request needs only one', 'Raise the timeout of the pool', 'Use a faster database'], 1, 'Each one holds a telephone and waits for another.', 'It is a deadlock inside the pool. With one connection per request it cannot happen. By the formula a pool of 10 × (2 − 1) + 1 = 11 would also just avoid it, but only until the number of threads changes. A longer timeout only prolongs the silence.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A service gets 250 requests per second, and each holds a connection for 40 ms. How many connections are busy on average?', '10', 'Requests per second × seconds.', ['40 ms = 0.04 s.', 'Little\u2019s law: busy = arrivals × time held.', eq('250 × 0.04 = 10')], check=10)
K.calc('e', 'There are 25 copies of a service with a pool of 12 each. How many connections must the database be able to bear?', '300', 'Every copy has its own pool.', ['One copy: 12.', '25 copies hold their pools at the same time.', eq('25 × 12 = 300')], check=300)
K.calc('m', 'A pool has 6 connections. 60 requests arrive together, and each holds a connection for 100 ms. After how many seconds is the last one done?', '1', 'How many rounds are there?', ['6 requests are served at a time, so 60 ÷ 6 = 10 rounds.', 'Each round takes 0.1 s.', eq('10 × 0.1 = 1 second')], check=1)
K.calc('m', 'The rule of the PostgreSQL project says twice the cores plus the turning disks. How many connections for 8 cores and 1 disk?', '17', 'Follow the rule.', ['2 × 8 = 16.', 'Add the disk.', eq('16 + 1 = 17')], check=17)
K.calc('m', 'A liveness probe runs every 10 seconds, and 3 failures in a row cause a restart. The start takes 25 seconds. How many seconds pass at most from the moment a copy hangs until it works again? Assume that the first failing probe comes 10 seconds after the hang.', '55', 'Failures at 10, 20 and 30 seconds.', ['The third failure is at 3 × 10 = 30 seconds.', 'Then the start takes 25 seconds.', eq('30 + 25 = 55 seconds')], check=55)
K.calc('h', 'With 12 threads and 3 connections for each at the same time, what is the smallest pool in which they can never block one another?', '25', 'threads × (connections − 1) + 1.', ['In the worst case each thread holds 2 and waits for a third: 12 × 2 = 24.', 'One more connection lets one thread finish.', eq('12 × (3 − 1) + 1 = 25')], check=25)
K.calc('h', 'A copy pauses for 8 seconds after the signal. Its longest request takes 20 seconds. You want 5 seconds of room. How long must the period of grace be, in seconds?', '33', 'Pause, then the last request, then room.', ['The last request may arrive at the very end of the pause, at 8 seconds.', 'It needs 20 seconds, so it ends at 28.', eq('8 + 20 + 5 = 33 seconds, more than the usual 30')], check=33)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('buildorder', 'm', 'In which order are the parts built',
         '<p>Write <code>build_order(needs)</code>. needs is a dict from the name of a part to the list of parts it needs. Parts that only appear in a list need nothing. Return a list with every part, each one after everything it needs. When several could come next, take the one that is first in the alphabet. If there is a circle, return <code>None</code>.</p>',
         '''
def build_order(needs):
    # your code here
    return []
''', [('build_order({"service": ["repo", "clock"], "repo": ["pool"], "pool": ["config"]})', ['clock', 'config', 'pool', 'repo', 'service']), ('build_order({"orders": ["invoices"], "invoices": ["orders"]})', None), ('build_order({"web": ["orders"], "admin": ["orders"], "orders": []})', ['orders', 'admin', 'web']), ('build_order({})', [])],
         '''
def build_order(needs):
    parts = set(needs) | {n for l in needs.values() for n in l}
    done = []
    while len(done) < len(parts):
        ready = sorted(p for p in parts if p not in done and all(n in done for n in needs.get(p, [])))
        if not ready:
            return None
        done.append(ready[0])
    return done
''', 'Collect all names first. In each round look for the parts whose needs are all done.', '<p>This is what a container does before it builds anything. If no part is ready although some are left, they wait for one another, and this is the circle.</p>')
K.assign('probes', 'm', 'What to answer to the doctor',
         '<p>Write <code>probe(kind, state)</code> that returns <code>200</code> or <code>503</code>. kind is <code>"live"</code> or <code>"ready"</code>. state is a dict with the booleans <code>started</code>, <code>stuck</code> (the program hangs and only a restart helps), <code>database</code> (the database answers) and <code>leaving</code> (the pause after SIGTERM is over and the door is closed). The liveness answer may only depend on <code>stuck</code>. The readiness answer is 200 when the copy has started, is not stuck and is not leaving. The database must not change either answer, because it is shared by all copies.</p>',
         '''
def probe(kind, state):
    # your code here
    return 0
''', [('probe("live", {"started": True, "stuck": False, "database": False, "leaving": False})', 200), ('probe("live", {"started": True, "stuck": True, "database": True, "leaving": False})', 503), ('probe("ready", {"started": False, "stuck": False, "database": True, "leaving": False})', 503), ('probe("ready", {"started": True, "stuck": False, "database": False, "leaving": False})', 200), ('probe("ready", {"started": True, "stuck": False, "database": True, "leaving": True})', 503)],
         '''
def probe(kind, state):
    if kind == "live":
        ok = not state["stuck"]
    else:
        ok = state["started"] and not state["stuck"] and not state["leaving"]
    return 200 if ok else 503
''', 'Write down for each fact whether it calls for a restart, for less traffic, or for nothing.', '<p>The value database is a trap. It is tempting to use it in both answers. In the first case all copies would be restarted together, in the second nobody would be left to show the customers a message.</p>')

K.must('Layers', 'Handler: HTTP. Service: rules. Repository: storage. Calls go down, and errors are translated on the way up.')
K.must('Injection', 'Say what you need in the constructor. Build everything in one place, starting with what needs nothing.')
K.must('Pool', 'Busy connections = requests per second × time held. Count copies × pool size against the limit of the database.')
K.must('Limits', 'Pool, lock, statement, connect, answer. Every inner limit ends before the outer one.')
K.must('Life', 'Liveness never looks at the database. After SIGTERM: go on for some seconds, close the door, finish, exit.')

T = K.topic(
    slug='sd-backend-anatomy', topic='sd-backend-anatomy', step=(2, 'Services that hold', 'sd-e2', 'What is inside a service, how it survives the trouble of its neighbours, when to split it, and how to test the whole.', 'Advanced'),
    title='Anatomy of a production service', short='Anatomy of a service', badge='6.6', minutes=140,
    lead='Open the box that every diagram draws as one rectangle: layers that keep the rules apart from HTTP and SQL, tools that are handed over, settings that are checked at the door, small pools, limits for every wait, honest probes and a polite end, and where to find each of these in Spring Boot, Express, NestJS, FastAPI, Django, Gin and Axum.',
    desc='layers, handler, controller, service layer, repository, middleware, dependency injection, container, composition root, configuration, twelve factor, secrets, connection pool, HikariCP, pool sizing, deadlock, timeouts, statement_timeout, lock_timeout, liveness, readiness, startup probe, graceful shutdown, SIGTERM, preStop, framework map',
    summary='What is inside a production service: layers, dependency injection, settings, pools, limits, probes and graceful shutdown, tried on real Postgres and real processes, with a map to the framework chapters.',
    keywords=['service anatomy', 'dependency injection', 'connection pool', 'timeouts', 'graceful shutdown', 'health probes', 'configuration'],
    recap='<p>Keep rules apart from technique, hand over the tools, hold connections briefly, give every wait an end, and leave politely.</p>',
    added='2026-12-25')
