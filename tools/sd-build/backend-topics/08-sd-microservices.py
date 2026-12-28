# Backend engineering 6.8: one program or many. Checked against Martin Fowler, "MonolithFirst" (3 June 2015: almost all
# the successful stories started with a monolith that got too big and was broken up) and "Strangler Fig" (rewritten 22
# August 2024, the figs seen in Queensland in 2001, transitional architecture); Kirsten Westeinde, "Deconstructing the
# Monolith" (Shopify Engineering, 21 February 2019) and Philip Mueller, "Under Deconstruction: The State of Shopify's
# Monolith" (16 September 2020: over 2.8 million lines of Ruby, 500,000 commits, 37 components, Packwerk on about a
# third); Alexandra Noonan, "Goodbye Microservices" (Segment, 10 July 2018: over 140 services into one, three full time
# engineers, the trade-offs listed at the end); RFC 9745 (Deprecation header, March 2025) and RFC 8594 (Sunset header,
# May 2019). Prime Video: the original post by Marcin Kolny (22 March 2023, primevideotech.com) is no longer served at
# its address and could not be opened, so its content was checked against the report of InfoQ (3 May 2023), The New
# Stack and a repost of the text. All numbers in the cost model of that lesson are our own inventions and say so.
# Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, pg, story, field, cfg, setup, lab, tmpl

chapter('sd-microservices')
K = Kit()


def at(src, *pairs):
    """Notes for a listing: {line number: note}, found by a piece of the line."""
    lines, out = src.strip('\n').split('\n'), {}
    for piece, text in pairs:
        n = [i + 1 for i, l in enumerate(lines) if piece in l]
        assert n, piece
        out[n[0]] = text
    return out


DISTANCE = r'''
# The same question three times: to a function, to a program on the same computer, and to one that is sometimes away.
import http.client
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
PRICES = {"book": 20, "pen": 2}


def price(item):
    return PRICES[item]


class PriceService(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    wbufsize = -1
    asked = 0

    def do_GET(self):
        PriceService.asked += 1
        body = json.dumps({"price": price(self.path.strip("/"))}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def ask(conn, item):
    conn.request("GET", "/" + item)
    return json.loads(conn.getresponse().read())["price"]


server = ThreadingHTTPServer(("127.0.0.1", PORT), PriceService)
threading.Thread(target=server.serve_forever, daemon=True).start()

N = 2000
start = time.perf_counter()
total = sum(price("book") for _ in range(N))
near = time.perf_counter() - start

conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=2)
ask(conn, "book")                                      # open the connection before the clock starts
start = time.perf_counter()
total_far = sum(ask(conn, "book") for _ in range(N))
far = time.perf_counter() - start

print("same answer:", total == total_far)
print(f"function call: {near / N * 1e6:8.2f} microseconds")
print(f"HTTP call:     {far / N * 1e6:8.0f} microseconds, over a network add the travel time")
print(f"factor: more than {10 ** (len(str(int(far / near))) - 1):,}")

conn.close()
server.shutdown()
server.server_close()                                  # the price service is gone
print("function:", price("pen"))
try:
    print("service:", ask(http.client.HTTPConnection("127.0.0.1", PORT, timeout=2), "pen"))
except OSError as e:
    print("service:", type(e).__name__)
'''

K.code('boundaries', r'''
# A guard for a modular monolith. It reads the imports and compares them with what the teams have agreed.
import ast

PROGRAM = {
    "orders/api.py":        "from catalogue.api import price\nfrom orders.rules import check",
    "orders/rules.py":      "import datetime",
    "catalogue/api.py":     "from catalogue.tables import Book",
    "catalogue/tables.py":  "import json",
    "payment/api.py":       "from orders.api import total",
    "reports/monthly.py":   "from payment.tables import Card\nfrom orders.api import total",
}
MAY_USE = {"orders": ["catalogue"], "catalogue": [], "payment": ["orders"], "reports": ["orders"]}

def imports(source):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            yield node.module
        elif isinstance(node, ast.Import):
            yield from (n.name for n in node.names)

def check(program):
    found = []
    for path, source in program.items():
        me = path.split("/")[0]
        for target in imports(source):
            other, _, inside = target.partition(".")
            if other == me or other not in MAY_USE:
                continue                                   # own module, or a library
            if inside != "api":
                found.append(f"{path}: {target} is private, use {other}.api")
            if other not in MAY_USE[me]:
                found.append(f"{path}: {me} may not use {other}")
    return found

for line in check(PROGRAM):
    print(line)
PROGRAM["orders/rules.py"] = "from payment.api import paid"      # somebody is in a hurry
print("--- after the next commit")
for line in check(PROGRAM):
    print(line)
''', long=True)

K.code('translate', r'''
# Two contexts use the same word, and an old system has words of its own. One place translates.
from dataclasses import dataclass

@dataclass
class Recipient:                 # what the shipping context calls a customer
    name: str
    street: str
    needs_ramp: bool

@dataclass
class Payer:                     # what the payment context calls a customer
    account: str
    trusted: bool

OLD = {                          # one row of the old system, exactly as it arrives
    "K1": {"NM1": "RAO", "NM2": "Priya", "STR": "Hill Road 4", "FLG": "RX", "KTO": "77-1", "MAHN": 0},
    "K2": {"NM1": "LEE", "NM2": "Min", "STR": "Lake View 9", "FLG": "", "KTO": "77-2", "MAHN": 3},
}

class OldCustomers:
    """The only place that knows the words of the old system."""
    def recipient(self, key):
        r = OLD[key]
        return Recipient(f"{r['NM2']} {r['NM1'].title()}", r["STR"], needs_ramp="R" in r["FLG"])
    def payer(self, key):
        r = OLD[key]
        return Payer(r["KTO"], trusted=r["MAHN"] < 2)

door = OldCustomers()
for key in OLD:
    print(door.recipient(key))
    print("  ", door.payer(key))
''')

K.code('lockstep', r'''
# Who has to be released together? The history of releases knows it better than any drawing.
from itertools import combinations
from collections import Counter

RELEASES = [                             # the services that went out on the same day for the same wish
    {"orders", "customers", "mail"}, {"orders", "customers"}, {"catalogue"}, {"orders", "customers", "stock"},
    {"catalogue"}, {"stock"}, {"orders", "customers"}, {"catalogue"}, {"mail"}, {"orders", "customers"},
]
alone, times, pairs = Counter(), Counter(), Counter()
for release in RELEASES:
    for s in release:
        times[s] += 1
        alone[s] += len(release) == 1
    for a, b in combinations(sorted(release), 2):
        pairs[a, b] += 1

for s in sorted(times):
    print(f"{s:10s} released {times[s]} times, alone {alone[s]} times")
for (a, b), n in pairs.most_common(3):
    share = n / (times[a] + times[b] - n)
    print(f"{a} + {b}: together {n} times, {share:.0%} of all releases of either")
''')

SHADOW = r'''
# A door in front of an old and a new program. First the new one only gets copies, then real customers.
import http.client
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))
OLD, NEW, DOOR = BASE, BASE + 1, BASE + 2


def old_price(user, amount):
    return amount * 0.9 if user % 50 == 0 else amount       # every 50th is a student. It is written nowhere


def new_price(user, amount):
    return amount * 0.9 if repaired and user % 50 == 0 else amount


class Quiet(BaseHTTPRequestHandler):
    wbufsize = -1

    def log_message(self, *args):
        pass

    def reply(self, body, by):
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Answered-By", by)
        self.end_headers()
        self.wfile.write(body)


def program(name, rule):
    class Program(Quiet):
        def do_GET(self):
            _, _, user, amount = self.path.split("/")
            self.reply(f"{rule(int(user), int(amount)):.2f}".encode(), name)
    return Program


def fetch(port, path):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request("GET", path)
    r = c.getresponse()
    body = r.read()
    c.close()
    return body, r.getheader("X-Answered-By")


class Door(Quiet):
    shadow, percent, differ = False, 0, []

    def do_GET(self):
        user = int(self.path.split("/")[2])
        if user % 100 < Door.percent:                       # the same customer always meets the same program
            body, by = fetch(NEW, self.path)
        else:
            body, by = fetch(OLD, self.path)
            if Door.shadow:
                copy, _ = fetch(NEW, self.path)             # compared and thrown away
                if copy != body:
                    Door.differ.append((user, body.decode(), copy.decode()))
        self.reply(body, by)


for port, handler in ((OLD, program("old", old_price)), (NEW, program("new", new_price)), (DOOR, Door)):
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever, daemon=True).start()


def customers(what):
    Door.differ = []
    by = [fetch(DOOR, f"/price/{user}/200")[1] for user in range(1, 201)]
    print(f"{what:32s} old: {by.count('old'):3d}  new: {by.count('new'):3d}  differences: {len(Door.differ)}")


repaired = False
customers("1. the door only passes on")
Door.shadow = True
customers("2. copies for the new program")
print("   customer, old, new:", Door.differ[:2])
repaired = True
customers("3. copies after the repair")
Door.percent = 10
customers("4. a tenth of the customers")
Door.percent = 100
customers("5. everybody")
'''

