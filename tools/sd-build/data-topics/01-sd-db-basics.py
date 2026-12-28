# Data and storage 3.1: database basics for design, for someone who has never used a database. Every program runs on a
# real Postgres 16. Checked against the PostgreSQL 16 documentation sources (storage.sgml: pages of usually 8 kB;
# perform.sgml: EXPLAIN, estimates come from ANALYZE samples; config.sgml: seq_page_cost 1.0, cpu_tuple_cost 0.01,
# random_page_cost 4.0; mvcc.sgml: Read Committed is the default, SQLSTATE 40001 "could not serialize access due to
# concurrent update"), E. F. Codd, "A Relational Model of Data for Large Shared Data Banks", CACM 13(6), June 1970
# (primary key, foreign key, normalization), Haerder and Reuter, "Principles of Transaction-Oriented Database
# Recovery", ACM Computing Surveys 15(4), December 1983 (atomicity, consistency, isolation, durability), the two
# 37signals posts on the Basecamp outage of 8 November 2018 (integer key ran out at 2,147,483,647, almost five hours
# read only) and Clerk's postmortem of 19 February 2026 (an automatic ANALYZE sampled only NULLs, the plan flipped,
# about 90 minutes). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, pg, story, field, cfg, setup, lab

chapter('sd-db-basics')
K = Kit()

K.code('pairs', r'''
# Two ways to join. The nested loop compares every pair. The hash join builds a small phone book first.
customers = [(1, "Asha"), (2, "Bilal"), (3, "Chen"), (4, "Dina")]
orders = [(101, 1), (102, 1), (103, 2), (104, 4), (105, 2), (106, 1)]

looks = 0
nested = []
for order_id, customer_id in orders:
    for cid, name in customers:
        looks += 1
        if cid == customer_id:
            nested.append((order_id, name))
print("nested loop:", nested)
print("  comparisons:", looks)

phone_book = {}                              # customer id -> name
for cid, name in customers:
    phone_book[cid] = name
hashed = [(order_id, phone_book[customer_id]) for order_id, customer_id in orders]
print("hash join gives the same result:", hashed == nested)
print("  rows touched:", len(customers) + len(orders))

big_c, big_o = 10_000, 200_000
print(f"with {big_c:,} customers and {big_o:,} orders: {big_c * big_o:,} comparisons against {big_c + big_o:,} rows touched")
''')

K.code('levels', r'''
# How many pages must be read to find one row? A scan reads the whole table, an index one page per level.
rows_per_page = 110          # rows of our customer table that fit into one page of 8 KB
fan_out = 200                # entries that fit into one page of the index

print("        rows   pages in a scan   index levels   pages with the index")
for rows in (1_000, 1_000_000, 1_000_000_000):
    scan = -(-rows // rows_per_page)          # divide and round up
    levels, reach = 1, fan_out
    while reach < rows:                       # every level multiplies the reach by the fan out
        reach *= fan_out
        levels += 1
    print(f"{rows:12,d} {scan:17,d} {levels:14d} {levels + 1:22d}")
''')

K.code('orders_of_events', r'''
# Two buyers, each with two steps: read the number of seats, then write the number minus one.
# We try every possible order of the four steps and look at what is left of 10 seats.
from itertools import permutations

steps = ["A reads", "A writes", "B reads", "B writes"]
good = bad = 0
for order in permutations(steps):
    if order.index("A reads") > order.index("A writes") or order.index("B reads") > order.index("B writes"):
        continue                              # a buyer always reads before writing
    seats, seen = 10, {}
    for step in order:
        who, what = step.split()
        if what == "reads":
            seen[who] = seats
        else:
            seats = seen[who] - 1
    good, bad = good + (seats == 8), bad + (seats != 8)
    print(", ".join(order), "->", seats, "left", "" if seats == 8 else "(wrong)")
print("right:", good, " wrong:", bad)
''')

SHARED_FILE = r'''
# Two shop assistants sell the same book at the same moment, five times. First the stock is a number in a file,
# then it is a row in Postgres.
import json
import os
import tempfile
import threading

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
path = os.path.join(tempfile.mkdtemp(), "stock.json")
both_have_read = threading.Barrier(2)          # makes the two assistants act at the same moment


def sell_from_file():
    for _ in range(5):
        both_have_read.wait()
        stock = json.load(open(path))["stock"]          # read the file
        both_have_read.wait()
        with open(path + str(threading.get_ident()), "w") as f:
            json.dump({"stock": stock - 1}, f)
        os.replace(f.name, path)                        # write the new number back


def sell_from_database():
    with psycopg.connect(DSN, autocommit=True) as db:
        for _ in range(5):
            both_have_read.wait()
            db.execute("UPDATE book SET stock = stock - 1 WHERE title = 'Dune'")


def two_assistants(job):
    people = [threading.Thread(target=job) for _ in range(2)]
    for p in people:
        p.start()
    for p in people:
        p.join()


json.dump({"stock": 100}, open(path, "w"))
two_assistants(sell_from_file)
print("file:     10 books sold, stock went from 100 to", json.load(open(path))["stock"])

with psycopg.connect(DSN, autocommit=True) as db:
    db.execute("CREATE TABLE book (title text, stock integer)")
    db.execute("INSERT INTO book VALUES ('Dune', 100)")
    two_assistants(sell_from_database)
    print("Postgres: 10 books sold, stock went from 100 to", db.execute("SELECT stock FROM book").fetchone()[0])
'''

FIRST = r'''
-- A table is a name, a list of columns and a type for each column.
CREATE TABLE book (
    title     text,
    price     integer,          -- in rupees
    published date
);
INSERT INTO book (title, price, published) VALUES
    ('Dune',           450, '1965-08-01'),
    ('Emma',           250, '1815-12-23'),
    ('The Hobbit',     390, '1937-09-21'),
    ('Things Fall Apart', 320, '1958-06-17');

-- Which books cost less than 400 rupees, the cheapest first?
SELECT title, price FROM book WHERE price < 400 ORDER BY price;

-- How many books are there, and what is the average price?
SELECT count(*) AS books, round(avg(price), 1) AS average_price FROM book;

-- Change one row, then look at it.
UPDATE book SET price = 420 WHERE title = 'Dune';
SELECT * FROM book WHERE title = 'Dune';
'''

RULES = r'''
# The database refuses rows that break the rules of the tables. We try one good order and four bad ones.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("""
    CREATE TABLE customer (
        id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        name  text NOT NULL,
        email text NOT NULL UNIQUE
    )""")
db.execute("""
    CREATE TABLE orders (
        id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        customer_id bigint NOT NULL REFERENCES customer (id),
        amount      integer NOT NULL CHECK (amount > 0)
    )""")
db.execute("INSERT INTO customer (name, email) VALUES ('Asha', 'asha@shop.example')")

tries = [
    ("a normal order",            "INSERT INTO orders (customer_id, amount) VALUES (1, 450)"),
    ("same email again",          "INSERT INTO customer (name, email) VALUES ('Asha K', 'asha@shop.example')"),
    ("order of nobody",           "INSERT INTO orders (customer_id, amount) VALUES (77, 450)"),
    ("negative amount",           "INSERT INTO orders (customer_id, amount) VALUES (1, -5)"),
    ("delete a buyer in use",     "DELETE FROM customer WHERE id = 1"),
]
for name, sql in tries:
    try:
        db.execute(sql)
        print(f"{name:22s} accepted")
    except psycopg.Error as e:
        print(f"{name:22s} refused  {e.sqlstate}  {e.diag.message_primary}")
print("customers:", db.execute("SELECT count(*) FROM customer").fetchone()[0],
      " orders:", db.execute("SELECT count(*) FROM orders").fetchone()[0])
'''

JOINS = r'''
CREATE TABLE customer (id bigint PRIMARY KEY, name text NOT NULL);
CREATE TABLE book     (id bigint PRIMARY KEY, title text NOT NULL, price integer NOT NULL);
CREATE TABLE orders   (id bigint PRIMARY KEY, customer_id bigint NOT NULL REFERENCES customer);
CREATE TABLE order_item (
    order_id bigint  NOT NULL REFERENCES orders,
    book_id  bigint  NOT NULL REFERENCES book,
    copies   integer NOT NULL,
    PRIMARY KEY (order_id, book_id)
);
INSERT INTO customer VALUES (1, 'Asha'), (2, 'Bilal'), (3, 'Chen');
INSERT INTO book     VALUES (10, 'Dune', 450), (11, 'Emma', 250), (12, 'The Hobbit', 390);
INSERT INTO orders   VALUES (100, 1), (101, 1), (102, 2);
INSERT INTO order_item VALUES (100, 10, 1), (100, 11, 2), (101, 12, 1), (102, 10, 1);

-- 1. Who placed each order? One join.
SELECT o.id AS order_id, c.name
FROM orders o JOIN customer c ON c.id = o.customer_id ORDER BY o.id;

-- 2. What is inside each order? Three joins.
SELECT o.id AS order_id, c.name, b.title, i.copies, i.copies * b.price AS amount
FROM orders o
JOIN customer   c ON c.id = o.customer_id
JOIN order_item i ON i.order_id = o.id
JOIN book       b ON b.id = i.book_id
ORDER BY o.id, b.title;

-- 3. How many orders has each customer placed? A LEFT JOIN keeps customers without any.
SELECT c.name, count(o.id) AS orders
FROM customer c LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.name ORDER BY c.name;
'''

FIND_ONE = r'''
# Find one customer among a million, first without an index on the email, then with one.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("SET max_parallel_workers_per_gather = 0")       # one worker, so the plan is easy to read
db.execute("CREATE TABLE customer (id bigint PRIMARY KEY, email text NOT NULL, city text NOT NULL)")
db.execute("""INSERT INTO customer
              SELECT n, 'user' || n || '@shop.example', 'city ' || n % 500 FROM generate_series(1, 1000000) AS n""")
db.execute("VACUUM ANALYZE customer")


def pages_read(sql):
    plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql).fetchone()[0][0]["Plan"]
    return plan["Node Type"], plan["Shared Hit Blocks"] + plan["Shared Read Blocks"]


def table_pages(name):
    return db.execute("SELECT pg_relation_size(%s) / 8192", (name,)).fetchone()[0]


QUERY = "SELECT * FROM customer WHERE email = 'user777777@shop.example'"
print(f"the table has 1,000,000 rows in {table_pages('customer'):,} pages of 8 KB")
print("without an index:  %s, %s pages read" % (pages_read(QUERY)[0], f"{pages_read(QUERY)[1]:,}"))

db.execute("CREATE UNIQUE INDEX customer_email ON customer (email)")
print("with an index:     %s, %s pages read" % pages_read(QUERY))

db.execute("CREATE EXTENSION pageinspect")                  # lets us look inside the index
root, level = db.execute("SELECT root, level FROM bt_metap('customer_email')").fetchone()
print(f"the index has {table_pages('customer_email'):,} pages in {level + 1} levels")
print("entries in the root page:", db.execute("SELECT count(*) FROM bt_page_items('customer_email', %s)", (root,)).fetchone()[0])
for sql in ("SELECT * FROM customer WHERE email LIKE '%777777%'", "SELECT * FROM customer WHERE upper(email) = 'USER777777@SHOP.EXAMPLE'"):
    print("cannot use it:", sql.split("WHERE ")[1][:28], "->", pages_read(sql)[0])
'''

