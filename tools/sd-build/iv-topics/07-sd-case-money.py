# Interviews 8.7: payments, wallet and exchange. Checked against "Designing robust and predictable APIs with idempotency"
# (Stripe, Brandur Leach, 22 February 2017) and the Stripe API reference on idempotent requests (first status and body saved,
# also for 500, keys removed after at least 24 hours, other parameters are an error), "Ledger" (Stripe, 16 February 2024:
# five billion events each day, clearing accounts that should be zero), "Books" (Square, 16 October 2019), "The LMAX
# Architecture" (Martin Fowler, 12 July 2011) and the order of the SEC against NASDAQ (34-69655, 29 May 2013).
# All loads of the design are ours. The programs ran on Postgres 16 and Python 3. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-case-money')
K = Kit()

LEDGER = r'''
# A wallet on a double entry ledger, in a real Postgres. The database itself refuses money that comes from nowhere.
import os
import random
import threading

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("""
    CREATE TABLE account (name text PRIMARY KEY, balance bigint NOT NULL DEFAULT 0, may_go_below_zero bool NOT NULL,
                          CHECK (may_go_below_zero OR balance >= 0));
    CREATE TABLE entry (transfer bigint NOT NULL, account text NOT NULL REFERENCES account, amount bigint NOT NULL, note text);
    CREATE FUNCTION adds_up() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF (SELECT sum(amount) FROM entry WHERE transfer = NEW.transfer) <> 0 THEN
            RAISE EXCEPTION 'transfer % does not add up to zero', NEW.transfer;
        END IF;
        RETURN NULL;
    END $$;
    CREATE CONSTRAINT TRIGGER adds_up AFTER INSERT ON entry DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION adds_up();
    CREATE INDEX ON entry (transfer);
    CREATE RULE no_update AS ON UPDATE TO entry DO INSTEAD NOTHING;
    CREATE RULE no_delete AS ON DELETE TO entry DO INSTEAD NOTHING;
    INSERT INTO account (name, may_go_below_zero) VALUES
        ('bank', true), ('asha', false), ('bela', false), ('chen', false), ('shop', false), ('fees', false);
""")


def transfer(con, number, lines, note):
    """lines: account -> amount in paise. Plus means the account gets it, minus means it gives it."""
    with con.transaction():
        for name in sorted(lines):                             # always in the same order, so no deadlock
            con.execute("UPDATE account SET balance = balance + %s WHERE name = %s", (lines[name], name))
            con.execute("INSERT INTO entry VALUES (%s, %s, %s, %s)", (number, name, lines[name], note))


def balances():
    return ", ".join(f"{n} {b / 100:.2f}" for n, b in db.execute("SELECT name, balance FROM account ORDER BY name"))


transfer(db, 1, {"bank": -100_000, "asha": 100_000}, "Asha loads her wallet")
transfer(db, 2, {"asha": -45_000, "shop": 44_100, "fees": 900}, "teapot, 2 percent fee")
print(balances())

for number, lines in ((3, {"asha": -90_000, "shop": 90_000}), (4, {"asha": -100, "shop": 99})):
    try:
        transfer(db, number, lines, "wrong")
    except psycopg.Error as e:
        print(f"transfer {number} refused:", str(e).split("\n")[0].replace('new row for relation "account" violates ', ""))

transfer(db, 5, {"shop": -44_100, "fees": -900, "asha": 45_000}, "takes back transfer 2")
print(balances())


def busy(seed):
    dice = random.Random(seed)
    with psycopg.connect(DSN, autocommit=True) as con:
        for n in range(100):
            a, b = dice.sample(["asha", "bela", "chen"], 2)
            try:
                amount = dice.randrange(1, 30_000)
                transfer(con, 1000 * seed + n, {a: -amount, b: amount}, "between friends")
            except psycopg.errors.CheckViolation:
                pass                                           # not enough money, nothing happened


crowd = [threading.Thread(target=busy, args=(s,)) for s in range(1, 9)]
for t in crowd:
    t.start()
for t in crowd:
    t.join()
total, lowest = db.execute("SELECT sum(balance), min(balance) FILTER (WHERE name <> 'bank') FROM account").fetchone()
wrong = db.execute("""SELECT count(*) FROM account a WHERE balance <>
                      (SELECT coalesce(sum(amount), 0) FROM entry e WHERE e.account = a.name)""").fetchone()[0]
print("after 800 attempts by 8 threads: sum of all accounts", total)
print("any wallet below zero?", lowest < 0, "  balances that do not match their entries:", wrong)
'''

PAY = r'''
# One payment, a server that dies at the worst moment, and a customer who presses again. Real HTTP, real Postgres.
import hashlib
import json
import os
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE payment (key text PRIMARY KEY, body text NOT NULL, state text NOT NULL, bank_ref text)")
db.execute("CREATE TABLE entry (key text NOT NULL, account text NOT NULL, amount bigint NOT NULL)")


class Bank(BaseHTTPRequestHandler):                            # another company. It remembers keys too
    done, wbufsize = {}, -1

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        key = self.headers.get("Idempotency-Key") or f"no key {len(self.done)}"
        ref = self.done.setdefault(key, (f"ref-{len(self.done) + 1}", body["amount"]))[0]
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"ref": ref}).encode())

    def log_message(self, *a):
        pass


def bank(amount, key=None):
    headers = {"Idempotency-Key": key} if key else {}
    q = urllib.request.Request(f"http://127.0.0.1:{PORT}/charge", json.dumps({"amount": amount}).encode(), headers)
    return json.load(urllib.request.urlopen(q))["ref"]


class Crash(Exception):
    pass


def careless(amount, crash=False):
    ref = bank(amount)
    if crash:
        raise Crash("the server died after the bank had said yes")
    return 200, ref


def careful(key, amount, crash=False):
    body = hashlib.sha256(str(amount).encode()).hexdigest()[:12]
    db.execute("INSERT INTO payment VALUES (%s, %s, 'started') ON CONFLICT DO NOTHING", (key, body))      # 1. write the intention
    old, state, ref = db.execute("SELECT body, state, bank_ref FROM payment WHERE key = %s", (key,)).fetchone()
    if old != body:
        return 422, "this key belongs to another request"
    if state == "done":
        return 200, ref + " (the stored answer)"
    ref = bank(amount, key)                                    # 2. ask the bank, with the same key every time
    if crash:
        raise Crash("the server died after the bank had said yes")
    with db.transaction():                                     # 3. result and entries together
        won = db.execute("UPDATE payment SET state = 'done', bank_ref = %s WHERE key = %s AND state = 'started'", (ref, key)).rowcount
        if won:
            db.execute("INSERT INTO entry VALUES (%s, 'customer', %s), (%s, 'shop', %s)", (key, -amount, key, amount))
    return 200, ref


def press(times, way, *args):
    for n in range(1, times + 1):
        try:
            print(f"  press {n}:", *way(*args, crash=n == 1))
        except Crash as e:
            print(f"  press {n}: no answer,", e)


server = ThreadingHTTPServer(("127.0.0.1", PORT), Bank)
threading.Thread(target=server.serve_forever, daemon=True).start()

print("without a key")
press(2, careless, 45_000)
print("  the bank took", sum(a for _, a in Bank.done.values()) / 100)

Bank.done.clear()
print("with a key")
press(3, careful, "k-5f0c", 45_000)
print("  the bank took", sum(a for _, a in Bank.done.values()) / 100, "  entries in our ledger:", db.execute("SELECT count(*) FROM entry").fetchone()[0])
print("  same key, other amount:", *careful("k-5f0c", 99_000))
server.shutdown()
'''

K.code('recon', r'''
# In the evening we compare our own book with the file of the bank, line by line.
ours = {"p1": 45000, "p2": 12000, "p3": 8000, "p4": 30000, "p5": 2500}         # payment -> paise
bank = [("p1", 45000), ("p2", 12000), ("p4", 3000), ("p5", 2500), ("p5", 2500), ("p9", 7000)]

seen = {}
for ref, amount in bank:
    seen.setdefault(ref, []).append(amount)

for ref in sorted(ours.keys() | seen.keys()):
    mine, theirs = ours.get(ref), seen.get(ref, [])
    if theirs == [mine]:
        continue                                        # the normal case, nothing to do
    if mine is None:
        what = "the bank has it, we do not"
    elif not theirs:
        what = "we have it, the bank does not"
    elif len(theirs) > 1:
        what = "charged more than once"
    else:
        what = "different amount"
    print(f"{ref}: ours {mine}, bank {theirs}: {what}")

print("our total", sum(ours.values()), " bank total", sum(a for _, a in bank))
''')