K.code('prime', r'''
# Our own model of the two designs, with invented prices. Only the shape of the result means something.
STEP, REQUEST, MACHINE = 25.0, 0.5, 70.0        # invented: per million steps, per million store requests, per machine and day
SECONDS = 86_400                                # one day

def many_parts(streams, steps=4, detectors=3):
    """Each second of each stream: some steps of the conductor, one save, one load for each detector."""
    n = streams * SECONDS
    return n * steps / 1e6 * STEP, n * (1 + detectors) / 1e6 * REQUEST

def one_process(streams, per_machine=50):
    machines = -(-streams // per_machine)       # rounded up
    return machines * MACHINE

print("streams   steps    store   together   one process")
for streams in (1, 10, 100, 1000):
    a, b = many_parts(streams)
    print(f"{streams:7d} {a:7,.0f} {b:8,.0f} {a + b:10,.0f} {one_process(streams):13,.0f}")

limit = 800                                     # invented: steps per second that the account allows
print("streams until the limit of the conductor:", limit // 4)
''')

SUNSET = r'''
# An old path of an API says goodbye in its headers, and a client that listens tells its owner.
import http.client
import os
import threading
from datetime import datetime, timezone
from email.utils import format_datetime, parsedate_to_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
OLD_SINCE = datetime(2027, 1, 1, tzinfo=timezone.utc)
GONE_ON = datetime(2027, 7, 1, tzinfo=timezone.utc)
TODAY = datetime(2027, 6, 1, tzinfo=timezone.utc)        # we pretend, so that the output is always the same


class Api(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):
        self.send_response(200)
        if self.path.startswith("/v1/"):
            self.send_header("Deprecation", f"@{int(OLD_SINCE.timestamp())}")
            self.send_header("Sunset", format_datetime(GONE_ON, usegmt=True))
            self.send_header("Link", '</docs/move-to-v2>; rel="deprecation"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


def call(path):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    c.request("GET", path)
    r = c.getresponse()
    r.read()
    print(path, r.status)
    for name in ("Deprecation", "Sunset", "Link"):
        if r.getheader(name):
            print(f"   {name}: {r.getheader(name)}")
    if r.getheader("Sunset"):
        left = parsedate_to_datetime(r.getheader("Sunset")) - TODAY
        print(f"   note to the owner: this path is gone in {left.days} days")


server = ThreadingHTTPServer(("127.0.0.1", PORT), Api)
threading.Thread(target=server.serve_forever, daemon=True).start()
call("/v2/orders")
call("/v1/orders")
server.shutdown()
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('distance', 'One program, and what a distance costs', f'''
<h3>The family workshop and the ten firms</h3>
<p>A family builds furniture. The father saws, the daughter glues, the son paints, and all of them stand in one room. When the painter needs a board that is a little shorter, he says so over his shoulder, and a minute later he has it. One day an adviser recommends that every step should become a firm of its own, in its own building. Now the painter writes an order. It is read on Tuesday, the board comes on Thursday by lorry, it is still too long, and sometimes the lorry does not come at all. In return the sawmill can now buy a larger machine without asking the painter, and if the paint shop burns down, the sawing goes on.</p>
<p>A <b>monolith</b> is the workshop. The whole system is one program that is built, released and started as one piece. <b>Microservices</b> are the ten firms: many small programs, each with its own data and its own release, that talk over the network. The picture carries us a long way, but it hides one thing. Firms are founded by people who want to be independent, while services are often cut by the same five people who afterwards have to run all ten.</p>
<h3>Why anybody splits a program</h3>
<p>With five people a single program is wonderful. With two hundred it can become a torment. Forty changes are waiting for the next release, one of them has a fault, and so none goes out. The tests need an hour. Nobody dares to touch the part that calculates discounts, because it is connected with everything. And if the reports need a lot of memory, the whole program has to be started on larger machines, including the ninety percent that did not need it.</p>
<p>Services promise a cure for each of these pains. A team releases when it wants to. A fault in the reports kills only the reports. Each part gets the machines that suit it. These promises are real, and large companies live from them. But all of them have the same price, and it is called the network.</p>
<h3>What used to be a function call</h3>
<p>Inside a program one part asks another one by calling a function. This takes less than a millionth of a second, and it always works. If the part exists at all, it answers. As soon as the network lies between them, the question becomes a message, and everything that you know about messages holds. It takes thousands of times as long. It may get lost, or the answer may. The other side may be slow, may be restarting, or may be running last week's version that does not know the new field. And two parts that used to change their data in one transaction can no longer do so.</p>
<p>The program below asks for the price of a book in both ways. The network call stays on one computer, so it is the kindest case that there is. At the end we switch the price service off.</p>
{real('distance', DISTANCE, at(DISTANCE, ('def price', 'The whole business rule. It is the same in both cases.'), ('total = sum(price', 'Two thousand function calls.'), ('ask(conn, "book")                 ', 'We are fair: the connection is already open.'), ('total_far', 'Two thousand questions over HTTP.'), ('server.server_close()', 'The price service has an accident.')), needs=('http',), why='It opens a real server on your computer.')}
<p>Both ways give the same answer, and the second one takes more than a thousand times as long, without any distance at all. Between two data centres a millisecond or more would be added to each call. The last lines show what is more important than the speed. The function still answers. The service does not, and now the caller needs a plan. All of the last chapter, the timeouts, the retries, the breakers, is work that a function call does not make necessary. If you raise N to 20,000, the times per call stay about the same, but you notice that you have to wait.</p>
<h3>Availability multiplies</h3>
<p>The second price is hidden. Suppose that each service works 99.9 percent of the time, which means that it is away for about 43 minutes in a month. If a request needs six of them, it only works when all six work, and these chances are multiplied.</p>
{viz('sdsvchain')}
<p>Six good services make a shop that is away for 259 minutes in a month and not for 43. Nobody has done bad work. The arithmetic has. The second preset shows the remedy that you know from the chapter on queues. What does not have to be answered at once goes through a queue, and then the customer only depends on two services. The third preset is the monolith. It has no neighbours to wait for, and that is one of its underestimated strengths.</p>
{fx('Availability of a chain', '<p>a<sub>all</sub> = a<sub>1</sub> × a<sub>2</sub> × ... × a<sub>n</sub></p>', 'For services that must all answer and that fail independently. Six at 99.9 percent: 0.999 multiplied six times = 0.99401.', key=True)}
<h3>By hand: a page with twenty questions</h3>
{steps('What a list of orders costs after the split', [
    'The page shows 20 orders, each with the name of the customer.',
    'In the monolith this is one query with a join: 1 question, 2 ms.',
    'After the split the names belong to the customer service. For each order the page asks it: 20 calls of 5 ms are 100 ms.',
    'You have met this pattern as the N + 1 problem in databases. Now it has a network in it.',
    'Better: one call that takes 20 numbers at once. 5 + 2 = 7 ms, but somebody has to build it.',
    'Or keep a copy of the names in the order service, updated by events. 2 ms, and the names may be a few seconds old.'])}