PLANS = r'''
SET max_parallel_workers_per_gather = 0;
CREATE TABLE customer (id bigint PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (id bigint PRIMARY KEY, customer_id bigint NOT NULL REFERENCES customer, status text NOT NULL, amount integer NOT NULL);
INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 10000) AS n;
INSERT INTO orders SELECT n, n * 7919 % 10000 + 1, CASE WHEN n % 100 = 0 THEN 'open' ELSE 'paid' END, n % 900 + 100
FROM generate_series(1, 200000) AS n;
CREATE INDEX orders_customer ON orders (customer_id);
VACUUM ANALYZE customer;
VACUUM ANALYZE orders;

-- Plan 1: one order by its key.
EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF) SELECT * FROM orders WHERE id = 4242;

-- Plan 2: almost every row matches.
EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF) SELECT * FROM orders WHERE status = 'paid';

-- Plan 3: the orders of one customer, with the name.
EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF)
SELECT c.name, o.amount FROM orders o JOIN customer c ON c.id = o.customer_id
WHERE o.customer_id = 77;

-- Plan 4: total per customer over the whole table.
EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF)
SELECT c.name, sum(o.amount) FROM orders o JOIN customer c ON c.id = o.customer_id GROUP BY c.name ORDER BY 2 DESC LIMIT 3;
'''

WRONG_GUESS = r'''
# The planner chooses by estimates. We give it old statistics, look at its guess, then refresh them.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)
db.execute("SET max_parallel_workers_per_gather = 0")
db.execute("CREATE TABLE customer (id bigint PRIMARY KEY, name text)")
db.execute("INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 50000) AS n")
db.execute("CREATE TABLE job (id bigint PRIMARY KEY, customer_id bigint, state text) WITH (autovacuum_enabled = false)")
db.execute("CREATE INDEX job_state ON job (state)")
db.execute("INSERT INTO job SELECT n, n % 50000 + 1, 'done' FROM generate_series(1, 200000) AS n")
db.execute("ANALYZE customer")
db.execute("ANALYZE job")                                   # statistics: every job is done
db.execute("UPDATE job SET state = 'waiting' WHERE id <= 60000")      # then the world changes

QUERY = "SELECT count(c.name) FROM job j JOIN customer c ON c.id = j.customer_id WHERE j.state = 'waiting'"


def walk(node, depth=0):
    pages = node["Shared Hit Blocks"] + node["Shared Read Blocks"]
    name = node["Node Type"] + (" on " + node["Relation Name"] if "Relation Name" in node else "")
    if depth:
        print(f"  {'  ' * depth}{name:<{34 - 2 * depth}s} guessed {node['Plan Rows']:>6,} rows, got {node['Actual Rows'] * node['Actual Loops']:>6,}, pages {pages:>7,}")
    for child in node.get("Plans", []):
        walk(child, depth + 1)


for label in ("old statistics", "after ANALYZE job"):
    print(label)
    walk(db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + QUERY).fetchone()[0][0]["Plan"])
    db.execute("ANALYZE job")
'''

TRANSFER = r'''
# Move 500 rupees from Asha to Bilal while the program fails in the middle, without and with a transaction.
import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)                  # autocommit: every statement is saved at once
other = psycopg.connect(DSN, autocommit=True)               # somebody else, looking at the same table
db.execute("CREATE TABLE account (owner text PRIMARY KEY, balance integer NOT NULL CHECK (balance >= 0))")


def fill():
    db.execute("DELETE FROM account")
    db.execute("INSERT INTO account VALUES ('Asha', 2000), ('Bilal', 300)")


def show(who, label):
    rows = dict(who.execute("SELECT owner, balance FROM account ORDER BY owner").fetchall())
    print(f"  {label:32s} {rows}  total {sum(rows.values())}")


def transfer(amount, crash):
    db.execute("UPDATE account SET balance = balance - %s WHERE owner = 'Asha'", (amount,))
    show(other, "another user sees in the middle")
    if crash:
        raise RuntimeError("the program stopped here")
    db.execute("UPDATE account SET balance = balance + %s WHERE owner = 'Bilal'", (amount,))


print("without a transaction")
fill()
try:
    transfer(500, crash=True)
except RuntimeError as e:
    print("  error:", e)
show(other, "afterwards")

print("with a transaction")
fill()
try:
    with db.transaction():                                  # BEGIN ... then COMMIT, or ROLLBACK on an error
        transfer(500, crash=True)
except RuntimeError as e:
    print("  error:", e)
show(other, "afterwards")

print("with a transaction and no failure")
with db.transaction():
    transfer(500, crash=False)
show(other, "afterwards")

print("a transfer that breaks a rule")
try:
    with db.transaction():
        transfer(9000, crash=False)
except psycopg.Error as e:
    print("  refused:", e.diag.message_primary)
show(other, "afterwards")
'''

TWO = r'''
# Two people buy the last concert seats at the same moment. Four ways to write the same purchase.
import os
import threading

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE show (id integer PRIMARY KEY, seats integer NOT NULL)")
db.execute("INSERT INTO show VALUES (1, 10)")


def read_then_write(c, meet):
    seats = c.execute("SELECT seats FROM show WHERE id = 1").fetchone()[0]
    meet()                                                  # both have read the same number now
    c.execute("UPDATE show SET seats = %s WHERE id = 1", (seats - 1,))


def lock_first(c, meet):
    meet()
    seats = c.execute("SELECT seats FROM show WHERE id = 1 FOR UPDATE").fetchone()[0]
    c.execute("UPDATE show SET seats = %s WHERE id = 1", (seats - 1,))


def one_statement(c, meet):
    meet()
    c.execute("UPDATE show SET seats = seats - 1 WHERE id = 1")


def buy(style, level, barrier, notes):
    with psycopg.connect(DSN) as c:
        c.isolation_level = level
        met = []

        def meet():
            if not met:
                met.append(barrier.wait(timeout=10))
        for attempt in (1, 2, 3):
            try:
                with c.transaction():
                    style(c, meet)
                return
            except psycopg.errors.SerializationFailure as e:
                notes.append(f"{e.sqlstate} {e.diag.message_primary}, so it tries again")


READ_COMMITTED, REPEATABLE_READ = psycopg.IsolationLevel.READ_COMMITTED, psycopg.IsolationLevel.REPEATABLE_READ
for label, style, level in (("read, then write", read_then_write, READ_COMMITTED),
                            ("read with FOR UPDATE", lock_first, READ_COMMITTED),
                            ("one UPDATE statement", one_statement, READ_COMMITTED),
                            ("read, then write, REPEATABLE READ", read_then_write, REPEATABLE_READ)):
    db.execute("UPDATE show SET seats = 10 WHERE id = 1")
    barrier, notes = threading.Barrier(2), []
    buyers = [threading.Thread(target=buy, args=(style, level, barrier, notes)) for _ in range(2)]
    for b in buyers:
        b.start()
    for b in buyers:
        b.join()
    left = db.execute("SELECT seats FROM show WHERE id = 1").fetchone()[0]
    print(f"{label:35s} 2 sold, {left} left   {'correct' if left == 8 else 'ONE SALE WAS LOST'}")
    for n in notes:
        print("    one buyer got", n)
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('table', 'From a notebook to a database', f'''
<h3>The notebook on the counter</h3>
<p>A small bookshop keeps its stock in a notebook. One line for each book: the title, the price and how many copies are on the shelf. When somebody buys a book, the assistant finds the line, crosses out 7 and writes 6. For years this is all the shop needs.</p>
<p>Then the shop grows. There are two assistants now, and both want the notebook at the same time. One of them writes a price into the column for copies. Somebody asks for all books under 400 rupees, and an assistant has to read every page. One evening a cup of tea falls over, and a year of work is gone. No single one of these events is dramatic. Together they are the reason why databases exist.</p>
<p>A database is a program that looks after such a notebook for you. In our picture the notebook is the data, the lines are rows, and the assistants are the programs that use it. The database is a new person who stands between them: a careful clerk. Nobody touches the notebook any more. You tell the clerk what you want, and the clerk finds it, changes it, keeps two people from getting in each other's way, and carries a copy to a safe place each evening. The comparison stops being true at speed. A clerk serves one person at a time, and a database serves thousands of requests per second and does many of them side by side.</p>
<h3>What goes wrong with a plain file</h3>
<p>You already know how to write a file from a program, so it is fair to ask why the shop does not simply use one. Let us try it with numbers. The file says that 100 copies of Dune are in stock. Two assistants each sell one copy in the same second. Both programs open the file and read 100. Both calculate 100 − 1. Both write 99. Two books left the shop, and the file believes in one.</p>
<p>Nobody made an error in arithmetic. Each program was correct on its own. The trouble lies between them, because reading and writing are two separate moments and somebody else can act in the gap. To close the gap you would have to invent a rule for who may touch the file when. Then you would need a way to find one line without reading all of them, a check that a price is really a number, and a plan for the power cut in the middle of writing. After some months you would have written a poor database.</p>
<p>The next program shows the gap for real. Two threads, which are two lines of work inside one program, play the assistants. A barrier makes them read at the same moment, so that the accident happens every time and not only on a busy Saturday. Then the same ten sales go to a real database.</p>
{real('shared_file', SHARED_FILE, {12: 'A barrier is a meeting point. Both threads must arrive before either goes on.', 18: 'Read the whole file and pick the number out of it.', 22: 'Write the new number. Whoever writes last wins, and the other sale disappears.', 29: 'We send the change itself, minus one, and not a number that we calculated.', 47: 'The same two assistants, the same ten sales, now through the database.'}, needs=('pg',), why='It opens two connections to a Postgres server.')}
<p>Ten books were sold in both runs. The file went from 100 to 95, so five sales disappeared without any error message. That is the worst kind of fault, one that nobody notices until the shelf is counted. In Postgres the number went from 100 to 90, which is right. Look at the UPDATE statement in the program for the reason. The program did not fetch a number, think, and send a new number back. It told the database what should happen, minus one, and the database made sure that the two changes were done one after the other. If you remove the barrier, the file version will often look correct, and that is exactly why such faults survive testing.</p>
<h3>A server that answers questions about tables</h3>
<p>Postgres is a server in the sense of the first chapter of this course. It is a program that waits on a port, normally 5432, and other programs send it requests. The requests are written in a language called SQL, which stands for structured query language and is often spoken like sequel. You say in SQL what you want and not how to get it.</p>
<p>The data lives in tables. A table has a name and a fixed list of columns, and each column has a type, for example text, a whole number or a date. Every entry is a row, with one value for each column. That sounds like a spreadsheet, and there are two differences. A column accepts only values of its type, so nobody can write maybe into the price. And the rows have no order of their own. If you want an order, you ask for it in the question.</p>
<p>This idea is older than most of the people who use it. Edgar Codd, a researcher at IBM, described it in June 1970. His first thought was that the users of a large collection of data should not need to know how it is arranged inside the machine. A program should name the things it wants, and the machine should be free to arrange them well. Codd called such a table a relation, and databases of this kind are still called relational.</p>
<h3>Your first four statements</h3>
<p>Four words carry you a long way. CREATE TABLE makes an empty table. INSERT adds rows. SELECT asks a question. UPDATE changes rows that are there already. A fifth, DELETE, removes them. Here they are on a real server. Read each statement, guess the answer, and then look at what the server printed below it.</p>
{pg('first_table', FIRST, {2: 'The definition of the table. After this, every row must have this shape.', 7: 'Four rows in one statement. Text and dates stand in single quotes, numbers do not.', 14: 'WHERE chooses rows, ORDER BY sorts them. Without ORDER BY any order may come back.', 17: 'count and avg look at many rows and return one line.', 20: 'WHERE is important here. Without it, every book would cost 420 rupees.'}, why='It is plain SQL and runs with psql, the command line program that comes with Postgres.')}
<p>The first answer has three lines, because Dune costs 450 and fails the test price &lt; 400. The second answer has a single line, 4 books and an average of 352.5. You can check it by hand: 450 + 250 + 390 + 320 = 1,410, divided by 4 is 352.5. The last answer shows Dune with its new price and its old date. If you leave out the WHERE in the UPDATE, all four books change, and the database does not ask whether you are sure. Many people have learned this on a live system. A good habit is to write the SELECT with the same WHERE first and look at the rows that will be changed.</p>
{wwh('A database is a server program that stores data and answers questions about it. A relational database keeps the data in tables made of rows and typed columns, and it is asked in SQL.',
     'Many programs need the same data at the same time. The database gives them one place that checks every value, finds rows quickly, keeps simultaneous changes apart and survives a crash.',
     'A program opens a connection to the server, usually over TCP, and sends an SQL statement as text. The server works out a way to do it, reads or changes its pages on disk and in memory, and sends rows back.')}