K.code('book', r'''
# A small stock exchange: best price first, and at the same price whoever came first.
import heapq

buys, sells, number = [], [], 0                          # two heaps, the best offer is always on top


def order(side, who, price, shares):
    global number
    number += 1                                          # the place in the line
    mine, other = (buys, sells) if side == "buy" else (sells, buys)
    while shares and other:
        key, nr, name, left = other[0]
        best = abs(key)
        if (price < best) if side == "buy" else (price > best):
            break                                        # the prices do not meet
        n = min(shares, left)
        print(f"   trade: {n} shares at {best} between {who} and {name}")
        shares -= n
        heapq.heappop(other)
        if left > n:
            heapq.heappush(other, (key, nr, name, left - n))
    if shares:
        heapq.heappush(mine, (-price if side == "buy" else price, number, who, shares))


for line in ["sell Asha 101 50", "sell Bela 100 30", "sell Chen 100 40", "buy Dev 99 20", "buy Esha 101 90", "sell Fay 98 30"]:
    side, who, price, shares = line.split()
    print(line)
    order(side, who, int(price), int(shares))
print("left to buy: ", [(w, -k, s) for k, _, w, s in sorted(buys)])
print("left to sell:", [(w, k, s) for k, _, w, s in sorted(sells)])
''')

K.code('replay', r'''
# The same orders in the same sequence give the same exchange. In another sequence they give another one.
import hashlib
import json


def engine(log, start='{"stock": 10, "money": {}}'):
    state = json.loads(start)                            # begin empty, or from a saved snapshot
    for who, shares in log:                              # one after the other: no clock, no dice, no threads
        n = min(shares, state["stock"])
        state["stock"] -= n
        state["money"][who] = state["money"].get(who, 0) - n * 100
    return json.dumps(state, sort_keys=True)


def mark(state):
    return hashlib.sha256(state.encode()).hexdigest()[:8]


log = [("Asha", 6), ("Bela", 6), ("Chen", 2)]            # the sequencer has given them the numbers 1, 2 and 3
first, second = engine(log), engine(log)
print("first copy ", mark(first), first)
print("second copy", mark(second), second)
other = engine([log[1], log[0], log[2]])
print("other order", mark(other), other)

snapshot = engine(log[:2])                               # saved after order 2, then the machine died
again = engine(log[2:], snapshot)                        # a new machine loads it and replays the rest
print("after the crash", mark(again), "the same as before:", again == first)
''')

NOTES = '''Wallet with payments, agreed in the first five minutes

Users          people with a wallet, shops that are paid, our own accountants
Functions      1. load the wallet from a card or bank     2. pay a shop or a friend     3. see all movements
Not now        loans, several currencies, shares (asked for later as a second part)
Load           50 million wallets, 20 million payments a day, ten times the average in the worst minute
Speed          a payment between wallets within 1 second, a card payment within some seconds
Never          money that appears or vanishes, a customer charged twice, a wallet below zero
Allowed        a payment that is still open, as long as we say so and finish it
Kept           each movement for ten years, never changed, always explainable'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('clarify', 'The turning wheel at the till', f'''
<h3>450 rupees and a dead spot</h3>
<p>Asha stands in a small shop with a teapot in her hand. She holds her phone over the code on the counter, types 450 and presses Pay. A wheel turns. The shop lies in a cellar, and the bars at the top of the screen have disappeared. After half a minute the phone writes: something went wrong. The woman behind the till looks at her own phone and shakes her head, nothing has arrived. Asha now has a decision to make. If she presses again, she may pay 900 rupees for one teapot. If she walks out, she may be a thief.</p>
<p>Every other system in this course may be a little wrong for a moment. A like may be missing, a car may stand one street further on, a message may come twice. Here Asha knows exactly how much money she had this morning. She will count, the shop will count, the bank will count, and all three must get the same number. The load is modest, and the machines are ordinary. What makes this case hard is that nobody forgives an error of a single rupee, while networks and servers go on failing as they always do.</p>
<h3>The simple version, and how it loses money</h3>
<p>One server, one table called wallet with a name and a balance. A payment takes 450 from Asha and adds 450 to the shop. That is two short writes. In a test it works a thousand times out of a thousand.</p>
<p>First failure: the server stops between the two writes. Say that this happens to one payment out of a million, because somebody installs a new version or a machine loses power. With 20 million payments a day there are 20 cases every day in which money has left one wallet and never entered another. After a year that makes 7,300 angry people. And you have no list of them, because the table only knows how much everybody has now, and not why.</p>
<p>Second failure: the answer gets lost, as in the cellar. The program cannot see the difference between a payment that never arrived and one that was done and whose answer disappeared. If the phone tries again by itself, some people pay twice. If it does not, some do not pay at all.</p>
<p>Third failure: somebody edits. A colleague in support finds an unhappy customer and changes a balance by hand to help. It was kindly meant, and from now on the sum of all wallets does not match the money at the bank. Nobody will ever find out which of 50 million rows is wrong.</p>
<h3>Three ideas that answer them</h3>
<p>The rest of the chapter rests on three old ideas, and none of them was invented by programmers. Merchants wrote each movement of money twice, once where it left and once where it arrived, so that a mistake showed itself in the evening. This is the ledger, and it answers the first and the third failure. A cloakroom gives you a number, and whoever comes with the same number gets the same coat. This is the idempotency key, and it answers the second. And a careful shopkeeper compares the till with the book each night, however sure he is. This is called reconciliation, and it finds what the other two have missed.</p>
<p>Look at how the three share the work. The ledger makes sure that our own numbers agree with each other. The key makes sure that a repeated wish does not become a second wish. The comparison makes sure that our numbers agree with the world. None of them can replace another one. A perfect ledger will happily book the same payment twice if it is told to, and a perfect key does not notice that a bank has forgotten something. When you explain a design for money, say for each part which of the three jobs it does. If you cannot say it, the part is probably not needed.</p>
<h3>Clarify</h3>
<p>We follow the method of the interview chapter. Ask first where the money comes from and where it goes. A payment between two wallets stays inside our own database, which makes it easy. As soon as a card or a bank is involved, another company has its own database and its own truth, and we cannot open a transaction over both. Ask which of the two the interviewer has in mind. Usually it is both, so say that you will build the inner part first.</p>
<p>Then ask what may be slow. A payment to a friend should be finished within a second. Money that is sent out to a bank may take a day, if the app says so. Ask whether a payment may stay open. It must be allowed, because after a lost answer nobody on earth knows the result for a while. A design that knows only yes and no will tell lies at this point. Finally ask who reads the data later. Accountants, the tax office and a judge may want to see each movement after years, so nothing may be overwritten.</p>
{tmpl('notes after five minutes', NOTES)}
<h3>What people get wrong at the start</h3>
<p>Many begin with the question of which database can take the load, and lose ten minutes on it. We will see that the load is some thousand payments per second, which several ordinary machines can carry. Others begin with the card networks and their many names. That is detail. Begin with one sentence instead: money is never created and never destroyed, it only moves from one account to another. If your design makes it impossible to break this sentence, you have solved the largest part of the case. A stock exchange looks like a completely different task, and we come to it in the second half. There the same care meets a new demand, namely that the order of events decides who gets what.</p>
{see('system-design', 'sd-interview-method', 'The interview method', 'The order of the steps that all twelve cases use.')}
''', kw=['payment system', 'wallet', 'requirements', 'double charge', 'correctness', 'open payment'])

K.lesson('numbers', 'A modest load and a strict table', f'''
<h3>The bank on the corner</h3>
<p>Look through the window of a small bank. Few people are inside, and nobody runs. Behind the counter a clerk writes slowly, and a second one reads what the first has written. The room is quiet because the work is serious, and it would be odd to praise the bank for the number of its customers per minute. Our system resembles this room more than the ticket sale of the last chapter. The numbers will show it.</p>
<h3>Estimate by hand</h3>
<p>We have 20 million payments a day. A day has 86,400 seconds, so 20,000,000 ÷ 86,400 is about 231 per second on average. People pay at noon and in the evening, and on the day before a feast much more. We plan for ten times the average, about 2,300 per second.</p>
<p>Now the paper. A payment touches the wallet of the buyer, the wallet of the shop, our account for fees, and often an account for the bank. Say four lines of 200 bytes each. That is 800 bytes for each payment, and 20 million × 800 bytes = 16 gigabytes per day, or about 5.8 terabytes per year. We must keep them for ten years, which gives 58 terabytes. Most of it is never read again, so old months can move to cheap storage, and only the last months stay in the fast database.</p>
<p>The balances are small. 50 million wallets × 100 bytes = 5 gigabytes, which fits into memory.</p>
{table(['What', 'Number', 'So'], [
    ['Payments', '231 per second, 2,300 at the worst', 'A few Postgres machines, split by wallet'],
    ['Lines in the ledger', '16 GB per day, 5.8 TB per year', 'Tables for each month, old ones move to cheap storage'],
    ['Balances', '5 GB', 'Always in memory'],
    ['Calls to banks', 'perhaps half of all payments', 'The slowest part, and not ours'],
    ['One payment in a million goes wrong', '20 each day', 'Finding and mending them must be a normal task of the system']])}
