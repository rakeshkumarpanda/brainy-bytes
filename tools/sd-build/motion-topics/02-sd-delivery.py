# Data in motion 5.2: delivery without loss and without doubles. Checked against the Stripe API reference on idempotent
# requests, the IETF draft "The Idempotency-Key HTTP Header Field" (draft-ietf-httpapi-idempotency-key-header-09, 21 November
# 2026, still a draft), the PostgreSQL 16 manual (logical decoding concepts, replication slots, max_slot_wal_keep_size,
# INSERT ON CONFLICT), the Debezium documentation (outbox event router), the design pages that ship with Apache Kafka 4.4.0
# (message delivery semantics, transactions, producer settings), "End-to-End Arguments in System Design" (Saltzer, Reed,
# Clark 1984), NBC News on Santander UK (December 2021) and the report of Hex on its outage of November 2022. All programs
# named "real" ran on PostgreSQL 16 and Apache Kafka 4.4.0. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-delivery')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('sequence', r'''
class Partition:
    """The leader of one partition. For each producer it remembers the last number it has taken."""
    def __init__(self):
        self.log, self.last = [], {}

    def append(self, producer, number, value):
        last = self.last.get(producer, -1)
        if number <= last:
            return "known, not written again"
        if number > last + 1:
            return f"refused, number {last + 1} is missing"
        self.log.append(value)
        self.last[producer] = number
        return f"written at {len(self.log) - 1}"


p = Partition()
print("m0:         ", p.append("P7", 0, "m0"))
print("m1:         ", p.append("P7", 1, "m1"), "(the answer gets lost)")
print("m1 again:   ", p.append("P7", 1, "m1"))
print("m3 too soon:", p.append("P7", 3, "m3"))
print("m2:         ", p.append("P7", 2, "m2"))
print("m3 again:   ", p.append("P7", 3, "m3"))
print(p.log)

# The program is started again. It gets a new producer id and sends m3 once more.
print("after a restart:", p.append("P8", 0, "m3"))
print(p.log)
''')

K.code('threeways', r'''
import random


def run(way, events=1000, crash=0.05, seed=4):
    """Each event is worth 10 rupees. The worker may crash between its two steps."""
    rng = random.Random(seed)
    total, seen, deliveries = 0, set(), 0
    for event in range(events):
        while True:                                  # until the place behind this event is saved
            deliveries += 1
            crashed = rng.random() < crash
            if way == "save the place first":
                if not crashed:
                    total += 10
                break                                # the place is saved, whatever happened to the work
            if way == "work first" or event not in seen:
                total += 10
                seen.add(event)                      # in one transaction with the work
            if not crashed:
                break
    return deliveries, total


for way in ("save the place first", "work first", "work first, remember ids"):
    deliveries, total = run(way)
    print(f"{way:25s} {deliveries} deliveries  {total:6d} rupees  off by {total - 10000:+d}")
''', long=True)

IDEM = r'''
# A payment server that can be asked twice. The client loses an answer, clicks twice and makes mistakes.
import hashlib
import http.client
import json
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE payment (id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, rupees int)")
db.execute("CREATE TABLE idempotency (key text PRIMARY KEY, fingerprint text, status int, body text)")


def pay(key, raw):
    fingerprint = hashlib.sha256(raw).hexdigest()
    with psycopg.connect(DSN) as conn:                      # one transaction for everything below
        new = conn.execute("INSERT INTO idempotency VALUES (%s, %s) ON CONFLICT DO NOTHING", (key, fingerprint)).rowcount
        if not new:
            old, status, body = conn.execute("SELECT fingerprint, status, body FROM idempotency WHERE key = %s", (key,)).fetchone()
            return (status, body) if old == fingerprint else (422, '{"error": "key was used for another request"}')
        number = conn.execute("INSERT INTO payment (rupees) VALUES (%s) RETURNING id", (json.loads(raw)["rupees"],)).fetchone()[0]
        status, body = 201, json.dumps({"payment": number})
        conn.execute("UPDATE idempotency SET status = %s, body = %s WHERE key = %s", (status, body, key))
    return status, body