<h3>What lies on the disk</h3>
<p>Under the tables there are files after all, but only the database touches them. Postgres cuts each file into pages of 8 kilobytes. A page is the smallest piece that it reads or writes. If you ask for a row of 60 bytes, the whole page with perhaps a hundred other rows comes with it. Pages that were used recently stay in memory, in an area called shared buffers, so that the disk is not asked again.</p>
<p>Keep the page in mind. Nearly everything about the speed of a database is a question of how many pages must be looked at, and in the lesson on indexes we will count them.</p>
<h3>The price of the clerk</h3>
<p>A database is a further server that must be installed, watched, updated and backed up. Every question travels over a connection, which costs at least a fraction of a millisecond, while reading a variable costs nothing you could notice. For settings that change once a month, a file is fine. For the notes of one person in a phone app, SQLite is a good answer. It is a database in the form of a library, without a server, that lives inside your program. Choose a database server when several programs or many users share data that must stay right.</p>
<p>You notice that a team should have used one by certain sentences. Please do not open the sheet, I am in it. The export of last night is broken again. Which of the three files is the real one.</p>
<h3>A database is more than a big spreadsheet</h3>
<p>People often think that a database is for large data and a spreadsheet for small data. Size is not the point. The shop above had one row, and the file still lost half of its sales. You take a database because of what it promises: values of the right type, answers without reading everything, changes that do not trample on each other, and data that is still there after a crash. The rest of this chapter goes through these promises one by one.</p>
<p>So the first idea is this. A database is one careful clerk between the data and everyone who wants it, and you talk to it in SQL by saying what should be true.</p>
''', kw=['database', 'table', 'row', 'column', 'SQL', 'SELECT', 'INSERT', 'UPDATE', 'Postgres', 'page', 'relational', 'Codd'])

K.lesson('keys', 'Keys, and why data is split into tables', f'''
<h3>Two patients with the same name</h3>
<p>A hospital has two patients called Asha Rao. Both were born in May. If the nurse writes gave medicine to Asha Rao in the book, somebody may be harmed. So every patient gets a wristband with a number at the entrance. The number says nothing about the person. It is not her age or her illness. It has only one quality, and that one is worth a great deal: no other patient has it.</p>
<p>From now on every note carries the number. The laboratory writes 40217 on the blood sample, the kitchen writes 40217 on the meal. When Asha marries and changes her name, the hospital corrects it in one place, on her card, and every sample and every meal still belongs to the right person.</p>
<p>In a database the wristband number is the primary key, the card at the entrance is a row in the table of patients, and the number on the blood sample is a foreign key, which means a reference to a row somewhere else. The picture is weaker in one respect. A nurse could still write a number that belongs to nobody. A database can be told to refuse that.</p>
<h3>The trouble with one wide table</h3>
<p>Beginners usually start with one table that holds everything, because that is how a spreadsheet looks. Here are three orders of our bookshop.</p>
{table(['order', 'customer', 'email', 'book', 'price'], [
    ['100', 'Asha', 'asha@shop.example', 'Dune', '450'],
    ['101', 'Asha', 'asha@shop.example', 'The Hobbit', '390'],
    ['102', 'Bilal', 'bilal@shop.example', 'Dune', '450']])}