<p>The last row deserves a second look. In most systems one error in a million is an excellent value. Here it means twenty people a day whose money is somewhere. So we do not only try to avoid errors. We build the part that finds them with the same care as the part that pays.</p>
<h3>The calls</h3>
{cfg('the calls of the wallet', """POST /v1/payments          Idempotency-Key: 5f0c...
{"from": "w-asha", "to": "w-teashop", "amount": 45000, "currency": "INR"}
201 Created    {"payment": "p-771", "state": "done"}
202 Accepted   {"payment": "p-771", "state": "started"}        a bank is involved, the end is not known yet
409 Conflict   {"why": "not enough money"}
422            {"why": "this key belongs to another request"}

GET  /v1/payments/p-771
200 OK         {"state": "started" | "done" | "failed", "amount": 45000}

GET  /v1/wallets/w-asha/entries?before=e-88120&limit=50
200 OK         {"balance": 55000, "entries": [{"id": "e-88119", "amount": -45000, "note": "teapot"}, ...]}""", None, 'text')}
<p>Two details carry most of the weight. The amount is the whole number 45000 and means paise, the hundredth part of a rupee. A decimal fraction such as 0.1 cannot be stored exactly in the usual floating point numbers of a computer, and the tiny errors add up. Whole numbers of the smallest coin have no such errors. If 100 rupees are split among three people, we decide ourselves who gets the last paisa: 33.34, 33.33 and 33.33.</p>
<p>The second detail is the state started. It is an honest answer. It says: we have your wish in writing, we do not know the end yet, ask again in a moment. The app shows &ldquo;payment is being checked&rdquo;, and Asha knows that she need not press again.</p>
<h3>The data</h3>
<p>Four tables. An account has a name, a kind and a balance. A wallet is an account, and so are our fees and our money at the bank. An entry is one line of the ledger: which transfer, which account, which amount with plus or minus. It is written once and never changed. A payment has its key, its state, and the number under which the bank knows it. And a table of tasks says what is still to be done, for example telling the shop.</p>
<p>The question that the database must answer most often is &ldquo;the last 50 entries of this wallet&rdquo;. An index over account and entry number answers it by reading one small stretch. The question &ldquo;how much does she have&rdquo; is answered by the balance in the account. You could also add up all entries each time. For an account with ten entries this is fine, and for a shop with ten million it is not. So the balance is a stored sum, and it is changed in the same transaction as the entry.</p>
<h3>Grow the drawing</h3>
<p>Now let the design grow. The first version is already correct, which is unusual in our cases. Every further box is there because somebody else has a truth of their own. At the end switch off one of the boxes and compare what the customers notice.</p>
{viz('sdygrowmoney')}
<p>You saw that payments between wallets need only the first three boxes. The gateway and the workers came with the bank. If the gateway is gone, card payments stay in the state started, and it would be wrong to call them failed. If the ledger is gone, we close. In most cases of this course we looked for ways to stay open when something breaks. Here the opposite is right for this one box, because a payment that we cannot write down must not happen.</p>
<h3>One payment, step by step</h3>
<p>Walk with the 450 rupees. The app makes a random key and sends the wish. The payment service writes the key and the wish down with the state started. Asha has only 100 rupees in her wallet, so 450 must come from her card. A quick risk check says that nothing looks strange. The gateway asks the bank and sends the key along. After two seconds the bank says yes and gives a number. In one transaction we write four things: the bank account minus 450, the wallet of the shop plus 441, our fees plus 9, and the state done. The phone shows a green tick. If any step after the question to the bank had failed, the row with the state started would still stand there, and a worker would find it.</p>
<p>It is tempting to add a cache for the balances to make things faster. Resist it. A payment must never decide on a number that may be old. The list of entries on the screen may come from a copy, the decision about money may not.</p>
{see('system-design', 'sd-numbers', 'Numbers every engineer uses', 'How to get from users per day to requests per second and terabytes.')}
''', kw=['estimation', 'payment API', 'minor units', 'integer money', 'states of a payment', 'data model', 'risk check'])

K.lesson('ledger', 'Every movement is written twice', f'''
<h3>The two bowls on the table</h3>
<p>Children play shop with a hundred beans. All beans lie in bowls, and each bowl has a name. When Asha buys something, a bean goes from her bowl into another one. After an hour of play you can count all the bowls together, and there are still a hundred beans. If there are 99, one lies under the table. You do not know yet who dropped it, but you know at once that something is wrong. A plain table with balances has no such alarm.</p>
<p>The bowls are accounts, the beans are the paise, and moving a bean is a transfer. In a computer nothing really moves. We write a smaller number here and a larger number there, and these are two separate acts. The picture breaks at exactly this point. A bean cannot be in no bowl while you carry it, but 450 rupees can, if the server stops between the two writes. So we must tie the two acts together ourselves.</p>
<h3>The rule</h3>
<p>Double entry means: each transfer consists of at least two lines, what one account gives has a minus, what another one gets has a plus, and all lines of a transfer add up to zero. A purchase of a teapot for 450 rupees with a fee of 2 percent has three lines: Asha −450, the shop +441, our fees +9. Add them and you get 0.</p>
<p>From this follows something strong. If each transfer adds up to zero, then all transfers together do, however many there are. So the sum over all accounts of the whole company is always zero, or the constant with which you began. It is one number, and it checks 20 million payments.</p>
{fx('The rule of the ledger', '<p>sum of the lines of a transfer = 0 &nbsp; and so &nbsp; sum of all accounts never changes</p>', 'Money that comes from outside also has an account. The account of the bank goes below zero when a wallet is loaded.', key=True)}
<p>The account of the bank confuses many people at first. When Asha loads 1,000 rupees, her wallet shows +1,000 and the account named bank shows −1,000. This does not mean that the bank has lost money. It says that 1,000 rupees of the money in our wallets came in through this door. If you turn the sign around, it is the amount that should lie in our real account at the real bank, and we will compare exactly this later on.</p>
<h3>Let the server die</h3>
<p>Type your own transfers and choose the write after which the server dies. First use two separate writes, then put both into one transaction. A transaction is a group of steps of which the database keeps all or none.</p>
{viz('sdyledger')}
<p>In the first example the server died after write number 3. Bela had given 50 rupees, and the shop had not got them. The sum fell from 300 to 250, and nobody saw an error. In the second example the same accident happened inside a transaction. When the database came back, it undid the open half, and the sum was 300 again. The transfer had never happened, and the customer can safely try once more.</p>
<h3>The same in Postgres, with guards</h3>
<p>A transaction protects us from accidents, but it does not protect us from a program that writes nonsense. If somebody books −1.00 for Asha and +0.99 for the shop, both lines are saved happily. So we put the rules into the database, where no program can forget them. The balance of a wallet may not fall below zero. The lines of a transfer must add up to zero when the transaction ends. And an entry can be neither changed nor deleted.</p>
{real('ledger', LEDGER, {12: 'A wallet can never fall below zero. Only the account of the bank may.', 16: 'The heart of the ledger: all lines of a transfer together are zero.', 21: 'Checked at the end of the transaction, since after the first line the sum cannot be zero yet.', 24: 'A line that has been written stays as it is. The database ignores every attempt to change it.', 34: 'Always the same order of accounts, so two transfers never wait for each other in a circle.'},
       why='Eight threads send money back and forth at the same time.', needs=('pg',))}