<p>Each solution is good engineering, and none of them was necessary before. This is what people mean when they say that splitting does not remove complexity but moves it from inside the program to the space between the programs. There it is harder to see, and no compiler checks it.</p>
<h3>What becomes of a transaction</h3>
<p>In the monolith an order did two things at once: it lowered the stock and wrote the order, and the database made sure that both happened or neither. Now the stock belongs to one service and the order to another. If the first step works and the second fails, a book is reserved for nobody. You know the ways out from the chapters on delivery and workflows, such as an outbox, a key against doubles, and a saga that takes back what was done. They work well. But they take the place of a single word, commit, and somebody has to write them, test them and explain them to the next colleague.</p>
<h3>Things that you now need as well</h3>
<p>One program needs one place to run, one log and one alarm. Forty services need an automatic way to build and release, logs in one central place, a means of following a request through all of them, a rule for who gets up at night, and secrets for each. All this can be bought or built. But it must be there before the tenth service and not after the outage that shows that it is missing.</p>
<h3>Small programs are not simpler</h3>
<p>Each single service is indeed easier to understand than the large program was. From this people conclude that the system has become simpler. But the customer does not use a service. He uses the shop, and in order to understand why his order is stuck, you now have to look at six programs and the messages between them. The sum of the parts is easy, and the whole has become harder.</p>
<p>A border between two parts of a program is free as long as it is only a line in your head. As soon as it becomes a network, you pay at every crossing. So first find out where the borders are, and only then decide which of them deserve a customs post.</p>
''', kw=['monolith', 'microservices', 'network call', 'availability', 'N + 1', 'serial dependencies', 'operational cost'])

K.lesson('modular', 'The modular monolith: walls without a network', f'''
<h3>A house with rooms</h3>
<p>Between a hall in which two hundred people work across one another and two hundred separate houses there is something that architects have known for a while, namely a house with rooms. Everybody works under one roof, and the heating is paid once. But there are doors, and there is a custom: you knock, you ask at the door, and you do not take things from other people's cupboards.</p>
<p>In software this is called a <b>modular monolith</b>. It is one program with one release, but inside it is divided into modules, and each module has a door. The door is a small set of functions that others may use. Everything behind it, the tables, the helper functions, the half finished ideas, is private. The weak spot of the comparison is the walls. In a house you cannot reach through them. In most programming languages you can, with one line of import, and nobody notices.</p>
<h3>The real illness</h3>
<p>If you ask people why they want to leave their monolith, they seldom complain about the single release. They say that every change breaks something elsewhere. That is not an illness of size. It is an illness of missing borders, and it has an unflattering name, the ball of mud. Everything may use everything, so everything uses everything.</p>
<p>Now imagine that you cut this ball into services. The threads that ran criss-cross through the program now run criss-cross through the network. You have the same confusion as before, a thousand times slower, and with messages that get lost. The order of the steps is therefore decisive: first borders, and then, perhaps, distance. And after the first step many teams find that they no longer need the second.</p>
<h3>Rules that a machine checks</h3>
<p>Two rules are enough for the beginning. First, whoever wants something from another module uses its door and nothing else, and in particular not its tables. Second, there is a list of who may use whom, and it contains no circles. If orders use payment and payment uses orders, then the two are in truth one module with a wall painted on it.</p>
<p>Rules like these are forgotten within weeks if they only stand in a document. On a Friday evening somebody needs a number quickly, and the number is in a table next door. So let a program watch. It reads the imports of all files and compares them with the list, and the build fails if something is wrong. The one below is short and complete. Look at the module reports and guess what it will be accused of.</p>
{run('boundaries')}
<p>The file reports/monthly.py is accused of two things in one line. It reads a table of the payment module, although only the door is public, and it uses payment although this was never agreed. The two are different problems. The first can be repaired by adding a function to the door. The second is a question for people: should reports be allowed to know payment? If so, one word is added to the list, and everybody can see in the history of the file who decided this and when.</p>
<p>After the next commit there is a new line. Orders now use payment, and payment already used orders. This is the beginning of a circle, and it was caught on the day on which it was created. If you add "payment" to the list of orders, the program is satisfied, although the circle exists. A complete guard would also check that the list itself has no circles, and you will write that part as an assignment.</p>
<h3>What a door looks like</h3>
<p>A good door is narrow. The catalogue in our example offers price(item) and perhaps find(words), and it answers with simple values such as numbers and texts. It does not hand out its own objects, with which others could reach into its tables without noticing. Whoever designs the door should imagine that a different company stands on the other side. What would you promise it, and what would you rather keep to yourself so that you can change it tomorrow?</p>
<p>The width of the door can even be counted. If a module has 60 functions and 55 of them are used from outside, then it hides nothing, and its border is in the wrong place. If five are used, the other 55 can be rewritten on any afternoon without asking anybody. This freedom is the actual gain, and you have it from the first day on, long before anybody thinks about services.</p>
<h3>The database is the real test</h3>
<p>Code is separated quickly. The honest test is the data. If the reports join the tables of all modules in one large query, every module is stuck, because nobody can change a column any more. So each module owns its tables, and the others ask at the door. In one database you can support this with separate schemas and separate users, so that the database itself refuses a query into the wrong room.</p>
<p>In return you keep something precious. Because all of it is one database, two modules can still take part in one transaction, if an order and its payment must appear together. Do this knowingly and rarely. Each such place is a thread that you would have to cut later, and then you would need the saga from the chapter on workflows.</p>
<h3>A company that stayed</h3>
{story('Shopify puts walls into its monolith', '2019 and 2020', 'Shopify runs a very large shop system as one Ruby program. When it became hard to change, its engineers decided against microservices and for what they call componentization. In 2020 they reported on a program of more than 2.8 million lines with about 500,000 commits, divided into 37 components with defined entrances. A tool of their own, Packwerk, checks the borders, and at that time about a third of the components used it. Only a few parts have become services, and each had a good reason, for example the part that shows the shops to buyers, and the one that keeps the numbers of credit cards.', 'https://shopify.engineering/shopify-monolith')}
<p>Two details deserve attention. The walls were not ready after a month, since even after years only a third was under the control of the tool. And the exceptions are instructive. The numbers of credit cards need stricter protection than anything else, and it is easier to guard a small house than a large one. Those are reasons for a service that do not depend on fashion.</p>
<h3>How to begin on Monday</h3>
{steps('From a ball of mud to rooms', [
    'Write down the parts of the business: catalogue, orders, payment, shipping. Five to ten names are enough.',
    'Give each a folder, and move the files. The program still does exactly the same.',
    'Turn on the guard, and write all existing violations into a list of exceptions. There may be 400.',
    'New violations are forbidden from today. The list may only become shorter.',
    'Take the module that hurts most, build its door, and bring its exceptions to zero.',
    'Repeat this. After a year look at the list: what is still on it shows you which borders were drawn in the wrong place.'])}
<h3>Where the walls end</h3>
<p>One roof has limits. A fault that eats all the memory still brings down everybody, whichever room it was in. All modules use the same language and mostly the same versions of their libraries. And one release remains one release: if 200 people work on it, it needs a good assembly line with many releases a day. For most companies this is easier than the alternative. For some it is not, and the next lessons are about them.</p>
<h3>Monolith is not a swear word</h3>
<p>The word is often used as if it meant old and badly built. It only says that something is released as one piece. A monolith can be beautifully divided, and a landscape of services can be a ball of mud. Order comes from borders that are respected. A network does not create them, it only makes it expensive to draw them wrongly.</p>
<p>So put up the walls first, and let a program guard them. If you ever want to give a room its own house, you will find that most of the work has been done.</p>
''', kw=['modular monolith', 'module boundary', 'ball of mud', 'dependency rule', 'Packwerk', 'Shopify', 'componentization', 'cyclic dependency', 'schema per module'])

K.lesson('contexts', 'Bounded contexts: where to cut', f'''
<h3>One word, three meanings</h3>
<p>In a hospital somebody says that bed 12 is free. For the nurse this means that no patient is lying in it. For the cleaner it means that it has been made. For the administration it means that nobody is paying for it. All three are right, and nobody is confused, as long as they stay in their own rooms. The trouble begins when an office decides that the hospital needs one common definition of a free bed. After two years the definition has forty fields and suits nobody.</p>
<p>In software we do this all the time. We build one class Customer for the whole company. Sales adds interests and birthdays. Shipping adds a street and whether there is a ramp. Accounts add a bank connection. In the end there are 140 fields, everybody depends on them, and nobody may touch any. The insight of Eric Evans, who wrote the book Domain-Driven Design in 2003, is as simple as the hospital: let the word have different meanings, but draw a line around the area in which each meaning holds. Such an area is called a <b>bounded context</b>.</p>
<h3>Two ways to cut a cake</h3>
<p>If a program has to be divided, the first idea is often to cut by technique: one service for the user interface, one for the rules, one for the data. This looks tidy, since similar things lie together. But think about how work arrives. Nobody ever says, please change something in the data layer. They say, we want to offer gift wrapping. And this wish has a button, a rule and a column.</p>
<p>The animation takes five such wishes and counts how many services have to be changed for each. Run it with both ways of cutting.</p>
{viz('sdsvcut')}
<p>With the cut by technique the five wishes needed 18 changes, 3.6 for each, and each time several teams had to agree on a day. With the cut by business there were 7, or 1.4 for each. Two of the wishes still touched two services, and that is normal. No cut is perfect. The aim is only that most wishes stay in one house, and you can measure this with the wishes of the last year. It is a better test of an architecture than any diagram.</p>
<h3>How to find the borders</h3>
<p>Listen to the language. Where the same word begins to mean something else, a border runs. An item in the catalogue is a description with pictures, and there is one of it. An item in the warehouse is a thing in a box, and there are 312 of it. An item on an invoice is a line with a price that must never change again. That makes three contexts.</p>
<p>Look at what changes together, and what has to be correct together. The balance of an account and its bookings belong into the same context, because a rule spans both. The number of stars that a book has does not need to be correct in the same moment as the stock. Rules that must hold at every moment should never cross a border, for only within one context do you have transactions.</p>
<p>And look at the people. In 1968 Melvin Conway observed that organisations produce designs that copy their own ways of communicating. Three teams that build a compiler build one with three passes. This is known as Conway's law, and you can use it in both directions. If a service belongs to two teams, it will split or suffer. If you want a certain design, form the teams accordingly, one team for each context with everything that it needs.</p>
<h3>Whoever owns the data answers for it</h3>
<p>For each fact there is exactly one context that owns it. Only this one may change it, and it is asked when there is doubt. Others may have copies. The order keeps the address to which it was sent and the price that was paid, and these are not even copies in the bad sense. They are facts of their own, because the parcel went to that address, even if the customer moves tomorrow. Many heated debates about duplicated data end as soon as somebody says this.</p>
{table(['Fact', 'Owner', 'Who has a copy, and why'], [
    ['Current price of a book', 'Catalogue', 'The basket, for a short time and only for showing it'],
    ['Price that was paid', 'Orders', 'The invoice, for ever'],
    ['Number in stock', 'Warehouse', 'The catalogue, some seconds old, for the words only 3 left'],
    ['Address of the customer', 'Customers', 'The order, as it was on the day of buying']])}