<p>It is easy to read, and it hides three traps. Asha gets a new email address. It stands in two rows here, and with a hundred orders it would stand in a hundred. If a program changes 99 of them, the table now claims that she has two addresses, and nobody can say which one is right. That is the first trap, a change that must be made in many places.</p>
<p>The second trap is a new book that nobody has ordered yet. There is no row to put it in, because a row is an order. The third trap is the opposite. If Bilal cancels his order and we delete the row, we also forget that Bilal exists. All three have the same root. The table mixes facts about customers, facts about books and facts about orders. A fact that is stored twice can contradict itself.</p>
<h3>One fact, one place</h3>
<p>So we give every kind of thing its own table. A table of customers with the name and the email. A table of books with the title and the price. A table of orders. Now an order must say who placed it, and here the wristband returns. Each customer gets a number, the primary key, and the order stores only that number.</p>
<p>A small question remains, and it matters in every design. One order can contain several books, and one book appears in many orders. You cannot put a list of books into one column of the order without losing the ability to ask who bought Dune. The way out is a table in the middle, with one row for each pair of an order and a book. Let us call it order_item. It holds the number of the order, the number of the book, and how many copies. Whenever two kinds of things are connected many to many, there is such a table in the middle.</p>
<p>This splitting is called normalization, and the word sounds harder than the thing. For daily work one sentence is enough: every column should say something about the key of its table, and about nothing else. The email says something about a customer, so it does not belong into an order.</p>
<p>There is one honest exception in our example. The price of a book may change next month, and the order of today must keep the price of today. The price at the moment of the sale is a fact about the order, not about the book. So a real shop stores it in order_item as well. That is not a copy of the same fact. It is a different fact with the same number today.</p>
{cfg('the bookshop in four tables', """CREATE TABLE customer (
    id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name  text NOT NULL,
    email text NOT NULL UNIQUE
);
CREATE TABLE book (
    id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title text NOT NULL,
    price integer NOT NULL CHECK (price > 0)
);
CREATE TABLE orders (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id bigint NOT NULL REFERENCES customer (id),
    placed_at   timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE order_item (
    order_id   bigint  NOT NULL REFERENCES orders (id),
    book_id    bigint  NOT NULL REFERENCES book (id),
    copies     integer NOT NULL CHECK (copies > 0),
    unit_price integer NOT NULL,
    PRIMARY KEY (order_id, book_id)
);""", {2: 'The database hands out the numbers itself: 1, 2, 3 and so on. bigint has room for more than nine quintillion of them.', 4: 'UNIQUE: no two customers may share an email address.', 13: 'REFERENCES makes this a foreign key. The customer must exist.', 14: 'A point in time with a time zone. DEFAULT fills it in when the program does not.', 20: 'The price at the moment of the sale, a fact about this order.', 21: 'Two columns together form the key: one row per order and book.'}, lang='sql')}
<h3>Rules that the database enforces</h3>
<p>The words NOT NULL, UNIQUE, CHECK and REFERENCES in this listing are called constraints. Each one is a rule about the data, and the database refuses every change that would break one. NOT NULL says that a value must be given. Null is the special mark for no value at all, which is different from zero and from an empty text.</p>
<p>You could check all of this in your program. The database is still the better place, because there is one of it and there are many programs: the website, the phone app, the nightly import and the colleague who repairs something by hand on a Friday evening. The next program tries one good order and four bad changes, to see which ones pass.</p>
{pg('rules', RULES, {16: 'The table of orders is defined with a reference to the customer.', 22: 'The first try is fine. The next four each break one rule.', 33: 'sqlstate is a code of five characters that programs can test. The message is for people.', 34: 'What is left in the tables at the end.'}, why='It shows the real error codes of Postgres.')}
<p>The good order was accepted and four changes were refused. The code 23505 means that a value which must be unique exists already. The code 23503 appears twice, for an order that belongs to customer 77, whom nobody knows, and for the attempt to delete Asha while an order still points to her. 23514 comes from the CHECK rule against the negative amount. In the last line there is one customer and one order, so nothing of the rejected work was left behind. If you leave out REFERENCES in the table of orders and run the program again, the order of nobody is accepted, and some months later a report will show an amount that belongs to no customer.</p>
<h3>Choosing the key</h3>
<p>An email address is unique as well, so it could serve as the key of a customer. It is called a natural key, because it exists in the world. The trouble is that the world changes. People get new addresses, and then every order would have to be changed too. A number that means nothing, a surrogate key, never needs to change. That is why most tables use one, and add UNIQUE to the email in addition.</p>
<p>The number can come from a counter, as in our example. It is small and it grows steadily, which is friendly to the index, as the chapter on storage engines will show. Its weakness is that only one place can count. If many servers must invent keys without asking each other, long random or time based identifiers are used, the UUIDs. The chapter on time and unique IDs compares them.</p>
<h3>When the numbers ran out</h3>
<p>A counter needs a type that is large enough. In Postgres a plain integer has four bytes and ends at 2,147,483,647. That looks like more than anybody will ever need.</p>
{story('Basecamp runs out of numbers', '8 November 2018', '<p>Basecamp is a tool with which teams organise their projects. It has a table called events that gets a new row for nearly everything anybody does. Its key was a plain integer. At 7:21 in the morning, Central time, the counter reached 2,147,483,647 and the database could not add another row. The team put the product into a mode in which people could read but not change anything, and moved the column to the larger type, bigint, which ends at 9,223,372,036,854,775,807. Rewriting such a large table alone took about three hours. The product was read only for almost five hours. Their report says openly that the limit was known. They were already preparing the change and had misjudged how fast the numbers were running out.</p>', 'https://signalvnoise.com/svn3/postmortem-on-the-read-only-outage-of-basecamp-on-november-9th-2018/')}
<p>The lesson costs four bytes per row. Use bigint for keys from the first day. At a thousand new rows per second it lasts for about 292 million years, and the plain integer lasts for 25 days.</p>
<h3>What the split costs</h3>
<p>To print one order you now need four tables, and the database must put the pieces together again. That is a join, the subject of the next lesson. Foreign keys cost something too. For each new order the database looks up the customer, which means one more read in an index. In nearly all systems this is money well spent.</p>
<p>In very busy systems teams sometimes store a copy on purpose, for example the number of comments next to an article, so that nobody has to count them for each visitor. This is called denormalization. It is a loan. Reading becomes cheaper, and from then on somebody must keep the copy right. Begin with one fact in one place, measure, and take the loan only for the page that needs it.</p>
<h3>Normalized does not mean slow</h3>
<p>You will hear that joins are slow and that serious systems avoid them. The sentence comes from systems that spread their tables over many machines, where the pieces of an order lie on different computers. On one machine, a join over a few dozen rows with the right index takes a small part of a millisecond. The four tables protect you against contradictions from the first day, and for most products that never becomes a problem.</p>
<p>What to keep: give every thing a number that never changes, store each fact once, and let the database refuse what cannot be true.</p>
''', kw=['primary key', 'foreign key', 'normalization', 'constraint', 'unique', 'not null', 'surrogate key', 'bigint', 'Basecamp', 'denormalization'])

K.lesson('join', 'Joins: putting the pieces together', f'''
<h3>Two lists on a desk</h3>
<p>A teacher has two lists. The first one has the names of the pupils, with a number in front of each name. The second one comes from the library and says which pupil has borrowed which book, and it contains only the numbers. The parents want a letter with names. So the teacher puts the lists next to each other. She takes the first line of the library list, sees number 12, runs her finger down the list of pupils to 12, finds Meena, and writes: Meena, Treasure Island. Then she takes the next line.</p>
<p>That is a join, complete with every detail. The two lists are two tables, the number is the foreign key on one side and the primary key on the other, and the letter is the result, which exists only on the paper. The two lists have not changed. The picture is modest in only one way. A teacher has thirty pupils. A database does the same with millions of rows, and then it matters very much how the finger finds the number.</p>
<h3>A question that needs two tables</h3>
<p>In the last lesson we split the shop into tables so that each fact has one place. The price for it is due now. The order knows only customer 1, and the parcel needs a name.</p>
<p>A program without joins would do this. It reads the 50 newest orders with one query. Then, in a loop, it asks for the customer of each order. That makes 1 + 50 = 51 queries. If each one takes a millisecond on the way to the database and back, the page needs 51 milliseconds only for asking. This mistake is so common that it has a name, the N plus one problem, and it is easy to miss on your own computer, where the database is next door and the table has three rows. With a join it is one question and one answer.</p>
<p>So we want to say: give me the orders, and next to each one the customer whose id equals the customer_id of the order. SQL writes this almost word for word. JOIN names the second table, and ON gives the condition that decides which rows belong together.</p>
<h3>Watch the pairs</h3>
<p>The animation has three customers and three orders. It takes one customer after the other and holds each order against it. Look at the small label between the tables, which says whether the pair matches, and at the result growing below. Before the last customer comes, think about what should happen to Chen, who has never ordered anything.</p>
{viz('sdbjoin')}
<p>Asha appeared twice in the result, because she has two orders. A join does not give one line per customer or one line per order as such. It gives one line for each pair that fits. Chen appeared nowhere, because no order fits him. This is correct for a list of parcels. For a letter to all customers it would be a mistake, and a quiet one, since nothing on the screen says that somebody is missing.</p>
<p>Now choose LEFT JOIN in the animation and play it again. The word left means the table that was named first. A LEFT JOIN promises that each row of the first table appears at least once. Where no partner exists, the places are filled with null.</p>
<h3>By hand, with four tables</h3>
<p>Take order 100. Its row says customer 1. In the customer table, number 1 is Asha. In order_item there are two rows with order 100: book 10, one copy, and book 11, two copies. In the book table, 10 is Dune for 450 and 11 is Emma for 250. So the result has two lines for this order. Asha, Dune, 1 × 450 = 450. Asha, Emma, 2 × 250 = 500. Order 100 was one row at the beginning, and it became two rows on the way, because it has two items. Remember this effect. If you now added up a delivery fee that is stored in the order, you would count it twice.</p>
<h3>The same on a real server</h3>
<p>The next listing builds these tables and asks three questions. The first one needs one join. The second one joins all four tables. The third counts the orders of each customer and must not lose Chen.</p>
{pg('joins', JOINS, {8: 'The table in the middle. It connects orders and books many to many.', 16: 'The letters o and c are short names for the tables, so that the query stays readable.', 20: 'A calculation in the list of columns: copies times price.', 23: 'Each JOIN adds one more table, with its own ON.', 28: 'GROUP BY makes one line per name, and count(o.id) counts only the values that are not null.'}, why='It is plain SQL and runs with psql.')}
<p>The first answer shows the names next to the order numbers. The second one shows the two lines that we worked out by hand, 450 and 500, and then the two other orders. The third has three lines, and the last one is Chen with 0. This zero is the purpose of the LEFT JOIN. Replace it with a plain JOIN and the line vanishes, so a report about customers without orders would show that there are none. A detail deserves a second look: the query counts o.id and not simply all rows. Chen has one row in the joined table, filled with null. count(*) would count that row and report one order for him.</p>
<h3>How the finger finds the number</h3>
<p>The animation compared every pair. That is called a nested loop, a loop inside a loop. For the small shop it is fine. For 10,000 customers and 200,000 orders it would mean two billion comparisons. A database has three better ways, and it is worth knowing them, because you will meet their names in every query plan.</p>
<p>The first is a nested loop with an index. For each row of one side the database looks up the partner through an index and does not search. This is excellent when one side has few rows. The second is a hash join. The database reads the smaller table once and builds a phone book in memory, called a hash table, from the key to the row. Then it reads the larger table once and looks up each key. The third is a merge join. If both tables are sorted by the key, the database walks through both at the same time, like closing a zip. The program compares the first idea with the second.</p>
{run('pairs')}
<p>Both ways print the same six pairs. The nested loop needed 24 comparisons, which is 4 customers times 6 orders. The hash join touched 10 rows, 4 for building and 6 for looking up. With so few rows nobody could feel the difference. The last line does the sum for the larger shop: two billion against 210,000. Multiplying has turned into adding. If you add ten more customers to the list, the first number grows by 60 and the second by 10.</p>
{table(['Way', 'What it does', 'Good when'], [
    ['Nested loop with an index', 'For each row of one side, look up the partner', 'One side has only a few rows'],
    ['Hash join', 'Build a lookup table from the smaller side, then read the larger side once', 'Many rows on both sides, no useful order'],
    ['Merge join', 'Walk through two sorted lists at the same time', 'Both sides are already sorted by the key']])}
<p>You do not choose between them. You write what you want, and the database chooses. Your part is to give it the material: an index on the foreign key and correct statistics. Postgres creates an index for a primary key by itself, but not for a foreign key. This is a frequent reason for slow pages. The question for all orders of customer 1 has no index to use until you create one on orders (customer_id).</p>
{field('joins', [
    ['A page makes hundreds of small queries', 'Look for a query inside a loop. Replace it with one join or one query with a list of ids'],
    ['A total is too high', 'A join has multiplied rows. Sum up before joining, or count each row once'],
    ['Customers are missing in a report', 'An inner join dropped those without a partner. Use a LEFT JOIN'],
    ['Deleting a customer takes seconds', 'The foreign key in the other table has no index, so every delete reads that whole table']])}