<p>After two transfers Asha has 550 rupees, the shop 441, we have 9, and the bank stands at −1,000. Add them in your head and you reach zero. Transfer 3 wants to take 900 from Asha and is refused by the check on her balance. Transfer 4 gives the shop 99 paise for 100, and the trigger refuses it. A trigger is a small function that the database calls by itself. Then we take the teapot back. We did not delete transfer 2. We wrote transfer 5 with the opposite signs, and both stay visible forever.</p>
<p>At the end eight threads make 800 attempts to send random amounts between three friends. The sum over all accounts is 0, no wallet fell below zero, and each stored balance equals the sum of its entries. This last comparison is worth running every night in a real system, because it finds any code that touches a balance without writing an entry.</p>
<h3>Why nothing is ever corrected</h3>
<p>A child rubs out a wrong number, an accountant crosses it out or adds a line. The reason is trust. If entries can be changed, every number in the book is only as good as the last person who touched it. If they cannot, the book explains itself. You can add up all entries until last Tuesday at noon and know what Asha had at that moment. You can show a judge why a balance is what it is. And a kind colleague in support cannot repair one wallet and damage the whole.</p>
{story('Books that cannot be rubbed out', '16 October 2019, Square', '<p>Square described the service in which it keeps its accounts. It is built on double entry, the entries of each journal entry balance to zero, and what has been written cannot be changed. A mistake is mended with a further, correcting entry. There are three main tables, for the books, the journal entries and the book entries, and only the books themselves can be changed. The service stores its data in Cloud Spanner, a database that spreads over many machines and still offers transactions.</p>', 'https://developer.squareup.com/blog/books-an-immutable-double-entry-accounting-database-service/')}
<p>You will meet the same thought in the chapter on logs. A ledger is a log of facts, and the balance is something that we calculate from it and keep at hand for speed. When both disagree, the log is right.</p>
<h3>A wrong comfort</h3>
<p>Some teams keep the balances in one service and write a history into another one, for the sake of a clean separation. Then a payment changes the balance, and a message about it is sent to the history. Sooner or later one of the two is lost, and you have a book that does not explain the money. Entry and balance belong into the same transaction of the same database. If you remember one thing from this lesson, take the bowls: a system for money needs a sum that must not change, and somebody who looks at it.</p>
{see('system-design', 'sd-transactions', 'Isolation and transactions', 'What a transaction promises, and what it does not.')}
''', kw=['double entry', 'ledger', 'journal entry', 'immutable', 'transaction', 'constraint trigger', 'balance', 'correcting entry'])

K.lesson('idem', 'Pressing twice, paying once', f'''
<h3>The number from the cloakroom</h3>
<p>In the theatre you hand in your coat and get a small metal number, 27. After the play you give the number to the woman at the counter, and she brings your coat. If the lights go out just then and you no longer know whether you have already asked, you simply ask again. She looks at hook 27. If the coat hangs there, she brings it. If it has gone, she says that you are already wearing it. However often you ask, you never get two coats. Without a number she would have to believe your story each time.</p>
<p>In our system the number is called an idempotency key. Idempotent is an old word from mathematics for an action that has the same effect once or many times. The phone invents a long random number at the moment when Asha presses Pay, and sends it with each attempt for this one wish. The picture has a limit. In the cloakroom the woman gives out the number. In our case the customer&rsquo;s side must invent it, because the very first message may already get lost.</p>
<h3>Three places where the line can break</h3>
<p>A phone asks our server. The line can break before the message arrives, while the work is being done, or when the answer goes back. For the phone all three look the same, an error after thirty seconds. For the money they are quite different. In the first case nothing has happened. In the last one everything has. The post of the company Stripe, which we quote below, sorts the failures in just this way.</p>
<p>Try all of them. Choose where the line breaks and how often Asha presses, first without and then with a key.</p>
{viz('sdyidem')}
<p>Without a key the bank took 450 rupees twice, although every part of the system did what it was told. With the key it took them once. Look closely at the second press. Our server found the key with the word started next to it. It had written down that it wanted to ask the bank, and it did not know the end. So it asked again and used the same key, and the bank recognised it. The key works only because it is handed on through the whole chain. In the third example the answer to the phone was lost. There the work was finished, and the server gave out the stored answer without bothering the bank.</p>
<h3>Write the wish down before you act</h3>
<p>Many people store the key only after the bank has said yes. Think about what happens if the server dies one moment earlier. The money is gone, and in our database there is no trace. The order has to be this. First write down the intention: key k, 450 rupees, state started. Then ask the bank with the same key. Then write the result and the lines of the ledger together in one transaction. After any crash the first row tells us that something was going on.</p>
<p>The next program does this with real HTTP and a real Postgres. A second small server plays the bank and counts how much it has taken. In the first attempt our server always dies after the bank has said yes, which is the worst moment.</p>
{real('pay', PAY, {23: 'The bank keeps the key too. A known key gives back the first result.', 43: 'The careless way asks the bank and has written nothing down before.', 51: 'Step 1. If the key exists already, nothing is inserted, and we go on with the old row.', 53: 'The same key with another amount is a mistake in the program of the caller. Say so.', 57: 'Step 2. If the state is started, we ask again. This is safe because the key is the same.', 61: 'Step 3. Only one attempt can turn started into done, so the entries are written once.'},
       why='Our bank is a small server on the same machine.', needs=('pg', 'http'))}
<p>Without a key the bank took 900 rupees, with the number ref-2 for the second press. With a key the first press got no answer, the second got ref-1, and the third got ref-1 from our own table. The bank took 450. Our ledger has exactly 2 entries, although three attempts ran through the code. The last line sends the same key with 990 rupees, and the server answers 422. It must not silently return the old answer, because the caller would believe that 990 rupees had been paid.</p>
<h3>Two presses in the same instant</h3>
<p>A nervous thumb can send two messages within 50 milliseconds, and they may land on two different servers. Both try to insert the key. The key is the primary key of the table, so the database lets only one of them in. In our program the other one goes on with the old row and asks the bank as well, and the bank repeats its first result. At the end the condition &ldquo;where the state is started&rdquo; lets one of them write the entries. We did not need any lock. If the bank did not understand keys, this would not be enough. Then the second server would have to wait, or answer 409 with the words &ldquo;in progress&rdquo;.</p>
<h3>If the other company knows no keys</h3>
<p>Not all banks are so modern. Some take a file each evening, some know only a reference number that they print on the statement. Then you do not repeat blindly. You first ask whether a payment with this reference exists. If there is no way to ask, you leave the payment open and wait for the statement of the bank. This is slow, and it is the only honest way. The harm of a payment that stays open for a day is smaller than the harm of one that is taken twice.</p>
{story('Three ways for a request to fail', '22 February 2017, Stripe', '<p>Brandur Leach explains why the interface of Stripe takes an idempotency key. A request can fail when the connection is made, it can fail in the middle of the work, and it can succeed while the connection breaks before the answer arrives. The client cannot tell these apart, so it must be able to repeat. The server ties the key to the state of the request. He also asks clients to wait longer after each failure and to add some chance to the waiting time, so that thousands of them do not come back at the same moment. The reference manual adds details: the status and the text of the first answer are kept, even if it was an error 500, other parameters under the same key are refused, and keys can be removed after at least 24 hours.</p>', 'https://stripe.com/blog/idempotency')}
<h3>How long to keep a key, and who makes it</h3>
<p>A key belongs to one wish, and a wish does not live long. A day or a few days are enough for the stored answers, and the payment itself of course stays forever. The common mistake lies on the other side. The app makes a new key for each attempt, because the programmer put the line into the function that sends the request. Then the key protects against nothing. It must be made when the payment page opens, and stored on the phone, so that it survives even a restart of the app.</p>
<p>People say that a message queue with exactly once delivery solves this problem. It cannot. The bank stands outside of our queue, and between &ldquo;the bank has done it&rdquo; and &ldquo;we have noted it&rdquo; there will always be a small gap in which a server can die. We cannot close the gap. We can make it harmless, by making the second attempt a question instead of an order.</p>
{see('system-design', 'sd-delivery', 'Delivery guarantees', 'Why a message may come twice, and how an effect still happens once.')}
''', kw=['idempotency key', 'retry', 'double charge', 'payment intent', 'timeout', 'exponential backoff', 'exactly once'])

K.lesson('recon', 'Two books that must agree', f'''
<h3>The till at closing time</h3>
<p>The shop has closed. The owner pulls the drawer out of the till, counts the coins, and compares the sum with the paper roll. Usually it fits. Tonight 50 rupees are missing. She does not call the police. She looks through the roll, finds that a customer brought back a cup, and writes one line. She does this every evening, on good days too. If she did it once a year, she would find a hole of 4,000 rupees and have no idea on which of 300 days to look.</p>
<p>We have the same two things. The paper roll is our ledger. The coins are what really happened at the bank, and each evening the bank sends a file with all payments that it knows. Comparing both is called reconciliation. Our picture is a little too simple, because the bank cuts its day at another hour, and sends the money of card payments one or two days later in one large sum. So a line may be missing today and appear tomorrow, without anything being wrong.</p>
<h3>Four kinds of difference</h3>
<p>Take a small evening by hand. We have five payments in our book, p1 to p5. The file of the bank has six lines. For p1 and p2 both sides agree, so we cross them out. What remains falls into few drawers. We know a payment, and the bank does not. The bank knows one, and we do not. Both know it, with different amounts. Or the bank has it twice. Before you look at the output, think about what each of them means for the customer.</p>
{run('recon')}
<p>p3 is in our book only. Either the bank will bring it tomorrow, or we have shown a green tick for money that never came. p4 was 300 rupees for us and 30 for the bank, probably a mistake with a zero in some program, and many customers may be affected. p5 was charged twice, so a customer must get money back before he notices. p9 is known only to the bank. Somebody has paid, and we have given him nothing. The totals, 97,500 and 72,000 paise, only tell you that something is wrong. If two errors cancel each other out, the totals even look fine. That is why the comparison goes line by line.</p>
<p>Change the list so that p1 is missing at the bank and another payment of the same size is missing on our side. The totals agree, and the program still finds both.</p>
<h3>What happens with the differences</h3>
<p>The program sorts them. Some can be settled by rules: p3 is less than two days old, so wait. A double charge under the same number is returned automatically up to a certain amount. The rest goes to people, each case with all that we know about it. And no correction changes an old entry, every one is a new transfer with a note. Two numbers go on the wall: how many differences there are, and how old the oldest one is. Ten new ones each day are normal life. One that is three weeks old means that nobody feels responsible.</p>
<h3>Accounts for money that is on its way</h3>
<p>There is an elegant trick that makes the ledger itself tell you what is missing. Suppose that wallets live on two databases, Asha on the first one and Bela on the second. One transaction cannot cover both without a heavy protocol. So we give each database an extra account called on the way. In the first database we write: Asha −300, on the way +300. In the same transaction we put a task into the outbox. A worker carries the task to the second database, where we write: on the way −300, Bela +300. Each half adds up to zero in its own database, and each is safe against repetition by the number of the transfer.</p>
<p>Now look at the accounts on the way of both databases together. While the task is travelling, they stand at +300. When it has arrived, they are at zero. If they are not at zero after an hour, some transfer has got stuck, and the entries say which one. The same trick works with banks. Money that a card payment has promised and the bank has not yet sent stands in an account for exactly this. We need no clever detective, only a question that is asked each hour: which of these accounts should be empty and is not.</p>
{story('Accounts that should be empty', '16 February 2024, Stripe', '<p>Stripe describes Ledger, its record of the movement of money. It is an unchangeable log in which each step can be checked later, and it sees five billion events each day. Money that is under way passes through clearing accounts. When all steps of a process have happened, such an account must stand at zero again. An account that is not at zero shows that a step is missing, late or wrong. So the search for errors becomes a search for accounts with a remaining balance.</p>', 'https://stripe.dev/blog/ledger-stripe-system-for-tracking-and-validating-money-movement')}
<h3>First reserve, then take</h3>
<p>A card payment usually has two steps. With the first one, called authorization, the bank checks the card and reserves the amount. With the second one, called capture, the money is really taken. A hotel reserves when you arrive and takes when you leave. A shop reserves when you order and takes when the parcel is sent. For us this means two more states, reserved and taken, and a further kind of open end: a reservation that nobody uses runs out after some days. Release it as soon as you know that it is not needed, because the customer sees less money on the card until then.</p>
<h3>One account that everybody touches</h3>
<p>Our table has a trap that shows itself only under load. Each payment writes a line for the account fees and raises its balance. So all 2,300 payments in the worst second want to change the same row. In the last chapter we calculated the limit of such a hot row. If a transaction holds the row for 5 milliseconds, 200 per second can pass.</p>
<p>Here the cure is easy, because nobody needs the balance of the fees at this moment. We write the entry and leave the balance alone. A job adds up the new entries once a minute and raises the stored balance in one step. Adding lines side by side is no conflict. For a very large shop we do the same, or give it several accounts under one name. For the wallet of a person we never do it, because there the balance must stop a payment at once. So the question to ask of each account is whether somebody may be told no because of it. Only then does it need an exact balance in the same transaction.</p>
<h3>What goes wrong here</h3>
{field('the evening comparison', [
    ['Thousands of differences on one morning', 'Usually the file is late, incomplete or in a new format. Check the number of its lines first, before the program begins to mend anything'],
    ['The same small difference every day', 'Rounding. Look for a place where a fee is calculated for the sum on one side and for each payment on the other'],
    ['Differences only around midnight', 'Two clocks. Compare by the day of the bank, and let young cases wait until tomorrow'],
    ['An automatic refund runs twice', 'A refund is a payment too. It needs its own key, made from the number of the original payment']])}
