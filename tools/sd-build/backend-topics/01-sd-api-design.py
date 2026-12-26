# Backend engineering 6.1: API styles. Checked against RFC 9457 (problem details, July 2023, obsoletes RFC 7807: type,
# status, title, detail, instance, about:blank, clients ignore unknown members), RFC 7396 (JSON merge patch, null removes),
# MDN on idempotent methods and on If-Match (strong comparison, 412, lost update), "Evolving API Pagination at Slack"
# (15 August 2017), "The GitHub GraphQL API" (14 September 2016), graphql.org "Serving over HTTP" and the DataLoader README,
# the grpc.io guides on deadlines and core concepts, the Stripe pages on webhooks (signature, 5 minutes, three days) and "APIs
# as infrastructure" (5 August 2017), the OpenAPI specification page (3.2). The programs ran on Postgres 16, graphql-core
# 3.3.2 and grpcio 1.86.1. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-api-design')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('repeat', r'''
# The answer got lost, so the client sends the same request a second time. What does the shop look like then?
import copy

def handle(shop, method, order, body=None):
    if method == "PUT":                                  # this is how order 7 shall look
        shop["orders"][order] = body
    elif method == "DELETE":                             # order 7 shall not exist
        shop["orders"].pop(order, None)
    elif method == "PATCH":                              # change a part, here: add to the amount
        shop["orders"][order]["cups"] += body["add"]
    elif method == "POST":                               # make a new one, the server picks the number
        shop["next"] += 1
        shop["orders"][shop["next"]] = body

start = {"next": 7, "orders": {7: {"cups": 2}}}
for method, body in (("PUT", {"cups": 5}), ("DELETE", None), ("PATCH", {"add": 1}), ("POST", {"cups": 1})):
    shop = copy.deepcopy(start)
    handle(shop, method, 7, body)
    once = copy.deepcopy(shop["orders"])
    handle(shop, method, 7, body)
    twice = shop["orders"]
    print(f"{method:6s} once {once}")
    print(f"       twice {twice}   {'the same' if once == twice else 'NOT the same'}")
''')

SHOP = r'''
# A small REST API for orders, with real status codes and errors in the format of RFC 9457.
import http.client
import json
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
orders = {1: {"id": 1, "cups": 2, "state": "paid"}}


class Problem(Exception):
    def __init__(self, status, kind, title, **more):
        self.status, self.body = status, {"type": f"https://shop.example/problems/{kind}", "title": title, "status": status, **more}


class Api(BaseHTTPRequestHandler):
    wbufsize = -1

    def answer(self, status, body=None, kind="application/json", **headers):
        raw = json.dumps(body).encode() if body is not None else b""
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        if raw:
            self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def order(self):
        number = int(re.fullmatch(r"/orders/(\d+)", self.path)[1])
        if number not in orders:
            raise Problem(404, "no-such-order", "There is no such order", instance=self.path)
        return orders[number]

    def do_GET(self):
        self.answer(200, self.order())

    def do_POST(self):                                              # POST /orders makes a new order
        try:
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        except ValueError:
            raise Problem(400, "not-json", "The body is not valid JSON")
        errors = []
        if type(data.get("cups")) is not int or not 1 <= data["cups"] <= 20:
            errors.append({"field": "cups", "problem": "must be a whole number from 1 to 20"})
        if not data.get("town"):
            errors.append({"field": "town", "problem": "is missing"})
        if errors:
            raise Problem(422, "invalid-order", "The order has mistakes", errors=errors)
        number = max(orders) + 1
        orders[number] = {"id": number, "cups": data["cups"], "state": "new"}
        self.answer(201, orders[number], Location=f"/orders/{number}")

    def do_DELETE(self):
        order = self.order()
        if order["state"] == "paid":
            raise Problem(409, "already-paid", "A paid order cannot be deleted", detail="Ask for a refund.", state="paid")
        del orders[order["id"]]
        self.answer(204)

    def handle_one_request(self):                                   # one place that turns every Problem into an answer
        try:
            super().handle_one_request()
        except Problem as p:
            self.answer(p.status, p.body, "application/problem+json")

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", PORT), Api)
threading.Thread(target=server.serve_forever, daemon=True).start()


def call(method, path, body=None):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    c.request(method, path, body if isinstance(body, str) else json.dumps(body) if body else None)
    r = c.getresponse()
    text = r.read().decode()
    print(f"{method} {path}\n   {r.status} {r.reason}" + (f", Location {r.getheader('Location')}" if r.getheader("Location") else ""))
    if text:
        print("  ", text)


call("GET", "/orders/1")
call("POST", "/orders", {"cups": 3, "town": "Pune"})
call("GET", "/orders/2")
call("POST", "/orders", {"cups": 500})
call("POST", "/orders", "{cups: 3")
call("DELETE", "/orders/1")
call("DELETE", "/orders/2")
call("DELETE", "/orders/2")
server.shutdown()
'''

PAGES = r'''
# Two ways to turn pages over the same 200,000 orders in a real Postgres.
import base64
import json
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE orders (id bigint PRIMARY KEY, placed timestamptz NOT NULL, cups int NOT NULL)")
db.execute("""INSERT INTO orders SELECT g, timestamptz '2026-01-01' + (g / 3) * interval '1 second', g % 9 + 1
              FROM generate_series(1, 200000) g""")            # three orders share each second
db.execute("CREATE INDEX newest ON orders (placed DESC, id DESC)")
db.execute("VACUUM ANALYZE orders")


def blocks(sql, args):                                          # pages of 8 kB that Postgres had to look at
    plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql, args).fetchone()[0][0]["Plan"]
    return plan["Shared Hit Blocks"] + plan["Shared Read Blocks"]


OFFSET = "SELECT id, placed FROM orders ORDER BY placed DESC, id DESC LIMIT %s OFFSET %s"
FIRST = "SELECT id, placed FROM orders ORDER BY placed DESC, id DESC LIMIT %s"
AFTER = "SELECT id, placed FROM orders WHERE (placed, id) < (%s, %s) ORDER BY placed DESC, id DESC LIMIT %s"


def encode(row):                                                # the cursor: where the last page stopped
    return base64.urlsafe_b64encode(json.dumps([row[1].isoformat(), row[0]]).encode()).decode()


def page(size, cursor=None):
    if cursor is None:
        rows = db.execute(FIRST, (size + 1,)).fetchall()
    else:
        placed, number = json.loads(base64.urlsafe_b64decode(cursor))
        rows = db.execute(AFTER, (placed, number, size + 1)).fetchall()
    more = len(rows) > size                                     # one row too many tells us that a next page exists
    rows = rows[:size]
    return [r[0] for r in rows], encode(rows[-1]) if more else None


print("blocks read for a page of 20 orders")
for deep in (0, 1000, 10000, 100000):
    row = db.execute(OFFSET, (1, deep)).fetchone()
    print(f"  after {deep:7,d} orders: offset {blocks(OFFSET, (20, deep)):5,d}   cursor {blocks(AFTER, (row[1], row[0], 20)):3d}")

print("a reader turns the page while 2 new orders arrive")
first = [r[0] for r in db.execute(OFFSET, (4, 0))]
ids, cursor = page(4)
db.execute("INSERT INTO orders VALUES (200001, '2026-02-01', 1), (200002, '2026-02-01', 1)")
print("  offset: page 1", first, " page 2", [r[0] for r in db.execute(OFFSET, (4, 4))])
print("  cursor: page 1", ids, " page 2", page(4, cursor)[0])
print("  the cursor looks like", cursor)
print("  and means            ", base64.urlsafe_b64decode(cursor).decode())

seen, cursor, pages = [], None, 0
while True:
    ids, cursor = page(5000, cursor)
    seen += ids
    pages += 1
    if cursor is None:
        break
print(f"walked {pages} pages, {len(seen):,d} orders, each once: {len(seen) == len(set(seen)) == 200002}")
'''

ETAG = r'''
# Version tags over real HTTP: they save bytes when we read, and they save work when two people write.
import hashlib
import http.client
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
page = {"title": "Opening hours", "text": "Open from 9 to 5. " * 40}
lock = threading.Lock()


def tag():                                                          # a fingerprint of the content, in quotes
    return '"' + hashlib.sha256(json.dumps(page, sort_keys=True).encode()).hexdigest()[:10] + '"'