<h3>Joining is not the enemy</h3>
<p>Some people avoid joins as a matter of principle and put everything into one wide table. They exchange a small cost at reading time for contradictions that never leave. The opposite mistake exists too. A single query with fourteen joins is hard to read, hard for the planner and hard to repair. If you need it for a report that runs once a day, let it be. If a page needs it for each visitor, the page asks too much at once, or it needs a prepared answer, which is what a cache is for.</p>
<p>In one line: a join gives one row for each pair of rows that agree on the key, LEFT JOIN keeps those without a partner, and an index on the foreign key makes it fast.</p>
''', kw=['join', 'inner join', 'left join', 'null', 'group by', 'nested loop', 'hash join', 'merge join', 'N plus one', 'foreign key index'])

K.lesson('index', 'How an index works', f'''
<h3>The register at the end of the book</h3>
<p>You have a cookbook with 500 pages and want everything about cardamom. You could read all 500 pages. Or you turn to the end, where a register lists the words in alphabetical order with page numbers. You open it somewhere in the middle, land at M, go back a little, find cardamom, 112 and 340, and turn to these two pages. The register is short, sorted, and it does not contain the recipes. It only says where they are.</p>
<p>A database index is this register. The recipes are the rows of the table, the words are the values of one column, and the page numbers are really page numbers, because the table lies in pages on the disk. The likeness even includes the price. Somebody has to write the register, it takes up paper, and if a recipe is moved, the register must be corrected as well. In a book this happens once per edition. In a database it happens with every change.</p>
<h3>Looking for one row among a million</h3>
<p>Suppose that a table has a million customers and somebody signs in with an email address. The rows lie in the pages in roughly the order in which they were added. That order says nothing about email addresses. So the database has to look at all of them, and it cannot even stop at the first match, because there might be a second one. This is called a sequential scan, or a full table scan.</p>
<p>Let us count. If about 110 customers fit into a page of 8 KB, a million customers need 1,000,000 ÷ 110 = about 9,091 pages. That is what every single sign in would read. If 100 people sign in per second, the database looks at almost a million pages per second to find 100 rows. The customers would notice it, and the database would be busy with nothing else.</p>
<h3>Sorting, and then a table of contents for the sorted list</h3>
<p>Now build the register. Take only the email addresses, sort them, and put next to each one the place of its row. In a sorted list you can halve the search with each look. A million entries need about 20 looks, because 2<sup>20</sup> is a little more than a million. That is much better than 9,091. But each look may land in another page, so it could still cost up to 20 pages.</p>
<p>So we go a step further. We look at the pages of the sorted list. If 200 entries fit into a page, the list has 5,000 pages. Now we write a table of contents for them: for each page, its first email address. That makes 5,000 entries, and they fit into 25 pages. And for these 25 pages we write one more table of contents, which fits into a single page. Three levels. The search starts at the top page, which says in which of the 25 pages to go on. That one says which of the 5,000 pages holds the address. And there stands the place of the row. Three pages, plus one for the row itself.</p>
<p>This structure is called a B-tree. The top page is the root, the pages at the bottom are the leaves. The number of entries in a page is the fan out, because the paths spread out from there like a fan. The large fan out is the whole secret. Each level multiplies the reach by 200, so the tree stays very low.</p>
{viz('sdbindex')}
<p>In the first run every page was read, all 16, though the number was found somewhere on the way. In the second run, with the index, look at how much is excluded with each step. The first page threw out three quarters of the table, the second one three quarters of the rest. The path had the same length for every number that you tried. That is a pleasant quality in daily work. A lookup by index costs nearly the same for the lucky and for the unlucky.</p>
<p>The little program calculates the same thing for tables of different sizes. Watch the second and the last column as the number of rows grows a thousandfold and then a thousandfold again.</p>
{run('levels')}
<p>A thousand rows fit into 10 pages, and the index is hardly worth it. With a million rows it is 9,091 pages against 4. With a billion rows the scan needs more than nine million pages, and the index needs 5. The table grew a million times and the way through the index grew from 3 pages to 5. Now change fan_out to 2, as in a simple binary tree. For a billion rows you get 30 levels in place of 4. This is why databases use broad, flat trees and not the narrow ones from textbooks about data structures in memory.</p>
<h3>Counting real pages</h3>
<p>We can check the sum on a real server. The program creates a million customers, asks for one of them and lets Postgres report how many pages it touched. Then it creates the index and asks again. At the end it opens the index itself and looks at its levels.</p>
{pg('find_one', FIND_ONE, {7: 'By default Postgres may use several workers for a large scan. One is easier to read.', 10: 'generate_series produces the numbers from 1 to a million, and each becomes a customer.', 11: 'VACUUM ANALYZE tidies up and collects statistics about the table.', 15: 'EXPLAIN with ANALYZE runs the query and reports what happened. BUFFERS adds the number of pages.', 27: 'One line creates the index. UNIQUE also forbids a second customer with the same address.', 30: 'pageinspect is an extension that ships with Postgres and shows the inside of pages.', 34: 'Two queries that ask about the email in a way that the index cannot answer.'}, why='It creates a million rows, which takes some seconds.')}
<p>The table has 9,062 pages, close to our estimate. Without the index the plan is called Seq Scan, a sequential scan, and it read all 9,062. With the index it read 4: three levels of the tree and one page of the table. That is what we predicted, on a real system. The index itself has 4,961 pages, more than half the size of the table, and its root has 32 entries. So the tree has plenty of room to grow. The root could hold several times as many entries before a fourth level is needed.</p>
<p>The last two lines are as important as the first ones. A search for an address that contains 777777 somewhere in the middle did not use the index. Think of the register in the cookbook. It helps you with words that begin with card, and not with words that contain dam. The second one asks for the address in capital letters. The register holds the original spelling, and the database does not know that upper() keeps the order. If you need such a search, you can create an index on the expression itself, on upper(email).</p>
<h3>One index for two columns</h3>
<p>Many pages ask for something like the newest orders of customer 1. An index can hold several columns, for example (customer_id, placed_at). It is sorted by the first column, and among equal customers by the second. A telephone book is sorted this way, by family name and then by first name. All orders of customer 1 stand side by side and already in order of time, so the database goes to the place, reads ten entries and is done.</p>
<p>The order of the columns decides what it can do. In a telephone book you can find everybody called Rao, and Rao, Asha. You cannot find everybody whose first name is Asha, because they are spread over the whole book. So the index on (customer_id, placed_at) helps with questions about one customer, and it does not help with all orders of yesterday. Put the columns that you compare with an equal sign first, and the one for the range or the sorting after them.</p>
{note('An index helps when the question gives the beginning of the sorted order: an exact value, a range, or the first letters. A function around the column, or a search in the middle of a text, hides the beginning.', 'tip')}
<h3>What an index costs</h3>
<p>Every index is a second place that must be kept right. A new customer means one page of the table and one page in each index. A table with eight indexes makes nine writes out of one. The indexes also take up memory which the table could use. So an index that no query uses does harm every day without giving anything back. Postgres counts how often each index is used, in a view called pg_stat_user_indexes, and it is worth looking there twice a year.</p>
<p>And there are questions for which an index is the wrong tool. If you want 90 percent of the rows, the way through the register is longer than reading the book. For each entry the database would jump to another page. The sequential scan reads each page once and in order. The database knows this and decides by itself. We will look at this decision in the next lesson.</p>
<p>In production you notice a missing index in a typical way. A page was quick for a year and becomes slower by a little each week, in step with the table. The code did not change. Only the number of pages did.</p>
<h3>More indexes do not make a database faster</h3>
<p>The first index on a slow query feels like magic, and it is tempting to put one on each column. Then writing gets slower, and most of the queries gain nothing, because a query usually uses one or two indexes. Start from the questions. Take the five queries that run most often or take the longest, and give each of them the index that fits its WHERE and its ORDER BY. That is usually fewer than you think.</p>
<p>The picture to keep is the register: small, sorted, with a table of contents on top, and paid for with every write.</p>
{see('system-design', 'sd-storage-engines', 'Logs, LSM trees and B-trees', 'How a B-tree splits its pages when it grows, and the quite different structure that is used where writes matter most.')}
''', kw=['index', 'B-tree', 'fan out', 'sequential scan', 'page', 'composite index', 'root', 'leaf', 'pageinspect'])

K.lesson('plan', 'Reading a query plan', f'''
<h3>Asking the driver before he starts</h3>
<p>You get into a taxi and name an address. A good driver does not simply start. He thinks for a moment: the bridge is shorter, the ring road is longer and has no traffic lights, and at this hour the bridge is full. You did not tell him the way. You told him where you want to be. But if the ride is suddenly twice as long as yesterday, you want to know which way he took, and why.</p>
<p>SQL works like this. You say which rows you want, and a part of the database called the planner chooses the way. It compares several possible ways, gives each of them a price, and takes the cheapest. The list of steps it has chosen is the query plan, and the word EXPLAIN in front of a query makes the database show it. The driver uses his experience of the traffic. The planner has statistics, a small summary of the table. If the summary is out of date, it drives confidently onto a closed bridge. That is where the comparison is exact, and it is the most useful thing in this lesson.</p>
<h3>Guessing where the time goes</h3>
<p>Without a plan, a slow query leads to guessing. Somebody adds an index, and nothing changes. Somebody else buys a larger machine, and the query is 20 percent faster where it should be a hundred times faster. A week has passed. With the plan you see in a minute that the database reads 200,000 rows to return 20. So EXPLAIN is the first thing to do, and not the last.</p>
<p>There are two forms. EXPLAIN alone shows the plan and the guesses, and does not run the query. EXPLAIN ANALYZE runs it and shows the guess and the reality side by side. Be careful with the second form. It really executes the statement. EXPLAIN ANALYZE in front of a DELETE deletes the rows.</p>
<h3>How to read one</h3>
<p>A plan is a tree, printed with indentation. The steps that stand furthest to the right run first and hand their rows to the step above them. So read from the inside to the outside. In every line there are two brackets. The first contains the guess, the second what happened. We will take one line apart.</p>
{cfg('one line of a plan', "Index Scan using orders_pkey on orders  (cost=0.42..8.44 rows=1 width=25) (actual rows=1 loops=1)", {1: 'The step, the index and the table. cost is the price in the units of the planner: before the first row, and until the last. rows is the expected number of rows, width their expected size in bytes. actual rows is what really came, for each time the step ran, and loops says how often it ran.'}, lang='text')}
<p>The cost is not a time. It is a sum of points. By default one page read in order costs 1 point, one page read out of order costs 4, and looking at one row costs one hundredth of a point. The planner uses the points only to compare ways with each other. For you, two numbers are more useful: the expected rows against the actual rows, and the number of rows that were read and thrown away.</p>
<p>Remember loops when you read actual rows. If a step shows rows=1 and loops=60000, it ran 60,000 times and produced 60,000 rows in all. The small number 1 has fooled many people.</p>
<h3>Four plans from a real shop</h3>
<p>The next listing creates 10,000 customers and 200,000 orders. Then it asks four very different questions, and we look at the plan of each one. Before you read the answers, make a guess for each query: will the database use an index or read the whole table.</p>
{pg('plans', PLANS, {5: 'One order in a hundred is open, all others are paid.', 7: 'We create the index on the foreign key ourselves.', 12: 'TIMING OFF and SUMMARY OFF hide the times, because they differ from run to run.', 15: 'This condition is true for 99 of 100 rows.', 19: 'The orders of one customer together with the name.', 24: 'A report over everything: the three customers who spent the most.'}, why='It is plain SQL and runs with psql.')}
<p>Plan 1 is an Index Scan. One row was expected and one row came. Plan 2 reads the whole table, even though you might wish for an index on status. It returns 198,000 of the 200,000 rows and removes 2,000 with the filter. No index can help somebody who wants nearly everything. A Seq Scan is not a fault in itself. It is a fault when Rows Removed by Filter is large and the number of returned rows is small.</p>
<p>Plan 3 has a tree. Start with the innermost line, the Bitmap Index Scan. It collects the places of all orders of customer 77 from the index. The line above it, Bitmap Heap Scan, then visits the table pages in their order on disk, each of them only once. The heap is simply the name for the table file. It found 20 orders in 20 different pages. The other branch finds the one customer. The Nested Loop at the top puts them together. All the guesses are right, 20 and 20, 1 and 1. The database read about two dozen pages out of more than a thousand.</p>
<p>Plan 4 answers a question about all orders. It reads both tables completely, builds a hash table of the 10,000 customers, joins 200,000 orders to it, adds up the amounts for each name in a HashAggregate, sorts and returns three rows. No index would help here, because each order takes part in the sum. If a page of your product needs this report for every visitor, the cure is not a better plan. The cure is to work it out once and remember it.</p>
<h3>The guess decides</h3>
<p>How does the planner know that 198,000 orders are paid before it has read them. It does not know. Now and then a background process takes a random sample of the rows and notes how many there are, which values are frequent and how the others are spread. The command for it is ANALYZE, and Postgres runs it by itself after enough rows have changed. The planner multiplies these shares with the size of the table. In the listing the guess was close to 198,000 and not exactly that number, which shows that it came from a sample.</p>
<p>The animation shows what follows from it. The planner compares two ways by the guessed number of rows, and afterwards the real number of rows pays the bill. Play the good guesses first. Then play old statistics and look at the moment in which the query meets reality.</p>
{viz('sdbplan')}
<p>In the third example the planner expected one row. For a single row the index is unbeatable, 4 pages against 1,200. Then 30,000 rows came, and it fetched them one by one, 30,003 pages in place of 1,200. Nothing in the query was wrong. The plan does not change while the query is running, so the wrong guess was paid to the last row.</p>
<p>Now the same on a real server. The program fills a table with finished jobs and lets Postgres take its statistics. Then 60,000 jobs change to waiting. We switch off the automatic refresh for this table, so that the statistics stay old. The program prints for each step the guessed rows, the real rows and the pages.</p>
{pg('wrong_guess', WRONG_GUESS, {10: 'autovacuum_enabled = false also stops the automatic ANALYZE for this table. Never do this on a real system without a reason.', 14: 'At this moment every job is done, and the statistics say so.', 15: 'Now 60,000 jobs are waiting, and the statistics do not know it.', 20: 'The program walks through the plan, which is a tree of steps.', 32: 'Refresh the statistics after the first round, then ask again.'}, why='It compares two plans for the same query.')}
<p>With the old statistics the planner expected 1 waiting job. For one job a Nested Loop is right: fetch the job, then look up its customer in the index. But 60,000 jobs came, and the lookup ran 60,000 times and touched 180,000 pages. After ANALYZE the guess was near 60,000, and the planner chose another way by itself. It read the customers once, built a hash table, and needed about 750 pages for the whole query. The same question, the same data, the same answer, and 240 times fewer pages. The only thing that changed was a sample.</p>
<h3>Ninety minutes because of a sample</h3>
{story('A plan flips at Clerk', '19 February 2026', '<p>Clerk handles the sign in for many other companies. In one of its tables, a column was empty, that is null, in 99.9996 percent of the rows. An automatic ANALYZE took its sample and met only empty values. So the planner concluded that all of them were empty and that a certain query would find nothing. In reality it found more than 17,000 rows, and the query ran very often. The plan that is right for zero rows used up nearly the whole database, and over 95 percent of the traffic was turned away. The team found the cause after more than an hour, ran ANALYZE again by hand, and the old plan came back. The service was restored after about 90 minutes. Afterwards they raised the size of the sample for that table, rewrote the query so that its plan does not depend on this guess, and built an alarm for sudden changes of plans.</p>', 'https://clerk.com/blog/2026-02-19-system-outage-postmortem')}
<p>The case is instructive because nobody had done anything. No release, no change of settings. When a query becomes slow from one minute to the next and nothing was changed, a new plan is the first suspect.</p>
<h3>Where this knowledge ends</h3>
<p>Plans depend on the data. The plan on your laptop with a hundred rows says nothing about the plan in production with a hundred million. With few rows the database reads the whole table, and it is right. So test with data of a realistic size. Plans also depend on what is already in memory, so run the statement twice and look at the pages, not only at the time. In a live system you do not have to wait for complaints. The extension pg_stat_statements lists all queries with their number of calls and their total time, and auto_explain writes the plan of each slow query into the log.</p>
{field('query plans', [
    ['Guessed rows and real rows differ by a hundred times', 'Run ANALYZE on the table. If it stays wrong, raise the statistics target of the column'],
    ['Seq Scan with a huge Rows Removed by Filter', 'An index that fits the WHERE is missing, or a function hides the column'],
    ['A Nested Loop with many thousand loops', 'The planner expected few rows. Look at the guess of the inner steps'],
    ['A query is suddenly slow and nothing was released', 'Compare the plan of today with an older one. The statistics or the amount of data crossed a line']])}