<p>Some believe that reconciliation is for old banks and that a modern system with good transactions does not need it. Transactions end at the border of our database. Beyond it other people work with other programs, and the only proof that both tell the same story is to compare them. The shop owner with her drawer knows this. Count each evening, while you still remember the day.</p>
{see('system-design', 'sd-workflows', 'Long workflows and sagas', 'Work in several steps over several services, with an undo for each step.')}
''', kw=['reconciliation', 'clearing account', 'settlement', 'authorization', 'capture', 'hot account', 'outbox', 'refund', 'sharding'])

K.lesson('book', 'The stock exchange: a book of orders', f'''
<h3>The cattle market</h3>
<p>The interviewer leans back and says that the wallet is fine. Now build a stock exchange. It sounds like another planet, so let us first go to a village market. Three farmers sell similar cows. One wants 100, two want 101. A buyer walks in and calls that he pays up to 101. He goes to the farmer with 100 first, since nobody pays more than he must. If he needs a second cow, he goes to one of those with 101, and among these two to the one who has stood there since the early morning. Buyers who offer only 99 stand on the other side and wait for somebody to become cheaper.</p>
<p>A stock exchange is this market with rules in place of shouting. A share is a small part of a company. An order says which side you are on, how many shares you want, and the worst price that you accept. This is called a limit order. Those who find no partner wait in the order book, which has a list of buyers and a list of sellers. What the picture leaves out is speed and strictness. In the village it is a matter of manners who came first. In the exchange it is a law, and a thousandth of a second decides.</p>
<h3>Two rules</h3>
<p>The first rule is price. The buyer who offers most and the seller who asks least are served first. The second rule is time. Among orders with the same price, the one that arrived earlier is served first. Together they are called price time priority. When a new order meets a waiting one, they trade at the price of the one who was waiting, because this price stood in the book for all to see.</p>
<p>Work through one by hand. Sellers wait with 3 shares at 101 and with 4 shares at 101, in this order, and one more with 5 at 102. A buyer comes with 5 shares at 101. He takes 3 from the first one and 2 from the second. The second still has 2 left and keeps his place. The seller at 102 is not touched. Then type orders of your own.</p>
{viz('sdybook')}
<p>The first example is the one you have just worked out. In the second a buyer wants 10 shares at up to 103 and eats through three prices: 3 at 101, 5 at 102 and 2 at 103. He pays 1,019 in total, about 101.9 for each share. Large orders move the price against themselves, and this has a name, slippage. In the third example the best buyer offers 100 and the best seller asks 104. Between them lies a gap, the spread, and nothing happens until somebody gives way.</p>
<h3>The engine in thirty lines</h3>
<p>The part that does this is called the matching engine. We need three things quickly: the best waiting order, a place for a new one, and the removal of an order that somebody cancels. Our small program uses a heap for each side. A heap is a list that always keeps its smallest element on top, and adding or removing takes only a few steps even with a million elements. For the buyers we store the price with a minus sign, so the highest price is on top.</p>
{run('book')}
<p>Follow Esha, who buys 90 shares for at most 101. She gets 30 at 100 from Bela, 40 at 100 from Chen and 20 at 101 from Asha. Bela came before Chen, so Bela was first at the same price. Asha was the very first in the market and comes last here, because her price was worse. Price beats time. Then Fay sells 30 shares for at least 98. Dev waits with 99, so Fay gets 99, better than she asked for. Dev wanted only 20, and the other 10 shares of Fay go into the book at 98. Change the order of the lines of Bela and Chen and see how the trades change. It is the same set of orders, and the result is different.</p>
<p>Real engines use another structure than a heap. For each price they keep a list of the waiting orders in the order of arrival, and a table finds each order by its number. The reason is cancelling. Traders take back many of their orders before they are filled, and a heap finds an element in the middle only by searching. With a list for each price and a table from number to place, one step is enough.</p>
<h3>Requirements and size</h3>
<p>Now apply the method again. Functions: place an order, cancel it, tell both sides about a trade, and show the book to the world. Not now: how money and shares are exchanged between banks at the end, which is a ledger with double entries such as the one that you know. We assume one billion messages a day, orders and cancellations together. The market is open for six and a quarter hours, which is 22,500 seconds. That gives about 44,000 messages per second on average. In the first minute of the day and after big news there may be ten times as many, about 444,000 per second.</p>
<p>The wallet had 2,300 in its worst second. This is two hundred times more, and each message must be handled in strict order with those for the same share. A disk write and a lock in a database for each message, at one or two milliseconds, would allow less than a thousand per second for one busy share. So Postgres is out, at least for the heart of the system. The next lesson shows what comes in its place, and it is surprisingly simple.</p>
<h3>Who may trade how much</h3>
<p>Before an order reaches the book, somebody must check that the buyer has the money and the seller has the shares. We cannot ask the wallet database each time. So the check keeps a small copy in memory: how much each member may still use. An order lowers it at once, before it goes on, and a cancellation gives it back. It is the hold of the ticket shop again, with money in the role of the chair. The amounts come from the ledger in the morning, and all trades go back into the ledger, so that the slow and strict book knows everything in the end.</p>
{versus('Two systems for value', ['', 'Wallet', 'Exchange'], [
    ['Worst second', '2,300 payments', '444,000 messages'],
    ['What must be exact', 'the sum of the money', 'the sum, and the order in which people came'],
    ['Where the truth is', 'tables in a database', 'a numbered log, with the state in memory'],
    ['Work side by side', 'easy, different wallets have nothing to do with each other', 'only for different shares'],
    ['Typical cure for load', 'more databases', 'less work for each message']],
    'Take a database until its speed for one hot thing is no longer enough.')}