<p>Go through this table with your own system. If you find two owners for a fact, you have found a future quarrel. If a copy has no reason, ask whether it is needed.</p>
<h3>A translator at the border</h3>
<p>Often a neighbour has a language that you do not want in your house, an old system with abbreviations or a payment provider with ideas of its own. If you use its words everywhere, your code soon speaks its language, and you can never replace it. So put a small piece of code at the border that translates, and let nobody else know the foreign words. Evans calls this an <b>anti-corruption layer</b>.</p>
{run('translate')}
<p>The old system stores a name in two fields, hides the ramp behind a letter R in the field FLG, and counts reminders in the field MAHN. All this is known by a single class. The shipping sees a recipient with a street and a ramp, and the payment sees an account and whether it is trusted. Neither has the 140 fields. If somebody replaces the old system tomorrow, one class is rewritten. If you set MAHN of the second customer to 1, he becomes trusted, and you see where the rule lives: at the border, because it interprets a foreign number.</p>
<h3>How large should a service be</h3>
<p>The word micro has done a lot of harm here. The number of lines says nothing. A context should be large enough that a team can fulfil most of its wishes alone, and small enough that this team can know it completely. If you are unsure, cut too coarsely. To divide a service that is too large is a planned piece of work on good days. To join two that should never have been separated is hard, because they have different databases, different versions, and usually two teams with their pride.</p>
<h3>The entity service</h3>
<p>A common mistake looks like this: one service for customers, one for products, one for orders, each with create, read, update and delete. It feels like a cut by business, because the names come from it. But they are tables with a network in front. Every interesting wish needs all of them, and the rules have no home, so they collect in some further service in the middle. Name your contexts by what they do, such as selling, sending, charging, and not by what they store.</p>
<p>Cut where the language changes, where wishes seldom cross, and where no rule must hold at the same moment on both sides. Then even a mistake can be repaired, since the border at least follows something real.</p>
''', kw=['bounded context', 'domain-driven design', 'Eric Evans', 'Conway\u2019s law', 'anti-corruption layer', 'data ownership', 'entity service', 'ubiquitous language'])

K.lesson('distributed', 'The distributed monolith: the worst of both', f'''
<h3>Ten firms that only move together</h3>
<p>Back to the furniture makers. The ten firms now have ten buildings. But the drawings are still made in such a way that a change of the table leg also changes the box, the paint and the lorry. So nobody delivers anything without having telephoned with the nine others. If one is on holiday, nine wait. They have all the disadvantages of separation, the lorries, the letters, the misunderstandings, and none of the freedom for which they separated.</p>
<p>This is a <b>distributed monolith</b>: many services that can only be changed, released or run together. It is the most frequent result of a hasty split, and it seldom shows on the drawing, where everything looks separate. The one point where the picture is too kind is that ten firms would notice after a month and merge. In software the state can last for years, because each day costs only a little.</p>
<h3>Three kinds of rope</h3>
<p>What ties services together can be of different kinds, and it helps to have words for them. The first is being tied in <b>release</b>. Orders and customers must go out on the same evening, since each expects the new version of the other. The second is being tied in <b>time</b>. If the customer service is away, no orders can be placed, because the call is made in the middle of the request. You calculated this in the first lesson. The third is being tied through <b>data</b>. Two services read the same table, and a renamed column in one breaks the other.</p>
<p>The third is the strongest rope and the best hidden one. A common database is an interface that nobody has designed, that has no version, and that shows everybody everything. In a monolith that is acceptable, because a search in the code finds all users. Between services nobody knows who reads along.</p>
<h3>One small wish, one long week</h3>
<p>Let us follow a single wish through such a system. Customers should be able to enter a second telephone number. On Monday the team of the customers adds a column and a field. On Tuesday it turns out that the order service reads the same table and checks that it knows all columns, so its tests are red. On Wednesday the orders are adapted, but they may only go out after the customers, because they would otherwise read a column that does not exist yet. The customers may only go out after the mail service, which stops at the unknown field. On Thursday evening three teams sit in one call and release in the right order. The second of the three releases has a fault. Now all three have to go back, in the opposite order, and nobody has practised that.</p>
<p>In a monolith this would have been one change, tested as a whole and released in one step, or taken back in one step. In a well cut system it would have been a change to one service that the others would not have noticed. What we have seen is the third possibility, which joins the work of both.</p>
<h3>The diary of releases</h3>
<p>You do not need an opinion about this. The history of your releases tells you who is tied to whom. The program takes ten releases of a small shop and counts who went out alone and who went out together.</p>
{run('lockstep')}
<p>The catalogue was released three times, always alone. That is a real service. Orders and customers went out five times, always together and never alone. Whatever the drawing says, they are one program with a network in the middle. The remedy can be surprising: join them again. Then five difficult evenings become five ordinary releases, and a call over the network becomes a function call. If you add a release with only customers, the share drops to 83 percent, and still nobody would call them independent.</p>
<p>Take the last hundred releases of your own system and do the same. It takes an hour, and it ends discussions that have lasted for months.</p>
<h3>How the ropes are cut</h3>
{steps('Orders and customers want to become independent', [
    'Data: orders read the table of the customers. Give the customers a door, move the queries behind it, and then take the right to read away from the user of the orders.',
    'Release: a new field is added and never replaced on the same day. First the customers send both the old and the new one, then the orders switch, and the old one is dropped weeks later. You know this from the chapter on encoding.',
    'Time: orders need the name of the customer for the confirmation. Customers publish an event for each change, and orders keep the two fields they need.',
    'Test: switch the customer service off in the test environment. Orders must still be accepted.',
    'If the test fails after all this effort and nobody misses the independence, join the two.'])}