<h3>The planner is not stupid</h3>
<p>When a plan is poor, the first wish is often to force the database to use an index. In nearly all cases the planner did a correct calculation with a wrong number. Give it the right number and it finds the way by itself, and it will find another one next year when the data has grown. If you force a way today, you freeze a decision that was right for the data of today.</p>
<p>So read a plan from the inside out, compare guessed with real rows, and look for work that was done and thrown away.</p>
''', kw=['EXPLAIN', 'ANALYZE', 'query plan', 'planner', 'cost', 'statistics', 'bitmap scan', 'nested loop', 'hash join', 'Clerk', 'plan flip'])

K.lesson('txn', 'Transactions: all of it or nothing', f'''
<h3>The exchange at the counter</h3>
<p>Two boys trade cards in the school yard. Each one holds his card in the right hand and grasps the other card with the left. Then they count to three and both let go at the same moment. They have good reason to do it in this way. If one gives first, the other may run away. The exchange is only fair if both halves happen, or none.</p>
<p>Many things that we store have two halves. Money leaves one account and arrives in another. An order is written, and the stock goes down. A seat is reserved, and a ticket is created. In the database each half is a separate change, and between two changes there is a gap in which the program can crash, the network can break or the power can fail. A transaction is the counting to three. It ties several changes together, so that they become one. The boys can cheat, of course, and a database cannot. That is where the picture becomes too weak. Once the database has confirmed a transaction, no accident can undo one half of it.</p>
<h3>The gap in the middle</h3>
<p>Asha has 2,000 rupees and Bilal has 300. She sends him 500. The program makes two changes: Asha 2,000 − 500 = 1,500, then Bilal 300 + 500 = 800. Before the transfer the two had 2,300 together, and afterwards they have 1,500 + 800 = 2,300 again.</p>
<p>Now let the program crash after the first change. Asha has 1,500 and Bilal has 300. The sum is 1,800, and 500 rupees do not exist any more. You could try the other order and give Bilal the money first. Then a crash creates money out of nothing. No order is safe. You could write a note, transfer started, and check for such notes each morning. People have really built systems like that, and they had to repair them by hand.</p>
<p>What we need is a way to tell the database that these changes belong together. BEGIN opens a transaction. All changes after it are provisional. COMMIT closes it and makes all of them valid at once. If something goes wrong, ROLLBACK throws them away, and the same happens by itself when the connection to the program breaks before COMMIT has arrived.</p>
<h3>Crash it yourself</h3>
<p>The animation has two halves. On the left is what the program is doing, on the right what everybody else sees. Play it first without a transaction and with a crash after the first write, and look at the total on the right. Then tick the box for the transaction and crash it at the same place. At last let it crash after COMMIT.</p>
{viz('sdbtxn')}
<p>Without the transaction every write was saved at once, so the crash left a half finished world. With it, the left side ran ahead while the right side did not move. The others kept seeing the old balances until COMMIT. Then both changes appeared on the right in the same step. The crash before COMMIT did no harm because there was nothing to repair. The crash after COMMIT did no harm either, because everything had been done.</p>
<h3>The same with a real program</h3>
<p>The next program does what the animation did, with two connections to a real server. The first one transfers the money. The second one plays another user who looks into the table while the transfer is running. The crash is an error that we raise on purpose between the two changes.</p>
{pg('transfer', TRANSFER, {7: 'autocommit means that each statement is its own small transaction and is saved at once.', 9: 'The CHECK rule says that nobody may have less than nothing.', 23: 'The first half of the transfer.', 24: 'Now the other connection looks at the table, in the middle of the transfer.', 26: 'The accident happens here, before the second half.', 41: 'The with block sends BEGIN, and at its end COMMIT. If an error leaves the block, it sends ROLLBACK.', 55: 'A transfer of more money than Asha has.'}, why='It uses two connections, so that you see what another user sees.')}
<p>Read the first block. The other user saw the total of 1,800 in the middle, and it was still 1,800 afterwards. The money is gone. In the second block the other user saw the old balances in the middle, with a total of 2,300, though the first change had already been made. After the error the table is as it was. In the third block nothing goes wrong, and both changes appear together: 1,500 and 800.</p>
<p>The fourth block shows a different kind of failure. Asha tries to send 9,000. The database refuses the first change because of the CHECK rule. The with block notices the error and rolls back, so that a program does not have to know which part of the work was done already. If you delete the CHECK from the table and run the program again, Asha ends with a negative balance. The transaction would not mind. It guarantees that everything happens or nothing, and it cannot know what makes sense. You have to tell it.</p>
<h3>Four promises with a short name</h3>
<p>The behaviour you have seen has a name that is asked in many interviews: ACID. Two researchers, Theo Haerder and Andreas Reuter, put the four letters together in a paper in December 1983. We have now met the first two, and the next lesson is about the other two.</p>
<p>A stands for atomicity. The word comes from the Greek for something that cannot be cut. A transaction happens as a whole or it does not happen. C stands for consistency. A transaction leads from one state in which all rules hold to another one in which they hold. The database checks the rules that you wrote down, such as UNIQUE, REFERENCES and CHECK. All other rules are your business. If a program takes 500 from Asha and gives 400 to Bilal, the database sees nothing wrong with it.</p>
<p>I stands for isolation. Transactions that run at the same time should not disturb each other. D stands for durability. What was confirmed stays, even if the power goes out one second later.</p>
{table(['Letter', 'Promise', 'Without it'], [
    ['Atomicity', 'All changes of a transaction or none', 'The money has left and never arrived'],
    ['Consistency', 'The rules that you declared still hold', 'An order that belongs to nobody'],
    ['Isolation', 'Transactions at the same time do not spoil each other', 'Two sales, and the stock went down by one'],
    ['Durability', 'What was confirmed survives a crash', 'The customer has a receipt, and the shop has no order']])}
<h3>How a change is taken back</h3>
<p>You may wonder where Postgres keeps the old balance while the new one is not yet valid. The answer is simple: in the table itself. An UPDATE does not write over the row. It adds a new version of the row and marks the old one as replaced by transaction 1234. In another place the database keeps a list that says whether transaction 1234 is still running, committed or given up. Whoever reads a row looks at that list and picks the version that is valid for them. This method is called multiversion concurrency control, or MVCC for short.</p>
<p>So COMMIT does not have to move any data. It changes one entry in the list from running to committed, and in the same moment all the new versions are valid. A rollback is just as cheap. The entry says given up, and the new versions are ignored from then on. The versions that nobody needs any more are swept up later by a helper called VACUUM. A chapter further on, about databases at scale, shows what happens when the sweeping falls behind.</p>
<h3>What a transaction costs</h3>
<p>A transaction that stays open holds things. The rows it has changed are locked against other writers, and old versions cannot be swept up as long as somebody might need them. So keep transactions short. The classic mistake is to call another company in the middle: open the transaction, write the order, ask the payment service, wait for 30 seconds, commit. During this time the rows are locked, one of the few connections to the database is occupied, and with fifty customers at once the shop stands still.</p>
<p>And a transaction ends at the border of its database. It cannot take back an email. It cannot undo a payment at another company. When a piece of work needs two systems, other methods are needed, and the chapters on the outbox and on sagas teach them.</p>
{field('transactions', [
    ['Connections with the state idle in transaction', 'A program opened a transaction and forgot it. Set idle_in_transaction_session_timeout and find the code'],
    ['Orders without items', 'The two inserts are not in one transaction'],
    ['An email was sent for an order that does not exist', 'The email went out before COMMIT, and then the transaction failed. Send it afterwards'],
    ['Locks pile up at noon', 'Look for transactions that wait for a network call']])}