<p>Put into words: the wallet can grow sideways, because Asha and Bela do not compete. In the exchange thousands want the same share in the same second, and splitting would break the rule of who came first. We can split by share, one engine for each group of companies. Inside one share the line stays a line.</p>
<p>What to take along: a book has two sorted lists, the best price is served first, then the earlier number, and everything depends on who gets which number.</p>
''', kw=['order book', 'matching engine', 'price time priority', 'limit order', 'heap', 'spread', 'slippage', 'cancel'])

K.lesson('seq', 'One line, two copies, no surprises', f'''
<h3>The recipe and the two cooks</h3>
<p>Two cooks stand in two kitchens and get the same recipe on a roll of paper, one step per line. Both begin with the same pot. Both do exactly what the paper says and in its order. After an hour the soups taste the same, although the cooks have never spoken. If the first one falls ill, the second one simply goes on. Now cut the roll into strips and throw them in the air. Both cooks pick up the same strips in different order, one salts before the potatoes and one after, and you have two soups.</p>
<p>The strips are the messages from the network, the cooks are two machines with the same program, and the roll is a log. One condition is hidden in the picture. The recipe must not contain &ldquo;add salt as you like&rdquo;. A program must not look at its own clock, throw dice, or depend on which of two threads is faster. A program that gives the same result for the same input in the same order is called deterministic. Then copying the input is enough, and we never have to copy the state.</p>
<h3>A small loss with real names</h3>
<p>Play it with ten shares. A and B want 6 each, C wants 2. The network brings A first to machine 1 and B first to machine 2, a difference of some microseconds. See who owns what at the end, then put a sequencer in front.</p>
{viz('sdyseq')}
<p>Without the sequencer machine 1 gave 6 shares to A and 4 to B, and machine 2 did the opposite. Each result alone is correct. Together they are a disaster, because after a change to the second machine B would own two shares more than he has been told, and A two fewer. The sequencer is a very small part. It gives each message the next number, writes it into the log, and passes it on. It does not know what a share is. Then both machines work in the order of the numbers and agree in everything. In the third example they agreed by luck, and this is the version that passes every test and fails on a Monday morning.</p>
<h3>The heart of the exchange</h3>
<p>Now the pieces come together. Orders arrive at gateways, which check the member and the limits. They go to the sequencer, which numbers them. The numbered message is sent to a second and a third machine and written to disk there. Only then does the engine work on it. The engine holds the whole book in memory and runs on a single thread. No database, no lock, no waiting. It creates new messages, &ldquo;30 shares traded at 100&rdquo;, and these are numbered too and go out to the members, to the public and to the ledger.</p>
<p>A single thread sounds like a step backwards. But look at what takes time in a normal server: waiting for the disk, waiting for the network, waiting for locks. An addition and a comparison in memory take some nanoseconds. If you take all the waiting out, one thread is enormously quick, and you get the strict order for free.</p>
{story('Six million orders per second on one thread', '12 July 2011, about LMAX', '<p>Martin Fowler described the system of the trading company LMAX. Its business logic ran on one thread and could handle 6 million orders per second on an ordinary server of the time. Everything was in memory, and the state could be rebuilt from the stored input events. Before the logic saw an event, other threads had written it to a journal and copied it to further machines. A snapshot was taken every night, and the system was started anew each night too. Two machines worked in the main data centre and a third one in another place, all with the same input, and only the output of one of them was used.</p>', 'https://www.martinfowler.com/articles/lmax.html')}
<p>Compare the 6 million with the 444,000 that we need in the worst second. We would even have a reserve of more than ten times, though their orders and ours are surely not equal work. So one engine might carry our whole market. We would still split by groups of shares, because a failure then stops only one group.</p>
<h3>After a crash</h3>
<p>If the state lives in memory, a power cut erases it. But the log is on disk, on three machines. A fresh machine starts with an empty book and reads the log from the first message on. At the end it has the same state, to the last share. This way of storing events in place of the state is called event sourcing. It has a price, the time for reading. One billion messages at a million per second take 1,000 seconds, almost 17 minutes. So from time to time we save a snapshot, a copy of the state with the number of the last message that it contains. After a crash we load it and read only the rest.</p>
{run('replay')}
<p>The program makes a short fingerprint of the state, so that we can compare two states at a glance. The first and the second copy have the same mark, 39243d13. With Bela and Asha exchanged the mark is 5ec3de39, and the money is different. Then we save the state after order 2, forget everything, load the snapshot and play only order 3. The mark is 39243d13 again. Real systems compare such marks between their copies all the time. If they differ, a part of the program is not deterministic, and it is better to learn this at noon than after a crash.</p>
<h3>When does a customer hear yes</h3>
<p>Imagine that the engine confirms an order and then the machine dies before the message has reached a second one. The customer has a confirmation for something that nobody else knows. So the rule is: first the copies, then the answer. Inside one building a round trip to the neighbour takes perhaps 50 millionths of a second. That is bearable. A copy in another city, some milliseconds away, is updated without waiting, and we say openly that after the loss of a whole building the last few milliseconds may be missing. How several machines agree on one log even while some fail is the subject of the chapter on consensus.</p>
<h3>Fast is not the only danger</h3>
{story('Nineteen minutes behind', '18 May 2012, order of the SEC of 29 May 2013', '<p>On the day when the shares of Facebook were first traded, NASDAQ had to calculate one opening price from all orders that had been collected. During the calculation new cancellations came in. A check at the end saw that the orders had changed and started the calculation again, and again. The opening had been planned for 11:00 and was first tried at 11:05. The team removed the check and switched to a second system, and the opening was complete at 11:30:09. But this result used only orders that had come in until 11:11. More than 38,000 later ones were not in it, and over 30,000 of them were stuck for more than two hours. The SEC, which supervises the markets, wrote that the decision was made without knowing the cause of the problem. NASDAQ paid 10 million dollars without admitting or denying the findings.</p>', 'https://www.sec.gov/files/litigation/admin/2013/34-69655.pdf')}
<p>Two lessons follow from this. A calculation over data that keeps changing may never end. With a numbered log you would say: we calculate with all messages up to number 5,000,000, and everything later belongs to the next round. A cut at a number is clear for all. The other lesson concerns people. A check that stops the business is annoying, and it is telling you something. If you remove it before you know why it fires, you no longer see the problem, and the problem is still there.</p>
<h3>Where else you can use it</h3>
<p>This pattern, one numbered log and several deterministic machines, is called a replicated state machine. You have met it in databases, where a replica reads the log of the main server, and in consensus systems. You can use it for a game server or a shared document as well. It does not suit work that must ask others in the middle. If the engine had to wait for a bank, the single thread would stand still, and the whole market with it. So everything slow must be settled before the message gets its number.</p>
<p>Some conclude from the story of LMAX that they should throw their database away. Look at your own number first. With 2,300 per second and accounts that have nothing to do with each other, the database is the calmer choice. The log with one thread pays off when many want the same thing at the same time and their order matters.</p>
{see('system-design', 'sd-consensus', 'Consensus', 'How machines agree on one log while some of them fail.')}
''', kw=['sequencer', 'determinism', 'event sourcing', 'state machine replication', 'snapshot', 'replay', 'LMAX', 'single thread', 'journal'])

K.lesson('fail', 'When money gets stuck, and the next questions', f'''
<h3>The night porter</h3>
<p>A good hotel has a porter who walks through the corridors at night. He does not repair the lift and does not cook. He looks at which doors stand open, which taps are running and who is sitting lost on the stairs, and he makes sure that by the morning everything has an owner. Payment systems need this porter more than they need another fast machine. Payments do not fail loudly. They remain standing somewhere between two states, and somebody has to go around and look.</p>
<h3>The bank is slow today</h3>
<p>The gateway of one bank normally answers in 2 seconds and today takes 40. In our payment service each waiting request keeps a thread and some memory. At 500 card payments per second for this bank, 500 × 40 = 20,000 requests hang around at the same time instead of 1,000. If all banks share one pool, the customers of the healthy banks stop being served as well. So each bank gets its own limit. If more than, say, 2,000 requests for this bank are waiting, we no longer ask it and tell the customer at once that cards of this bank do not work at the moment, and offer another way to pay. The chapter on resilience calls the first measure a bulkhead and the second one a circuit breaker.</p>
<h3>Payments without an end</h3>
<p>After each such day there are rows in the state started. A worker, our porter, picks up those that are older than two minutes and asks the bank about each one, with the key. If it says done, we write the entries. If it says that it has never heard of it, we may send the wish once more or close it as failed. If it does not answer, the worker waits longer each time. After a day a person looks at it. The point is that each state of a payment has somebody who moves it on. When you draw the states in an interview, write beside each one who does this. A state without such a name is a place where money gets stuck.</p>
{cfg('who moves each state on', """state       who moves it on                                         after
started     the request itself, then the worker that asks the bank    2 minutes
reserved    the shop (take or release), then a job that releases      7 days
done        nobody, this is an end                                    a refund is a new payment
failed      nobody, this is an end                                    a new try is a new payment
disputed    a person in support                                       5 working days""", None, 'text')}
<h3>The ledger loses its machine</h3>
<p>The database has a second server that confirms each write before we say yes, so no confirmed entry is lost when the first one dies. During the change, perhaps thirty seconds, nobody can pay. The app says so and keeps the key, and the next attempt with the same key is safe, whatever happened to the first. You see how the parts help each other. The key was made for cellars without a network and also covers the change of a database.</p>
<h3>A wrong program books wrong numbers</h3>
<p>On Tuesday a new version calculates the fee with 20 percent instead of 2, for eleven minutes. All transfers add up to zero, all keys work, and the money is still wrong. No rule of the database can see it. What helps is that the entries stay and carry a note with the version of the program. We can find all of them with one question and write a correcting transfer for each. Two further guards would have made the harm smaller: a new version first gets one percent of the payments, and an alarm compares the income from fees with the same hour of the week before.</p>
{field('the numbers that somebody looks at', [
    ['The sum over all accounts', 'Must be 0. If not, stop everything that writes, and find the first transfer that does not add up'],
    ['Payments in the state started, and the age of the oldest', 'Rises before customers call. Usually it is one bank'],
    ['Share of payments that a bank refuses', 'If it jumps from 5 to 30 percent, either the bank or our last version has a problem'],
    ['Accounts for money on its way that are not empty', 'Each amount has a transfer that got stuck'],
    ['Differences from the evening comparison', 'Watch the number and the age']])}