class Api(BaseHTTPRequestHandler):
    wbufsize = -1

    def answer(self, status, body=b"", **headers):
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("If-None-Match") == tag():              # you have this version already
            return self.answer(304, ETag=tag())
        self.answer(200, json.dumps(page).encode(), ETag=tag())

    def do_PUT(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        want = self.headers.get("If-Match")
        if want is None:
            return self.answer(428)                                 # say which version you have changed
        with lock:                                                  # compare and write as one step
            if want != tag():
                return self.answer(412, ETag=tag())
            page.update(body)
            self.answer(200, ETag=tag())

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", PORT), Api)
threading.Thread(target=server.serve_forever, daemon=True).start()


def call(who, method, body=None, **headers):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    c.request(method, "/pages/hours", json.dumps(body) if body else None, {k.replace("_", "-"): v for k, v in headers.items()})
    r = c.getresponse()
    raw = r.read()
    note = " ".join(f"{k} {v}" for k, v in headers.items()).replace("_", "-")
    print(f"{who:6s} {method} {note:28s} -> {r.status} {r.reason}, {len(raw)} bytes, ETag {r.getheader('ETag')}")
    return r.getheader("ETag"), raw


old, _ = call("phone", "GET")
call("phone", "GET", If_None_Match=old)
print()
tag_a, _ = call("Asha", "GET")
tag_b, _ = call("Ben", "GET")
call("Asha", "PUT", {"text": "Open from 8 to 5."}, If_Match=tag_a)
call("Ben", "PUT", {"title": "Hours"}, If_Match=tag_b)
new, raw = call("Ben", "GET")
print("Ben now sees:", json.loads(raw)["text"])
call("Ben", "PUT", {"title": "Hours"}, If_Match=new)
call("Carl", "PUT", {"text": "Closed."})
print("at the end:", page)
server.shutdown()
'''

K.code('breaking', r'''
# A tiny guard for an API. It compares two versions of the contract and names every change that can break a client.
old = {"request": {"cups": ("int", True), "note": ("text", False)},
       "answer": {"id": "int", "state": "text", "verified": "bool"}}
new = {"request": {"cups": ("int", True), "note": ("text", False), "town": ("text", True), "gift": ("bool", False)},
       "answer": {"id": "text", "state": "text", "status": "text"}}

def compare(old, new):
    found = []
    for name, (kind, needed) in new["request"].items():
        if name not in old["request"]:
            found.append((needed, f"request: new field {name}" + (", required" if needed else ", optional")))
        elif needed and not old["request"][name][1]:
            found.append((True, f"request: {name} became required"))
    for name, kind in old["answer"].items():
        if name not in new["answer"]:
            found.append((True, f"answer: {name} is gone"))
        elif new["answer"][name] != kind:
            found.append((True, f"answer: {name} was {kind}, is {new['answer'][name]}"))
    for name in new["answer"]:
        if name not in old["answer"]:
            found.append((False, f"answer: new field {name}"))
    return found

changes = compare(old, new)
for breaks, text in changes:
    print("BREAKS" if breaks else "ok    ", text)
print("the build", "stops" if any(b for b, _ in changes) else "goes on")
''')

GRAPH = r'''
# One GraphQL query on a real Postgres, first with the naive way to load authors, then with a DataLoader.
import asyncio
import json
import os

import psycopg
from graphql import build_schema, graphql

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE author (id int PRIMARY KEY, name text)")
db.execute("CREATE TABLE book (id int PRIMARY KEY, title text, author_id int REFERENCES author)")
db.execute("INSERT INTO author SELECT g, 'Author ' || g FROM generate_series(1, 20) g")
db.execute("INSERT INTO book SELECT g, 'Book ' || g, g % 20 + 1 FROM generate_series(1, 100) g")
log = []


def ask(sql, *args):                                       # every query of this program goes through here
    log.append(sql)
    return db.execute(sql, args).fetchall()


schema = build_schema("""
    type Author { id: Int!  name: String! }
    type Book   { id: Int!  title: String!  author: Author  price: Int }
    type Query  { books(first: Int = 10): [Book!]! }
""")


class DataLoader:
    """Collects the keys of one moment and loads them all with one call."""
    def __init__(self, load_many):
        self.load_many, self.waiting, self.known = load_many, {}, {}

    def load(self, key):
        if key not in self.known:
            if not self.waiting:                           # the first key of this round: run when all others have asked
                asyncio.get_running_loop().call_soon(self.flush)
            self.known[key] = self.waiting[key] = asyncio.get_running_loop().create_future()
        return self.known[key]

    def flush(self):
        batch, self.waiting = self.waiting, {}
        for future, value in zip(batch.values(), self.load_many(list(batch))):
            future.set_result(value)


def authors_by_id(ids):                                    # as many answers as keys, in the same order
    rows = {r[0]: r for r in ask("SELECT id, name FROM author WHERE id = ANY(%s)", ids)}
    return [{"id": i, "name": rows[i][1]} if i in rows else None for i in ids]


class Root:
    def books(self, info, first):
        return [{"id": b[0], "title": b[1], "author": one_author(b[2]), "price": price(b[0])}
                for b in ask("SELECT id, title, author_id FROM book ORDER BY id LIMIT %s", first)]


def one_author(key):
    def resolve(info):                                     # runs only when the query asks for the author
        return info.context["authors"](key)
    return resolve


def price(book):
    def resolve(info):
        if book == 2:
            raise RuntimeError("the price service is down")
        return 100 + book
    return resolve


def show(name, query, context):
    log.clear()
    result = asyncio.run(graphql(schema, query, root_value=Root(), context_value=context))
    print(f"{name}: {len(log)} queries at the database")
    return result


LIST = "{ books(first: 50) { title author { name } } }"
show("one by one", LIST, {"authors": lambda key: authors_by_id([key])[0]})
show("DataLoader", LIST, {"authors": DataLoader(authors_by_id).load})
show("titles only", "{ books(first: 50) { title } }", {})
print(log[-1])
print()
r = show("small query", "{ books(first: 2) { title price author { name } } }", {"authors": DataLoader(authors_by_id).load})
print(json.dumps(r.data))
print("errors:", [(e.message, e.path) for e in r.errors])
r = show("wrong field", "{ books { colour } }", {})
print("errors:", r.errors[0].message, "| data:", r.data)
'''

DEADLINE = r'''
# Three real gRPC services in a row. The caller gives a deadline, and it travels with the call.
import os
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import grpc

folder = tempfile.mkdtemp()
open(os.path.join(folder, "shop.proto"), "w").write("""
syntax = "proto3";
package shop;
message StockRequest { int32 product = 1; }
message StockReply   { int32 pieces = 1; }
service Stock { rpc Check (StockRequest) returns (StockReply); }
""")
sys.path.append(folder)
shop, rpc = grpc.protos_and_services("shop.proto")             # the contract becomes Python classes
PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
log, lock, begin = [], threading.Lock(), 0.0


def say(who, text):
    with lock:
        log.append(f"{who:9s} {text}")


def about(seconds):
    return f"about {round(seconds, 1)} s"


class Warehouse(rpc.StockServicer):                            # the last one: slow work in five pieces
    def Check(self, request, context):
        say("warehouse", f"has {about(context.time_remaining())} left" if context.time_remaining() < 1e6 else "has no deadline at all")
        for piece in range(1, 6):
            if not context.is_active():                        # nobody waits any more
                say("warehouse", f"stops before piece {piece} of 5, the caller is gone")
                return shop.StockReply()
            time.sleep(0.2)
        say("warehouse", "did all 5 pieces")
        return shop.StockReply(pieces=7)


class Middle(rpc.StockServicer):                               # calls the warehouse, passes the deadline on or forgets it
    def __init__(self, stub, passes_on):
        self.stub, self.passes_on = stub, passes_on

    def Check(self, request, context):
        time.sleep(0.2)                                        # its own work
        left = context.time_remaining()
        say("middle", f"has {about(left)} left")
        try:
            return self.stub.Check(request, timeout=left if self.passes_on else None)
        except grpc.RpcError as e:
            context.abort(e.code(), "the warehouse was too slow")


def serve(servicer, port):
    server = grpc.server(ThreadPoolExecutor(4))
    rpc.add_StockServicer_to_server(servicer, server)
    server.add_insecure_port(f"127.0.0.1:{port}")
    server.start()
    return server, rpc.StockStub(grpc.insecure_channel(f"127.0.0.1:{port}"))


warehouse, to_warehouse = serve(Warehouse(), PORT)
polite, to_polite = serve(Middle(to_warehouse, True), PORT + 1)
careless, to_careless = serve(Middle(to_warehouse, False), PORT + 2)

for name, stub, seconds in (("deadline 2 s, passed on", to_polite, 2.0), ("deadline 0.7 s, passed on", to_polite, 0.7),
                            ("deadline 0.7 s, forgotten on the way", to_careless, 0.7)):
    log.clear()
    print(name)
    start = time.perf_counter()
    try:
        say("client", f"gets {stub.Check(shop.StockRequest(product=5), timeout=seconds).pieces} pieces")
    except grpc.RpcError as e:
        say("client", f"gets {e.code().name} after {about(time.perf_counter() - start)}")
    time.sleep(1.2)                                            # let the servers finish what they do
    print("  " + "\n  ".join(log))

wire = shop.StockRequest(product=5).SerializeToString()
print("the request on the wire:", wire.hex(" "), f"({len(wire)} bytes), as JSON", '{"product":5}', "(13 bytes)")
for s in (warehouse, polite, careless):
    s.stop(None)
'''

K.code('signature', r'''
# How a receiver checks that a webhook is real, whole and fresh. The sender and the receiver share a secret.
import hashlib
import hmac

SECRET = b"whsec_demo_only"

def sign(body, now):
    text = f"{now}.".encode() + body                          # the time is a part of what is signed
    return f"t={now},v1={hmac.new(SECRET, text, hashlib.sha256).hexdigest()}"

handled = set()

def receive(header, body, event_id, now):
    parts = dict(p.split("=", 1) for p in header.split(","))
    right = hmac.new(SECRET, f"{parts['t']}.".encode() + body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(right, parts["v1"]):           # takes equally long wherever the first difference is
        return "400 wrong signature"
    if abs(now - int(parts["t"])) > 300:
        return "400 too old"
    if event_id in handled:
        return "200 already handled"
    handled.add(event_id)
    return "200 put into the queue"

body = b'{"id":"evt_1","type":"order.paid","amount":500}'
header = sign(body, 1000)
print(header[:30] + "...")
print("the real one        :", receive(header, body, "evt_1", 1002))
print("sent again          :", receive(sign(body, 1060), body, "evt_1", 1061))
print("amount changed      :", receive(header, body.replace(b"500", b"900"), "evt_1", 1002))
print("one space added     :", receive(header, body.replace(b":", b": "), "evt_1", 1002))
print("replayed an hour on :", receive(header, body, "evt_1", 4600))
print("new time, old seal  :", receive(header.replace("t=1000", "t=4600"), body, "evt_1", 4600))
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('rest', 'Things with addresses: REST', f'''
<h3>The cloakroom of a theatre</h3>
<p>You arrive at a theatre and hand your coat to the attendant. She hangs it up and gives you a small tag with the number 48. Later you can come back and say: show me number 48, exchange number 48, give number 48 back. You do not need to know where in the long rows your coat hangs, and she does not need to know why you want it. There are thousands of coats, but only a handful of things that anybody can ask her to do, and every guest understands them after one visit.</p>
<p>Many interfaces between programs are built in the same way. An API, an application programming interface, is the list of requests that one program accepts from others, together with the answers it promises. In the style called REST, everything the program looks after is a <b>resource</b>, which simply means a thing with an address. The tag is the address, for example <code>/orders/48</code>. The few actions are the methods of HTTP: GET to look, POST to hand in something new, PUT to replace, PATCH to change a part and DELETE to remove. The comparison ends at the coat itself. A guest takes the real coat home, while a client of an API only ever gets a description of the thing, usually as JSON text, and the thing stays on the server.</p>
<h3>What happened before there was a common way</h3>
<p>Imagine a shop whose programmers invent one address for each action: <code>/createOrder</code>, <code>/getOrderById</code>, <code>/order_remove</code>, <code>/doRefund2</code>. After two years there are 140 of them, and a new colleague has to read about each one, because the name of one tells you nothing about the next. Worse, the machines in between cannot help. The caches and load balancers from the earlier chapters see only opaque words, so a cache does not dare to keep anything and a proxy does not dare to send a request a second time.</p>
<p>With resources the list becomes short and regular. If you know that <code>/orders</code> exists, you can guess that GET on it lists orders, that POST on it makes one, and that <code>/orders/48/items</code> holds the items of one order. The nouns belong to your business, the verbs belong to everybody.</p>
<h3>What each verb promises</h3>
<p>The verbs are more than habits, because each carries a promise that other software relies on. A method is <b>safe</b> when it only looks and changes nothing, as GET does. That is why a cache may store the answer and a search engine may follow the link. A method is <b>idempotent</b> when doing it twice leaves the server in the same state as doing it once. We met this word in the chapter on delivery, where a lost answer forced a client to ask again. PUT and DELETE are idempotent by definition, POST and PATCH are not guaranteed to be.</p>
<p>The next program shows the difference with one lost answer. A client sends each kind of request, hears nothing and sends it again. We print the orders of the shop after the first and after the second time.</p>
{run('repeat')}
<p>PUT says how order 7 shall look, namely five cups, so saying it twice changes nothing more. DELETE removed the order the first time and found nothing to remove the second time, and in both cases the order is gone. PATCH in this shop means add one cup, so the repetition added a second one. POST made order 8 and then order 9, although the customer wanted one. If you change the PATCH so that it carries the final number instead of the difference, it becomes repeatable as well, and this is a good habit. For POST you need the idempotency key from the chapter on delivery.</p>
<h3>The answer has a number, and the number is for machines</h3>
<p>Every answer starts with a status code of three digits, and the first digit says who has to act. Codes from 200 mean that it worked. Codes from 300 mean look somewhere else, or use the copy you have. Codes from 400 mean that the client did something wrong, so sending the same request again will fail again. Codes from 500 mean that the server failed, so trying later may help. A retry library, a load balancer and an alarm all decide by this first digit, and none of them reads your text.</p>
<p>That is why an answer with status 200 and the body <code>{{"error": "not found"}}</code> does real harm. The dashboard shows a perfect day while every customer sees an error. Use the honest number, and put the explanation for people into the body.</p>
<h3>One shape for every error</h3>
<p>If every team invents its own error body, every client needs one parser for each team. RFC 9457, published in July 2023, describes a common shape called problem details. It is a small JSON object with the media type <code>application/problem+json</code>. The member <code>type</code> is a web address that names the kind of problem and never changes, <code>title</code> is a short sentence for people, <code>status</code> repeats the number, <code>detail</code> speaks about this one case, and <code>instance</code> names the single occurrence. You may add members of your own, and clients must ignore those they do not know, so you can add more later without breaking anybody.</p>
<p>Here is a small shop API with all of this. The program starts a real server, sends eight requests and prints the answers. Watch the numbers, and watch the second and the last DELETE.</p>
{real('shop_api', SHOP, at(SHOP, ('class Problem', 'Every expected error of this API is raised as one of these.'), ('raise Problem(404', 'The address is well formed, but there is nothing behind it.'), ('raise Problem(400', 'The text cannot even be read.'), ('raise Problem(422', 'The text can be read, but its content makes no sense. All mistakes come in one answer.'), ('self.answer(201', 'Something new exists now, and Location says where.'), ('raise Problem(409', 'The request is fine, but the present state forbids it.'), ('self.answer(204)', 'It worked, and there is nothing to say.'), ('application/problem+json")', 'The media type of RFC 9457.')), needs=('http',), why='It starts a web server.')}
<p>The first answer is 200 with the order. POST gives 201, which means created, and the header Location carries the address of the new thing, so the client can fetch it in the next line. The order for 500 cups gets 422 with two entries in <code>errors</code>, so that a form can mark both fields at once and the customer does not have to fail twice. The broken JSON gets 400. Order 1 is paid, so deleting it is refused with 409, and the extra member <code>state</code> tells the program why. Order 2 can be deleted and gives 204. The same DELETE again gives 404, and this surprises people who have learned that DELETE is idempotent. The promise is about the state of the server and not about the answer. After both requests order 2 is gone, and that is all that was promised.</p>
<h3>Where REST starts to hurt</h3>
<p>Not everything is a thing. Cancelling a trip, paying an invoice or merging two accounts are events with rules, and squeezing them into a PUT on a field hides those rules. The usual way out is to make the event itself a thing: <code>POST /orders/48/refunds</code> creates a refund, which then has its own address, state and history. A second pain is the number of trips. A phone screen that needs a customer, five orders and the picture of each product may need seven requests, and over a mobile network every round trip is felt. The lesson on GraphQL deals with that.</p>
<p>Never put the inside of your system into an error. A stack trace or an SQL text in <code>detail</code> helps nobody who is honest and tells an attacker a lot. Write the details to your own log, together with a random number that you also show to the customer.</p>
<p>Some people believe that an API is REST as soon as it speaks JSON over HTTP. The format is not the point. An address <code>/doRefund2</code> with JSON is still a private phone line, while honest methods and honest status codes let every cache, proxy and library in the world work for you without knowing you. So give your things addresses, use the verbs for what they promise, and tell the truth in the first digit.</p>
''', kw=['API', 'REST', 'resource', 'method', 'GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'safe', 'idempotent', 'status code', 'problem details', 'RFC 9457', '404', '409', '422'])

K.lesson('paging', 'Turning pages in a list that never stands still', f'''
<h3>The librarian and the bookmark</h3>
<p>A librarian reads you the list of newly arrived books, ten at a time. When she stops after the tenth, there are two ways to remember the place. She can note that she has read ten, and next time count ten from the top. Or she can put a bookmark behind the last title. If nobody touches the list, both work. But new books arrive all day and are written at the top. When she comes back and counts ten from the top, two of the ten are new, so she reads you two titles that you have already heard. The bookmark does not care, because it sticks to a title and not to a number.</p>
<p>The list is the answer of an API, the ten are a <b>page</b>, and handing out a long list in pieces is called pagination. Counting from the top is <b>offset</b> pagination. The bookmark is a <b>cursor</b>. There is one difference to the library: a librarian who counts to ten is as quick as one who opens a bookmark, while a database that has to count to 100,000 is not.</p>
<h3>Why an API must cut its lists</h3>
<p>On the first day the table has 30 orders, and <code>GET /orders</code> returns all of them in a few kilobytes. Two years later there are 2 million, each 300 bytes long, and the same harmless request wants to send 600 MB. The server builds the text in memory, the phone tries to read it, and both fail. So every list needs a limit from the first day, and the server must enforce a maximum even if the client asks for more. Adding a limit later breaks clients who believe that they always receive everything.</p>
<h3>The obvious way, and its two faults</h3>
<p>SQL offers <code>LIMIT 20 OFFSET 40</code>, which means skip 40 rows and then give me 20. It is easy to build, and a client can jump to page 17. The first fault is the one of the librarian: when rows are added or deleted at the front, everything behind moves, and the reader sees entries twice or misses some. Missing is worse than seeing twice, because nobody notices it.</p>
<p>The second fault is the work. The database cannot jump to row 100,001, for the index does not know how many entries stand before a given place. It has to walk over 100,000 entries and throw them away. Each page is therefore slower than the one before, and a program that reads the whole list in pages of 100 walks over the first entries thousands of times.</p>
<h3>The bookmark</h3>
<p>A cursor names the last entry the reader has seen, and the next query asks for the entries behind it. In SQL this is a condition: <code>WHERE id &lt; 199997 ORDER BY id DESC LIMIT 20</code>. An index is a sorted list, so the database goes straight to 199997, as you open a dictionary at a word, and then reads 20 neighbours. The work is the same on the first page and on the ten thousandth.</p>
<p>Try both ways in the player. Look at the bottom of the picture, where it counts how often the reader has seen each order.</p>
{viz('sdapage')}
<p>With the offset and one arrival, each new page began with an order the reader knew already, since the whole row had moved by one place. With three arrivals and a page of three orders, a whole page came twice. The cursor never showed anything twice, and it did not have to walk over a single entry. It also did not show the new arrivals, and that is right for a reader who goes back in time. An app shows them with a separate request from the top.</p>
<h3>The hard part: a sort that has ties</h3>
<p>People rarely want to sort by a number that is unique. They want the newest first, and three orders can carry the same second. If the cursor only says 18:31:05, the condition <code>placed &lt; 18:31:05</code> jumps over the other orders of that second, and <code>placed &lt;= 18:31:05</code> shows them again. The way out is to add a second column that is unique, and to compare both as a pair: earlier second, or same second and smaller number. Postgres writes this as <code>(placed, id) &lt; (a, b)</code>, and an index on <code>(placed DESC, id DESC)</code> serves it directly.</p>
<p>By hand, with page size 2 and the orders (05, 7), (05, 6), (05, 5), (04, 4): the first page is 7 and 6, and the cursor is the pair (05, 6). The next page needs pairs smaller than (05, 6). The pair (05, 5) has the same second and a smaller number, so it belongs to the page. The pair (04, 4) has an earlier second, so it belongs, too. Nothing is lost and nothing comes twice, although three orders share a second.</p>
<h3>On 200,000 real rows</h3>
<p>The program fills a real Postgres with 200,000 orders, three in every second. It asks Postgres how many blocks of 8 kB it had to look at for one page of 20, first near the front and then deeper and deeper. Afterwards a reader turns a page while two orders arrive, and at last it walks through everything.</p>
{real('pages', PAGES, at(PAGES, ('CREATE INDEX newest', 'The index has the same order as the list, including the number that breaks ties.'), ('def blocks', 'We count blocks and not milliseconds, since blocks are the same on every computer.'), ('AFTER = ', 'The pair comparison jumps to the right place in the index.'), ('def encode', 'The cursor is packed, so that nobody is tempted to build one by hand.'), ('more = len(rows)', 'Fetch one row too many. If it is there, a next page exists.')), needs=('pg',), why='It needs a Postgres database.')}
<p>The offset query looked at 4 blocks on the first page, 42 after ten thousand orders and 387 after a hundred thousand, while the cursor needed 4 blocks every time. In the second part two orders arrived. The offset showed 199998 and 199997 a second time, and the cursor went on with 199996. The cursor itself looks like noise, but it is only the time and the number in a packed form called Base64. The last line proves the promise: 41 pages, 200,002 orders, each exactly once.</p>
<h3>What belongs into the answer</h3>
<p>Send the entries together with a field such as <code>next_cursor</code>, and leave it empty on the last page. Tell clients to treat the cursor as an opaque word, which means that they send it back and never look inside. Then you are free to change what is in it. An opaque cursor is not a secret, though, since everybody can unpack Base64. So never trust what comes back: check the user's rights again on every page, and if the cursor carries a filter or a customer number, sign it.</p>
{story('Slack changes its pages', '15 August 2017', '<p>Slack described why it moved its web API to cursors. Methods that were made for some hundred records now had to return hundreds of thousands. With an offset, the database still read all the skipped rows from disk, and lists that change often skipped or repeated entries between two pages. The new cursors are opaque Base64 text. One of the examples unpacks to a user number, and another simply hides an offset, so old and new endpoints could offer the same interface to clients.</p>', 'https://slack.engineering/evolving-api-pagination-at-slack/')}
<h3>What you give up</h3>
<p>With a cursor there is no jump to page 17 and no line that says page 3 of 912. The total is a separate and expensive question anyway, because counting two million matching rows means reading them. For a table in an office tool with a few hundred rows and page numbers at the bottom, an offset is fine and simpler. For feeds, exports and everything that machines read to the end, use cursors.</p>
<p>It is often said that a big offset is only slow because an index is missing. In our program the index was there and was used, and the 387 blocks are blocks of the index. An index finds a value quickly, but it does not know what stands at position 100,000. So remember a place by what stands there, and not by how far you have walked.</p>
''', kw=['pagination', 'offset', 'cursor', 'keyset', 'limit', 'next_cursor', 'Slack', 'tie breaker', 'Base64', 'index'])

K.lesson('etag', 'Version tags: save bytes, and save the work of others', f'''
<h3>Two cooks and one recipe card</h3>
<p>A restaurant keeps its soup recipe on a card. In the morning Asha copies the card into her notebook, and so does Ben. Asha corrects the amount of salt in her notebook, writes a fresh card and hangs it up. An hour later Ben improves the name of the dish in his notebook, writes a fresh card from it and hangs that up. His card has the new name and the old amount of salt, because he copied it before Asha made her change. Her work is gone, neither of them made a mistake, and the soup is too salty again.</p>
<p>The card is a resource on a server, the notebooks are the copies in two browsers, and hanging up a card is a PUT. This accident is called a <b>lost update</b>. In a kitchen the two would probably talk. Two browsers never do, so the server must notice it for them.</p>
<h3>A name for each version</h3>
<p>The repair is one small idea. Each time the card changes, it gets a new number in the corner. When Ben brings his card, he has to say which number he copied. If the card on the wall still has that number, his card may replace it. If not, somebody was faster, and he has to look again.</p>
<p>In HTTP this number is the header <code>ETag</code>, short for entity tag. It is a short text in quotes that the server attaches to an answer, and it changes whenever the content changes. A row version from the database works, and so does a hash, which is a fingerprint computed from the bytes. The client does not interpret the tag. It only sends it back, and it can do so in two situations.</p>
<h3>First use: do not send what I already have</h3>
<p>A client that wants the page again sends <code>If-None-Match</code> with the tag of its copy, which means send it only if it is no longer this version. If the tag still fits, the server answers 304 Not Modified, without a body, and the client uses its copy. We saw this in the chapter on the edge, where a CDN asks the origin in the same way.</p>
<p>Suppose a phone asks for a list of 40 KB every minute, and the list changes ten times a day. Without tags it loads 1,440 × 40 KB, which is about 58 MB a day. With tags it loads ten full lists and otherwise only headers of a few hundred bytes, which is about 1 MB. The server still has to find out the present tag, so if it builds the whole list only to hash it, you save bytes on the line and no work in the database. A version number that is stored beside the data saves both.</p>
<h3>Second use: do not overwrite what I have not seen</h3>
<p>For a change the client sends <code>If-Match</code> with the tag it has seen, which means do this only if the page is still that version. If the tag no longer fits, the server answers 412 Precondition Failed and changes nothing. The client then fetches the new version, shows the difference or repeats the small change on top of it, and tries again. This way of working is called optimistic locking. Nobody has to reserve the page while editing. We hope that nobody else changes it, and we check at the last moment.</p>
<p>In the player two people save one after another. Begin without the check and look at what the page on the right side holds in the end. Then switch on the check.</p>
{viz('sdaetag')}
<p>Without the check both savers received a 200, and yet one change was missing. That is what makes this fault so unpleasant: no log contains an error, and the customer who calls sounds confused. With the check the second save came back with 412, the page was untouched, and after one more look both changes were in it. The price was one additional round trip for the slower person.</p>
<h3>The same over real HTTP</h3>
<p>Now a real server does both. A phone loads the opening hours twice. Then Asha and Ben play their scene with If-Match, and Carl sends a PUT without any tag. The page is hashed, so you can watch the tag change with the content.</p>
{real('etag', ETAG, at(ETAG, ('return \'"\'', 'The tag is a fingerprint of the content. Equal content gives an equal tag.'), ('return self.answer(304', 'The client has this version, so no body is sent.'), ('return self.answer(428)', 'This API insists on a tag for every change.'), ('with lock:', 'Comparing and writing must be one step, or two savers could both pass the check.'), ('return self.answer(412', 'Somebody was faster. Nothing is changed.')), needs=('http',), why='It starts a web server.')}
<p>The first load of the phone brought 758 bytes, the second one 304 and 0 bytes. Asha and Ben both received the tag beginning with 42e9. Asha's save fitted and produced a new tag, 45f3. Ben still had the old one and got 412. He loaded the page again, saw Asha's new hours, sent his title with the new tag and succeeded. Carl got 428, Precondition Required, because this server does not accept blind changes. The last line shows both the title of Ben and the hours of Asha. If you remove the check for If-Match, Ben's first save would pass, and in this program it would even do no harm, because he sends only the title. The harm appears as soon as clients send the whole page back, as most forms do.</p>
<h3>Inside the server: one step, not two</h3>
<p>The line <code>with lock</code> matters. If the server first compares the tag and then writes, two requests can both compare at the same moment, both find version 1, and both write. It is the same gap between looking and writing that let a customer pay twice in the chapter on delivery. With a database you do not need a lock in your program, since one statement can do both. The program below shows the usual form.</p>
{cfg('Compare and write in one statement', """
UPDATE page
SET    text = 'Open from 8 to 5.', version = version + 1
WHERE  id = 12 AND version = 1;
-- 1 row changed: answer 200 and the new version
-- 0 rows changed: somebody was faster, answer 412
""", {2: 'The new version number becomes the new tag.', 3: 'The condition contains the version from If-Match. The database checks and writes as one step.'}, 'sql')}
<h3>Strong and weak tags</h3>
<p>A tag can begin with <code>W/</code>, which marks it as weak. It then promises only that two versions mean the same, not that they are equal byte for byte, for example when just the time in the footer has changed. For saving bytes a weak tag is good enough. If-Match compares strictly, and a weak tag never fits there. This has a trap. Some proxies compress an answer on the way and turn your strong tag into a weak one, and suddenly every save fails with 412. If you meet that, use your own version field in the JSON body for changes, and leave ETag to the caches.</p>
<h3>When to use it, and when not</h3>
<p>Use the check for everything that people edit in forms: profiles, documents, prices, settings. Leave it out for changes that only add, such as a new comment, because two comments do not hurt each other. And think again if many clients change the same thing all the time. A stock counter with 200 buyers per second would refuse nearly everybody with 412, and they would all try again. There a single statement such as <code>SET stock = stock - 1 WHERE stock &gt; 0</code> is right, since the database puts the changes in a row.</p>
<p>A common belief is that transactions in the database already prevent lost updates. They protect the milliseconds in which the server works. Between Ben's GET and his PUT lie five minutes in front of a screen, and no transaction stays open that long. The tag is the thread that connects the two requests. So hand out a version with every answer, and ask for it back with every change.</p>
''', kw=['ETag', 'If-Match', 'If-None-Match', '304', '412', '428', 'lost update', 'optimistic locking', 'conditional request', 'version', 'weak'])

K.lesson('contract', 'A promise in writing: OpenAPI, and changes that break nobody', f'''
<h3>The key that no longer fits</h3>
<p>A landlord has given out 200 keys over the years, to tenants, to the cleaner, to the man who reads the meter. One day he likes a better lock and installs it. The new lock is excellent. But on Monday the cleaner cannot get in, the meter is not read, and some of the people with old keys cannot even be reached, because he never wrote down who has one. He could have added a second door. He could have told everybody and waited a month. He may do nearly everything to his house, as long as the old keys still turn.</p>
<p>An API is such a lock. Every program that calls you has the shape of your answers built in, and most of those programs belong to people you do not know. The picture breaks down at one point: a landlord can change a lock back within an hour, while an app on two million phones is updated when its owner feels like it, and some never are.</p>
<h3>First write the promise down</h3>
<p>An agreement that lives only in the code is discovered by accident. So we describe the API in a file that people and programs can read. The common format is <b>OpenAPI</b>, and its description lists each address, each method, the fields of the request and of every answer, and which of them must be there. The present family of versions is 3.2, whose first edition appeared in September 2025. You do not have to write all of it by hand. Many frameworks produce the file from your code, and others start from the file and produce the code. What matters is that there is one file and that a machine compares it with the running server.</p>
{cfg('A piece of an OpenAPI description', """
openapi: 3.2.0
info: {title: Shop API, version: "1.4"}
paths:
  /orders:
    post:
      summary: Place an order
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [cups, town]
              properties:
                cups: {type: integer, minimum: 1, maximum: 20}
                town: {type: string}
      responses:
        "201":
          description: The order exists
          headers:
            Location: {schema: {type: string}}
        "422":
          description: The order has mistakes
          content:
            application/problem+json:
              schema: {type: object}
""", {1: 'The version of the format, not of your API.', 4: 'One address, with one entry for each method.', 13: 'These two fields must be there. Everything else is a free addition.', 15: 'The limits are a part of the promise, so tools can check them.', 25: 'The errors are described as well, since clients must handle them.'}, 'yaml')}
<p>From this file come the documentation page, client libraries in several languages, a pretend server for the app team that starts earlier than you, and tests that send every kind of request. Its greatest use is the next one: comparing yesterday's file with today's.</p>
<h3>Which changes hurt</h3>
<p>There is one rule behind all the others. You may ask for less and promise more, but never ask for more or promise less. Adding a new address hurts nobody. Adding a field to an answer is safe, provided that clients ignore what they do not know, which you should tell them on the first page of your documentation. Adding an optional field to a request is safe, because old clients do not send it and nothing happens.</p>
<p>Removing a field from an answer breaks everybody who reads it. So does renaming it, or changing a number into a text. A new required field in a request breaks every old client at once, since none of them sends it. And there are changes that no schema shows: a status that used to have three values and now has four, an answer that was sorted by date and now is not, a limit that falls from 100 to 50. In the chapter on encoding we saw the same rules for stored data. There they were called forward and backward compatibility.</p>
<p>The next program is a small guard. It holds two versions of a contract and names every difference that can break a client. Before you run it, go through the two versions and count the breaking changes yourself.</p>
{run('breaking')}
<p>Three changes break something. The new field town is required, so every old client will receive an error. The number id became a text, so a program that adds or sorts it will fail. The field verified has disappeared. The optional field gift and the additional field status do no harm. If you put verified back in and make town optional, only the change of id is left, and the build still stops. Such a check runs in every build and costs seconds, while finding the same fault in production costs a night.</p>
<h3>When you must break something</h3>
<p>Sometimes the old shape is simply wrong. Then the old and the new one have to live side by side, and the client must be able to say which one it speaks. A version in the address, such as <code>/v2/orders</code>, is visible, easy to test in a browser and easy to route. A version in a header keeps the addresses stable, but nobody sees it in a log line unless you add it. A version by date, tied to the account, is the most polite form and the most work.</p>
{story('One account, one version', '5 August 2017', '<p>Stripe explained how it keeps old integrations alive. The first request of an account pins it to the newest version of that day. Later requests get that version for ever, unless the customer upgrades or sends the header Stripe-Version. Inside, the code only knows the newest shape. Each breaking change is a small module that can turn a newer answer back into the older one, and an answer walks back through these modules until it reaches the version of the customer. At the time of the article there had been almost a hundred such upgrades in six years.</p>', 'https://stripe.com/au/blog/api-versioning')}
<p>The idea in that story is worth keeping even for a small team. The heart of the system has one shape, and the old shapes live in thin translators at the door. Without this, an <code>if version == 1</code> spreads through the whole code, and nobody dares to remove any of them.</p>
<h3>Taking the old one away</h3>
<p>Adding a version is easy, but removing one is a project. It begins with measuring: count the requests of each version for each customer, or you will never know who still has an old key. Then announce a date, and say it in the answers themselves with the headers Deprecation and Sunset, which the chapter on microservices takes up again. Write to the last customers in person. Shortly before the end, switch the old version off for an hour in the middle of a working day, so that those who read no mail notice it while you can still switch it back on. Only then remove it.</p>
{versus('Where to put the version', ['', 'In the address', 'In a header', 'By date, for each account'], [
    ['Looks like', '/v2/orders', 'Api-Version: 2', 'Fixed at the first request'],
    ['Seen in logs and links', 'Yes', 'Only if you log it', 'Only if you log it'],
    ['Size of a step', 'Large, everything at once', 'Large or small', 'Small, one change at a time'],
    ['Work for you', 'Little', 'Some', 'A lot, a translator for each change']],
    'Take the address for most APIs. Pin by date when thousands of outside customers depend on you.')}
<p>In words: for a team with a handful of callers, <code>/v1</code> in the address is enough, and you hope never to need <code>/v2</code>. The finer the steps you want to offer, the more machinery you have to maintain.</p>
<h3>The price of a promise</h3>
<p>Every field you publish is a field you must keep. So publish little. An internal column that slips into an answer because the code returns the whole row becomes a promise on the same day, and it may also be a leak. List the fields of each answer by hand. An API that is used only by your own website, delivered together with the server, needs far less of this care, because you can change both sides in one step, apart from the few minutes in which old pages are still open.</p>
<p>Many teams think that a version number gives them the freedom to change things. It is the other way round, since each version is one more house with old keys. The freedom comes from additions that hurt nobody, and the version number is for the rare day on which that is not enough. Ask for less, promise more, and let a machine watch over it.</p>
''', kw=['OpenAPI', 'contract', 'schema', 'breaking change', 'backward compatible', 'versioning', 'Stripe', 'deprecation', 'Sunset', 'required field'])

K.lesson('graphql', 'Ask for exactly what the screen needs: GraphQL', f'''
<h3>Set menu and shopping list</h3>
<p>A canteen offers three set menus. If you only want the soup of menu 1 and the dessert of menu 3, you must take both trays and leave most of it standing. That is quick for the kitchen, which knows the trays by heart. In the shop next door you hand over a list instead: soup, dessert, one apple. You get one bag that holds exactly this. The shop assistant now has more work, for she must be ready for every possible list, also for the one that asks for 400 different things from 400 shelves.</p>
<p>REST answers are set menus, and <b>GraphQL</b> is the shopping list. The client sends one text that names the fields it wants, and the answer has the same shape with the values filled in. The assistant is the GraphQL server, and the shelves are your databases and services. One thing is easier than in the shop: the list is checked against a catalogue of everything that exists before anybody starts to walk.</p>
<h3>The problem it came from</h3>
<p>Think of a phone screen that shows ten books, each with title and author name. With REST you fetch <code>/books?limit=10</code> and receive thirty fields for each book, of which you need two. The author comes as a number, so ten more requests follow. That is one request and then ten more, and since the second step can only begin after the first, the user waits for at least two round trips. You can build a special address for this screen, but soon there is one for every screen of every app, and each change of a screen needs a change on the server.</p>
{story('GitHub adds a second kind of API', '14 September 2016', '<p>GitHub wrote that its REST API was responsible for over 60 percent of the requests made to its database tier, partly because clients had to follow link after link. Sometimes two or three calls were needed to put together one complete view, and at the same time the answers contained much that nobody had asked for. So it offered a GraphQL API next to the REST API. Both still exist.</p>', 'https://blog.github.com/developer-skills/github/the-github-graphql-api/')}
<h3>A catalogue, a query and a crowd of small functions</h3>
<p>The server publishes a <b>schema</b>. It lists the types, such as Book, the fields of each type, and what kind of value each field has. An exclamation mark means that the value is always there. A <b>query</b> names a starting point and then goes down through the fields. For each field the server has a small function, the <b>resolver</b>, that knows how to get this one value. The engine walks through the query and calls the resolver of every field it meets.</p>
<p>This gives GraphQL its freedom, since any combination of fields works without new code. It also plants a trap. The resolver for the author of a book sees one book. It does not know that 49 others are being asked at the same moment. So it does the obvious thing and sends one query. For a list of 50 books that makes 1 query for the list and 50 for the authors. This is the N + 1 problem, and its cruelty is that nobody wrote a loop that a reviewer could notice.</p>
<h3>Wait a moment, then ask for all</h3>
<p>The cure is a small helper, the <b>DataLoader</b>. The idea goes back to a tool that was written at Facebook in 2010. A resolver no longer asks the database. It hands its key to the loader and receives a promise that the value will come. The loader does nothing until every resolver of this round has spoken. Then it takes all collected keys, sends one query for all of them, and gives each resolver its value. It also remembers what it has loaded, so the same author is not fetched twice.</p>
<p>In the player, start one by one, count the queries at the bottom, and then switch to the loader. Pay attention to the moment in which the basket is full and nothing has been sent yet.</p>
{viz('sdaloader')}
<p>One by one, five books caused six queries, and author 3 was fetched twice within the same page. With the loader the keys gathered in the basket, the doubles fell away, and a single query brought all authors. The important step is the waiting. It costs next to nothing, because it lasts only until the engine has finished its round through the fields, far less than a millisecond, and it saves a walk to the database for each book.</p>
<h3>A real GraphQL server on a real Postgres</h3>
<p>The program uses the Python library graphql-core and counts every query. It has 100 books by 20 authors, and the loader is written out so that you can see that there is no magic in it. Afterwards it shows two things that surprise beginners: an answer that is half right, and a query that is refused.</p>
{real('graph', GRAPH, at(GRAPH, ('schema = build_schema', 'The catalogue. An exclamation mark means that the value can never be missing.'), ('call_soon(self.flush)', 'Do not load now. Run flush as soon as everybody in this round has asked.'), ('self.known[key] = self.waiting[key]', 'A place for the answer, handed out before the answer exists.'), ('for future, value in zip', 'Each waiting field gets its own value.'), ('WHERE id = ANY', 'One query for many keys.'), ('for i in ids]', 'The answers must stand in the order of the keys, and a missing author is None.'), ('def resolve(info):                                     # runs', 'A resolver: it runs only when the query names this field.'), ('raise RuntimeError', 'The price of book 2 cannot be found.')), needs=('pg',), why='It needs pip install graphql-core and a Postgres database.')}
<p>With 50 books the naive way sent 51 queries and the loader 2. When the query asked only for titles, the authors were never touched, and one query was enough. The small query shows the half right answer. Book 2 has no price because that resolver failed, so the price is null, everything else is present, and a separate list named errors says what went wrong and at which place. Over HTTP such an answer has a status in the 200 range, since there is no number for partly successful. The last query asked for a field named colour, which does not exist, and the server refused it before a single resolver ran.</p>
<p>There is a rule hidden in <code>authors_by_id</code>. The function must return as many values as it got keys, in the same order. SQL promises no order, so the function sorts the rows into place itself. If you forget this, books get the wrong authors, and only sometimes.</p>
<h3>What it costs to accept any list</h3>
<p>With REST you know your 60 addresses and can tune each of them. With GraphQL there is one address, and a stranger can write a query you have never seen. If authors have books and books have authors, a query can go round in circles: ten books, their authors, all their books, all their authors. With 10 at each level, six levels ask for a million values. So a public GraphQL server limits the depth, gives each field a cost and refuses queries above a budget. For your own apps there is a stronger way: at build time you store the queries your apps really use, and the server accepts only those.</p>
<p>Caching changes as well. A CDN keeps answers by their address, but here every query goes to the same address, usually with POST. You can store queries under a short name and fetch them with GET, or cache inside the server, resolver by resolver. Measuring needs more thought, too, because the status is 200 even if half of the answer is missing. Count the entries in errors, by query name and by field.</p>
<p>The loader must be made new for every request. It remembers what it has loaded, and if two users share one loader, the second may be shown what only the first was allowed to see. The documentation of the library warns of exactly this. For the same reason the check whether this user may read this object belongs next to the data, not at the entrance, because in GraphQL there are many ways to reach the same object.</p>
<p>People say that GraphQL is faster than REST. It saves trips between the phone and the server, and that can be a lot on a mobile network. Inside the server the same work remains, and without loaders it becomes more. So choose it when many different screens need many different slices of connected data, and stay with REST when a few clients ask for a few well known things. Let the client name what it needs, and make sure that somebody collects the keys before walking to the shelf.</p>
''', kw=['GraphQL', 'schema', 'query', 'resolver', 'N+1', 'DataLoader', 'batching', 'partial errors', 'query depth', 'persisted queries', 'GitHub', 'overfetching'])

K.lesson('grpc', 'Calls between services: gRPC and deadlines', f'''
<h3>The kitchen intercom</h3>
<p>Guests in a restaurant speak to a waiter in full and friendly sentences. Between the waiter and the kitchen there is an intercom, and there the language is different: two fives, one nine, quick. Both sides have the same printed list on the wall, so a number is enough. Nobody outside would understand a word, and nobody outside has to. And there is one more habit. When the waiter orders, he says until when it makes sense. If the guests leave for the theatre at eight, a dish that arrives at ten past eight is of no use, and the cook would rather hear that before he lights the stove.</p>
<p>Public APIs are the friendly sentences, and <b>gRPC</b> is the intercom. It is a way for programs of one company to call functions on each other's machines. The printed list is a file that both sides compile into their code. The time at which it stops making sense is the <b>deadline</b>, and it is the best idea in the whole package. Unlike the cook, a server cannot see the guests leaving, so somebody has to tell it.</p>
<h3>The list on the wall</h3>
<p>The contract is written in Protocol Buffers, the format we met in the chapter on encoding. It names the messages with numbered fields and the services with their methods. A tool turns the file into classes for Java, Go, Python and others, so a Go program and a Java program can call each other, and a misspelled field does not even compile.</p>
{cfg('shop.proto', '''
syntax = "proto3";
package shop;

message StockRequest { int32 product = 1; }
message StockReply   { int32 pieces  = 1; }

service Stock {
  rpc Check (StockRequest) returns (StockReply);
  rpc Watch (StockRequest) returns (stream StockReply);
}
''', {4: 'The number 1 travels on the wire, the name product does not.', 8: 'One question, one answer. This is called unary.', 9: 'One question, and then answers as long as the line is open.'}, 'text')}
<p>On the wire the message takes a few bytes where JSON takes many. The calls travel over HTTP/2, so hundreds of them share one connection without waiting for each other. Besides the simple call there are three kinds of streams: the server sends many answers, the client sends many messages, or both talk at the same time. At the end of each call the server sends a status of its own, such as OK, NOT_FOUND or UNAVAILABLE. It comes after the data, because only at the end is it known whether everything worked.</p>
<h3>Why a timeout is not enough</h3>
<p>From the chapter on partial failure you know that every call needs a limit. Give each call a timeout of one second and look at a row of three services. The app waits one second for A. A works for 0.8 seconds and then calls B with a fresh timeout of one second. B works for 0.5 seconds, calls C and gives it another second. The app left long ago, and C is still working on an answer that nobody will read. Every service kept its rule, and together they waste as much work as they do for real callers, or more. This happens exactly when the system is slow, so the waste comes on the day when you can afford it least.</p>
<p>A deadline is a point in time for the whole journey. The app says 500 ms. When A calls B after 150 ms, it passes on what is left, 350 ms. When B calls C after another 250 ms, 100 ms remain. If C knows that it needs 300, it can refuse at once. Each service subtracts and passes on.</p>
<p>The player shows this row of services. The first example does not pass the deadline on. Look for the red part of the bars, which is work done for nobody.</p>
{viz('sdadeadline')}
<p>Without passing it on, C worked from 400 to 700 ms, although the app had given up at 500, so 200 ms were wasted. With the deadline passed on, C heard that 100 ms were left, used them and stopped. The app got no answer in either case. The difference is what the servers did in the meantime, and in a crowded hour it decides whether they come back to their feet. With 800 ms the same work succeeded, so the deadline does no harm to calls that are fast enough.</p>
<h3>Three real services</h3>
<p>The program starts three real gRPC servers. The warehouse needs one second for its answer, in five pieces of 0.2 seconds. The service in the middle works 0.2 seconds itself and then calls the warehouse. One version of it passes the remaining time on, the other forgets it. We call them with different deadlines and let everybody write down what they see.</p>
{real('deadline', DEADLINE, at(DEADLINE, ('grpc.protos_and_services', 'Reads the contract and makes the message classes and the client.'), ('has no deadline at all', 'Without a deadline the remaining time is a huge number.'), ('if not context.is_active()', 'The server asks before each piece whether anybody is still waiting.'), ('left = context.time_remaining()', 'gRPC has already subtracted the time that is gone.'), ('timeout=left if self.passes_on', 'Pass on the rest, or forget it.'), ('timeout=seconds).pieces', 'The deadline of the whole journey.')), needs=('http',), why='It needs pip install grpcio grpcio-tools and opens three ports.')}
<p>With two seconds everything fits. The middle saw 1.8 seconds left, and so did the warehouse, which did all five pieces. With 0.7 seconds the client got DEADLINE_EXCEEDED after 0.7 seconds, and the warehouse stopped before piece 4, because it could see that nobody was waiting. In the third part the middle forgot to pass the deadline on. The client got the same error after the same time, so from the outside the two versions cannot be told apart. But the warehouse did all five pieces for nothing. The last line compares the sizes: 2 bytes for the request against 13 as JSON. For one call this is nothing, for a million calls per second it is a network cable.</p>
<p>Notice who does the stopping. The library ends the call, yet it cannot stop your function in the middle of a line. The warehouse stopped because its loop asked. If it had been waiting for a database query, that query would need a limit of its own, calculated from the same remaining time.</p>
<h3>What to know before you use it</h3>
<p>gRPC sets no deadline unless you do, so a call without one can wait for ever. Make it a rule in your code review, or set a default in the shared client library. In some languages, such as Java and Go, the deadline travels on by itself as long as you hand over the context object, in others you must pass it by hand as we did. On the wire it is sent as the remaining duration and not as a time of day, so clocks that disagree do no damage.</p>
<p>Client and server can also disagree about the result. The server finishes at 0.69 seconds and notes a success, the answer needs 0.02 seconds for the way, and the client notes a failure at 0.70. Both are honest. So a call that changes something needs an idempotency key here as well, just as with HTTP.</p>
<p>There is a trap with load balancers. All calls to a service share one long connection, and a simple balancer that distributes connections, the layer 4 kind from the chapter on load balancing, sends all of them to a single server. You need a balancer that understands HTTP/2, or a client that knows all servers and chooses for itself.</p>
{versus('Three styles', ['', 'REST', 'GraphQL', 'gRPC'], [
    ['Best for', 'Public APIs, things with addresses', 'Many screens, connected data', 'Calls between your own services'],
    ['The client is', 'Anybody, even curl', 'An app that knows its fields', 'Generated code'],
    ['Caching on the way', 'Easy', 'Hard', 'Hardly used'],
    ['Readable on the wire', 'Yes', 'Yes', 'No, you need a tool'],
    ['Browser', 'Yes', 'Yes', 'Only through a translator']],
    'Many companies use two or three of them: REST or GraphQL at the edge, gRPC behind it.')}
<p>To choose, ask who will call. If strangers call, take REST, because everybody can use it within five minutes. If your own app teams change their screens every week, GraphQL gives them freedom. If your services call each other all day, gRPC gives you a checked contract, small messages and deadlines. A company with three services and thirty calls per second gains little from it and loses the comfort of trying a request in the browser.</p>
<p>It is tempting to think that gRPC makes a remote call as reliable as a local one, since the code looks the same. The line is only prettier. The call can still be slow, be lost or be carried out without an answer. So give each journey one deadline, pass on the rest, and look at the clock before each large piece of work.</p>
''', kw=['gRPC', 'Protocol Buffers', 'proto', 'deadline', 'timeout', 'DEADLINE_EXCEEDED', 'streaming', 'HTTP/2', 'cancellation', 'unary', 'status'])

K.lesson('webhooks', 'Do not call us, we call you: webhooks', f'''
<h3>The repair shop</h3>
<p>You leave your bicycle at a repair shop. You could phone every hour to ask whether it is ready. That is a nuisance for the shop, and you still learn it up to an hour late. So you leave your number, and they call you once when it is done. Now you have a different problem. The phone rings, and a voice says that the repair costs 900 and that you should transfer the money. You would like to know whether this is really the shop.</p>
<p>A <b>webhook</b> is such a call. You give another company the address of a page on your server, and when something happens over there, a payment, a delivery, a merged change, their server sends a POST request to yours. The roles from the first chapter are turned round. For this moment they are the client and you are the server. Your phone number can be kept secret, but the address of a web server cannot, so everybody in the world can call it and claim to be the shop.</p>
<h3>Why asking all the time does not scale</h3>
<p>Asking again and again is called polling. Take 10,000 shops that want to know whether a payment has arrived, and let each of them ask every 10 seconds. That makes 1,000 requests per second, all day long, and if each shop has 50 payments a day, about 86.4 million requests carry the news of 500,000 events. More than 99 percent of the answers are: nothing new. With webhooks there are about 500,000 requests, one for each event, and they arrive within a second or two.</p>
<h3>Is it really them</h3>
<p>When you register the address, the sender gives you a long random <b>secret</b> that only the two of you know. For each message it computes a seal from the message and the secret. The recipe is called <b>HMAC</b>, a hash that needs a key. Whoever does not know the secret cannot make a fitting seal, and if a single character of the message changes, the seal no longer fits. You compute the seal yourself from what has arrived and compare.</p>
<p>That alone is not enough. A real message with a real seal can be recorded, for example from a log file, and sent again next week. So the time of sending is made a part of what is sealed. The receiver refuses everything that is older than a few minutes. Stripe, for example, sends a header with <code>t=</code> for the time and <code>v1=</code> for the seal, which is computed over the time, a dot and the exact body, and its libraries accept five minutes of difference.</p>
<p>The program plays the sender and the receiver. It sends the real message, sends it again, changes the amount, adds a harmless space, replays the message an hour later and finally puts a new time on the old seal. Try to say for each line what the receiver will answer.</p>
{run('signature')}
<p>The real one is accepted. The second delivery has a new time and a new seal, but the same event number, so it is recognised as already handled and still answered with 200, since the sender should stop trying. The changed amount does not fit the seal. The added space is instructive, because the content is the same for a person and still the seal is wrong. It is made from bytes. So you must check the raw body as it arrived, before any framework turns it into an object and back. An hour later the message is too old, and changing the time in the header does not help, because the time was sealed as well.</p>
<p>The function <code>compare_digest</code> takes the same time wherever the first difference lies. A normal comparison stops at the first wrong character, and somebody who can measure this very precisely could guess a seal character by character.</p>
<h3>Answer fast, work later</h3>
<p>The sender waits for your answer, but not for long. If you create an invoice, send a mail and update the stock before you answer, you will be too slow one day, the sender will count it as a failure and send the event again. So do three things only: check the seal, put the event into a queue or a table, and answer with a code in the 200 range. The real work happens afterwards, at your own speed. This is the queue from the chapter on asynchronous work, and the table is the inbox from the chapter on delivery.</p>
<p>If your server is down, the sender tries again. Stripe does so for up to three days, with pauses that grow longer. Growing pauses are called exponential backoff. The steps below do the arithmetic of such a plan.</p>
{steps('A plan of retries, by hand', [
    'The first try is made at once. It fails, because your server is being restarted.',
    'The pauses double, beginning with 1 minute: 1, 2, 4, 8, 16 minutes and so on.',
    'After 6 failed retries 1 + 2 + 4 + 8 + 16 + 32 = 63 minutes have passed.',
    'After 12 retries it is 2<sup>12</sup> − 1 = 4,095 minutes, which is about 2.8 days.',
    'So a dozen tries cover a whole weekend, and your server gets only one extra request now and then.'])}
<p>With retries come two consequences that you know from earlier chapters. The same event can come twice, because an answer can be lost, so remember the event numbers. And events can come in the wrong order, because the first one is waiting for its retry while the second one goes through. A message that an order was cancelled may arrive before the message that it was placed. The safest receivers treat the event as a hint only: something about order 12 has changed. They then ask the API of the sender for the present state of order 12, which is always the newest.</p>
<h3>If you are the sender</h3>
<p>Sending webhooks is harder than receiving them. Save the event in an outbox together with the change, so that none gets lost. Give each customer a line of their own, since one customer whose server hangs for 30 seconds must not hold up all others. Set a short timeout, and stop after some days of failure and tell the customer. Offer a list of past deliveries and a button to send one again, because this answers half of the questions to your support.</p>
<p>There is also a danger for the sender. The customer chooses the address, and a dishonest one can enter an address inside your own network, for example the page where your cloud keeps its access keys. Your server would then fetch or change things on the attacker's behalf. This is called server side request forgery. So allow only https, look up the name yourself, refuse private and internal addresses, do not follow redirects, and send webhooks from a machine that can reach nothing inside.</p>
{field('a webhook endpoint', [
    ['Every seal is wrong since the last release', 'A new library reads the body before the check. Verify the raw bytes, and keep a test with one recorded message.'],
    ['The sender switched the endpoint off', 'It failed for days and nobody noticed. Alarm on the time since the last good event.'],
    ['The secret has to be changed', 'Accept the old and the new one for some days, then remove the old one.'],
    ['Some events never came', 'Compare once a day with a list from the API of the sender, and fetch what is missing.']])}
<h3>When not to use one</h3>
<p>If the receiver has no public address, as with a program on a laptop or a phone, a webhook cannot reach it. If you need every change in a strict order, a log that you read at your own pace is better. And a receiver that needs the news once a day should simply ask once a day.</p>
<p>A widespread belief is that a long secret address is protection enough, because nobody can guess it. But addresses end up in logs, in browser histories and in screenshots for the support team. The address says where the door is, and only the seal says who is knocking. So check the seal, check the time, remember the number, answer quickly and do the work afterwards.</p>
{lab('a contract you can rely on', '<p>Start the program <code>shop_api.py</code> in one window with the last line, <code>server.shutdown()</code>, replaced by <code>input()</code>, so that it stays open. In a second window send a request with <code>curl -i -X POST http://127.0.0.1:8601/orders -d &#39;{{"cups": 3, "town": "Pune"}}&#39;</code>. On Windows use PowerShell and <code>curl.exe</code>. Then extend the server: add a list at GET /orders with a cursor, an ETag for each order, and If-Match for DELETE. Finally write the OpenAPI file for it and open it in the free Swagger Editor.</p>')}
''', kw=['webhook', 'polling', 'HMAC', 'signature', 'secret', 'replay', 'timestamp', 'retry', 'backoff', 'SSRF', 'Stripe', 'event id'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>REST</b>: things have addresses, and the methods keep promises. GET only looks, PUT and DELETE can be repeated, POST needs an idempotency key.',
    '<b>Errors</b>: the first digit tells machines who must act. RFC 9457 gives the body one common shape.',
    '<b>Pages</b>: a cursor names the last entry seen. It costs the same on every page, and nothing comes twice.',
    '<b>ETag</b>: If-None-Match saves bytes, If-Match prevents lost updates. Compare and write in one step.',
    '<b>Contract</b>: ask for less, promise more. OpenAPI writes it down, and a machine compares old and new.',
    '<b>GraphQL</b>: the client names the fields. A DataLoader turns N + 1 queries into 2.',
    '<b>gRPC</b>: a compiled contract between your own services, and one deadline that travels along.',
    '<b>Webhooks</b>: check the seal over the raw body, check the time, remember the number, answer fast.'],
    'Next: what to do when the server has something to say and nobody has asked.')}
{ladder('An API is a list of things you may ask another program. Everything it keeps has an address, and you can look at it, add to it, change it or remove it.',
        'Resources with URLs, HTTP methods with safe and idempotent semantics, honest status codes, cursor pagination over an index, ETags for caching and optimistic locking.',
        'Contracts under evolution: schema compatibility checks in the build, translators at the edge for old versions, batching in resolvers, deadline propagation, signed and deduplicated webhooks.',
        'Open questions concern partial success and its status codes, cost models for arbitrary queries, a standard idempotency header, and how agents that read OpenAPI files change what a good description is.')}
{setup('the tools of this chapter', [
    ('Python packages', 'All systems: <code>python -m pip install graphql-core grpcio grpcio-tools "psycopg[binary]"</code>, best in a virtual environment.'),
    ('Postgres 16', 'Windows: the installer from postgresql.org. macOS: <code>brew install postgresql@16</code>. Linux: <code>sudo apt install postgresql</code>. The chapter on database basics has the first steps.'),
    ('curl', 'It is already there on Windows, macOS and most Linux systems. In PowerShell type <code>curl.exe</code>.'),
    ('grpcurl', 'Optional, a curl for gRPC. macOS: <code>brew install grpcurl</code>. Others: download it from the releases of fullstorydev/grpcurl on GitHub.')])}
{see('golang', 'go-grpc', 'gRPC in Go', 'Extra reading: the same ideas in the language in which many gRPC services are written.')}
{files('Two tasks: walk through all pages with a cursor, and find the breaking changes between two contracts.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a resource in REST?', ['A free server', 'A thing with an address', 'A table in the database', 'A function with a name'], 1, 'The tag at the cloakroom.', 'Everything the API looks after gets an address, and a few common methods work on it. A table is tempting, but a resource can be put together from many tables or from none.')
K.quiz('e', 'Which method is not guaranteed to be safe to send again after a lost answer?', ['GET', 'PUT', 'DELETE', 'POST'], 3, 'What happens twice.', 'POST makes something new each time. PUT and DELETE change the server, and still a repetition leaves it in the same state.')
K.quiz('e', 'An answer has the status 422. Who has to act?', ['The client, because the request is wrong', 'The server, because it has failed', 'Nobody, it worked', 'The load balancer'], 0, 'Look at the first digit.', 'Codes from 400 say that the same request will fail again. A retry helps only with codes from 500.')
K.quiz('e', 'What does a cursor contain?', ['The number of the page', 'The number of all entries', 'The place of the last entry seen', 'The password of the reader'], 2, 'The bookmark.', 'It names an entry, so it does not move when others arrive. The number of the page is what an offset is made from.')
K.quiz('m', 'Ben sends PUT with If-Match "v1" and the page is v2. What happens?', ['The page becomes v3', 'He gets 412, and nothing changes', 'He gets 304', 'The server mixes both versions'], 1, 'Somebody was faster.', 'The condition fails, so nothing is written. 304 belongs to reading with If-None-Match. Mixing is the job of the client, which knows what was meant.')
K.quiz('m', 'Which change of an API breaks old clients?', ['A new field in the answer', 'A new address', 'A new required field in the request', 'A new optional field in the request'], 2, 'Ask for less, promise more.', 'Old clients do not send the new field and are refused. The other three can be ignored by anybody who does not know them.')
K.quiz('m', 'A GraphQL page shows 30 orders, each with its customer, without a DataLoader. How many queries are sent?', ['1', '2', '30', '31'], 3, 'One for the list.', 'One query for the list and one for each customer. With a DataLoader it would be 2. The answer 30 forgets the list.')
K.quiz('m', 'A webhook arrives with a right seal, and its time is two hours old. What is the best reaction?', ['Accept it, the seal is right', 'Refuse it, it may be a recording', 'Accept it if the amount is small', 'Ask the sender for the secret'], 1, 'A real message can be sent again by somebody else.', 'The seal proves who wrote it and not when it was sent. Real retries carry a new time and a new seal, so refusing old ones does no harm.')
K.quiz('h', 'List sorted by time, newest first. The cursor holds only the time 12:00:05, and three orders have this time. The page ended after the first of them. The next query asks for times before 12:00:05. What happens?', ['The two others come next', 'The two others are never shown', 'The first one comes again', 'The database refuses'], 1, 'Look for what lies between.', 'They are not before 12:00:05, so the query jumps over them. With at most 12:00:05 the first one would come again. A unique second column solves both.')
K.quiz('h', 'A gRPC client gets DEADLINE_EXCEEDED for a call that books a seat. What does it know about the seat?', ['It is booked', 'It is free', 'Nothing certain', 'It will be booked soon'], 2, 'Both sides decide for themselves.', 'The server may have finished a moment too late, or it may have stopped. Believing that nothing happened is tempting. Ask again with the same idempotency key.')
K.quiz('h', 'Why must a DataLoader be made new for every request?', ['It becomes slow', 'It remembers values, and another user might get what he may not see', 'Python cannot use it twice', 'The database closes the connection'], 1, 'What is in its memory.', 'It keeps loaded objects without knowing for whom. Growing memory is a second reason, but the leak is the serious one.')
K.quiz('x', 'An API returns ETags made from the version column. The update runs as: SELECT version, compare in the program, then UPDATE ... WHERE id = 12. Two savers with the same tag arrive together. What can happen?', ['One gets 412, always', 'Both get 200, and one change is lost', 'Both get 412', 'The database reports a deadlock'], 1, 'There is a gap between looking and writing.', 'Both read version 1, both find it right, and both write. The comparison must stand in the WHERE of the UPDATE, so that the second one changes 0 rows.')

# ------------------------------------------------------------------------------------------------ calc
K.calc('e', 'A list has 1,250 entries and a page holds 100. How many requests does a client need to read everything with cursors?', '13', 'The last page may be half empty.', ['1,250 ÷ 100 = 12.5.', 'The rest of 50 needs a page of its own.', eq('13 requests')], check=13)
K.calc('e', 'A page of a table shows 25 books with their authors. How many queries are sent without a DataLoader, and what is the difference to the 2 queries with one? Give the difference.', '24', 'N + 1.', ['Without: 1 + 25 = 26 queries.', 'With: 2 queries.', eq('26 − 2 = 24')], check=24)
K.calc('m', 'A client reads 10,000 rows in pages of 100 with OFFSET. How many rows does the database walk over in total and throw away?', '495000', 'Page k throws away (k − 1) × 100 rows.', ['There are 100 pages. They skip 0, 100, 200 and so on up to 9,900 rows.', 'The sum is 100 × (0 + 1 + ... + 99) = 100 × 4,950.', eq('495,000 rows, almost 50 times the table')], check=495000)
K.calc('m', 'A phone asks for a 40 KB list 1,440 times a day. The list changes 10 times a day, and a 304 answer costs 0.3 KB. How many KB are loaded with ETags?', '829', 'Full answers plus small ones.', ['10 full answers: 10 × 40 = 400 KB.', '1,430 small ones: 1,430 × 0.3 = 429 KB.', eq('829 KB instead of 57,600 KB')], check=829)
K.calc('m', 'An app calls with a deadline of 900 ms. Service A works 200 ms, B works 350 ms, and each hop on the network takes 10 ms on the way there. How many ms are left when C receives the call?', '320', 'Subtract everything that has passed.', ['Hop to A 10, work of A 200, hop to B 10, work of B 350, hop to C 10.', 'Together 580 ms.', eq('900 − 580 = 320 ms')], check=320)
K.calc('m', 'Retries of a webhook wait 1, 2, 4, 8 minutes and so on. How many minutes after the first try is the 8th retry made?', '255', 'A sum of powers of two.', ['The pauses are 1 + 2 + 4 + 8 + 16 + 32 + 64 + 128.', 'Such a sum is 2<sup>8</sup> − 1.', eq('255 minutes, a bit more than 4 hours')], check=255)
K.calc('h', '10,000 shops ask every 15 seconds for news. Each shop has 60 events a day. How many percent of the requests find an event, if at most one event is found by each request? (round to one digit after the point)', '1.0', 'Requests of one shop per day.', ['86,400 ÷ 15 = 5,760 requests per shop and day.', '60 of them find something: 60 ÷ 5,760 = 0.0104.', eq('about 1.0 percent')], check=1.0, tol=0.05)
K.calc('h', 'A GraphQL query asks for 10 authors, 10 books of each, 10 reviews of each book, and the author of each review. How many objects are asked for in total?', '2110', 'Go down level by level.', ['Authors 10, books 10 × 10 = 100.', 'Reviews 100 × 10 = 1,000, and their authors 1,000.', eq('10 + 100 + 1,000 + 1,000 = 2,110')], check=2110)

# ------------------------------------------------------------------------------------------------ tasks
K.assign('walk', 'm', 'Walk through pages that have ties',
         '<p>Write <code>page(rows, size, cursor)</code>. <code>rows</code> is a list of pairs <code>(second, id)</code> in any order. The list is read newest first: larger second first, and for equal seconds larger id first. <code>cursor</code> is <code>None</code> for the first page, or the last pair the reader has seen. Return a pair: the list of up to <code>size</code> pairs of this page, and the cursor for the next page, which is <code>None</code> if nothing follows.</p>',
         """
def page(rows, size, cursor):
    # your code here
    return [], None
""", [('page([(5, 7), (5, 6), (5, 5), (4, 4)], 2, None)', ([(5, 7), (5, 6)], (5, 6))), ('page([(5, 7), (5, 6), (5, 5), (4, 4)], 2, (5, 6))', ([(5, 5), (4, 4)], None)), ('page([(4, 4), (5, 5), (9, 8), (5, 6), (5, 7)], 2, (5, 6))', ([(5, 5), (4, 4)], None)),
      ('page([(1, 1), (2, 2), (3, 3)], 2, None)', ([(3, 3), (2, 2)], (2, 2))), ('page([(1, 1)], 3, (1, 1))', ([], None)), ('page([], 3, None)', ([], None))],
         """
def page(rows, size, cursor):
    behind = [r for r in rows if cursor is None or r < cursor]     # pairs are compared from left to right
    behind.sort(reverse=True)
    some = behind[:size]
    return some, some[-1] if len(behind) > size else None
""", 'Python compares pairs exactly like the row comparison in Postgres: first the left part, then the right one.', '<p>The third test adds a new order at the front, and the page does not change, since the pair (9, 8) is not smaller than the cursor. If you compare only the seconds, the second test loses the order (5, 5). If you return a cursor whenever the page is full, the second test fails, too, because the reader would be sent to an empty page. That is why real servers fetch one row more than they need.</p>')
K.assign('guard', 'm', 'Can this change go live?',
         '<p>Write <code>breaks(old, new)</code>. Both are dictionaries with the keys <code>request</code> and <code>answer</code>. <code>request</code> maps a field name to <code>True</code> (required) or <code>False</code> (optional). <code>answer</code> maps a field name to its type as a text. Return the sorted list of field names whose change can break an old client. A field breaks if it is a request field that is required now and was not required before, or an answer field that disappeared or changed its type. A name that breaks on both sides appears once.</p>',
         """
def breaks(old, new):
    # your code here
    return []
""", [('breaks({"request": {"a": True}, "answer": {"x": "int"}}, {"request": {"a": True}, "answer": {"x": "int", "y": "int"}})', []), ('breaks({"request": {"a": True}, "answer": {"x": "int"}}, {"request": {"a": True, "b": True, "c": False}, "answer": {"x": "text"}})', ['b', 'x']),
      ('breaks({"request": {"a": False}, "answer": {"x": "int", "z": "int"}}, {"request": {"a": True}, "answer": {"x": "int"}})', ['a', 'z']), ('breaks({"request": {"a": True}, "answer": {}}, {"request": {}, "answer": {}})', []), ('breaks({"request": {}, "answer": {"n": "int"}}, {"request": {"n": True}, "answer": {}})', ['n'])],
         """
def breaks(old, new):
    bad = {f for f, needed in new["request"].items() if needed and not old["request"].get(f, False)}
    bad |= {f for f, kind in old["answer"].items() if new["answer"].get(f) != kind}
    return sorted(bad)
""", 'Go through the new request and through the old answer. The two directions are different.', '<p>For the request the new contract decides, because it can ask for more. For the answer the old contract decides, because it can promise more than the new one keeps. The fourth test removes a request field, and this is harmless as long as the server ignores fields it does not know. Many people mark it as broken by habit.</p>')

K.must('Methods', 'GET is safe. PUT and DELETE are idempotent. POST and PATCH are not guaranteed to be, so a repeated POST needs a key.')
K.must('Status codes', '2xx worked, 4xx the client must change the request, 5xx the server failed and a retry may help. Bodies in application/problem+json.')
K.must('Cursor', 'WHERE (sort, id) &lt; (last sort, last id) ORDER BY sort DESC, id DESC LIMIT n + 1, with an index in the same order.')
K.must('ETag', 'If-None-Match gives 304. If-Match gives 412 when the version has changed. Put the comparison into the WHERE of the UPDATE.')
K.must('Compatible change', 'New addresses, new answer fields and optional request fields are safe. Everything else needs a new version.')
K.must('DataLoader', 'Collect keys, one query, answers in the order of the keys, a new loader for each request.')
K.must('Deadline', 'One point in time for the whole journey. Pass on what is left, and check it before each large piece of work.')
K.must('Webhook', 'HMAC over time and raw body, a few minutes of tolerance, remember the event id, answer 2xx first and work later.')

T = K.topic(
    slug='sd-api-design', topic='sd-api-design', step=(1, 'Talking to clients and knowing them', 'sd-e1', 'The interfaces a backend offers, news that is pushed to clients, logins, rights between services, and many customers on one system.', 'Advanced'),
    title='API design: REST, GraphQL, gRPC and webhooks', short='API styles', badge='6.1', minutes=150,
    lead='An interface is a promise to programs you will never see. You build a REST API with honest status codes, turn pages over 200,000 real rows with a cursor, stop two people from overwriting each other, guard a contract against breaking changes, tame GraphQL with a DataLoader, pass a deadline through three gRPC services and check the seal of a webhook.',
    desc='REST, resource, HTTP methods, idempotent, status codes, problem details, RFC 9457, cursor pagination, offset, ETag, If-Match, optimistic locking, OpenAPI, versioning, breaking change, GraphQL, DataLoader, N+1, gRPC, Protocol Buffers, deadline, webhook, HMAC',
    summary='REST with problem details, cursor pagination, ETags, contracts and versioning with OpenAPI, GraphQL with DataLoader, gRPC deadlines and signed webhooks.',
    keywords=['REST', 'GraphQL', 'gRPC', 'webhook', 'cursor pagination', 'ETag', 'OpenAPI', 'versioning', 'DataLoader', 'deadline', 'problem details'],
    recap='<p>Give things addresses and tell the truth in the status. Remember places and versions, not positions. Ask for less and promise more.</p>',
    added='2026-12-25')