<h3>One statement is already a transaction</h3>
<p>Some people think that only BEGIN gives them protection, and others think that BEGIN protects them from everything. Both are wrong. A single UPDATE that changes a thousand rows changes all of them or none, without BEGIN. Every statement is its own transaction. And BEGIN alone does not protect you from two people who do the same thing at the same time. For this we need the letter I.</p>
<p>The point of this lesson is short. Changes that belong together go between BEGIN and COMMIT, and then no crash can leave half of them behind.</p>
''', kw=['transaction', 'BEGIN', 'COMMIT', 'ROLLBACK', 'ACID', 'atomicity', 'consistency', 'MVCC', 'autocommit'])

K.lesson('isolation', 'Two people at once, and the power cut', f'''
<h3>Two hands in the cookie jar</h3>
<p>There are ten cookies in a jar, and a note on it says 10. Mia looks at the note, takes a cookie, and writes 9. If Leo comes a minute later, he sees 9, takes one and writes 8. Now let both come at the same time. Mia reads 10. Leo reads 10 over her shoulder. Each takes a cookie. Mia writes 9. Leo writes 9. Eight cookies are in the jar, and the note says nine.</p>
<p>The jar with its note is a row in a table, and the children are two programs with a transaction each. You met this accident in the first lesson of the chapter with a file. It is worth looking at it again, because it also happens inside a database, and even between BEGIN and COMMIT. In the kitchen a mother would say: one after the other. A database could do the same and let only one transaction in at any time. It would be right, and it would be terribly slow, since thousands of transactions that have nothing to do with each other would stand in one queue.</p>
<h3>How a correct program becomes wrong</h3>
<p>A concert has 10 free seats. The program reads the number, checks that it is larger than zero, subtracts one and writes the result. Any test with one buyer passes. With two buyers there are four steps, and they can mix in several ways. The program goes through all of them.</p>
{run('orders_of_events')}
<p>There are six possible orders. In two of them one buyer is finished before the other begins, and 8 seats are left, which is right. In the other four both read before the first one has written, and 9 are left. So four out of six orders are wrong. In a quiet test you never see them, because each purchase takes a few milliseconds and hardly ever meets another. In the first minute of a big sale they meet all the time. An error that depends on timing in this way is called a race condition.</p>
<p>This special case is the lost update. Both transactions committed, both users got a yes, and one of the two changes has no effect.</p>
<h3>Three cures</h3>
<p>The first cure is to give the whole change to the database in one statement: SET seats = seats − 1. While the database changes a row, the row is locked, and a second UPDATE of the same row waits until the first transaction is over. Then it looks at the row again and calculates with the fresh number. The gap between reading and writing is gone, because the program does not read at all.</p>
<p>The second cure is for changes that cannot be said in one statement, for example if the program has to look at the age of the buyer and at three discount rules. Then you read with SELECT and the words FOR UPDATE. They mean: give me this row and lock it, I am going to change it. Everybody else who wants to do the same waits for your COMMIT. This is called pessimistic locking, because it expects trouble.</p>
<p>The third cure is to work without a lock and to notice trouble at the end. The database remembers what the world looked like at the beginning of the transaction. If a row that you want to change was changed by somebody else in the meantime, your transaction is refused, and your program starts it again. This is the optimistic way. It is good when conflicts are rare.</p>
{viz('sdbiso')}
<p>In the first run both buyers held the number 10 in their hands, and the last writer covered the work of the first. In the second one, FOR UPDATE forced buyer B to wait, and what he got after the wait was the new number 9. That is the important detail. He was not only delayed. He was shown the truth of the later moment. In the third run nobody needed to wait at the level of the program, and the two messages were enough.</p>
<h3>Four versions on a real server</h3>
<p>The program sells two seats to two buyers at the same moment and does it four times, each time written differently. A barrier takes care that both have read before one of them writes, if the version reads first.</p>
{pg('two_at_once', TWO, {15: 'The two buyers wait for each other here, so that the race happens every time.', 21: 'FOR UPDATE locks the row until the transaction ends.', 27: 'The database reads and writes in one step.', 32: 'The isolation level says how strictly this transaction is kept apart from others.', 44: 'A refused transaction is not a disaster. It is tried again from the start.', 52: 'Each version starts with 10 seats and sells two of them.'}, why='The race needs two real connections at the same time.')}
<p>The first line shows the accident on a real Postgres, inside transactions: two sold and 9 left. The next two lines are right. The last line used the same careless code as the first one, and the result is right as well, because the isolation level was changed to REPEATABLE READ. One of the buyers received the error 40001, could not serialize access due to concurrent update. The program caught it and tried again, and the second try saw the new number. If you remove the loop with the three attempts, that buyer gets an error message, and the number of seats is still correct. A visible error is better than a silent loss.</p>
<h3>Levels of strictness</h3>
<p>The SQL standard describes several isolation levels, from loose to strict. In Postgres the usual level is READ COMMITTED. Each statement sees what was committed before it began. It is fast, it hides unfinished work of others, and it allows the lost update that you have just seen. At REPEATABLE READ the whole transaction sees one picture of the world, taken at its beginning, and conflicting writes are refused. SERIALIZABLE promises that the result is the same as if all transactions had run one after the other, in some order.</p>
<p>Why not always take the strictest one. It has to keep more records, and it refuses more transactions, so every program must be ready to repeat its work. For most of a shop, READ COMMITTED with one of the first two cures is a good choice. The chapter on isolation anomalies goes through the stranger cases, such as two doctors who both go off duty because each of them saw the other one on the list.</p>
<h3>The power cut</h3>
<p>One letter is left. The database answers COMMIT with yes, and a second later somebody trips over the cable. Durability promises that the order is still there after the restart.</p>
<p>The difficulty is that a fast database works in memory, and memory forgets everything without power. Writing every changed page to its place on the disk before each answer would be safe and slow, because the pages are spread out. So the database keeps a diary. Before it says yes, it writes a short line into one file, always at the end: transaction 1234, page 88, this value became that one, committed. Then it asks the operating system to bring the line really onto the disk, with a call named fsync. The changed pages themselves can follow later, at leisure. If the power fails, the database reads its diary after the restart and does again whatever is missing in the pages.</p>
<p>This diary is the write ahead log, or WAL. The name says it all: write to the log first, and ahead of the data. It explains why a single COMMIT costs about as much as the disk needs for one small, safe write. The chapter on storage engines builds such a log and crashes it at every possible point.</p>
<p>Durability has limits that you should know. It protects against a crash and not against a broken disk or a fire. For this you need copies on other machines, which is replication, and backups. And you can switch part of it off. With synchronous_commit set to off, Postgres answers before the line is on the disk. It is faster, and a crash may lose the last fraction of a second of confirmed work. For clicks in a statistic this may be fine, and for payments it is not.</p>
{table(['Situation', 'Good choice', 'Reason'], [
    ['Counter, stock, balance', 'One UPDATE that calculates in the database', 'Short, and no gap'],
    ['Decision with several checks before the change', 'SELECT with FOR UPDATE in a short transaction', 'Others wait until you are done'],
    ['Conflicts are rare, or the user thinks for minutes', 'A version number or REPEATABLE READ, and try again', 'No lock is held while waiting'],
    ['Rules over several rows', 'SERIALIZABLE with retries, or a constraint', 'Locks on single rows do not see the whole']])}