<h3>Three questions with weak and strong answers</h3>
<p><b>Why not use an eventually consistent database, it scales better.</b> A weak answer is that money needs strong consistency, full stop. A strong answer separates. The decision whether Asha may spend 450 needs the newest balance, so it happens in one place, and that is a question of her wallet alone. It scales, because wallets can be spread over many machines. The list of her payments, the statistics of the shop and the search may lag behind by seconds. And between two companies there is no strong consistency at all. There we live with the state started, with keys and with the evening comparison.</p>
<p><b>How would you move money between two databases.</b> A weak answer says two phase commit, or a distributed transaction, and stops there. A strong answer knows it and names its cost: while the coordinator is silent, both sides hold their locks. For payments the account on the way is calmer. The first database gives and notes the task in one transaction, the second takes as soon as the task arrives, and the number of the transfer protects against repetition. For a second or two the money is visibly on its way. If the second wallet is closed, a transfer in the opposite direction brings the money back.</p>
<p><b>Your exchange runs on one thread. What if it is not enough.</b> A weak answer adds threads and locks to the engine. A strong answer first measures what the thread does and moves out all that is not matching: reading messages, checking members, writing for the public. Then it splits by share, because orders for different companies have no common order to keep. The first moment of the day is the hardest, so I would test with a recorded log of the worst day, played at three times the speed. The log that we keep anyway is the best test data one can have.</p>
<h3>What the levels add</h3>
<p>A beginner builds two writes and learns to join them. With some experience come keys and states. A senior engineer thinks from the open cases: who finds them, who moves them on, how old the oldest may become. A staff engineer looks beyond the own system. Which banks do we depend on, what do we do if one is down for a day, which rules of the authorities apply, who may write a correcting entry and who must approve it. The best sentence that I can recommend at this level is: we assume that we make mistakes, and we build so that we find each one within a day.</p>
{ladder('When you give a friend a coin, you have one less and he has one more. We write down both. If the numbers do not fit in the evening, we know that somebody has made a mistake.',
 'Book each movement as lines that add up to zero, inside one transaction, and never change a line. Send a key with each payment, so that a repeated message is recognised. Compare with the bank each evening.',
 'Inside one database use transactions, constraints and an append only ledger. Across companies use a stored intention, keys that are passed on, states with an owner, and reconciliation. For an exchange, order the input in a replicated log and run a deterministic engine on it.',
 'Exactly once effects over an unreliable channel are impossible to guarantee by messages alone, but idempotent operations with stable identifiers give the same visible result. Clearing accounts turn missing steps into a nonzero invariant. State machine replication reduces agreement on state to agreement on the order of inputs.', title='Money that adds up, at four depths')}
<h3>The last four minutes</h3>
<p>Say it calmly. A wallet is an account in a ledger with two sides, on Postgres, with a second server that confirms. Each wish carries a key from the phone to the bank. A payment has states, and a worker moves on what got stuck. In the evening we compare every line with the bank. The load of 2,300 per second is spread by wallet. The weak point is the other company, because we see only its answers, and sometimes not even these. If the task is an exchange, the picture turns around: the order becomes the most important thing, so a numbered log leads, and one thread follows it.</p>
{see('system-design', 'sd-resilience', 'Resilience', 'Timeouts, limits for each partner, and circuit breakers.')}
''', kw=['failure modes', 'circuit breaker', 'bulkhead', 'stuck payments', 'interview questions', 'two phase commit', 'saga', 'correcting entry'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Ledger</b>: each transfer is several lines that add up to zero. All in one transaction, and no line is ever changed.',
    '<b>One sum</b>: the total over all accounts never moves. It checks millions of payments with a single number.',
    '<b>Key</b>: one wish has one key, from the phone to the bank. Write the intention down before you act.',
    '<b>Open is a state</b>: after a lost answer nobody knows the end. Say so, and give each state somebody who moves it on.',
    '<b>Comparison</b>: each evening line by line against the bank. Accounts for money on its way must become empty again.',
    '<b>Exchange</b>: best price first, then the earlier number. A sequencer numbers, copies are written, and one deterministic thread calculates.'],
    'Next: Video streaming and file sync, where the data is large and the truth is a small list.')}
{files('Two tasks: a ledger that refuses wrong transfers, and a buyer who eats through an order book.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does double entry mean?', ['Each payment is sent twice for safety', 'Each transfer has lines that add up to zero, what one account gives another one gets', 'Each balance is stored on two servers', 'Two people must approve a payment'], 1, 'Two bowls and one bean.', 'The two sides of the same movement are both written, so a missing half shows itself in the sum. Copies on two servers protect against a dead machine and say nothing about a wrong booking. Sending twice is exactly what we want to avoid.')
K.quiz('e', 'Why is the amount sent as 45000 and not as 450.00?', ['Whole numbers of the smallest coin have no rounding errors', 'It is shorter', 'Banks do not know the decimal point', 'To hide the amount'], 0, 'Try to write one tenth in binary.', 'Floating point numbers cannot store many decimal fractions exactly, and over millions of lines the errors add up. Whole paise are exact. The length of the text plays no role.')
K.quiz('e', 'A transfer was booked by mistake. What do you do?', ['Delete its lines', 'Change the amount to zero', 'Write a new transfer with the opposite signs', 'Correct the balance by hand'], 2, 'An accountant does not own a rubber.', 'The mistake and its correction both stay visible, and the sum stays right at every moment. Deleting or changing lines makes the book worthless as proof. Changing only the balance leaves a number that no entry explains.')
K.quiz('m', 'The phone gets no answer to a payment. What does it know?', ['The payment failed', 'The payment went through', 'Nothing, both are possible', 'The bank is closed'], 2, 'Three places where the line can break.', 'The message may have been lost on the way there, and the answer may have been lost on the way back. From outside both look the same. So the phone repeats with the same key, and the server finds out which one it was.')
K.quiz('m', 'When must the key of a payment be stored in our database?', ['After the bank has said yes', 'Before we ask the bank', 'When the customer opens the next page', 'In the evening'], 1, 'Think of a crash at the worst moment.', 'If the server dies after the yes of the bank, only a row that was written before tells us that something was going on. Storing it afterwards leaves a gap in which money is gone without a trace.')
K.quiz('m', 'A request comes with a known key and another amount. What is the right answer?', ['The stored answer of the first request', 'Charge the new amount', 'An error, because the key belongs to another wish', 'Charge the difference'], 2, 'Same key means same wish.', 'Returning the old answer would make the caller believe that the new amount was paid. Charging would break the promise that a key pays once. The caller has a bug and should hear about it.')
K.quiz('m', 'In the book wait sellers with 100 (arrived second) and 101 (arrived first). A buyer accepts up to 101. Who sells first?', ['The one with 101, since he came first', 'The one with 100, since price comes before time', 'Both half', 'Nobody'], 1, 'Price first, then time.', 'Time decides only among equal prices. The buyer gets the cheaper offer first and goes on to 101 if he needs more. If time came first, nobody would have a reason to offer a better price.')
K.quiz('m', 'All transfers add up to zero, and the comparison with the bank still shows differences. How can this be?', ['The database is broken', 'The rule checks our own lines among themselves, and the bank has its own book', 'Double entry does not work', 'The sum must be calculated twice'], 1, 'The till and the paper roll.', 'Our ledger can be perfect in itself and still contain a payment that the bank never made. Only a comparison with the other book finds this. The rule catches lost halves, not wrong beliefs about the world outside.')
K.quiz('h', 'Each of 2,300 payments per second raises the balance of the account fees. A lock lasts 5 ms. What helps most simply?', ['Write only the entry, and let a job add up the balance once a minute', 'A larger machine', 'Leave out the entry', 'Lock the whole table'], 0, 'Nobody is told no because of this balance.', 'Without a change of the common row no payment waits for another one. The entries are complete, so the balance can be calculated later. A larger machine does not change the limit of 200 per second for one row. Without the entry the transfer would not add up.')
K.quiz('h', 'Two copies of a matching engine run the same program and end in different states. What is the most likely cause?', ['One machine is slower', 'They got the messages in different order, or the program looks at a clock', 'One has more memory', 'The network is encrypted'], 1, 'Two cooks and strips of paper.', 'Same start, same input, same order and no chance inside give the same end. A slower machine only arrives later at the same state. So look for a missing number in the input or for something in the program that differs by itself.')
K.quiz('h', 'Why can one thread be faster than eight with locks in a matching engine?', ['One thread uses more memory', 'All orders for a share must be handled in order anyway, so eight threads would mostly wait for each other', 'Threads are slow in every program', 'It skips the checks'], 1, 'What is the work, and what is the waiting.', 'Matching one order is a tiny calculation in memory. Passing a lock from thread to thread costs more than the calculation itself. For work that is independent, such as reading messages from many members, several threads are still right.')
K.quiz('x', 'Asha and Bela live on two databases. After a transfer the account on the way stands at +300 for an hour. What does this mean?', ['300 rupees are lost', 'The first half is booked, the second has not arrived, and the entries say which transfer it is', 'Bela has got the money twice', 'The rule of zero is broken'], 1, 'What should be empty and is not.', 'Each half adds up to zero in its own database, so no rule is broken and no money is lost. The task to book the second half got stuck. If Bela had been paid twice, the account would stand below zero.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A teapot costs 600 rupees, and we keep 2 percent. How many rupees does the shop get?', '588', 'First the fee, then the rest.', ['Fee: 600 × 0.02 = 12.', 'Shop: 600 − 12.', eq('588 rupees, and −600 + 588 + 12 = 0')], check=588)
K.calc('e', '43.2 million payments are made in a day of 86,400 seconds. How many per second is that on average?', '500', 'Divide.', ['43,200,000 ÷ 86,400.', '432,000 ÷ 864.', eq('500 payments per second')], check=500)
K.calc('m', 'A payment writes 4 entries of 250 bytes. There are 30 million payments a day. How many gigabytes per day are written?', '30', 'Bytes for one payment first.', ['4 × 250 = 1,000 bytes for each payment.', '30,000,000 × 1,000 = 30,000,000,000 bytes.', eq('30 GB per day')], check=30)
K.calc('m', 'Sellers offer 10 shares at 50, 20 at 51 and 30 at 52. Somebody buys 40 shares and accepts up to 52. What does he pay in total?', '2040', 'Best price first.', ['10 × 50 = 500.', '20 × 51 = 1,020.', '10 × 52 = 520.', eq('500 + 1,020 + 520 = 2,040')], check=2040)
K.calc('m', 'A bank normally answers in 2 seconds and today in 30. We send it 200 payments per second. How many wait at the same time today?', '6000', 'Little&rsquo;s law: arrivals per second times time inside.', ['On a normal day: 200 × 2 = 400.', 'Today: 200 × 30.', eq('6,000 waiting payments')], check=6000)
K.calc('h', 'A log holds 900 million messages. A new machine replays 1.5 million per second. How many seconds does it need without a snapshot?', '600', 'Messages divided by speed.', ['900,000,000 ÷ 1,500,000.', '9,000 ÷ 15.', eq('600 seconds, so 10 minutes in which it cannot take over')], check=600)
K.calc('h', 'One payment in 500,000 loses its answer. There are 25 million payments a day, and people press again in 40 percent of these cases. Without keys, how many customers pay twice each day?', '20', 'First the lost answers, then those who press again.', ['25,000,000 ÷ 500,000 = 50 lost answers.', '50 × 0.4.', eq('20 customers a day, 7,300 a year')], check=20)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('post', 'm', 'A ledger that says no',
         '<p>Write <code>post(accounts, transfers)</code>. accounts is a dictionary from name to balance in paise. transfers is a list of dictionaries from name to amount, plus for getting and minus for giving. Carry them out one after the other. Refuse a transfer completely if its amounts do not add up to zero, or if any account other than "bank" would fall below zero. Return a pair: the new balances, and the list of the places of the refused transfers, beginning with 1. Do not change the dictionary that you were given.</p>',
         '''