class Shop(BaseHTTPRequestHandler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        key = self.headers.get("Idempotency-Key")
        status, body = pay(key, raw) if key else (400, '{"error": "Idempotency-Key is missing"}')
        if self.headers.get("X-Lose-Answer"):
            return self.connection.close()                  # the work is done, the answer never leaves
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


def ask(rupees, key=None, lose=False):
    headers = {"Idempotency-Key": key} if key else {}
    if lose:
        headers["X-Lose-Answer"] = "yes"
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    try:
        c.request("POST", "/payments", json.dumps({"rupees": rupees}), headers)
        r = c.getresponse()
        return f"{r.status} {r.read().decode()}"
    except (http.client.HTTPException, OSError):
        return "no answer"


server = ThreadingHTTPServer(("127.0.0.1", PORT), Shop)
threading.Thread(target=server.serve_forever, daemon=True).start()
count = lambda: db.execute("SELECT count(*) FROM payment").fetchone()[0]

key = str(uuid.uuid4())                                     # made once, before the first try
print("first try:        ", ask(500, key, lose=True))
print("second try:       ", ask(500, key), " payments:", count())

key, answers = str(uuid.uuid4()), []
clicks = [threading.Thread(target=lambda: answers.append(ask(800, key))) for _ in range(5)]
for c in clicks:
    c.start()
for c in clicks:
    c.join()
print("five at once:     ", set(answers), " payments:", count())
print("same key, 900:    ", ask(900, key))
print("no key:           ", ask(100))
print("a new key, again 800:", ask(800, str(uuid.uuid4())), " payments:", count())
server.shutdown()
'''

OUTBOX = r'''
# An order must be in the database and an event about it in the log. The shop crashes between the two at order 2.
import os
import uuid

import psycopg
from confluent_kafka import Consumer, KafkaError, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic

KAFKA = os.environ.get("SD_KAFKA", "localhost:9092")
db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
admin = AdminClient({"bootstrap.servers": KAFKA})
producer = Producer({"bootstrap.servers": KAFKA})


class Crash(Exception):
    pass


def save(order):
    db.execute("INSERT INTO orders VALUES (%s)", (order,))


def send(topic, order):
    producer.produce(topic, key=str(order), value=f"order {order} placed")
    producer.flush()


def database_first(order, crash, topic):
    save(order)
    if crash:
        raise Crash
    send(topic, order)


def log_first(order, crash, topic):
    send(topic, order)
    if crash:
        raise Crash
    save(order)


def with_outbox(order, crash, topic):
    with db.transaction():                          # the order and the note about it, together
        save(order)
        if crash:
            raise Crash
        db.execute("INSERT INTO outbox (id, key, event) VALUES (%s, %s, %s)",
                   (uuid.uuid4(), str(order), f"order {order} placed"))


def relay(topic):
    """Carry the notes from the table to the log, oldest first. Run it again and again."""
    with db.transaction():
        rows = db.execute("SELECT nr, id, key, event FROM outbox ORDER BY nr LIMIT 100 FOR UPDATE").fetchall()
        for nr, event_id, key, event in rows:
            producer.produce(topic, key=key, value=event, headers={"id": str(event_id)})
        producer.flush()                            # first the log has them for certain
        db.execute("DELETE FROM outbox WHERE nr = ANY(%s)", ([r[0] for r in rows],))


def events(topic):
    c = Consumer({"bootstrap.servers": KAFKA, "group.id": "check", "enable.partition.eof": True})
    c.assign([TopicPartition(topic, 0, 0)])
    found = []
    while True:
        m = c.poll(1)
        if m is not None and m.error() and m.error().code() == KafkaError._PARTITION_EOF:
            c.close()
            return found
        if m is not None and not m.error():
            found.append(int(m.key()))


for way in (database_first, log_first, with_outbox):
    topic = way.__name__
    admin.create_topics([NewTopic(topic, 1)])[topic].result()
    db.execute("DROP TABLE IF EXISTS orders, outbox")
    db.execute("CREATE TABLE orders (id int PRIMARY KEY)")
    db.execute("CREATE TABLE outbox (nr bigint GENERATED ALWAYS AS IDENTITY, id uuid, key text, event text)")
    for order in (1, 2, 3):
        try:
            way(order, order == 2, topic)
        except Crash:
            pass
    if way is with_outbox:
        relay(topic)
    in_db, in_log = {r[0] for r in db.execute("SELECT id FROM orders")}, events(topic)
    print(f"{topic:15s} database {sorted(in_db)}  log {in_log}  without an event: {sorted(in_db - set(in_log))}"
          f"  about nothing: {sorted(set(in_log) - in_db)}")
'''

INBOX = r'''
# The same event arrives more than once and in the wrong order. A stock program with and without an inbox.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE stock (item text PRIMARY KEY, pieces int)")
db.execute("CREATE TABLE inbox (event_id text PRIMARY KEY, done_at timestamptz DEFAULT now())")
db.execute("CREATE TABLE price (item text PRIMARY KEY, rupees int, version int)")


def sold_naive(event):
    db.execute("UPDATE stock SET pieces = pieces - %s WHERE item = %s", (event["pieces"], event["item"]))


def sold(event):
    with db.transaction():                                # the note and the change, together
        new = db.execute("INSERT INTO inbox VALUES (%s) ON CONFLICT DO NOTHING", (event["id"],)).rowcount
        if new:
            sold_naive(event)
    return new


arrived = [{"id": "e1", "item": "tea", "pieces": 2}, {"id": "e2", "item": "tea", "pieces": 1},
           {"id": "e2", "item": "tea", "pieces": 1},        # the relay crashed after sending
           {"id": "e1", "item": "tea", "pieces": 2}, {"id": "e2", "item": "tea", "pieces": 1},   # our own restart
           {"id": "e3", "item": "tea", "pieces": 4}]

for handler in (sold_naive, sold):
    db.execute("DELETE FROM stock")
    db.execute("INSERT INTO stock VALUES ('tea', 20)")
    for event in arrived:
        handler(event)
    left = db.execute("SELECT pieces FROM stock").fetchone()[0]
    print(f"{handler.__name__:11s} {len(arrived)} deliveries of 3 events, 20 pieces became {left}")
print("in the inbox:", [r[0] for r in db.execute("SELECT event_id FROM inbox ORDER BY event_id")])


def new_price(item, rupees, version):
    return db.execute("""INSERT INTO price VALUES (%s, %s, %s)
                         ON CONFLICT (item) DO UPDATE SET rupees = excluded.rupees, version = excluded.version
                         WHERE price.version < excluded.version""", (item, rupees, version)).rowcount


for rupees, version in ((40, 1), (45, 3), (42, 2), (45, 3)):
    print(f"price {rupees}, version {version}:", "taken" if new_price("tea", rupees, version) else "ignored, it is not newer")
print("price of tea:", db.execute("SELECT rupees FROM price").fetchone()[0])
'''

CDC = r'''
# Reading the changes of a real Postgres out of its log, with a logical replication slot.
import os, shutil, subprocess, tempfile
import psycopg

BIN = os.environ.get("SD_PG_BIN", "/usr/lib/postgresql/16/bin")
PORT = os.environ.get("SD_PG_PORTS", "5522").split()[0]
AS = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []
home = tempfile.mkdtemp(prefix="pg-cdc-", dir="/tmp")
os.chmod(home, 0o777)


def tool(name, *args):
    subprocess.run([*AS, f"{BIN}/{name}", "-D", f"{home}/data", *args], cwd="/tmp", check=True, stdout=subprocess.DEVNULL)


def one(sql):
    return db.execute(sql).fetchone()[0]


def changes(how, slot="search"):
    """peek only looks, get also moves the place of the slot"""
    rows = db.execute(f"SELECT data FROM pg_logical_slot_{how}_changes('{slot}', NULL, NULL, 'include-xids', '0')")
    return [r[0].replace("table public.", "") for r in rows if r[0] not in ("BEGIN", "COMMIT")]


try:
    tool("initdb", "-U", "postgres", "-A", "trust")
    tool("pg_ctl", "-w", "-l", f"{home}/log", "-o", f"-p {PORT} -k /tmp -c wal_level=logical -c max_slot_wal_keep_size=64MB", "start")
    link = f"host=127.0.0.1 port={PORT} user=postgres"
    db, other = psycopg.connect(link, autocommit=True), psycopg.connect(link)
    db.execute("CREATE TABLE product (id int PRIMARY KEY, name text, rupees int)")
    db.execute("SELECT pg_create_logical_replication_slot('search', 'test_decoding')")

    other.execute("INSERT INTO product VALUES (1, 'tea', 40)")          # begins first, commits last
    db.execute("INSERT INTO product VALUES (2, 'rice', 90)")
    other.commit()
    db.execute("UPDATE product SET rupees = 42 WHERE id = 1")
    other.execute("INSERT INTO product VALUES (3, 'gold', 9999)")
    other.rollback()                                                     # never happened
    db.execute("DELETE FROM product WHERE id = 2")
    print(*changes("peek"), sep="\n")

    print("crash before the place was saved, so again:", len(changes("peek")), "changes")
    print("handled and saved:", len(changes("get")), "changes, then:", len(changes("get")))

    kept = "SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)::bigint / 1000000 FROM pg_replication_slots"
    print("log kept for the reader:", one(kept), "MB")
    for step in range(3):                                                # the reader is away, the shop is busy
        db.execute("INSERT INTO product SELECT n, repeat('x', 200), 1 FROM generate_series(%s::int, %s::int) n",
                   (step * 100000 + 10, step * 100000 + 100009))
        db.execute("CHECKPOINT")
        print("reader is away, kept:", one(kept), "MB, state:", one("SELECT wal_status FROM pg_replication_slots"))
    changes("get")                                                       # the reader comes back
except psycopg.Error as e:
    print("Postgres says:", e)
finally:
    tool("pg_ctl", "-m", "immediate", "stop")
    shutil.rmtree(home)
'''

TXN = r'''
# Read orders, write invoices, save the place: all in one Kafka transaction. A crash in the middle, and a zombie.
import os
import subprocess
import sys

from confluent_kafka import Consumer, KafkaError, KafkaException, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic

KAFKA = os.environ.get("SD_KAFKA", "localhost:9092")


def writer():
    p = Producer({"bootstrap.servers": KAFKA, "transactional.id": "invoice-maker", "log_level": 0})
    p.init_transactions()                                 # ends what an earlier writer of this name left open
    return p


def make_invoices(crash_after=None):
    p = writer()
    c = Consumer({"bootstrap.servers": KAFKA, "group.id": "invoice-maker", "auto.offset.reset": "earliest",
                  "enable.auto.commit": False, "enable.partition.eof": True, "session.timeout.ms": 6000})
    c.subscribe(["orders"])
    done = 0
    while True:
        m = c.poll(1)
        if m is None:
            continue
        if m.error():
            if m.error().code() == KafkaError._PARTITION_EOF:
                c.close()
                return done
            continue
        p.begin_transaction()
        p.produce("invoices", value=m.value().decode().replace("order", "invoice"))
        p.flush()                                         # the invoice is in the log now
        if done == crash_after:
            os._exit(1)                                   # and the place is not saved
        place = [TopicPartition("orders", 0, m.offset() + 1)]
        p.send_offsets_to_transaction(place, c.consumer_group_metadata())
        p.commit_transaction()
        done += 1


def read(level):
    c = Consumer({"bootstrap.servers": KAFKA, "group.id": "look", "enable.partition.eof": True, "isolation.level": level})
    c.assign([TopicPartition("invoices", 0, 0)])
    rows = []
    while True:
        m = c.poll(1)
        if m is not None and m.error():
            c.close()
            return rows
        if m is not None:
            rows.append(m.value().decode())


if sys.argv[1:] == ["crash"]:
    make_invoices(crash_after=1)

admin = AdminClient({"bootstrap.servers": KAFKA})
for f in admin.create_topics([NewTopic("orders", 1), NewTopic("invoices", 1)]).values():
    f.result()
p = Producer({"bootstrap.servers": KAFKA})
for n in (1, 2, 3):
    p.produce("orders", value=f"order {n}")
p.flush()

subprocess.run([sys.executable, __file__, "crash"])
print("the first maker crashed at order 2")
print("the second maker did", make_invoices(), "orders")
print("read_uncommitted sees:", read("read_uncommitted"))
print("read_committed sees:  ", read("read_committed"))

old = writer()
old.begin_transaction()
old.produce("invoices", value="invoice from a zombie")
old.flush()
new = writer()                                            # the same name: the old one must stop
try:
    old.commit_transaction()
except KafkaException as e:
    print("the old writer wants to commit:", e.args[0].name())
print("read_committed sees:  ", len(read("read_committed")), "invoices")
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('keys', 'A key for each intention', f'''
<h3>The cheque with a number</h3>
<p>Meera sends her landlord a cheque by post. Two weeks pass and she hears nothing. The letter may be lost. It may have arrived, and the landlord has forgotten to call. She wants him to have the rent, and she does not want to pay twice. So she writes a second cheque and puts the same number on it, 1042, with a line below: this replaces the first one. If both arrive, the bank pays the first, sees the number again and stops. Meera can now send as many letters as she likes. The number has taken the danger out of repeating.</p>
<p>In a system the letter is a request, the landlord is a server, and the number is an idempotency key. It is a random name that the client makes for one wish before it asks for the first time, and that it sends along with every attempt for this wish. The comparison ends at the bank. A bank clerk sees both cheques one after the other on his desk. A server may have both requests in its hands in the same thousandth of a second, on two different machines.</p>
<h3>Three endings that look the same</h3>
<p>A phone sends a request to pay 500 rupees and waits. No answer comes. There are three possible stories behind this silence. The request never reached the server. The server is still working on it. Or the payment was made, and only the answer was lost. From the outside they cannot be told apart, because in all three the phone sees the same thing, which is nothing.</p>
<p>If the phone gives up, the customer may have no ticket in the first story. If it asks again, he may pay twice in the third. Suppose one answer in a thousand gets lost and a shop takes 50,000 payments a day. That is 50 unlucky customers a day, and with a simple retry all of them pay twice. Waiting longer does not help either, since an answer that is lost never comes.</p>
<p>Some requests can be repeated without harm. Set the address to Park Street 5 gives the same result once or ten times. Such an operation is called idempotent, a word that means equal to its own power, like 1 × 1 = 1. Reading, setting a value and deleting are of this kind. Pay 500 and add one to the counter are not. The key turns the second kind into the first. The operation becomes: make payment number K happen, and that is either already true or not.</p>
<h3>What the server does with the key</h3>
<p>The server needs a table with one row for each key. When a request comes, it tries to write the key. If the key is new, it does the work and stores the answer in the same row. If the key is already there, it does no work and sends the stored answer. The client cannot tell whether it was the first or the third try, and it does not have to.</p>
<p>It also stores a fingerprint, a hash of the content of the request. If the same key comes with a different amount, something is wrong in the client, for example a key that was made once when the app started. Returning the old answer would hide the mistake, and paying the new amount would break the promise. So the server refuses.</p>
<p>In the player you choose the trouble and the protection. Look at the third example with special care. It has a key, and it still pays twice. Try to say why before the last step.</p>
{viz('sdmidem')}
<p>With a key and a lost answer the second try found the row and got the old answer. With two clicks in the same moment and a server that only looks first, both threads looked before either had written. Both saw nothing, and both paid. Looking and writing were two steps, and the other request fitted into the gap. In the fourth example the claim itself is the test. The database lets only one of two equal keys in, because the column is a primary key, and it makes the second one wait until the first has finished.</p>
<h3>A real server that can be asked twice</h3>
<p>Now the same with a real web server and a real Postgres. The program loses an answer on purpose, clicks five times at once, uses a key for the wrong amount, forgets the key, and finally makes the same payment again with a new key. It prints the number of payments after each part, so that you can check the promise.</p>
{real('idempotency', IDEM, at(IDEM, ('CREATE TABLE idempotency', 'The primary key is what makes the claim safe.'), ('fingerprint = hashlib', 'The same content gives the same hash.'), ('with psycopg.connect(DSN) as conn', 'Everything in this block is committed together or not at all.'), ('new = conn.execute', 'Claim the key. If another transaction holds the same key, this line waits for it.'), ('if not new:', 'Somebody was here before. Compare and send the stored answer.'), ('UPDATE idempotency SET status', 'The answer is saved in the same transaction as the payment.'), ('return self.connection.close()', 'The bad phone line.'), ('key = str(uuid.uuid4())      ', 'One key for one wish. The second try uses it again.'), ('for _ in range(5)', 'Five threads at the same time with the same key.')),
       needs=('pg', 'http'), why='It needs a database and a web server.')}
<p>The first try got no answer, although the payment was made. The second try got payment 1, and the table held one payment, not two. The five clicks all received payment 2, and the count went from 1 to 2. So one of them did the work and four waited for it. The same key with 900 rupees was refused with status 422, and a request without a key with 400. In the last line the customer really wanted to pay 800 again. The app made a new key, and payment 3 was created. This last line matters as much as the first. A server that compares only the amount and the customer would have swallowed an honest second purchase.</p>
<h3>Where the key must be made</h3>
<p>The key belongs to the wish, so it must be made where the wish is born: when the payment page opens or when the button is pressed, and before the first request. It must also survive. If the app crashes and starts again, it should find the key next to the unfinished order. A frequent mistake is to make the key inside the function that sends. Then every retry has a new key, all tests are green, and nothing is protected.</p>
<p>The payment company Stripe has made this habit well known. Its first interface accepts keys of up to 255 characters for every POST request, stores the status and the body of the first answer, even if it was an error 500, compares the parameters, and may remove keys after at least 24 hours. There is also an attempt to make the header <code>Idempotency-Key</code> a common standard. At the end of 2026 it is still a draft of the IETF. It suggests 400 for a missing key, 422 for a key with other content, and 409 when the first request is still being processed.</p>
{cfg('A request with a key', '''
POST /payments HTTP/1.1
Host: api.shop.example
Content-Type: application/json
Idempotency-Key: "8e03978e-40d5-43e8-bc93-6894a57f9324"

{"rupees": 500, "order": 12}
''', {5: 'Made by the client when the button was pressed. Every retry for order 12 sends the same value.'}, 'http')}
<h3>When the work leaves your database</h3>
<p>Our server could put everything into one transaction, because the payment was a row in the same database. A real shop calls a card company over the network, and no transaction reaches that far. Holding the transaction open during the call would also keep a database connection busy for seconds. The usual answer has three steps. First commit the key with the state started. Then call the card company, and give it a key as well, made from your own. Then commit the answer with the state done. If you crash in the middle, a cleaning program finds rows that have been in the state started for too long and makes the call again. This is safe because the card company sees its key a second time. So the chain holds only if every link understands keys.</p>
<h3>The price</h3>
<p>Each request costs one more write, and the table grows. With 50,000 payments a day, a row of about 500 bytes and seven days of memory it holds 350,000 rows, about 175 MB. That is little. Decide how long you remember, tell your clients, and delete the rest every night. A retry that comes after this time counts as new. Reading requests need no key at all.</p>
<p>Many people believe that a payment can be protected by switching off the button after the first click. This is good manners and no protection. The retry may come from the browser, from a proxy, from the operating system or from a customer who reloads the page. Only the place that keeps the money can decide whether it has already moved.</p>
<p>So give every wish a name before you ask for it the first time, and let the database decide who was first. The next question is harder. Your own server must tell a second system what happened, and there is no single database that sees both.</p>
''', kw=['idempotency', 'idempotency key', 'retry', 'Stripe', 'fingerprint', '422', '409', 'ON CONFLICT', 'double payment', 'lost answer', 'race'])

K.lesson('outbox', 'Two systems and one crash: the outbox', f'''
<h3>The baker and his brother</h3>
<p>A baker takes orders for wedding cakes. Each order goes into his order book, and then he calls his brother, who buys the ingredients. One afternoon he writes down a cake for Saturday, and at that moment the oven smokes. When the smoke has cleared, he has forgotten the call. The book says cake, the brother knows nothing, and on Saturday there are no eggs. After this he tries it the other way round. He calls first and writes later. Two weeks on, the oven smokes again between the call and the pen. Now there are forty eggs and no order.</p>
<p>His wife finds the answer. Beside each order he writes a small remark in the same line of the book: tell brother. Both are written with one stroke of the pen. In the evening she goes through the book, calls about each open remark and crosses it out. If she is interrupted between the call and the crossing out, she calls again the next day, and the brother says: I know that one already.</p>
<p>The book is the database, the brother is another system, for example Kafka or a mail service. The remark is a row in a table that is called the outbox, and the wife is a small program, the relay. In one point the picture is kinder than reality. People notice that eggs are missing. Programs do not.</p>
<h3>Why no order of steps is right</h3>
<p>A shop must do two things when an order comes in: save it, and publish the event order placed, so that the stock, the invoice and the mail can start. These are writes to two systems, and the pattern is called a dual write. Between two writes there is always a gap, and a program can die in every gap. A new version is rolled out, the memory is full, the machine is switched off, the network is gone for a minute.</p>
<p>How often this happens is easy to underestimate. If a server handles 200 orders per second and the gap is 5 thousandths of a second long, there is on average one order in the gap at any moment, because 200 × 0.005 = 1. So every hard stop of a server costs about one order. With 20 servers and a new version every day this would be about 20 broken orders a day, if the servers stop hard. And no error appears in any log, since the program that could write it is dead.</p>
<p>Turning the two steps round only turns the damage round. Database first loses events. Event first tells the world about things that do not exist. A retry at the end does not help either, because it dies with the program. What we need is a memory of the open work that survives, and this memory must be created in the same moment as the order.</p>
<h3>One write in place of two</h3>
<p>We already own a tool that makes several changes happen in one moment, the transaction of the database. It only cannot reach Kafka. So we do not try to reach it. We write the event into a table of the same database, in the same transaction as the order. After the commit both exist, before it neither. Sending is now a separate task that can be repeated until it works, because the row in the outbox stays until somebody deletes it.</p>
<p>In the player you choose one of the three ways and the step after which the power fails. Watch the large box at the bottom. It compares the database with the log and tells you whether they agree.</p>
{viz('sdmoutbox')}
<p>With the database first, a crash after step 1 left an order that nobody heard of. With the event first, the same crash left an event about nothing. With the outbox, a crash before the commit left nothing at all, which is a good result: the customer sees an error and tries again. The last example shows the honest price. The relay had sent the event, and it died before it could delete the note. After the restart it sent the event again. So the outbox never loses an event, and it may send one twice. We have exchanged a mistake that nobody can find for one that the reader can recognise by its id.</p>
<h3>Three ways on real systems</h3>
<p>The program below does three orders in each of the three ways, with a real Postgres and a real Kafka, and crashes at order 2 between the steps. Then it compares the order numbers in the database with the ones in the log.</p>
{real('outbox', OUTBOX, at(OUTBOX, ('def database_first', 'The common way. It works in every test.'), ('def log_first', 'The same two steps, turned round.'), ('with db.transaction():                          #', 'One transaction for the order and the note.'), ('INSERT INTO outbox', 'An id for the reader, a key for the partition, and the event itself.'), ('FOR UPDATE', 'Lock the rows, so that a second relay cannot take the same ones.'), ('producer.flush()                            #', 'Wait until Kafka has confirmed everything.'), ('DELETE FROM outbox', 'Only now the notes may go. A crash one line above sends them again.')),
       needs=('pg', 'kafka'), why='It needs a database and a Kafka broker.')}
<p>In the first line order 2 is in the database and not in the log. The stock was never reduced, no mail was sent, and no program will ever ask why. In the second line it is the opposite, event 2 speaks of an order that does not exist. In the third line both sides show 1 and 3. Order 2 is missing in both, because its transaction was rolled back as a whole. If you move the crash behind the block of the transaction, order 2 will appear on both sides, since the relay runs later and finds its note.</p>
<h3>A useful outbox table</h3>
<p>The table needs few columns, and each has a reason. A growing number gives the relay an order to work in. A random id travels with the event, so that readers can recognise a repetition. The key says which thing the event is about, and it becomes the key in Kafka, so that all events of order 12 stay in one partition. A type tells the reader what happened, and the content says the rest. The tool Debezium, which we meet two lessons further on, expects nearly the same columns and calls the kind of thing the aggregate type and its number the aggregate id.</p>
{cfg('An outbox table for daily use', '''
CREATE TABLE outbox (
    nr             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id             uuid        NOT NULL DEFAULT gen_random_uuid(),
    aggregate_type text        NOT NULL,
    aggregate_id   text        NOT NULL,
    type           text        NOT NULL,
    payload        jsonb       NOT NULL,
    created_at     timestamptz NOT NULL DEFAULT now()
);
''', {2: 'The relay works in this order.', 3: 'Readers use it to recognise a repetition.', 4: 'For example order. It chooses the topic.', 5: 'For example 12. It becomes the key.', 6: 'For example OrderPlaced.', 8: 'The age of the oldest row is the number to watch.'}, 'sql')}
<h3>What it costs and how it fails</h3>
<p>Every order now needs a second insert and later a delete, and the event arrives a little later, usually by the pause between two rounds of the relay. A relay that asks once per second adds half a second on average. The worst failure is a relay that stands still. The shop goes on, customers are happy, and the table grows in silence. So watch the age of the oldest row and raise an alarm when it is older than a minute.</p>
<p>A second trap is one event that can never be sent, for example because it is larger than Kafka allows. The relay tries it again and again, and everything behind it waits. Give it a limited number of tries, move it to a table for broken events and tell a human.</p>
<p>A common belief is that a broker with very high availability makes all this unnecessary. But the gap lies in your own program. Kafka can be up for a hundred years, and the shop can still die between line one and line two. When both writes go to the same database, on the other hand, you need no outbox at all, only a transaction. And if a lost event is no harm, as with a counter of page views, the simple way is good enough.</p>
<p>Two systems never change in one step. Therefore change one of them, put a note about the other beside it, and let a patient program carry the notes.</p>
''', kw=['outbox', 'dual write', 'relay', 'transaction', 'aggregate', 'lost event', 'Debezium', 'polling publisher', 'at least once'])

K.lesson('inbox', 'Twice and in the wrong order: the inbox', f'''
<h3>The pharmacist and the prescription book</h3>
<p>A doctor sends prescriptions to a pharmacy, and the messenger is overcautious. When he is not sure whether he has delivered one, he brings a copy. The pharmacist cannot stop him. She could ask him to be more careful, but then a sick person might one day get nothing. So she keeps a book. Every prescription has a number. Before she hands out the tablets, she writes the number into the book, and if it is already there, she puts the copy aside.</p>
<p>It matters how she does it. If she writes the number first and is then called to the telephone, the book says done, and the patient has no tablets. If she hands out first and is called away before writing, the next copy brings a second box. In a pharmacy one can put both on the counter and finish them together. In a program we need the transaction for this. The book is a table that is called the inbox, the tablets are the change in our own data, and both are committed in one moment. A machine does this better than a person, because it cannot be interrupted in the middle of a commit.</p>
<h3>Where the copies come from</h3>
<p>In the last chapter a worker crashed after its work and before saving its place, and the next worker repeated an event. In the last lesson the relay did the same on the sending side. A producer that hears no answer sends again. A person who repairs a mistake sets the place of a group back by a day and reads everything again. These are four different sources of copies, and only one of them is a crash. So copies are no accident that better hardware will prevent. A system that never loses anything must repeat sometimes, and the reader must be ready for it.</p>
<p>Take a shelf with 20 packets of tea and three sales, 2, 1 and 4 packets. After them 13 should be left. If the sale of 1 packet arrives three times and the sale of 2 packets twice, a simple program subtracts 2 + 1 + 1 + 2 + 1 + 4 = 11 and says 9. Nothing crashed, no error was written, and four packets of tea exist that nobody will sell until the next count of the shelves.</p>
<h3>First ask whether you need a book</h3>
<p>Some handlers are safe by themselves, and this is always the best solution. Set the price to 45 can be done ten times. Insert the invoice for order 12 can be done ten times when the order number is unique in the table, since the second insert is refused. So before you build a store for ids, try to write the change in such a way that the thing itself carries the memory. Set the stock to 13 is safe where take away 1 is not, provided that only one source knows the right number.</p>
<p>Only when the change adds to what is there, or when it consists of several steps, you need the inbox. The program below runs the same six deliveries through a handler without and one with an inbox. Its second half is about order, which we come to in a moment.</p>
{real('inbox', INBOX, at(INBOX, ('CREATE TABLE inbox', 'One row for each event that was handled.'), ('CREATE TABLE price', 'The version of the last change that was taken.'), ('with db.transaction():', 'The number in the book and the change in the stock belong together.'), ('ON CONFLICT DO NOTHING', 'If the id is there, no row is inserted and the count is 0.'), ('if new:', 'Only the first delivery does the work.'), ('WHERE price.version <', 'Take the change only if it is newer than what we have.')),
       needs=('pg',), why='It needs a database.')}
<p>The simple handler turned 20 pieces into 9, just as we calculated. The handler with the inbox got the same six deliveries and ended with 13. The inbox holds three ids, one for each real event. If the program died between the two statements inside the block, both would be undone, and the next delivery would do both. If you delete the inbox and send e1 again, it counts as new. The memory is only as good as the time you keep it.</p>
<h3>Which id to write into the book</h3>
<p>The id must be made by the one who created the event, once, and must be part of it. An id that the relay makes when it sends is useless, since the copy would get another one. The place in Kafka, that is topic, partition and offset, is a good id for copies that come from your own restart. It fails for copies that the relay has written, because these lie at two different offsets. Different groups of readers need separate books, or the name of the reader as a part of the key. Otherwise the invoice program would find the id that the stock program has written, and do nothing.</p>
<h3>When a late event wants to win</h3>
<p>Copies are half of the trouble. The other half is order. Suppose the price of tea changes from 40 to 42 and then to 45. The event with 42 gets stuck in a retry and arrives last. If the reader simply sets what it hears, the shop sells tea for 42 for the rest of the month. The inbox does not help here, because no event came twice.</p>
<p>Each change therefore carries a version, a number that the source raises by one with every change of this product. The reader stores the version beside the value and takes a change only if its version is larger. In the output, version 1 was taken and version 3 was taken. Then version 2 arrived and was ignored, because it is not newer. Version 3 came again and was ignored for the same reason. So a version also protects against copies, and for values that are replaced as a whole it is cheaper than an inbox: one number for each product in place of one row for each event.</p>
<p>It has a limit. A version can skip a value that is replaced. It cannot skip a sale. If the events say minus 2 and minus 1, each of them counts, and ignoring the late one would be wrong. For such events you need either the order or an operation in which the order does not matter. Subtracting is of this second kind. 20 − 2 − 1 and 20 − 1 − 2 are the same.</p>
{table(['What the event says', 'Copies', 'Wrong order', 'What to use'], [
    ['Set the price to 45', 'harmless', 'harmful', 'a version'],
    ['Take away 2 packets', 'harmful', 'harmless', 'an inbox'],
    ['Create invoice for order 12', 'harmful', 'harmless', 'a unique column'],
    ['Open, then close the account', 'harmful', 'harmful', 'one partition per key, and an inbox']])}
<p>To use the table, ask two questions about each kind of event. What happens if it comes twice, and what happens if its neighbour comes first. The answers name the tool, and it is often a smaller one than people expect.</p>
<h3>How large the book may get</h3>
<p>With 300 events per second and an id with its time and index of about 100 bytes, a day needs 300 × 86,400 × 100 bytes, that is about 2.6 GB. Nobody keeps this for ever. Keep the ids for as long as a copy can still arrive. In a log this is the retention, for example seven days, since after that nobody can read the event again. Cut the table into one partition per day and drop the oldest, which is far cheaper than deleting single rows.</p>
<p>A wrong but popular solution keeps the ids in the memory of the worker or in Redis with a short life, while the change goes into the database. This catches quick repetitions and is fine as a first filter. But the id and the change are then in two systems again, and we are back at the baker with two notebooks. The safe book lies in the same database as the change.</p>
<p>In short, a sender that never loses must repeat, so the reader keeps a book. The number and the work are written in one stroke, and versions deal with late news.</p>
''', kw=['inbox', 'deduplication', 'dedupe', 'idempotent consumer', 'version', 'out of order', 'event id', 'ON CONFLICT', 'upsert', 'replay'])

K.lesson('cdc', 'Reading the diary of the database: CDC', f'''
<h3>The clerk who reads the ledger</h3>
<p>In an old trading house ten clerks sell, buy and correct. The owner's son wants to keep a second list of the stock for the warehouse. He first asks every clerk to tell him about each change. They promise it, and they forget it, above all on busy days, and the new clerk never knew about it. Then he notices something. By an iron rule of the house, nobody may change anything before it is written into the ledger. So he sits down beside the ledger and copies from there. He misses nothing, he disturbs nobody, and not one clerk had to change his habits.</p>
<p>The ledger is the write ahead log of the database, WAL in short, which we know from the chapters on storage and replication. Every change is written there before it counts, so that the database can repair itself after a crash. Reading it to feed other systems is called change data capture, CDC. The son at the ledger is the CDC reader. One thing is different. The house keeps its ledgers for ever, and a database throws its log away as soon as it does not need it. Most of the trouble in this lesson comes from there.</p>
<h3>Why not simply ask every minute</h3>
<p>The obvious way to follow a table is to ask for all rows whose column <code>updated_at</code> is younger than the last visit. It is easy, and sometimes it is enough. It has three holes. A deleted row is not there any more, so nobody can report it. A row that changed three times between two visits shows only the last state. And a transaction that began at 10:00:00 and commits at 10:00:05 writes the time of its beginning. If you asked at 10:00:03, the row was not visible yet, and at your next visit it looks older than your last one. It is never found.</p>
<p>The log has none of these holes. It holds every change, deletes as well, and it knows the order of the commits. It also costs the tables nothing, because nobody has to search them.</p>
<h3>From bytes to rows, and only what was committed</h3>
<p>The log was made for repair, so it speaks about pages of files and not about products. Turning it back into rows is called logical decoding. In Postgres you must switch it on with <code>wal_level=logical</code>, and a plugin decides about the form of the output.</p>
<p>There is one more difficulty. Many transactions write into the log at the same time, so their entries are mixed, and some of them will be rolled back. The decoder therefore puts the changes of each transaction aside and gives them out together when it sees the commit. If it sees a rollback, it throws them away. So the order that comes out is the order of the commits, and not the order in which the changes were made.</p>
<p>The reader needs a bookmark that lives in the database, since the database must know which part of the log it may delete. This bookmark is called a replication slot. In the player the entries A1 and A2 are changes of transaction A, A+ is its commit and A- would be its rollback. Watch two things: when changes come out, and how many entries the database has to keep.</p>
{viz('sdmcdc')}
<p>Transaction A began first, and B came out first, because B committed first. C never appeared. While A was still open, its first entry held back the whole log, although B was long finished. In the second example the reader was away, and the kept part grew with every entry of the shop. In the third the reader crashed after its work and before it could confirm. The slot knew nothing of this and offered A1 and A2 again. So CDC does not free us from copies, and its readers need the tools of the last lesson.</p>
<h3>A real slot, and a reader who does not come back</h3>
<p>The program starts a Postgres server of its own, makes a slot and mixes two transactions. The first changes come out as text through the plugin <code>test_decoding</code>, which Postgres brings along for experiments. Looking without moving the bookmark is called peek, and looking with moving it is called get. Then the reader stays away while the shop writes a lot. The server was told to keep at most 64 MB for a slot.</p>
{real('cdc', CDC, at(CDC, ('def changes(how', 'peek leaves the bookmark where it is, get moves it.'), ('max_slot_wal_keep_size=64MB', 'The limit of patience. Without it, the server keeps the log until the disk is full.'), ('pg_create_logical_replication_slot', 'From here on the server remembers where this reader is.'), ('# begins first, commits last', 'The insert of tea is written into the log before the one of rice.'), ('other.rollback()', 'Gold must never appear.'), ('kept = "SELECT', 'The distance between the end of the log and the oldest part that the slot still needs.'), ('db.execute("CHECKPOINT")', 'At a checkpoint the server tidies up old log files.'), ('# the reader comes back', 'Too late.')),
       needs=('pgs',), why='It starts a Postgres server with logical decoding.')}
<p>Rice comes out before tea, because the transaction with tea committed later. The change of the price to 42 and the delete with its id follow, and gold is nowhere. The second peek returns the same 4 changes, which is what a reader sees that crashed before it had saved its place. Then get takes the 4 changes, and the next get finds 0.</p>
<p>Then the reader is away. After the first round the server keeps 33 MB for it, after the second 67 MB. At the third checkpoint the limit takes effect. The state is lost, and when the reader comes back, Postgres refuses, because the slot has exceeded the maximum reserved size. This is hard for the reader. It must start again with a full copy of the table. But the shop is still alive. Without the limit it would have been the other way round.</p>
<h3>The disk that filled up</h3>
{story('A reader nobody was missing', 'November 2022, Hex', '<p>Hex, a company that makes a tool for data work, used a CDC service to copy its Postgres database into a data warehouse. The service reached the database through a tunnel. This tunnel was built anew, and since its fingerprint had changed, the reader could no longer connect. The slot in the database stayed. Postgres kept every piece of its log for a reader that never came. The disk of the managed database grew by itself, again and again, up to 1.8 TB, until it could not be made larger for some time. Then the database had no room left and the product stood still. A warning about little free space had existed, and it had been switched off because it was too noisy. In their report the engineers planned to move to a version of Postgres in which the log kept for a slot can be limited.</p>', 'https://hex.tech/blog/we-took-down-production/')}
<p>A side system, needed for reports only, stopped the main one. This is the special danger of a slot. It exists without its reader, and the database trusts it. So set <code>max_slot_wal_keep_size</code>, watch how much log each slot holds back, and delete slots that nobody uses any more.</p>
<h3>Debezium and the first copy</h3>
<p>In daily work you rarely write such a reader yourself. Debezium is a well known open source program that reads the logs of Postgres, MySQL and other databases and writes each change into a Kafka topic, usually one topic for each table, with the primary key as the key. When it is started for the first time, the old rows are not in the log any more. So it first copies the whole table as it was at one moment, the snapshot, and goes on from exactly this place in the log. A new reader of the topic can thus begin with a complete picture.</p>
<h3>Rows are not facts</h3>
<p>CDC tells you that the column status of row 12 changed from 3 to 4. It does not say that the customer cancelled because the parcel was late. And if other teams read your tables through CDC, your columns have become a public contract. If you rename one, you break programs you have never heard of.</p>
<p>The best of both worlds is to use CDC on the outbox table only. The shop writes a well chosen event into the outbox, in its transaction. Debezium reads the log and carries it to Kafka within moments, and no relay has to ask the table again and again. Its outbox router puts the id into a header, uses the aggregate id as the key, and ignores the deletes. The shop can even delete the row right after inserting it, in the same transaction. The table then stays empty for ever, and the log still tells the story.</p>
{versus('Four ways to get a change out of a database', ['', 'Two writes', 'Ask for new rows', 'Outbox with a relay', 'CDC'], [
    ['Can lose a change', 'yes', 'yes, deletes and late commits', 'no', 'no, while the slot is alive'],
    ['Can repeat a change', 'yes, if you retry', 'yes', 'yes', 'yes'],
    ['The application must change', 'yes', 'no', 'yes', 'no'],
    ['Says why it happened', 'yes', 'no', 'yes', 'no, only which row'],
    ['Extra parts to run', 'none', 'a small job', 'a small program', 'a reader, a slot and an alarm']],
    'For events that other teams use, take the outbox. To copy whole tables into a search index or a warehouse, take CDC. For a nightly report, asking is enough.')}
<p>Choose by asking who reads. If a machine only needs an equal copy of a table, the rows are the right language, and CDC gives them without any change in the shop. If people from another team build on it, give them facts through an outbox. If you carry the outbox itself with CDC, you get both.</p>
<p>One belief should go. CDC is often sold as a way to follow a database without any effect on it. The reading is cheap, that is true. The bookmark is not, since it binds the disk of your most important system to the health of a side program. If you put an alarm on this bond, CDC is one of the most reliable tools in this chapter.</p>
''', kw=['CDC', 'change data capture', 'logical decoding', 'replication slot', 'WAL', 'Debezium', 'snapshot', 'max_slot_wal_keep_size', 'wal_level', 'test_decoding', 'updated_at', 'Hex'])

K.lesson('kafka-once', 'Numbers and transactions inside Kafka', f'''
<h3>The cook who counts the plates</h3>
<p>A waiter calls orders into a loud kitchen. Often he cannot hear whether the cook has answered, so he calls again. In the first week the cook made some dishes twice. Then they agree on numbers. Each evening the waiter gets a new badge, and he counts his calls: badge 7, call 1, badge 7, call 2. The cook remembers for each badge only the last number. If he hears call 2 again, he shouts yes and does nothing. If he hears call 4 after call 2, he stops the waiter, because call 3 must have been lost in the noise. He needs no list of all orders of the evening. One number per badge is enough.</p>
<p>The waiter is a Kafka producer, the badge is its producer id, the count is the sequence number, and the cook is the leader of a partition. The next morning shows where this ends. If the waiter goes home and comes back with a new badge, the cook cannot know that call 1 of badge 8 is the same order as the last call of badge 7. The numbers protect against a bad line. They do not protect against a waiter with a bad memory.</p>
<h3>A model in twenty lines</h3>
<p>The model below is the rule of the cook and nothing else. The producer P7 sends m0 and m1, the answer to m1 gets lost, and it sends m1 again. Then a message arrives too soon. At the end the program is started again and gets the new id P8. Before you look at the output, decide what will happen to m3 at the end.</p>
{run('sequence')}
<p>The message m1 was written at place 1 and recognised the second time. The producer gets a yes and can go on. m3 with number 3 was refused, because number 2 had not arrived. After m2 it was accepted. So the numbers prevent doubles and also keep the order. In the last lines the new producer P8 sent m3 again with number 0. For the partition this is a message from a stranger, and the log now holds m3 twice.</p>
<p>In real Kafka this is called <code>enable.idempotence</code>. The Java client switches it on by default, and in the library that our Python programs use, you set it yourself, or it comes along with transactions. The broker remembers the last five batches of each producer and partition, and this is why a producer may have at most five requests on the way when it wants this protection. The cost is close to nothing, a few bytes for each batch. You get it for free and should know exactly what you got: no doubles from retries of the client, within the life of one producer. If your own code calls send twice, these are two messages with two numbers.</p>
<h3>Reading, working and writing as one step</h3>
<p>Many programs read from one topic and write to another. A maker of invoices reads orders and writes invoices. It does two things that must fit together: it writes the invoice, and it saves its place in the orders. If it dies between the two, the next copy writes the invoice again. That is a new program with a new badge, so the numbers do not help.</p>
<p>But look at where the two things are stored. The invoice goes into a Kafka topic. The place is stored in a topic as well, the internal one that is named <code>__consumer_offsets</code>. Both writes go to the same system. So this system can make them one step, just as a database can with two rows. That is a Kafka transaction.</p>
<p>It works with markers. The invoices are written into the log at once, and they are visible there for everybody who does not care. At the end a coordinator writes a marker behind them, committed or aborted, into every partition that took part. A reader with the setting <code>isolation.level=read_committed</code> waits for the marker and skips what was aborted. Nothing is ever taken out of the log.</p>
{viz('sdmtxn')}
<p>In the first example invoice 2 was written, then came the crash, and the place was still 1. The new copy wrote it again, and every reader saw two. In the second example the log also holds the invoice twice, but the first one belongs to an aborted transaction. The careful reader sees each invoice once. The third example is there as a warning. Without a crash both ways look the same, so a test on a quiet day proves nothing.</p>
<h3>A crash and a zombie on a real broker</h3>
<p>The program makes three orders. A first maker, in a process of its own, does order 1 and is ended in the middle of order 2, when the invoice is already in the log. A second maker finishes. Then we look at the invoices with both kinds of reader. At the end we play a nasty case. The old maker was not dead. It was only frozen for a while, for example by a long pause of the machine, and now it wakes up and wants to commit.</p>
{real('transaction', TXN, at(TXN, ('"transactional.id"', 'The name that survives a restart. It is not the producer id.'), ('p.init_transactions()', 'Ends an open transaction of the same name and shuts out older writers.'), ('"enable.auto.commit": False', 'The place must be saved inside the transaction and nowhere else.'), ('p.begin_transaction()', 'From here everything belongs together.'), ('os._exit(1)', 'The invoice is written, the place is not saved, the program is gone.'), ('p.send_offsets_to_transaction', 'The new place of the group becomes a part of the transaction.'), ('"isolation.level": level', 'The reader decides whether it cares.'), ('new = writer()', 'A second writer with the same name. From now on the first one is a zombie.')),
       needs=('kafka',), why='It needs a Kafka broker.')}
<p>The second maker did 2 orders, number 2 and number 3, because the saved place was behind order 1. The reader with read_uncommitted sees four records, with invoice 2 twice. The reader with read_committed sees three. Then the zombie. When the new writer called init_transactions with the same name, the coordinator raised a counter for this name, the epoch. The old writer still carries the smaller number, and its commit is refused with _FENCED. We have met this idea twice, with leader epochs in the last chapter and with fencing tokens for locks. A newer number shuts out the older one, whatever the older one believes.</p>
<h3>Four settings that must fit</h3>
<p>Such a transaction protects you only if all parts play along. The producer needs a stable <code>transactional.id</code>. The automatic saving of the place must be off, and the place must be sent into the transaction. The readers of the result must use <code>read_committed</code>, and the default differs. The Java client reads everything unless you ask for care, and the library of our program is careful by itself. So set the value yourself and do not trust any default. In Kafka Streams, a library for such programs, one setting, <code>processing.guarantee=exactly_once_v2</code>, takes care of all this.</p>
<h3>The price of a commit</h3>
<p>A transaction costs a few extra messages to the coordinator and a marker for each partition. For every single order, as in our program, this is expensive. Real programs put many events into one transaction, for example everything that arrives in a tenth of a second. The result is then visible a tenth of a second later, since careful readers wait for the marker. An open transaction also holds up all careful readers of this partition, not only those who wait for this producer. If a producer dies without a successor, they wait until the coordinator gives up, by default after one minute.</p>
<h3>Where the circle ends</h3>
<p>Now the point that is misunderstood most often. The transaction covers topics of Kafka and saved places in Kafka. It does not cover your database, the card company or the mail server. If the maker of invoices also sends a mail inside the block, the mail goes out twice after a crash, and no marker brings it back. Kafka's own pages say it clearly: when you write to an external system, the place must be stored together with the output there.</p>
<p>This gives a good recipe for a database at the end. Do not save the place in Kafka at all. Keep a table with topic, partition and offset, and change it in the same transaction as your data. When the worker starts, it reads its place from the table and tells Kafka where to begin. That is the inbox again in its smallest form, with one row per partition in place of one row per event.</p>
<p>So numbers remove the doubles of a bad line, and transactions tie output and place together. Both are strong inside Kafka and mean nothing one step outside.</p>
''', kw=['idempotent producer', 'producer id', 'sequence number', 'Kafka transactions', 'transactional.id', 'read_committed', 'fencing', 'zombie', 'exactly_once_v2', 'enable.idempotence', 'send_offsets_to_transaction', 'marker', 'epoch'])

K.lesson('exactly', 'What exactly once really means', f'''
<h3>The invitation that must arrive once</h3>
<p>Two friends live on two hills, and a boy carries letters between them. One writes: come to dinner on Friday. She wants him to come, and she wants to be certain that he knows. No answer arrives. So she sends the boy again. The friend now holds two letters. Did he get the invitation exactly once. As paper, no, there are two sheets on his table. As a dinner, yes. He will come on Friday, one time, because the second letter told him nothing new.</p>
<p>Almost every quarrel about this topic comes from mixing the paper with the dinner. The paper is the delivery. The dinner is the effect. Over a line that can lose letters, nobody can promise that a letter is carried exactly once and also certainly arrives. But the effect can happen once, if the receiver can recognise a letter that he has already read. This is what serious systems mean by exactly once, and a more honest name is effectively once.</p>
<h3>Two ways to be wrong, one to be right</h3>
<p>There are only two possible orders for a worker. It can note that it is finished and then work, or it can work and then note it. We have met both. The first is at most once: nothing is done twice, and a crash loses work. The second is at least once: nothing is lost, and a crash repeats work. No third order exists, because two things that lie in two places cannot be done in the same moment.</p>
<p>What remains is to choose the second and make the repetition harmless. The simulation counts this. There are 1,000 events, each worth 10 rupees, so the right sum is 10,000. The worker crashes with a chance of 5 percent between its two steps. That is far more than in real life, and it lets us see the difference in one run.</p>
{run('threeways')}
<p>When the place is saved first, 1,000 deliveries bring 9,450 rupees. So 55 events were lost, and 550 rupees are missing. When the work comes first, there are 1,060 deliveries, 60 of them repetitions, and the sum is 600 too high. In the third line the deliveries are the same 1,060. The paper still arrives more than once. But the ids are remembered together with the work, and the sum is exactly 10,000. This is effectively once in one line of output. If you lower the chance of a crash to 0.1 percent, the first two errors get small, and they do not go away. They only become harder to notice.</p>
<h3>The formula to remember</h3>
{fx('Effectively once', '<p>at least once delivery + a receiver that recognises repetitions = one effect</p><p>place + result in one transaction = the smallest way to recognise them</p>', 'Without the first part you lose, without the second you double.', key=True)}
<p>Every method of this chapter is one of these two lines. The idempotency key and the inbox recognise by an id. The version recognises by a number that only grows. The Kafka transaction and the table with offsets put place and result into one step. When a product promises exactly once, look for the line it uses, and then ask where its circle ends.</p>
<h3>An old argument about networks</h3>
<p>In 1984 Jerome Saltzer, David Reed and David Clark wrote a paper on this question that is still read today, on end-to-end arguments in system design. Their point is that some duties cannot be fulfilled by the parts in the middle. A network can remove all doubles that it makes itself. But if the user presses the button twice, or if a program sends again after a restart, these are two proper messages for the network. Only the application knows that they mean the same. So the application must remove doubles anyway, and what the network does in addition is a gain in speed and not in correctness.</p>
<p>You can test any design with this thought. Follow the wish from the finger of the person to the last lasting effect, and look at every hop. If the ids are born in the middle, doubles from before that point go through. A pipeline with perfect transactions behind a payment form without a key still charges twice, exactly once for each click.</p>
<h3>Christmas money</h3>
{story('75,000 payments, twice', '25 December 2021, Santander UK', '<p>On Christmas Day many people in Britain found money in their accounts that they had not expected. The bank Santander had carried out payments from about 2,000 business customers a second time. About 75,000 transactions were doubled, wages among them, with a sum of 130 million pounds. The second payments came out of the bank&apos;s own money. The bank spoke of a scheduling issue that was quickly found and repaired, and then had to ask for the money back, partly from people who had their accounts at other banks. It published no technical details.</p>', 'https://www.nbcnews.com/business/business-news/bank-accidentally-deposits-176-million-peoples-accounts-christmas-day-rcna10538')}
<p>We do not know what went wrong inside, and we should not pretend to. But the case shows two things. A batch that starts twice is the same problem as a button that is pressed twice, only 75,000 times larger. A key such as customer, purpose and month, stored where the money moves, would make the second run find that everything is done. And it shows how unequal the two mistakes are. A payment that is missing is noticed by the receiver within a day. A payment too many is noticed by the one who has to ask for it back.</p>
<h3>Three places where people stop too early</h3>
{field('delivery in production', [
    ['The key is made inside the retry loop', 'Every try is a new wish. Make the key once and store it with the order'],
    ['The memory of ids is shorter than the longest delay', 'A queue for failed messages is replayed after two weeks, and the ids were kept for one day. Make the memory at least as long as any replay'],
    ['The mail is sent inside the transaction', 'A rollback cannot call it back. Write it into the outbox and give the mail service an id'],
    ['Each part was tested, but no crash', 'Stop the program between the steps on purpose, as the programs here do, and count'],
    ['Nobody compares', 'Once a day compare the sums of both systems. It finds the mistakes you did not think of']])}
<p>The last row deserves a word. Banks have done this for centuries and call it reconciliation. Once a day a program counts orders, events and payments on both sides and lists the differences. It costs little, and it is the only method here that also finds errors in your own reasoning. In the week after you have built an outbox, it tells you whether it works.</p>
<h3>When a mistake is allowed</h3>
<p>All this has a price in writes, storage and thinking, and not every event deserves it. A counter of page views may be wrong by one in ten thousand, and at most once is cheap and fine. A temperature that is measured every second may be lost, since the next one comes soon. Money, stock, medicine and permissions need the full care. The wrong idea is to buy one guarantee for the whole company. Decide for each kind of event what one too few and one too many would cost.</p>
{ladder(
    '<p>If you are not sure that your letter arrived, send it again with the same number on it. The other side throws away what it already has.</p>',
    '<p>A lost answer cannot be told from a lost request. So send again with the same key. Save an order and the note about it in one transaction, and let the reader keep a list of the ids it has handled.</p>',
    '<p>Unique keys in the database that holds the effect, an outbox carried by a relay or by CDC with a limited slot, an inbox or versions on the reading side, and alarms on the age of the oldest note and on the size of the kept log.</p>',
    '<p>Draw the circle of each guarantee and look at what crosses it. Ids are born where the wish is born and checked where the effect lasts. Plan the memory of ids against the longest replay, and prove the whole with crash tests and daily reconciliation.</p>')}
{setup('What the programs of this chapter need', [
    ('PostgreSQL 16', 'macOS: <code>brew install postgresql@16</code>. Debian, Ubuntu or WSL: <code>sudo apt install postgresql</code>. The program on CDC starts a server of its own from the folder with initdb and pg_ctl.'),
    ('Kafka', 'As in the last chapter. The scripts look for it at <code>localhost:9092</code>.'),
    ('Python', '<code>pip install "psycopg[binary]" confluent-kafka</code> in a virtual environment.'),
    ('Look at slots', '<code>SELECT slot_name, active, wal_status, restart_lsn FROM pg_replication_slots;</code> in psql.'),
    ('Remove a slot', '<code>SELECT pg_drop_replication_slot(&apos;search&apos;);</code> when you are done. A forgotten slot fills the disk.')])}
{lab('Kill it everywhere', 'Build a small shop with one table for orders, an outbox, a relay to Kafka and a reader that keeps the stock with an inbox. Then write a script that places 1,000 orders and kills the shop, the relay and the reader with kill -9 at random moments, starting each again after a second. When all is quiet, compare three numbers: rows in orders, different ids in the topic, and pieces taken from the stock. They must agree. Now break it in three ways, one after another, and look at which number moves: delete the note before sending, write the inbox in a separate transaction, and make a new id at each sending.')}
{grow('Add an idempotency key to one form of yours, and press the button ten times.', 'Replace one dual write in a real project with an outbox and measure the age of the oldest note for a week.', 'Write the reconciliation between two systems that you run, and explain every difference it finds.')}
<p>A letter may arrive twice and the dinner still takes place once. Send until you are sure, recognise what you have, and count at the end of the day.</p>
''', kw=['exactly once', 'effectively once', 'at least once', 'at most once', 'end-to-end argument', 'Santander', 'reconciliation', 'dedupe window', 'duplicate payment'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Idempotency key</b>: made once for each wish, claimed in the database in the same transaction as the work. The same key gets the same answer.',
    '<b>Outbox</b>: the change and the note about it in one transaction, a relay carries the note. Nothing is lost, something may come twice.',
    '<b>Inbox and versions</b>: write the id and the change together, or take only what is newer.',
    '<b>CDC</b>: read committed changes from the log of the database through a slot. Limit what a slot may keep, and watch it.',
    '<b>Kafka</b>: sequence numbers remove doubles of retries, transactions join output and place, but only inside Kafka.',
    '<b>Exactly once</b>: at least once delivery and a receiver that recognises repetitions.'],
    'Next: work that has many steps in many systems, and what to do when step four fails.')}
{files('Two tasks: remember ids for a limited time, and carry the outbox through crashes.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'A phone sends a payment and gets no answer. What does it know?', ['The payment was not made', 'The payment was made', 'Nothing certain about the payment', 'The server has crashed'], 2, 'Three stories end in the same silence.', 'The request, the work or the answer may have been lost. Believing that nothing happened is tempting, and it is how customers pay twice.')
K.quiz('e', 'When should the idempotency key be made?', ['By the server when the request arrives', 'By the client, once, before the first try', 'By the client, new for each try', 'By the database after the payment'], 1, 'The number on the cheque.', 'It names the wish, so all tries must share it. A new key for each try looks careful and protects nothing.')
K.quiz('e', 'What does the outbox put into one transaction?', ['The order and the sending to Kafka', 'The order and a note about the event', 'The event and the reading of it', 'Two topics'], 1, 'One stroke of the pen.', 'Both are rows of the same database. The sending cannot be part of it, because the transaction does not reach Kafka.')
K.quiz('e', 'What does an inbox remember?', ['The ids of the events that were handled', 'All events that were sent', 'The passwords of the senders', 'The lag of the group'], 0, 'The book of the pharmacist.', 'With the ids a repetition is recognised. All events that were sent is closer to the outbox, or to the log itself.')
K.quiz('m', 'A server first looks whether a key exists and writes it after the payment. Two equal requests arrive at the same moment. What can happen?', ['One of them always waits', 'Both see no key, and both pay', 'Both are refused', 'The key is written twice and nothing else happens'], 1, 'There is a gap between looking and writing.', 'Both look before either has written. Waiting happens only when the claim itself is an insert into a unique column.')
K.quiz('m', 'A relay sends an event and crashes before it deletes the note. What follows?', ['The event is lost', 'The event is sent again after the restart', 'The order is rolled back', 'The note is deleted by Kafka'], 1, 'The note is still there.', 'The relay finds the note and sends it a second time with the same id. The order was committed long ago and is not touched.')
K.quiz('m', 'Price events with versions 1, 3 and 2 arrive in this order. Which price is stored at the end, if only newer versions are taken?', ['The one of version 1', 'The one of version 2', 'The one of version 3', 'None'], 2, 'The late one is not newer.', 'Version 2 is smaller than the stored 3 and is ignored. A reader without versions would keep the last arrival, which is version 2.')
K.quiz('m', 'The reader of a replication slot is switched off for a week, and no limit is set. What happens?', ['The slot is deleted after a day', 'The database keeps its log until the disk may be full', 'The database stops at once', 'The changes are kept in the memory of the reader'], 1, 'The bookmark lives in the database.', 'The slot promises that the log is still there. This is what happened at Hex. Only max_slot_wal_keep_size sets a limit, and then the reader is the one who loses.')
K.quiz('h', 'A program reads from Kafka, writes to Kafka and sends a mail, all inside a Kafka transaction. It crashes before the commit and runs again. How many mails go out?', ['None', 'One', 'Two', 'It depends on read_committed'], 2, 'Where does the circle end.', 'The mail server knows nothing of the transaction. The record in Kafka is marked as aborted, and the mail is gone. read_committed only changes what readers of the topic see.')
K.quiz('h', 'Why does the idempotent producer not help when a program is started again and sends the last message once more?', ['It is switched off by default', 'The new producer has another id, so the numbers begin again', 'The broker forgets all numbers after a second', 'It works only with acks=1'], 1, 'A new badge in the morning.', 'The broker compares numbers only within one producer id. The broker does not forget after a second, and the feature needs acks=all. Whether it is on by default depends on the client and changes nothing here.')
K.quiz('h', 'A reader keeps ids in Redis and the stock in Postgres. It writes the id first. Then it crashes. What is the result?', ['The sale is counted twice', 'The sale is not counted at all', 'Everything is right', 'Redis rolls the id back'], 1, 'Two notebooks again.', 'The id says done, and the stock was not changed. The next delivery is thrown away. Counted twice would be the result of the other order.')
K.quiz('x', 'An outbox is read with ORDER BY nr and a bookmark: read rows with nr above the last one, and never delete. Two transactions take the numbers 57 and 58, and 58 commits first. What is the danger?', ['58 is sent twice', '57 is never sent', 'Both are lost', 'The numbers are given again'], 1, 'The bookmark jumps.', 'The relay sees 58, sets its bookmark to 58, and 57 becomes visible later, below the bookmark. A relay that deletes notes after sending has no bookmark and finds 57 in the next round. CDC reads in the order of the commits and is safe, too.')

# ------------------------------------------------------------------------------------------------ calc
K.calc('e', 'A shop handles 400 orders per second, and between saving and sending lie 5 ms. How many orders are in this gap on average when the power fails?', '2', 'Rate times time.', ['5 ms = 0.005 seconds.', '400 × 0.005.', eq('2 orders')], check=2)
K.calc('e', 'Idempotency rows have 500 bytes, 60,000 arrive per day, and they are kept for 30 days. How many MB is that? (1 MB = 1,000,000 bytes)', '900', 'Count the rows first.', ['60,000 × 30 = 1,800,000 rows.', '1,800,000 × 500 = 900,000,000 bytes.', eq('900 MB')], check=900)
K.calc('m', 'Stock 50. The sales 4, 3 and 6 arrive. The sale of 3 comes three times in total, the sale of 6 twice. How far is the count off without an inbox?', '12', 'Only the extra deliveries matter.', ['Extra: two times 3 and once 6.', '2 × 3 + 6 = 12.', 'Right would be 37, the program says 25.', eq('12 pieces too few')], check=12)
K.calc('m', 'A database writes 6 MB of log per second. The limit for a slot is 100,000 MB. After how many hours of silence is the reader lost? (round to one digit after the point)', '4.6', 'Divide and change the unit.', ['100,000 ÷ 6 = 16,667 seconds.', '16,667 ÷ 3,600 = 4.63 hours.', eq('about 4.6 hours')], check=4.6, tol=0.05)
K.calc('m', 'A relay asks for new notes every 2 seconds. An event also needs 10 ms to be sent. What is the average delay in ms?', '1010', 'A note is born somewhere between two visits.', ['On average it waits half the pause: 1,000 ms.', 'Plus the sending: 10 ms.', eq('1,010 ms')], check=1010)
K.calc('h', '2,000,000 events arrive per day. A worker crashes 4 times a day and repeats 250 events each time. Each event is worth 30 rupees. How many rupees are counted too much in 30 days without an inbox?', '900000', 'Only the repetitions count.', ['4 × 250 = 1,000 repeated events per day.', '1,000 × 30 rupees = 30,000 rupees per day.', '30,000 × 30 days.', eq('900,000 rupees')], check=900000)
K.calc('h', 'A transaction costs 12 ms, and handling one event costs 0.2 ms. How many events per second does the worker reach with 100 events in one transaction? (round to a whole number)', '3125', 'Time for one round first.', ['100 × 0.2 = 20 ms for the events.', '20 + 12 = 32 ms for a round.', '100 ÷ 0.032 = 3,125.', eq('3,125 per second')], check=3125)

# ------------------------------------------------------------------------------------------------ tasks
K.assign('window', 'm', 'A memory that forgets in time',
         '<p>Write <code>total(events, window)</code>. <code>events</code> is a list of <code>(minute, id, rupees)</code> in the order of arrival, and the minutes never go down. An id is remembered from the minute in which it was counted, and it is forgotten as soon as <code>window</code> minutes have passed. An event is counted if its id is not remembered at that moment. A repetition that is thrown away does not make the memory longer. Return the sum of the counted rupees.</p>',
         '''
def total(events, window):
    # your code here
    return 0
''', [('total([(0, "a", 10), (1, "a", 10)], 5)', 10), ('total([(0, "a", 10), (5, "a", 10)], 5)', 20), ('total([(0, "a", 10), (4, "a", 10), (6, "a", 10)], 5)', 20),
      ('total([(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 10)', 45), ('total([(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 20)', 35), ('total([], 5)', 0)],
         '''
def total(events, window):
    counted = {}                       # id -> minute in which it was counted
    result = 0
    for minute, event_id, rupees in events:
        if event_id in counted and minute - counted[event_id] < window:
            continue
        counted[event_id] = minute
        result += rupees
    return result
''', 'For each id you need only the minute in which it was counted last.', '<p>In the fourth test the right sum would be 35, and the program says 45, because the last copy of a came after 12 minutes and the memory lasts 10. With 20 minutes the sum is right. So the window is a promise with a date. In real life you must also delete the old ids, or the dictionary grows for ever. The usual mistake is to refresh the minute when a copy arrives. Then the third test gives 10, and a sender that repeats often enough could block an id for all time.</p>')
K.assign('relay', 'm', 'The relay and its crashes',
         '<p>Write <code>carry(notes, batch, crashes)</code>. <code>notes</code> is the list of ids in the outbox, oldest first. In each round the relay takes the first <code>batch</code> notes, sends them one after another and then deletes them all at once. <code>crashes</code> is a list of round numbers, starting with 1, in which it crashes after sending and before deleting. The next round then starts with the same notes. Return a pair: the list of ids in the log, with all repetitions, and the list of what a reader with an inbox has handled.</p>',
         '''
def carry(notes, batch, crashes):
    # your code here
    return [], []
''', [('carry([1, 2, 3], 2, [])', ([1, 2, 3], [1, 2, 3])), ('carry([1, 2, 3], 2, [1])', ([1, 2, 1, 2, 3], [1, 2, 3])), ('carry([1, 2, 3], 3, [1, 2])', ([1, 2, 3, 1, 2, 3, 1, 2, 3], [1, 2, 3])),
      ('carry([5, 6], 1, [2])', ([5, 6, 6], [5, 6])), ('carry([], 2, [1])', ([], []))],
         '''
def carry(notes, batch, crashes):
    outbox, log, number = list(notes), [], 0
    while outbox:
        number += 1
        some = outbox[:batch]
        log += some
        if number not in crashes:
            outbox = outbox[batch:]
    handled, inbox = [], set()
    for event in log:
        if event not in inbox:
            inbox.add(event)
            handled.append(event)
    return log, handled
''', 'Count the rounds. A crash changes only one thing: the notes stay.', '<p>However often the relay crashes, the second list is always the same as the outbox. The first list grows with the size of the batch. A large batch is quicker on a good day and repeats more on a bad one. If you delete before you send, the first list gets shorter and the second one, too, and then no reader can repair it. Try it by moving one line.</p>')

K.must('Idempotency key', 'One random name for one wish, made before the first try. INSERT it into a unique column in the same transaction as the work.')
K.must('Outbox', 'Save the change and the note in one transaction. A relay sends, then deletes. At least once, never lost.')
K.must('Inbox', 'Insert the event id and make the change in one transaction. A known id does nothing.')
K.must('CDC slot', 'Gives committed changes in commit order. It keeps the log for its reader, so set max_slot_wal_keep_size and an alarm.')
K.must('Kafka transaction', 'Output and place together, transactional.id, read_committed. It covers Kafka and nothing outside.')
K.must('Exactly once', 'At least once delivery + recognising repetitions = one effect.')

T = K.topic(
    slug='sd-delivery', topic='sd-delivery', step=(1, 'Facts that travel', 'sd-m1', 'Logs that many programs read, and how a fact gets from one system to another without being lost and without being counted twice.', 'Advanced'),
    title='Idempotency, the outbox, CDC and exactly once', short='Delivery and exactly once', badge='5.2', minutes=140,
    lead='Lines break and programs die between two steps. You build a payment server that can be asked twice, an outbox that never forgets an event, a reader that recognises repetitions, change data capture on a real Postgres slot and transactions on a real Kafka, and you learn what exactly once can mean and what it cannot.',
    desc='idempotency key, retry, dual write, outbox, relay, inbox, deduplication, version, change data capture, logical decoding, replication slot, Debezium, idempotent producer, Kafka transaction, read_committed, fencing, exactly once, reconciliation',
    summary='Idempotency keys, outbox and inbox, CDC through Postgres logical decoding, Kafka transactions, and an honest meaning of exactly once.',
    keywords=['idempotency', 'outbox', 'inbox', 'CDC', 'Debezium', 'exactly once', 'Kafka transactions', 'deduplication', 'replication slot'],
    recap='<p>Send until you are sure, with the same name on every try. Write the change and the note together. Recognise what you have already done.</p>',
    added='2026-12-25')