<p>To choose, start at the top of the table and stop at the first line that fits. Most changes in a normal product fit into the first two. Never hold a lock while a person is thinking. A form that somebody edits for ten minutes needs a version number: the row carries a counter, and the final UPDATE says WHERE id = 7 AND version = 3. If it changes no row, somebody else was faster, and the program can show both versions.</p>
<h3>BEGIN is not a magic wand</h3>
<p>The most expensive misunderstanding about databases is this one: I use transactions, so I am safe. The first line of the last program was a transaction, and it lost a sale. Atomicity protects you from half finished work. Protection from others who work at the same time comes from isolation, and at the default level you get only a part of it. Whenever your code reads a value, thinks, and writes something that depends on it, stop and choose one of the three cures.</p>
<p>Two sentences to keep. Reading and writing with a gap in between needs a lock, a single statement or a retry. And a commit is a promise written into a log before the answer is given.</p>
{ladder(
    '<p>A database is a careful clerk for data. It keeps tables, refuses wrong values, finds rows with a register, and does linked changes all together or not at all.</p>',
    '<p>Each thing gets a table and a key, foreign keys link them, joins bring them back together. A B-tree index finds a row in three or four pages. BEGIN and COMMIT tie changes together.</p>',
    '<p>The planner compares join methods and access paths with sampled statistics. MVCC keeps row versions so that readers and writers do not block each other, and the isolation level decides which anomalies remain.</p>',
    '<p>Relational systems separate the logical question from the physical path, so indexes, storage and plans can change without touching programs. Serializable snapshot isolation, log based recovery and cost based optimization are the three research lines behind a modern engine.</p>')}
{grow('Draw the tables, keys and foreign keys of an app you use every day.', 'Take the slowest query of a system, read its plan and explain each line to a colleague.', 'Write a team rule for which isolation level and which locking style is used for which kind of change, with a reason for each.')}
{setup('Postgres 16 and the Python driver', [
    ('Windows', 'Download the installer from postgresql.org, or install Ubuntu in WSL with <code>wsl --install</code> and follow the Linux line inside it.'),
    ('macOS', '<code>brew install postgresql@16</code>, then <code>brew services start postgresql@16</code>.'),
    ('Linux', 'On Ubuntu 24.04: <code>sudo apt install postgresql</code>. Then <code>sudo -u postgres psql</code> opens a session.'),
    ('An empty database', '<code>createdb shop</code> creates one and <code>psql shop</code> opens it. Type <code>\\\\d</code> to list the tables and <code>\\\\q</code> to leave.'.replace('\\\\', '&#92;')),
    ('Python driver', '<code>python3 -m venv sd</code>, activate it, then <code>pip install "psycopg[binary]"</code>. The programs read the address of the server from <code>SD_PG_DSN</code>.')])}
{lab('Make it slow, then make it fast', 'Create the million customers from find_one.py in your own database. Ask for all customers of one city and write down the number of pages from EXPLAIN (ANALYZE, BUFFERS). Predict the new number before you create an index on city, then check it. Next, open two psql windows. Type BEGIN and an UPDATE of the same customer in both, and watch the second window wait until you type COMMIT in the first. Finally close the first window in the middle of a transaction and look at what is left of it.')}
''', kw=['isolation', 'lost update', 'race condition', 'FOR UPDATE', 'READ COMMITTED', 'REPEATABLE READ', 'SERIALIZABLE', 'durability', 'write ahead log', 'fsync', 'optimistic locking'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Tables</b>: rows with typed columns, asked in SQL. You say what you want, and the database finds the way.',
    '<b>Keys</b>: a primary key names a row for ever, a foreign key points to it. One fact has one place, and constraints refuse what cannot be true.',
    '<b>Joins</b>: one result row for each pair that agrees on the key. LEFT JOIN keeps rows without a partner. Index the foreign key.',
    '<b>Indexes</b>: a sorted register with a table of contents on top. One page per level in place of the whole table, paid for with every write.',
    '<b>Plans</b>: read from the inside out, compare guessed rows with real rows. A wrong sample makes a wrong plan.',
    '<b>Transactions</b>: all or nothing. Reading, thinking and writing needs a lock, a single statement or a retry. A commit is in the log before the answer.'],
    'Next: Choosing a data model, when tables are the right shape for your data and when a document, a key and value, a wide row or a graph fits better.')}
{files('Two tasks: write a join that keeps customers without orders, and run a batch of transfers that happen completely or not at all.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a primary key do?', ['It encrypts the row', 'It names exactly one row of its table', 'It sorts the table on the screen', 'It links two databases'], 1, 'The wristband in the hospital.', 'No two rows may share it and it is never empty, so it points to one row. It has nothing to do with encryption, although the word key suggests it. It does not promise an order in the output, only ORDER BY does.')
K.quiz('e', 'Which statement asks a question without changing anything?', ['INSERT', 'UPDATE', 'SELECT', 'DELETE'], 2, 'You want to look and not to touch.', 'SELECT only reads. The other three add, change and remove rows. That is why a careful person tries the WHERE of an UPDATE in a SELECT first.')
K.quiz('e', 'An order stores customer_id 77, and no customer has this number. What stops this?', ['An index', 'A foreign key', 'A transaction', 'A backup'], 1, 'REFERENCES.', 'A foreign key makes the database check that the customer exists. An index makes a search faster and forbids nothing, unless it is a unique one. A transaction would happily commit the wrong order.')
K.quiz('m', 'You want a list of all customers with their number of orders, also those with none. Which join is right?', ['JOIN', 'LEFT JOIN from customer to orders', 'LEFT JOIN from orders to customer', 'No join is needed'], 1, 'Which table must keep all its rows.', 'The left table keeps every row, so customer has to stand first. A plain JOIN loses the customers without orders. With orders on the left, all orders are kept, and the customers without one are still missing.')
K.quiz('m', 'A table has 1 million rows. A lookup by an indexed column reads about how many pages?', ['1', '4', '1,000', '9,000'], 1, 'Levels of the tree plus the row.', 'Three levels of the B-tree and one page of the table. 1 would mean that the database knows the place without looking. 9,000 is the size of the whole table, the cost of a scan.')
K.quiz('m', 'There is an index on email. Which condition can use it directly?', ["email LIKE '%rao%'", "upper(email) = 'ASHA@SHOP.EXAMPLE'", "email = 'asha@shop.example'", 'length(email) = 17'], 2, 'The register is sorted by the value as it is written.', 'Only the exact value gives the beginning of the sorted order. The percent sign at the front hides the beginning. A function around the column gives another value, which this index does not contain.')
K.quiz('m', 'EXPLAIN ANALYZE shows rows=1 in the guess and 60,000 rows in reality. What do you do first?', ['Buy more memory', 'Refresh the statistics with ANALYZE', 'Drop all indexes', 'Rewrite the program in another language'], 1, 'The planner calculates with a sample.', 'The plan was chosen for one row. With fresh statistics the planner usually finds the right way by itself. More memory only makes the wrong plan a little faster. Dropping indexes takes away the good ways too.')
K.quiz('m', 'A program crashes between two UPDATE statements inside one transaction. What is in the table afterwards?', ['The first change', 'Both changes', 'Neither change', 'It depends on the size of the table'], 2, 'COMMIT was never sent.', 'Without COMMIT the database rolls back everything. The first change would stay only without a transaction, which is the case that people remember from their first programs. The size does not matter.')
K.quiz('h', 'Two transactions at the level READ COMMITTED read seats = 10, and both write 9. Which change of the code makes the result right?', ['Put BEGIN and COMMIT around it', 'UPDATE show SET seats = seats − 1', 'Read the number twice', 'Add an index on seats'], 1, 'Close the gap between reading and writing.', 'One statement reads and writes with the row locked. BEGIN and COMMIT were there already, and they protect against half finished work and not against the other buyer. Reading twice leaves a gap after the second reading.')
K.quiz('h', 'A query returns 90 percent of a table, and the planner chooses a sequential scan although an index exists. Why?', ['The index is broken', 'Jumping to nearly every page through the index costs more than reading all pages in order', 'The statistics must be wrong', 'Sequential scans are always faster'], 1, 'Would you use the register to read almost the whole book.', 'The index would add its own pages and visit the table out of order. The planner is right here. The index would win for a small share of the rows, so the last answer is wrong as well.')
K.quiz('h', 'Why should a transaction not wait for a payment service on the internet?', ['HTTP is not allowed in SQL', 'It holds locks and a connection for as long as the other side needs', 'The payment would be rolled back by the database', 'COMMIT would be sent twice'], 1, 'What does everybody else do in the meantime.', 'Rows stay locked and one of few connections is blocked, so other customers wait. The third answer is a dangerous belief. The database cannot take back a payment at another company.')
K.quiz('x', 'A report joins orders to order_item and sums a delivery fee that is stored in orders. The total is too high. What happened?', ['The planner chose a wrong plan', 'An order with three items appears in three rows, so its fee is counted three times', 'The fee has the wrong type', 'A row was locked'], 1, 'A join gives one row per matching pair.', 'The join multiplied the order rows. Sum the fee before the join, or join to a table that already has one row per order. A plan never changes the result, only the time, and a lock would delay the report and not falsify it.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A row takes 80 bytes and a page has 8,000 bytes for rows. How many pages does a table with 500,000 rows need?', '5000', 'First rows per page.', ['8,000 ÷ 80 = 100 rows per page.', '500,000 ÷ 100.', eq('5,000 pages')], check=5000)
K.calc('e', 'A page of a B-tree holds 200 entries. How many rows can a tree with 3 levels reach?', '8000000', 'Each level multiplies.', ['Level one reaches 200 entries.', 'Level two reaches 200 × 200 = 40,000.', eq('200<sup>3</sup> = 8,000,000 rows')], check=8000000)
K.calc('m', 'A page shows 40 orders. The program reads the list with one query and then the customer of each order with one query each. A query takes 2 ms. How many milliseconds are spent on queries?', '82', 'One plus N.', ['1 + 40 = 41 queries.', '41 × 2 ms.', eq('82 ms')], check=82)
K.calc('m', 'A plain integer key ends at 2,147,483,647. A table gets 500 new rows per second. After how many days, rounded down, is it full?', '49', 'Seconds first, then days.', ['2,147,483,647 ÷ 500 = 4,294,967 seconds.', 'A day has 86,400 seconds. 4,294,967 ÷ 86,400 = 49.7.', eq('49 full days')], check=2147483647 // 500 // 86400)
K.calc('m', 'A nested loop compares 2,000 customers with 30,000 orders pair by pair. A hash join touches each row once. How many times fewer steps does the hash join need, rounded to a whole number?', '1875', 'Multiply for one, add for the other.', ['2,000 × 30,000 = 60,000,000 comparisons.', '2,000 + 30,000 = 32,000 rows.', eq('60,000,000 ÷ 32,000 = 1,875')], check=1875)
K.calc('h', 'The planner counts 1 point for a page read in order and 4 points for a page read out of order. A table has 10,000 pages. An index lookup needs one random page for each matching row, and the pages of the index are ignored. For how many matching rows do both ways cost the same?', '2500', 'Set the two costs equal.', ['The scan costs 10,000 × 1 = 10,000 points.', 'The index costs 4 points for each row.', eq('10,000 ÷ 4 = 2,500 rows')], check=2500)
K.calc('h', 'A table has 6 indexes. Every new row changes one page of the table and one page of each index. How many page changes per second do 300 inserts per second cause?', '2100', 'The table counts too.', ['1 + 6 = 7 pages per row.', '300 × 7.', eq('2,100 page changes per second')], check=2100)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('leftjoin', 'm', 'A left join with a lookup table',
         '<p>Write <code>left_join(customers, orders)</code>. customers is a list of <code>(id, name)</code> and orders is a list of <code>(order_id, customer_id)</code>. Return a list of <code>(name, order_id)</code>. Go through the customers in their order, and through the orders of each customer in their order. A customer without orders appears once with <code>None</code>. Build a lookup table first, so that you go through the orders only once.</p>',
         '''
def left_join(customers, orders):
    # your code here
    return []
''', [('left_join([(1, "Asha"), (2, "Bilal"), (3, "Chen")], [(100, 1), (101, 1), (102, 2)])', [('Asha', 100), ('Asha', 101), ('Bilal', 102), ('Chen', None)]), ('left_join([(5, "Dina")], [])', [('Dina', None)]), ('left_join([(1, "A"), (2, "B")], [(9, 2), (8, 7), (7, 2)])', [('A', None), ('B', 9), ('B', 7)]), ('left_join([], [(1, 1)])', [])],
         '''
def left_join(customers, orders):
    by_customer = {}
    for order_id, customer_id in orders:
        by_customer.setdefault(customer_id, []).append(order_id)
    result = []
    for cid, name in customers:
        for order_id in by_customer.get(cid, [None]):
            result.append((name, order_id))
    return result
''', 'Collect the orders by customer number in a dictionary of lists.', '<p>This is a hash join. The dictionary is built with one pass over the orders, and each customer is one lookup. In the third test, order 8 belongs to customer 7, who does not exist. It does not appear, because a LEFT JOIN keeps all rows of the left side only. The tempting version is a loop inside a loop. It gives the same answer and takes customers × orders steps.</p>')
K.assign('batchtransfer', 'h', 'Transfers that happen completely or not at all',
         '<p>Write <code>run_batch(accounts, transactions)</code>. accounts is a dictionary from name to balance. Each transaction is a list of transfers <code>(source, target, amount)</code>. The transfers of one transaction are carried out in order. If a name is unknown, or if a balance would become negative, the whole transaction is undone and the next one starts. Return a pair: the final accounts, and a list with <code>True</code> for every committed and <code>False</code> for every undone transaction. Do not change the dictionary that was passed in.</p>',
         '''
def run_batch(accounts, transactions):
    # your code here
    return accounts, []
''', [('run_batch({"a": 100, "b": 0}, [[("a", "b", 60)], [("a", "b", 60)]])', ({'a': 40, 'b': 60}, [True, False])), ('run_batch({"a": 100, "b": 0, "c": 0}, [[("a", "b", 50), ("b", "c", 70)], [("a", "c", 10)]])', ({'a': 90, 'b': 0, 'c': 10}, [False, True])), ('run_batch({"a": 5}, [[("a", "x", 1)]])', ({'a': 5}, [False])), ('run_batch({"a": 5}, [])', ({'a': 5}, []))],
         '''
def run_batch(accounts, transactions):
    state = dict(accounts)
    done = []
    for transfers in transactions:
        draft = dict(state)
        ok = True
        for source, target, amount in transfers:
            if source not in draft or target not in draft or draft[source] < amount:
                ok = False
                break
            draft[source] -= amount
            draft[target] += amount
        if ok:
            state = draft
        done.append(ok)
    return state, done
''', 'Work on a copy, and replace the original only at the end.', '<p>The copy plays the part of the private changes before COMMIT, and the single line state = draft is the commit. In the second test the first transfer of 50 was fine and the second one failed, so the 50 must go back too. A program that changes the balances directly passes the first test and fails this one, which is the same trap as an UPDATE without BEGIN.</p>')

K.must('Keys', 'A primary key names one row and never changes, use bigint. A foreign key points to it, and the database refuses a pointer to nothing.')
K.must('Joins', 'One result row per matching pair. LEFT JOIN keeps rows without a partner. Give the foreign key an index, and avoid one query per row.')
K.must('Index', 'A B-tree finds one row of a million in about 4 pages. It helps with exact values, ranges and beginnings, and it slows every write.')
K.must('Plan', 'EXPLAIN (ANALYZE, BUFFERS). Read from the inside out and compare guessed rows with real rows. Wrong statistics make wrong plans.')
K.must('ACID', 'All or nothing, declared rules hold, transactions do not spoil each other, commits survive a crash. The default level still allows lost updates.')

T = K.topic(
    slug='sd-db-basics', topic='sd-db-basics', step=(1, 'How data is kept', 'sd-d1', 'Databases from the first table on: keys, joins, indexes and transactions, the different shapes of data, how engines store it and how it is written as bytes.', 'Beginner'),
    title='Database basics for design', short='Database basics', badge='3.1', minutes=130,
    lead='Everything about databases that the rest of the course needs, from zero, on a real Postgres: tables and SQL, keys, joins, how an index finds one row among a million in four pages, how to read a query plan, and how transactions keep money from disappearing.',
    desc='database basics, tables, SQL, primary key, foreign key, normalization, joins, left join, index, B-tree, query plan, EXPLAIN ANALYZE, statistics, transactions, ACID, isolation, lost update, locking, durability, Postgres',
    summary='Tables, keys, joins, indexes, query plans and transactions from zero, every step run and measured on a real Postgres 16.',
    keywords=['database', 'SQL', 'index', 'join', 'transaction', 'ACID', 'query plan', 'Postgres'],
    recap='<p>One fact in one place, a key for each row, an index for each important question, and BEGIN and COMMIT around changes that belong together.</p>',
    added='2026-12-25')