def post(accounts, transfers):
    # your code here
    return dict(accounts), []
''', [('post({"bank": 0, "asha": 0}, [{"bank": -500, "asha": 500}])', ({'bank': -500, 'asha': 500}, [])), ('post({"asha": 100, "shop": 0, "fees": 0}, [{"asha": -100, "shop": 98, "fees": 2}, {"asha": -1, "shop": 1}])', ({'asha': 0, 'shop': 98, 'fees': 2}, [2])), ('post({"asha": 100, "shop": 0}, [{"asha": -50, "shop": 49}, {"asha": -60, "shop": 60}])', ({'asha': 40, 'shop': 60}, [1]))],
         '''
def post(accounts, transfers):
    now, refused = dict(accounts), []
    for place, lines in enumerate(transfers, 1):
        after = {name: now[name] + amount for name, amount in lines.items()}
        if sum(lines.values()) != 0 or any(b < 0 for name, b in after.items() if name != "bank"):
            refused.append(place)
        else:
            now.update(after)
    return now, refused
''', 'Calculate the new balances aside, check both rules, and only then take them over.', '<p>Working aside first is what a transaction does for you. Whoever changes the accounts line by line and finds the problem at the second line has to undo the first one. In the third test the first transfer loses one paisa on the way and is refused, so Asha still has 100 for the second one.</p>')
K.assign('buy', 'm', 'Eat through the order book',
         '<p>Write <code>buy(sells, shares, limit)</code>. sells is a list of <code>(price, number, shares)</code> in any order, where number is the place in the line of arrival. Somebody wants to buy the given number of shares and pays at most limit for each. Return the list of trades as <code>(number, shares, price)</code> in the order in which they happen: best price first, then the smaller number.</p>',
         '''
def buy(sells, shares, limit):
    # your code here
    return []
''', [('buy([(102, 1, 5), (101, 2, 3), (101, 3, 4)], 5, 101)', [(2, 3, 101), (3, 2, 101)]), ('buy([(103, 1, 4), (101, 2, 3), (102, 3, 5)], 10, 103)', [(2, 3, 101), (3, 5, 102), (1, 2, 103)]), ('buy([(105, 1, 5), (104, 2, 2)], 6, 100)', [])],
         '''
def buy(sells, shares, limit):
    trades = []
    for price, number, offered in sorted(sells):
        if price > limit or shares == 0:
            break
        n = min(shares, offered)
        trades.append((number, n, price))
        shares -= n
    return trades
''', 'Pairs are sorted by their first part, and by the second one if the first parts are equal.', '<p>Because each offer begins with the price and goes on with the number, plain sorting already is the rule of price and time. The first two tests are the examples from the animation. For the side of the buyers you would have to sort by the highest price and still by the smallest number, so a plain reversed sort would be wrong there.</p>')

K.must('Double entry', 'All lines of a transfer add up to zero, in one transaction. Never change a line, write a correcting transfer.')
K.must('Whole numbers', 'Money is stored in the smallest coin as a whole number.')
K.must('Idempotency key', 'One key for one wish, made by the customer&rsquo;s side, stored before acting, handed on to the bank.')
K.must('Open state', 'No answer does not mean failed. Keep the state started, and let a worker ask.')
K.must('Reconciliation', 'Compare line by line with the other company each day. Accounts for money on its way must return to zero.')
K.must('Sequencer', 'Number the input, copy it, then calculate with one deterministic thread. Snapshot plus log gives the state again.')

T = K.topic(
    slug='sd-case-money', topic='sd-case-money', step=(1, 'Case studies: products people use', 'sd-i1', 'Eight products designed from the first question to the last failure.', 'Advanced to staff'),
    title='Design payments, a wallet and a stock exchange', short='Payments and exchange', badge='8.7', minutes=160,
    lead='You press Pay, the wheel turns, and an error appears. Nobody knows yet whether the money is gone. You build a ledger in a real Postgres that refuses money from nowhere, let a server die right after the bank has said yes and still charge only once, compare two books line by line, and then build the heart of a stock exchange, where the order of arrival decides who gets what.',
    desc='design a payment system, design a digital wallet, double entry ledger, idempotency key, double charge, reconciliation, clearing account, authorization and capture, design a stock exchange, matching engine, order book, price time priority, sequencer, event sourcing, LMAX',
    summary='Payments, wallet and exchange: a ledger that adds up, one charge for one wish, the evening comparison with the bank, and an order book fed by a numbered log.',
    keywords=['payment system', 'digital wallet', 'ledger', 'idempotency', 'reconciliation', 'stock exchange', 'order book', 'matching engine'],
    recap='<p>Write both halves together, give each wish a key, and compare the books each evening. Where order matters, number the input first.</p>',
    added='2026-12-25')