<p>The order of these steps is not an accident. The rope of data comes first, because as long as two services share a table, every other separation is only painted on. The rope of release comes second, since it can be loosened with discipline alone and without new technology. The rope of time comes last. It costs the most, because copies and events bring with them all the questions of stale data that you know from the chapters on replication and delivery. Many systems can live with this last rope for a long time. A call at the moment of the request is honest and easy to understand, and if both services are reliable, it may stay.</p>
<h3>The library that everybody shares</h3>
<p>There is a fourth rope that looks like a virtue. All services use a common library with useful things, the model of a customer, the rules for prices. Whoever changes it must release all of them, or accept that forty services run eleven different versions. A small library for technical matters, such as logging, is fine, since it is no tragedy if somebody is behind. A library with business rules is a piece of monolith in every service. Some duplicated lines are often cheaper than such a tie.</p>
<h3>A company that went back</h3>
{story('Segment says goodbye to its microservices', '10 July 2018', 'Segment forwards customer data to many other systems, called destinations. Each destination had its own service, its own queue and its own code, so that one slow destination could not hold up the others. That worked. But by the time there were more than 140 of them, three engineers were busy full time just keeping them alive. The shared libraries existed in many versions, and the tests called foreign systems and failed for foreign reasons. The team put all destinations into one service with one version of each library, and recorded the answers of the foreign systems for the tests. Afterwards one engineer could release all of it in minutes. They also named the price: a fault in one destination can now bring down all of them, and a cache in memory is less useful when it is spread over thousands of processes.', 'https://twilio.com/en-us/blog/developers/best-practices/goodbye-microservices')}
<p>Read this story twice, since it is often told as proof that microservices are wrong. The split had solved a real problem, namely a slow destination that held up the queue. What had become unbearable was the number of parts for each engineer, more than 140 services for one small team. And the solution did not come for free, as the authors say themselves. It is not a story about right and wrong. It is one about a bill that somebody has added up.</p>
<h3>Signs that you can see from outside</h3>
{field('a distributed monolith', [
    ['A release needs a calendar and a meeting', 'Count which services always go out together, and join them or cut the rope'],
    ['To try something on your laptop you have to start 14 services', 'The borders cross every wish. Look for the two or three services that belong together'],
    ['One wish, five tickets for five teams', 'Cut by technique or by tables. Go back to the contexts'],
    ['Nobody dares to rename a column', 'Somebody reads your tables. Find out who with separate users for each service, and give them a door'],
    ['When one service is down, all are', 'Chains of calls. Put events and copies in their place, or think again about the cut']])}
<h3>An event does not untie by itself</h3>
<p>It is often said that services should talk only through events, because then they are decoupled. It is true for the rope of time. But if an event contains the whole internal model of the sender, all receivers depend on this model just as firmly as they would on a table. They break later and in the background, which is worse. An event is a promise to the public, and it deserves the same care as an API.</p>
<p>Independence shows on the calendar and not on the drawing. If two services never go out alone, they are one, and you may as well give them back the comfort of living together.</p>
''', kw=['distributed monolith', 'temporal coupling', 'release coupling', 'shared database', 'shared library', 'lockstep deployment', 'Segment', 'expand and contract'])

K.lesson('strangler', 'The strangler fig: replacing a program while it runs', f'''
<h3>The tree that grows around a tree</h3>
<p>In the rain forests of Queensland there are figs whose seeds are dropped by birds high up in the branches of another tree. The young fig sends its roots down along the trunk until they reach the ground. It grows for years, its roots become thick and join, and at some time the old tree inside dies and rots away. What remains is a fig in the shape of a tree. There was never a day on which one tree was felled and another planted.</p>
<p>Martin Fowler saw these trees in 2001 and later used them as a name for a way of replacing old software. In the <b>strangler fig</b> pattern the new system grows around the old one, piece by piece, and both live together for a long time. The comparison is a little unfair towards the old program. It is no victim. It has earned the money with which the new one is paid.</p>
<h3>Why not simply write it anew</h3>
<p>The tempting plan is to build the new program beside the old one, and to switch over in eighteen months. It fails with great regularity, for three reasons. The old one goes on changing in the meantime, since the business does not stand still for eighteen months, and so the new one chases a moving target. Nobody knows what the old one really does, because over ten years hundreds of small rules have been added, each because of a real customer, and none of them written down. And everything comes to light on the same day, the day of the switch, when it is most expensive.</p>
<p>The fig turns this around. Many small switches take the place of a large one, and each of them can be taken back. Each brings something of use, and if the money runs out in the middle, what has been replaced stays replaced.</p>
<h3>The door in front</h3>
<p>It begins with something unspectacular. You put a door in front of the old program, a proxy as you know it from the chapter on load balancing. At first it passes everything on, and nothing changes for anybody. But from now on there is one place at which you can decide who answers which question. Then you choose one piece, the search for example. The new search gets copies of real requests, its answers are compared with the old ones, and they are thrown away. This is called <b>shadow traffic</b>. If the answers agree, a small part of the customers gets the new search, then everybody. The old code for it is deleted, and the next piece follows.</p>
{viz('sdsvfig')}
<p>In the first preset the comparison found that 3 of 1,000 prices differed. A discount for students existed that nobody remembered. No customer noticed anything. In the second preset we saved ourselves the comparison, and a hundred customers saw wrong prices until one line in the door was changed back. Notice that even this version was harmless compared with a big day on which all customers would have been hit and there would have been no way back.</p>
<h3>The door, for real</h3>
<p>The program starts three servers: the old one, the new one, and the door. The old one has a rule that nobody has written down. We send 200 customers through the door in each of five phases.</p>
{real('strangler', SHADOW, at(SHADOW, ('It is written nowhere', 'The secret of the old program. Every 50th customer is a student.'), ('if repaired and', 'The new program learns the rule only in phase 3.'), ('user % 100 < Door.percent', 'Decided by the number of the customer. Chance would show him two different prices in one hour.'), ('copy, _ = fetch(NEW', 'The new program answers as well, and nobody is told.'), ('Door.differ.append', 'This list is worth more than any document about the old system.')), needs=('http',), why='It opens three real servers on neighbouring ports.')}
<p>In phase 1 nothing happens, and that is its purpose. The door proves that it does no harm. In phase 2 all customers still get the old answer, and the door has found four differences: customer 50 pays 180.00 with the old program and would have paid 200.00 with the new one. Look at the numbers of the customers, 50, 100, and you nearly have the forgotten rule. After the repair there are no differences any more. Only then do 20 of 200 customers get the new program, and at last all of them do. If you leave out phase 3 by keeping repaired at False, phase 5 shows no differences either, because nobody is comparing any more. The mistake would be there all the same.</p>
<h3>Copies only for questions</h3>
<p>Shadow traffic has a trap. A question can be asked twice without harm. An order cannot. If you copy the request that charges a card, the customer pays twice. For such pieces you let the new program calculate everything and stop before the last step, or you give it its own database and a fake payment provider and compare what it would have done. And note that the copies cost work. The old program and everything behind it may see more load than before.</p>
<h3>The data, again</h3>
<p>Requests are easily redirected. The difficult part is the data, because for some time both programs need it. There are three ways, and they become harder from one to the next. The new program may read the old database for the time being, which is quick and ties both together, so it has to end one day. Or changes flow from the old one to the new one, by the change data capture that you know from the chapter on delivery, and the old one remains the owner until the switch. Or both write. Avoid the last one if you can, since two writers without a common transaction drift apart, as you have seen.</p>
<p>Decide for each fact at each moment who owns it. Write the day of the change of ownership into the plan. If you cannot say today which of the two is right when they differ, you are not ready for the next step.</p>
<h3>Scaffolding</h3>
<p>The door, the comparison, the flow of data from old to new, all of it will be thrown away at the end. Fowler calls this transitional architecture. It hurts to build something that is meant for the bin, and managers like to strike it from the plan. Think of the scaffolding at a house. Nobody would call it waste, because without it the workers would fall down.</p>
<h3>The fig that never finishes</h3>
<p>The usual failure of this pattern is quiet. The first pieces go well, the enthusiasm fades, and the last third of the old program stays for years, with a door, two databases and two teams. Then you pay for both worlds. So choose the order wisely, and begin with a piece that is small but really used, to learn the method. Then take the pieces that hurt most. Count what is left every month, and delete the old code on the day on which it is no longer called. A piece is finished only when its predecessor is gone.</p>
<h3>Old code is not worthless code</h3>
<p>Whoever looks at ten years of code sees strange conditions and thinks that they are rubbish. Much of it is, but some of it is the student discount. The new program is not better because it is new. It gets better by proving on real requests that it knows everything that the old one had learned.</p>
<p>Change over in pieces that you can take back, compare before you trust, and count the days until the scaffolding comes down.</p>
''', kw=['strangler fig', 'shadow traffic', 'canary', 'transitional architecture', 'proxy', 'dual write', 'big bang rewrite', 'Martin Fowler', 'migration'])

K.lesson('prime', 'The Prime Video case, read carefully', f'''
<h3>The headline and the text</h3>
<p>In May 2023 a sentence went round the world of software: Amazon leaves microservices and saves 90 percent. For some it was the end of an era. For others it was embarrassing, since the company that sells the building blocks had moved away from them. Most of those who argued had read the headline. In this lesson we read further, because the case is much more useful than the headline, and because reading cases well is a skill in itself.</p>
<p>One remark first, in keeping with this lesson. The original article by Marcin Kolny appeared on 22 March 2023 on the technology blog of Prime Video. Its old address no longer leads to it. What follows rests on the detailed report of InfoQ, on a second report and on a repost of the text. All numbers about the case come from there. All numbers in our animation and our program are invented, and they are marked as such.</p>
<h3>What was built</h3>
<p>Prime Video shows live events. The team for the quality of video wanted a tool that watches thousands of streams and notices when something is wrong: when the picture freezes, when it breaks into blocks, or when sound and picture drift apart. Notice what this is not. It is not Prime Video. It is one tool of one team, which looks at the streams from outside.</p>
<p>The first version had three kinds of parts. A converter turned the stream into single pictures and pieces of sound. Detectors looked at them for faults, each for a certain kind. And a conductor led the whole, started the steps in the right order and collected the results. All parts ran as functions in the cloud, small programs that are started for each task. The conductor was a service for workflows that is paid for each step. The pictures travelled from part to part through a store for files.</p>
<p>This was a reasonable way to begin. The team could build it quickly out of ready-made parts, and according to the article the tool was at first never meant to run at large scale.</p>
<h3>Where it broke</h3>
<p>Then it was to watch many more streams, and it hit a hard limit at about 5 percent of the expected load. Two things were responsible. The conductor made several steps for every second of every stream. There is a limit for how many steps an account may make, and each one costs money. And every picture was written into the store and loaded from there by each detector, millions of small transfers for data that nobody needed a second later.</p>
{viz('sdsvprime')}
<p>In our small model a hundred streams cause 2,400 paid actions in three seconds: 1,200 steps of the conductor, and 1,200 times saving and loading. None of them looks at a picture. All of it is the price of the distance between parts that need each other every second. In the second preset the converter leaves the picture in memory, the detectors read it there, and this number falls to zero.</p>
<h3>Calculate it yourself</h3>
{run('prime')}
<p>The prices in the program are invented, so please do not quote them. Only the shape counts. With a single stream the many parts cost 9 and the machine 70, because the machine is there even when it has nothing to do. Somewhere below ten streams the lines cross. With a thousand streams the parts cost 8,813 and the machines 1,400. The first design grows with every second of every stream, and the second one with the number of machines. Look also at the last line. With an invented limit of 800 steps per second the conductor stops at 200 streams, whatever you are willing to pay. Set steps to 1, and the bill of the many parts falls to about a quarter, although not one picture is looked at differently. This tells you where to look first: at the number of crossings per unit of work.</p>
<h3>What they did</h3>
<p>The team put the converter, the detectors and the conductor into one single process, so that pictures move through memory. It runs on ordinary rented servers with containers. The rough structure remained the same, there still are converters, detectors and something that leads them, and therefore much of the code could be used again. The costs of the infrastructure fell by more than 90 percent, and the tool could now cope with thousands of streams.</p>
<p>And then comes the part that the headline leaves out. In the first version you could add detectors at will, since each was a function of its own. Now all of them have to fit into one machine, and one day they did not. So the team started the program several times, each copy with a different selection of detectors, and put a light layer in front that distributes the streams. In other words, there are again several programs with a network between them. But the cut now runs elsewhere. A stream goes over the network once, and its pictures never do.</p>
{versus('What moved and what stayed', ['', 'First version', 'Second version'], [
    ['Pictures from part to part', 'Through a store, once for each detector', 'In memory'],
    ['Who leads the steps', 'A paid workflow service, several steps for each second of a stream', 'Code in the same process'],
    ['More streams', 'Until the limit for steps', 'More machines'],
    ['More detectors', 'Easy, another function', 'Several copies with different detectors'],
    ['Good for', 'A quick start, little or irregular load', 'Constantly high load']],
    'The second is not the better design. It is the better one for this load.')}
<h3>What it teaches</h3>
<p>The first lesson is a rule for cutting. Things that exchange a lot of data very often belong into the same process. You can estimate that before you build: multiply the number of crossings per unit of work by the units per second, and look at the price and the limit of a crossing. For our tool that takes five minutes on a piece of paper.</p>
<p>The second is about time. The first version was not a mistake. It proved that the idea works, before anybody knew whether it would be needed on a large scale. The mistake would have been to defend it afterwards. The team kept its structure and changed the borders, and this was possible because the parts were cleanly separated in the code. That is the modular monolith again, reached from the other side.</p>
<p>The third is about reading. The article itself says that the choice between services and one program has to be made case by case. Whoever quotes it as proof for the one or the other has not reached the end. When you meet such a case, ask four questions. What exactly was changed, the whole company or one tool? What was the load? What did they give up? And what would have to be the same in your system for the result to be the same?</p>
<h3>The belief that serverless is expensive</h3>
<p>Another conclusion that people draw is that functions in the cloud are too expensive. For work that comes rarely or in bursts they are often by far the cheapest, since you pay nothing while nothing happens. Our program shows it in its first line. What was expensive here was the transport and the leading of tiny steps, under constant load. A lorry is not expensive either, unless you use it to carry single screws from one table to the next.</p>
<p>A good case does not tell you what to do. It shows you which quantity somebody had overlooked, so that you look for it in your own drawing.</p>
''', kw=['Prime Video', 'serverless', 'Step Functions', 'orchestration cost', 'data transfer', 'cost model', 'crossings', 'case study', '2023'])

K.lesson('choosing', 'Gateways, meshes, farewells, and the decision', f'''
<h3>Moving to a larger flat</h3>
<p>Some people move because the children need rooms. Others move because the neighbours have moved. The first are content after a year, and the second notice that they now have to clean more. Before we come to the decision, let us look at the furniture that a landscape of services needs, because it belongs to the costs of the move. As with a flat, you can live without some of it for a while. In contrast to a flat, moving back is possible here, as Segment has shown.</p>
<h3>One door for the outside</h3>
<p>If there are twelve services, the app on the phone should not know twelve addresses. So one program stands in front, the <b>API gateway</b>. It ends the encryption, checks who is calling, limits the rate, and passes each request on to the service in charge. You know all these tasks from earlier chapters, and here they come together in one place, so that not every team has to build them again. What does not belong there is the business. As soon as the gateway knows discounts, every wish has to pass through it, and its team becomes the bottleneck for all the others.</p>
<p>The phone and the large screen often need different things. The phone wants one small answer, since each trip over the mobile network costs time. The screen wants everything. If one common API is to please both, it becomes either too talkative or too fat. So a small server is built for each kind of client, which asks the services and puts together exactly what this client needs. This is called a <b>backend for frontend</b>, or BFF, and it belongs to the team that builds the client. It is worth it when the clients really differ. With a single website it is one more program without a purpose.</p>
<h3>A helper beside every service</h3>
<p>Between the services you need timeouts, retries, encryption and measurements at every call. If the services are written in four languages, you need four libraries for that, which are all a little different. A <b>service mesh</b> takes this out of the program. Beside each copy runs a small proxy, all calls go through it, and it does these things in the same way for everybody, steered from one place. Known examples are Istio and Linkerd. In newer variants one proxy serves all copies on a machine, which saves memory, and the idea stays the same.</p>
<p>This is a strong tool with a weight of its own. Every call passes two additional programs, which costs a little time and memory for each copy, and a new system has to be operated that touches everything. The mesh also does not know whether a request may be repeated. For five services in one language a good library is enough. For two hundred in four languages the calculation is different.</p>
{table(['Tool', 'Which traffic', 'Who needs it'], [
    ['API gateway', 'From outside to the services', 'Nearly everyone with more than two or three services'],
    ['Backend for frontend', 'From one kind of client to the services', 'Teams with very different clients'],
    ['Service mesh', 'From service to service', 'Many services in several languages'],
    ['A shared library', 'From service to service', 'Few services in one language']])}
<p>Start with the first and the last line of this table. The other two answer problems that you will clearly feel before you need them.</p>
<h3>Saying goodbye to an old version</h3>
<p>Services change, and their users are other people with other plans. Additions are harmless, as you know from the chapter on encoding. Sometimes, however, something has to go. Then both versions live side by side for a while, and the question is how the users hear of it. An email goes to somebody who left the company two years ago. Therefore the message belongs where the program sees it, into the answer itself.</p>
<p>There are two standards for this. The header <b>Deprecation</b>, RFC 9745 of March 2025, says since when or from when a path should no longer be used. It still works. The header <b>Sunset</b>, RFC 8594 of May 2019, says from when it is expected to be gone. The program shows a server that sends both and a client that listens to them.</p>
{real('sunset', SUNSET, at(SUNSET, ('TODAY =', 'A fixed day, so that the output is the same every time.'), ('self.send_header("Deprecation"', 'An @ and a number of seconds since 1970. This is how the standard wants it.'), ('self.send_header("Sunset"', 'The older standard uses the usual date of HTTP.'), ('rel="deprecation"', 'Where a person can read what to do.'), ('left = parsedate', 'The client calculates how much time its owner has.')), needs=('http',), why='It sends real headers over a real connection.')}
<p>Both answers have the status 200, so the old path does its duty as before. Only the headers differ, and a client that writes them into its log reports 30 days before the end that something has to be done. The two dates are written in different ways, since the standards come from different years, and Sunset must not be earlier than Deprecation. If you call a third path of your own that starts with /v1/, it gets the same headers, for the rule applies to everything below it.</p>
<p>On the side of the server, count who still uses the old path. Before the last day switch it off for ten minutes, twice, at an announced time. Whoever has overlooked everything calls you then, and you can switch it on again.</p>
<h3>The decision</h3>
<p>Now for the question with which this chapter began. Start with one program that has clean walls. Fowler observed as early as 2015 that almost all successful stories about microservices that he knew had begun with a monolith that became too big, and that systems built as services from the start often got into serious trouble. The reason is easy to understand by now. You learn the right borders only by working, and moving a wall inside a program takes an afternoon.</p>
<p>Take a part out when you can name the reason, and when it is one of these. It needs a very different amount or kind of machine, such as much memory or a graphics card. It must be protected more strictly than the rest. It must stay alive when the rest is dead, or the rest must survive it. Or several teams demonstrably block one another at releases, although the walls are in order. If you only say that it would be cleaner, use a module.</p>
{steps('A shop with 14 developers asks', [
    'Pain 1: a release takes two hours, and there is one a day. The slow tests are the cause. Cure: split the tests into parallel parts. No service is needed.',
    'Pain 2: resizing pictures eats all processors at noon. Reason: another kind of machine, and nobody waits for the result. Take it out, with a queue in front.',
    'Pain 3: the reports slow down the database. Cure: a read replica. No service is needed.',
    'Pain 4: card numbers must be checked by auditors every year. A small separate service, or better a provider who takes this over, keeps the rest out of the audit.',
    'Result: one program with walls, one worker for pictures, and one separate part for cards. Two parts taken out, each with a sentence that explains why.'])}
<h3>The size of a company as an argument</h3>
<p>Netflix has a great many services, and from this some small firms conclude that this is the way to become like Netflix. The causality runs the other way. With thousands of engineers one has to find a form in which they do not constantly wait for one another. With eight engineers this problem does not exist, while the bill for forty services does. As a rough guide, there should be clearly fewer services than developers, and each should have one team that answers for it at night.</p>
<p>Write down for each border what you gain by the network and what you pay for it. If the left column stays empty, leave the wall and save yourself the road.</p>
{ladder(
    '<p>If you all sit in one room, you can simply ask one another. If everybody has a house of his own, you must write letters, and letters take time and get lost.</p>',
    '<p>Begin with one program and divide it into rooms with doors. Only give a part its own house if you can say why.</p>',
    '<p>Cut by business and not by technique. Each fact has one owner. Watch the calendar: what is always released together is one thing. Replace old programs piece by piece, with a door and shadow traffic.</p>',
    '<p>Count crossings per unit of work, multiply availabilities, and compare both with what independent releases are worth. Plan the way back as well, and measure couplings from history and not from drawings.</p>')}
{grow('Divide a small program into three modules, each with a door, and write a guard that checks the imports.', 'Replace one function of an old project with the strangler fig, with a door and a comparison of the answers.', 'Analyse the release history of a real system, name the pairs that belong together, and defend a proposal to join or to cut.')}
{lab('Grow a fig', '<p>Use strangler.py from this chapter. 1. Add a second path, /shipping/user/weight, to the old program, with a secret rule of your choice, and let a friend write the new version without telling him the rule. 2. Let the door collect differences and find the rule from the list alone. 3. Make the door save the percentage for each path, so that prices can be at 100 while shipping is at 10. 4. Break the new program on purpose at 10 percent, and let the door go back to the old one by itself when 5 of the last 20 answers were errors. You need nothing but Python 3 on Windows, macOS or Linux.</p>')}
''', kw=['API gateway', 'backend for frontend', 'BFF', 'service mesh', 'sidecar', 'Deprecation header', 'RFC 9745', 'Sunset header', 'RFC 8594', 'API versioning', 'monolith first'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Distance</b>: a network call takes thousands of times as long as a function call, and it can fail. Availabilities multiply along a chain.',
    '<b>Modular monolith</b>: one release, clear rooms, one door for each, and a program that guards the borders.',
    '<b>Bounded context</b>: an area in which a word has one meaning. Cut by business, with one owner for each fact.',
    '<b>Distributed monolith</b>: services that always move together. The history of releases reveals it.',
    '<b>Strangler fig</b>: a door, shadow traffic, a tenth, everybody, and then delete the old code.',
    '<b>Prime Video 2023</b>: one tool, too many crossings per second of video. Moving the border saved more than 90 percent.',
    '<b>Decision</b>: begin with one program, and take out a part only for a reason that fits into one sentence.'],
    'Next: testing distributed systems, or how to find the fault before the customer does.')}
{files('Two tasks: find circles between modules, and decide which program a customer meets.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What makes a program a monolith?', ['It is old', 'It is built and released as one piece', 'It has no modules', 'It is written in one file'], 1, 'Think of the release.', 'The word only says that everything goes out together. It can be new and well divided. That it is badly built is a prejudice.')
K.quiz('e', 'What is the largest new difficulty when a function call becomes a call over the network?', ['It needs another programming language', 'It is slow and may fail or remain without an answer', 'It needs more disk', 'It cannot carry numbers'], 1, 'What did the last line of the first program show?', 'A function always answers. A service may be away, slow or of an older version, so the caller needs a plan for that. The language may even stay the same.')
K.quiz('e', 'What is a bounded context?', ['A limit for the size of a program', 'An area in which each word has one agreed meaning', 'A timeout', 'A network with a firewall'], 1, 'The free bed in the hospital.', 'Within the line a word such as customer has one meaning, and outside it may have another. It has nothing to do with lines of code.')
K.quiz('e', 'What does the door do in the first step of a strangler fig?', ['It deletes the old program', 'It passes everything on to the old program', 'It sends everything to the new program', 'It blocks half of the customers'], 1, 'Nothing changes for anybody.', 'First the door has to prove that it does no harm. Only later does it decide who answers. Sending everything to the new program at once would be the big day that we want to avoid.')
K.quiz('m', 'Orders and customers have been released 12 times, always together. What does this suggest?', ['They are well decoupled', 'They are one unit with a network in the middle, and joining them is worth considering', 'Each needs its own database', 'They need a service mesh'], 1, 'Look at the calendar.', 'Independent services go out alone. If they never do, they pay for the network without getting the freedom. A mesh would only make the calls between them more comfortable.')
K.quiz('m', 'A shop is cut into a service for screens, one for rules and one for data. What happens with the wish for gift wrapping?', ['Only the rules change', 'Usually all three services change', 'Nothing changes', 'Only the data change'], 1, 'A button, a rule and a column.', 'A cut by technique puts a piece of every wish into every service. A cut by business would keep it in the orders.')
K.quiz('m', 'Why does the door in our program choose by the number of the customer and not by chance?', ['It is faster', 'The same customer should always meet the same program', 'Chance is not allowed in HTTP', 'So that students are found'], 1, 'Imagine reloading the page.', 'With chance one customer would see 180 and then 200 within a minute. A fixed rule also makes complaints easier to follow. Speed plays no role here.')
K.quiz('m', 'Which request must not simply be copied to the new program as shadow traffic?', ['Show the price of a book', 'Search for a title', 'Charge the credit card', 'List the last orders'], 2, 'Which one changes something?', 'A copied charge takes the money twice. Reading requests can be repeated without harm. For the charge the new program must stop before the last step, or talk to a fake provider.')
K.quiz('h', 'What was the main cause of the costs in the first version of the Prime Video tool?', ['The detectors calculated too slowly', 'The steps of the conductor and the transfer of pictures through a store, several times for each second of a stream', 'Too many developers', 'The language in which it was written'], 1, 'Count the crossings.', 'The article names the orchestration and the passing of data. The work of detecting itself was moved nearly unchanged. That is why moving the border helped so much.')
K.quiz('h', 'A path answers with a Deprecation date in the past and a Sunset date in two months. What does this mean?', ['It is already switched off', 'It still works, should no longer be used, and is expected to be gone in two months', 'It is new', 'The two dates contradict each other'], 1, 'Two headers, two statements.', 'Deprecation says that one should move on, and Sunset says when it will probably be switched off. Sunset must not be earlier than Deprecation, so this order is correct.')
K.quiz('h', 'A team of 9 people has a monolith in which every change breaks something elsewhere. What should come first?', ['Cut it into 12 services', 'Draw borders between modules and let a program guard them', 'Install a service mesh', 'Rewrite it from scratch'], 1, 'Which illness is it?', 'The missing borders are the problem. If you cut now, the confusion moves into the network and becomes harder to see. A rewrite loses all the rules that nobody has written down.')
K.quiz('x', 'Service A calls B, and B calls C and D. All must answer, and each works 99.9 percent of the time. A copy of the data of C and D is put into B. What changes?', ['Nothing', 'The request now depends on two services and not on four, so it fails about half as often, and B may show data that are a little old', 'It becomes four times faster in every case', 'C and D can be deleted'], 1, 'Multiply again with fewer factors.', '0.999 to the power of 4 is 99.6 percent, and to the power of 2 it is 99.8 percent. The failures fall from 0.4 to 0.2 percent. C and D remain the owners of the data, so they cannot be deleted, and the copy may be a little behind.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A page asks another service once for each of 30 orders, 4 ms each, one after the other. How many ms are spent waiting?', '120', 'Number of calls times the time of one.', ['Calls: 30.', 'Each takes 4 ms.', eq('30 × 4 = 120 ms')], check=120)
K.calc('e', '6 wishes cause 15 changes in services. How many changes is that for each wish?', '2.5', 'Divide.', ['Changes: 15.', 'Wishes: 6.', eq('15 ÷ 6 = 2.5')], check=2.5)
K.calc('m', 'A request needs 3 services, each available 99 percent of the time. How many percent is the request available? Two decimals.', '97.03', 'Multiply.', ['0.99 × 0.99 = 0.9801', '0.9801 × 0.99 = 0.970299', eq('97.03 percent')], check=97.03, tol=0.01)
K.calc('m', 'A tool makes 5 paid steps for each second of a stream. How many million steps do 200 streams make in one day of 86,400 seconds?', '86.4', 'Steps per second first.', ['In each second: 5 × 200 = 1,000.', 'In a day: 1,000 × 86,400.', eq('86,400,000 = 86.4 million')], check=86.4)
K.calc('m', 'Orders were released 8 times and stock 6 times, 4 of these together. How many percent of all releases of either were common ones?', '40', 'Do not count the common ones twice.', ['All releases of either: 8 + 6 − 4 = 10.', 'Common: 4.', eq('4 ÷ 10 = 40 percent')], check=40)
K.calc('h', 'A machine costs 60 a day and copes with 40 streams. The version with many parts costs 3 a day for each stream. From how many streams on is one machine cheaper?', '21', 'Where do the two costs meet?', ['Equal costs: 3 × n = 60, so n = 20.', 'At 20 both cost 60.', eq('from 21 streams on, 63 > 60')], check=21)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('circle', 'm', 'Find the circle between modules',
         '<p>Write <code>circle(uses)</code>. uses is a dict from the name of a module to the list of modules it uses. Return the sorted list of all modules that are part of a circle, that means that they can reach themselves by following the uses. A module that merely leads into a circle does not belong to it. A name without an entry uses nothing.</p>',
         '''
def circle(uses):
    # your code here
    return None
''', [('circle({"orders": ["catalogue"], "payment": ["orders"], "catalogue": []})', []), ('circle({"orders": ["payment"], "payment": ["orders"], "reports": ["orders"]})', ['orders', 'payment']), ('circle({"a": ["b"], "b": ["c"], "c": ["a"], "d": ["d"]})', ['a', 'b', 'c', 'd']), ('circle({"a": ["x"]})', [])],
         '''
def circle(uses):
    def reach(start):
        seen, todo = set(), list(uses.get(start, []))
        while todo:
            m = todo.pop()
            if m not in seen:
                seen.add(m)
                todo.extend(uses.get(m, []))
        return seen
    return sorted(m for m in uses if m in reach(m))
''', 'From each module, collect everything that can be reached. Is the module itself among it?', '<p>Modules in a circle can only be understood, tested and taken out together, so in truth they are one module. A guard in the build should run this check on the list of what has been agreed.</p>')
K.assign('door', 'm', 'Which program does the customer meet',
         '<p>Write <code>route(path, user, plan)</code>. plan is a dict from the beginning of a path to the percentage of customers who get the new program, for example <code>{"/price": 10}</code>. The longest beginning that fits decides. A customer gets <code>"new"</code> if <code>user % 100</code> is smaller than the percentage, and otherwise <code>"old"</code>. A path that is not in the plan goes to <code>"old"</code>.</p>',
         '''
def route(path, user, plan):
    # your code here
    return ""
''', [('route("/price/7", 105, {"/price": 10})', 'new'), ('route("/price/7", 110, {"/price": 10})', 'old'), ('route("/price/students", 5, {"/price": 100, "/price/students": 0})', 'old'), ('route("/basket", 5, {"/price": 100})', 'old'), ('route("/basket", 99, {"/": 100})', 'new')],
         '''
def route(path, user, plan):
    fitting = [p for p in plan if path.startswith(p)]
    if not fitting:
        return "old"
    return "new" if user % 100 < plan[max(fitting, key=len)] else "old"
''', 'First collect all beginnings that fit, and then take the longest one.', '<p>The unknown path goes to the old program, since that one knows everything. The longest beginning lets you keep a difficult corner back while the rest has already moved. And because the number of the customer decides, he meets the same program every time.</p>')

K.must('Distance', 'A network call is thousands of times slower than a function call, and it can fail. Availability of a chain = product of its parts.')
K.must('Modular monolith first', 'One release, one door for each module, private tables, and a guard in the build. Take a part out only for a reason in one sentence.')
K.must('Bounded context', 'Cut where the meaning of words changes. One owner for each fact. Most wishes should stay in one house.')
K.must('Distributed monolith', 'Always released together, one shared table, or down together. Look at the release history, then join or cut the rope.')
K.must('Strangler fig', 'Door, shadow traffic, 10 percent, 100 percent, delete. Copy only requests that read.')

T = K.topic(
    slug='sd-microservices', topic='sd-microservices', step=(2, 'Services that hold', 'sd-e2', 'What is inside a service, how it survives the trouble of its neighbours, when to split it, and how to test the whole.', 'Advanced'),
    title='Monolith to microservices and back', short='Monolith or microservices', badge='6.8', minutes=140,
    lead='One program or many, decided with numbers and not by fashion: what the network costs, walls inside one program, where to cut, how to recognise services that only move together, how to replace an old program while it runs, and what the Prime Video case really says.',
    desc='monolith, modular monolith, microservices, bounded context, domain-driven design, Conway\u2019s law, anti-corruption layer, distributed monolith, coupling, strangler fig, shadow traffic, Prime Video 2023, Segment, Shopify, API gateway, backend for frontend, service mesh, sidecar, Deprecation header, Sunset header, API versioning',
    summary='Monolith, modular monolith, bounded contexts, the distributed monolith, the strangler fig with real servers, the Prime Video case read carefully, and a way to decide.',
    keywords=['microservices', 'modular monolith', 'bounded context', 'distributed monolith', 'strangler fig', 'service mesh', 'BFF'],
    recap='<p>Draw the borders first, count what crosses them, and pay for a network only where it buys you something.</p>',
    added='2026-12-25')
