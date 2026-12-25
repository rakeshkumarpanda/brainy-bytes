# Backend engineering 6.5: many customers on one system. Checked against the PostgreSQL 18 documentation on row security
# (default deny, owners, FORCE, BYPASSRLS, unique checks as a covert channel), CVE-2024-10976 (14 November 2024), the AWS
# whitepaper on tenant isolation (silo, pool, bridge, marked as historical), the PgBouncer feature table, "Herding elephants"
# by Notion (6 October 2021), "Shard balancing" by Shopify (24 September 2021), the report of Atlassian on its outage of April
# 2022, and the AWS article on fairness in multi-tenant systems. The programs ran on Postgres 16 and redis-server 7.0.15. Read
# December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-multi-tenancy')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('keys', r'''
# The database is right, and still a customer sees foreign numbers. Three places that forgot the tenant.
from contextvars import ContextVar

orders = [("north", 1, 40), ("south", 1, 900), ("south", 2, 70)]
tenant = ContextVar("tenant")                                 # set once at the entrance of each request
cache = {}

def total(key):
    if key not in cache:
        cache[key] = sum(s for t, n, s in orders if t == tenant.get())
    return cache[key]

for name in ("north", "south"):
    tenant.set(name)
    print(f"{name}: key 'total' gives {total('total')}, key with tenant gives {total((name, 'total'))}")

def order(number):                                            # the lookup forgets the tenant
    return next(o for o in orders if o[1] == number)

def order_safe(number):
    return next((o for o in orders if o[0] == tenant.get() and o[1] == number), None)

print("south asks for order 1:", order(1), "| with the tenant:", order_safe(1))

queue = [{"job": "send invoice", "order": 1}]                 # which order 1?
queue_safe = [{"job": "send invoice", "order": 1, "tenant": "south"}]
tenant.set("nobody")                                          # the worker runs later, outside of any request
job = queue_safe[0]
tenant.set(job["tenant"])
print("the worker with the tenant in the job:", order_safe(job["order"]))
print("the worker without it:", "does not know whose order", queue[0]["order"], "is meant")
''')

RLS = r'''
# Row level security on a real Postgres: the database adds the condition on the tenant by itself.
import os

import psycopg

admin = psycopg.connect(os.environ["SD_PG_DSN"], autocommit=True)
admin.execute("""
    CREATE ROLE rls_owner; CREATE ROLE rls_app; GRANT CREATE ON SCHEMA public TO rls_owner;
    SET ROLE rls_owner;
    CREATE FUNCTION me() RETURNS int STABLE LANGUAGE sql AS $$ SELECT NULLIF(current_setting('app.tenant', true), '')::int $$;
    CREATE TABLE invoice (tenant_id int NOT NULL DEFAULT me(), id int NOT NULL, sum int, PRIMARY KEY (tenant_id, id));
    CREATE TABLE coupon  (code text PRIMARY KEY, tenant_id int NOT NULL DEFAULT me());
    INSERT INTO invoice VALUES (1, 1, 40), (1, 2, 70), (2, 1, 900);
    INSERT INTO coupon VALUES ('SUMMER', 2);
    ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
    ALTER TABLE coupon  ENABLE ROW LEVEL SECURITY;
    CREATE POLICY own ON invoice USING (tenant_id = me()) WITH CHECK (tenant_id = me());
    CREATE POLICY own ON coupon  USING (tenant_id = me()) WITH CHECK (tenant_id = me());
    GRANT SELECT, INSERT, UPDATE, DELETE ON invoice, coupon TO rls_app;
    RESET ROLE;
""")


def ask(role, tenant, sql):
    with admin.transaction(), admin.cursor() as c:              # one transaction is one request
        c.execute(f"SET LOCAL ROLE {role}")
        if tenant:
            c.execute("SELECT set_config('app.tenant', %s, true)", (str(tenant),))    # true: only for this transaction
        try:
            with admin.transaction():
                c.execute(sql)
                return c.fetchall() if c.description else f"{c.rowcount} rows changed"
        except psycopg.Error as e:
            return "ERROR " + str(e).split("\n")[0]


ALL = "SELECT tenant_id, id, sum FROM invoice ORDER BY 1, 2"
print("tenant 1 asks for everything:", ask("rls_app", 1, ALL))
print("tenant 2 asks for everything:", ask("rls_app", 2, ALL))
print("no tenant set:               ", ask("rls_app", None, ALL))
print("1 changes invoices of 2:     ", ask("rls_app", 1, "UPDATE invoice SET sum = 0 WHERE tenant_id = 2"))
print("1 writes a row for 2:        ", ask("rls_app", 1, "INSERT INTO invoice VALUES (2, 9, 5)"))
print("1 writes without a tenant:   ", ask("rls_app", 1, "INSERT INTO invoice (id, sum) VALUES (3, 5) RETURNING tenant_id, id"))
print("1 takes a coupon name of 2:  ", ask("rls_app", 1, "INSERT INTO coupon (code) VALUES ('SUMMER')"))
print("the owner of the table:      ", len(ask("rls_owner", 1, ALL)), "rows")
admin.execute("ALTER TABLE invoice FORCE ROW LEVEL SECURITY")
print("the owner after FORCE:       ", len(ask("rls_owner", 1, ALL)), "rows")
print("a superuser:                 ", len(ask("postgres", 1, ALL)), "rows")
admin.execute("CREATE VIEW report AS SELECT * FROM invoice; GRANT SELECT ON report TO rls_app")
print("a view made by a superuser:  ", len(ask("rls_app", 1, "SELECT * FROM report")), "rows")
admin.execute("ALTER VIEW report SET (security_invoker = true)")
print("the view with the rights of the caller:", len(ask("rls_app", 1, "SELECT * FROM report")), "rows")
admin.execute("DROP OWNED BY rls_owner, rls_app CASCADE; DROP ROLE rls_owner, rls_app")
'''

POOL = r'''
# A connection is used by one request after another. What does the second one find there?
import os

import psycopg

admin = psycopg.connect(os.environ["SD_PG_DSN"], autocommit=True)
admin.execute("""
    CREATE ROLE pool_app;
    CREATE TABLE invoice (tenant_id int, id int, sum int);
    INSERT INTO invoice SELECT n % 500 + 1, n, n % 90 FROM generate_series(1, 200000) n;
    ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
    CREATE POLICY own ON invoice USING (tenant_id = NULLIF(current_setting('app.tenant', true), '')::int);
    GRANT SELECT ON invoice TO pool_app;
    ANALYZE invoice;
""")
shared = psycopg.connect(os.environ["SD_PG_DSN"], autocommit=True)      # the one connection of our small pool
shared.execute("SET ROLE pool_app")
COUNT = "SELECT count(*), min(tenant_id) FROM invoice"


def careless(tenant):
    if tenant:                                                          # a bug: some path forgets to set it
        shared.execute(f"SET app.tenant = '{int(tenant)}'")             # stays until the connection is closed
    return shared.execute(COUNT).fetchone()


def careful(tenant):
    with shared.transaction():
        if tenant:
            shared.execute("SELECT set_config('app.tenant', %s, true)", (str(tenant),))
        return shared.execute(COUNT).fetchone()                         # the setting ends with the transaction


print("careless, request of tenant 7:       ", careless(7))
print("careless, next request forgets it:   ", careless(None), "<- rows of tenant 7")
shared.execute("RESET app.tenant")
print("careful, request of tenant 7:        ", careful(7))
print("careful, next request forgets it:    ", careful(None))


def plan():
    with shared.transaction():
        shared.execute("SELECT set_config('app.tenant', '7', true)")
        lines = [r[0] for r in shared.execute("EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF, BUFFERS) SELECT sum(sum) FROM invoice")]
    pages = next(l for l in lines if "Buffers" in l).split(":")[1].replace("shared", "").split()
    scan = next(l for l in lines if "Scan" in l).replace("->", "").split(" on ")[0].split(" (")[0].strip()
    return scan, sum(int(p.split("=")[1]) for p in pages if p.startswith(("hit", "read"))), "pages of 8 KB"


print("without an index:                    ", *plan())
admin.execute("CREATE INDEX ON invoice (tenant_id, id)")
admin.execute("VACUUM ANALYZE invoice")
print("with an index that begins with tenant:", *plan())
shared.close()
admin.execute("DROP OWNED BY pool_app; DROP ROLE pool_app")
'''

K.code('fair', r'''
# One worker, one big customer and two small ones. Who waits how long?
from collections import OrderedDict, deque

jobs = [(0, "whale", i) for i in range(12)] + [(1, "asha", 0), (1, "ben", 0), (2, "asha", 1)]     # (second, tenant, number)

def run(jobs, fair):
    todo, now, waits = deque(sorted(jobs, key=lambda j: j[0])), 0, {}
    lines = OrderedDict()                                     # one waiting line for each tenant
    while todo or lines:
        while todo and todo[0][0] <= now:
            job = todo.popleft()
            lines.setdefault(job[1] if fair else "all", deque()).append(job)
        if lines:
            name, line = next(iter(lines.items()))            # the tenant whose turn it is
            start, tenant, _ = line.popleft()
            waits.setdefault(tenant, []).append(now - start)
            del lines[name]
            if line:
                lines[name] = line                            # back to the end of the round
        now += 1                                              # each job takes one second
    return waits

for name, fair in (("one line for all", False), ("one line for each", True)):
    print(name)
    for tenant, w in run(jobs, fair).items():
        print(f"   {tenant:5s} waits {w}, on average {sum(w) / len(w):.1f} s")
''', long=True)

QUOTA = r'''
# Two limits for each customer: requests in a second, and expensive jobs at the same time. The plan decides the numbers.
import os

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
PLANS = {"free": {"rate": 2, "burst": 4, "jobs": 1}, "team": {"rate": 20, "burst": 40, "jobs": 3}}
tenants = {"small": "free", "whale": "team"}

BUCKET = r.register_script("""
local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
local rate, burst, now = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
local tokens = math.min(burst, (tonumber(b[1]) or burst) + (now - (tonumber(b[2]) or now)) * rate)
local ok = tokens >= 1
if ok then tokens = tokens - 1 end
redis.call('HSET', KEYS[1], 'tokens', tostring(tokens), 'at', tostring(now))
redis.call('EXPIRE', KEYS[1], math.ceil(burst / rate) + 1)
if ok then return {1, '0'} end
return {0, tostring((1 - tokens) / rate)}
""")

SLOT = r.register_script("""
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])         -- slots of workers that died
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) then return 0 end
redis.call('ZADD', KEYS[1], ARGV[3], ARGV[4])
return 1
""")


def request(tenant, now):
    p = PLANS[tenants[tenant]]
    ok, wait = BUCKET(keys=[f"rate:{tenant}"], args=[p["rate"], p["burst"], now])
    return "200" if ok else f"429 try again in {float(wait):.1f} s"


def begin(tenant, job, now, lease=300):
    ok = SLOT(keys=[f"jobs:{tenant}"], args=[now, PLANS[tenants[tenant]]["jobs"], now + lease, job])
    return "started" if ok else "waits"


answers = [request("whale", 100.0) for _ in range(60)]
print("whale sends 60 requests at once:", answers.count("200"), "served, the next answer:", answers[-1])
print("small, in the same moment:      ", [request("small", 100.0) for _ in range(5)])
print("small, one second later:        ", [request("small", 101.0) for _ in range(3)])
print("whale starts four exports:      ", [begin("whale", f"export-{i}", 100) for i in range(4)])
print("small starts one:               ", begin("small", "export-1", 100))
r.zrem("jobs:whale", "export-0")
print("one of the whale is finished:   ", begin("whale", "export-3", 160))
print("a worker died without a word:   ", begin("small", "export-2", 200), "| after its lease:", begin("small", "export-2", 401))
'''

MOVE = r'''
# A large customer moves from the shared database into one of its own, while people go on working.
import os
import threading
import time

import psycopg

dsn = os.environ["SD_PG_DSN"]
old = psycopg.connect(dsn, autocommit=True)
old.execute("DROP DATABASE IF EXISTS own_house WITH (FORCE)")
old.execute("CREATE DATABASE own_house")
new_dsn = dsn.replace("dbname=" + old.info.dbname, "dbname=own_house")
new = psycopg.connect(new_dsn, autocommit=True)
TABLE = "CREATE TABLE item (tenant_id int, id int, stock int, PRIMARY KEY (tenant_id, id))"
old.execute(TABLE)
new.execute(TABLE)
old.execute("""
    INSERT INTO item SELECT t, n, 100 FROM generate_series(1, 3) t, generate_series(1, 20000) n;
    CREATE TABLE home (tenant_id int PRIMARY KEY, place text NOT NULL);
    INSERT INTO home VALUES (1, 'shared'), (2, 'shared'), (3, 'shared');
    CREATE TABLE touched (seq bigint GENERATED ALWAYS AS IDENTITY, tenant_id int, id int);
    CREATE FUNCTION note() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN INSERT INTO touched (tenant_id, id) VALUES (COALESCE(NEW.tenant_id, OLD.tenant_id), COALESCE(NEW.id, OLD.id)); RETURN NULL; END $$;
    CREATE TRIGGER note AFTER INSERT OR UPDATE OR DELETE ON item FOR EACH ROW EXECUTE FUNCTION note();
""")
stop, sold, slowest = threading.Event(), 0, 0.0


def shop():                                                     # the application: sells one piece after another
    global sold, slowest
    a, b, n = psycopg.connect(dsn), psycopg.connect(new_dsn), 0
    while not stop.is_set():
        n, start = n % 20000 + 1, time.monotonic()
        with a.transaction():                                   # FOR SHARE: nobody can move the home during this sale
            place = a.execute("SELECT place FROM home WHERE tenant_id = 2 FOR SHARE").fetchone()[0]
            if place == "shared":
                a.execute("UPDATE item SET stock = stock - 1 WHERE tenant_id = 2 AND id = %s", (n,))
        if place == "own":
            with b.transaction():
                b.execute("UPDATE item SET stock = stock - 1 WHERE tenant_id = 2 AND id = %s", (n,))
        sold, slowest = sold + 1, max(slowest, time.monotonic() - start)


def catch_up(source):                                           # bring every touched row to its present state
    with source.transaction(force_rollback=False):
        ids = [r[0] for r in source.execute("DELETE FROM touched WHERE tenant_id = 2 RETURNING id")]
        rows = source.execute("SELECT * FROM item WHERE tenant_id = 2 AND id = ANY(%s)", (ids,)).fetchall()
        with new.transaction(), new.cursor() as c:
            c.execute("DELETE FROM item WHERE tenant_id = 2 AND id = ANY(%s)", (ids,))
            with c.copy("COPY item FROM STDIN") as out:
                for row in rows:
                    out.write_row(row)
    return len(ids)


def sums(db):
    return db.execute("SELECT count(*), sum(stock), sum(hashint8(id::bigint * 1000 + stock)) FROM item WHERE tenant_id = 2").fetchone()


worker = threading.Thread(target=shop)
worker.start()
last, copied = 0, 0
while True:                                                     # 1. copy in small pieces
    rows = old.execute("SELECT * FROM item WHERE tenant_id = 2 AND id > %s ORDER BY id LIMIT 2000", (last,)).fetchall()
    if not rows:
        break
    with new.cursor() as c, c.copy("COPY item FROM STDIN") as out:
        for row in rows:
            out.write_row(row)
    last, copied = rows[-1][1], copied + len(rows)
    time.sleep(0.05)
print("1 copied", f"{copied:,}", "rows, and meanwhile the shop went on selling:", sold > 100)
rounds = 0
while catch_up(old) > 20 and rounds < 50:                       # 2. catch up until almost nothing is left
    rounds += 1
print("2 caught up, the rest is small:", rounds < 50)
with old.transaction():                                         # 3. close the door for a moment
    old.execute("SELECT 1 FROM home WHERE tenant_id = 2 FOR UPDATE")
    catch_up(old)
    a, b = sums(old), sums(new)
    print("3 both sides equal:", a == b)
    if a == b:
        old.execute("UPDATE home SET place = 'own' WHERE tenant_id = 2")
before = sold
time.sleep(0.5)
stop.set()
worker.join()
print("4 the shop sells in the new house:", sold > before)
print("  sold pieces missing in the books:", sold - (2_000_000 - sums(new)[1]))
print("  slowest sale under half a second:", slowest < 0.5)
print("  the other customers did not move:", old.execute("SELECT count(*) FROM item WHERE tenant_id <> 2").fetchone()[0], "rows")
print("5 days later, remove the old copy: ", old.execute("DELETE FROM item WHERE tenant_id = 2").rowcount, "rows")
new.close()
old.execute("DROP DATABASE own_house WITH (FORCE)")
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('models', 'House, flat or shared flat: silo, pool and bridge', f'''
<h3>Three ways to live in a city</h3>
<p>Some families have a house of their own. They hear nobody, they can paint the walls in any colour, and if a pipe bursts, only they get wet. They also pay for the whole roof and mow the lawn. Others live in a block of flats, where one roof and one lift serve sixty families. It is much cheaper for each. But if the lift is broken, everybody walks, and the neighbour with the drums is heard on four floors. And there are streets in which both stand side by side, with a few large houses and one tall block.</p>
<p>When you sell software that companies use over the internet, each company is a family. We call it a <b>tenant</b>, the word for somebody who rents a place. The question where the data and the programs of each tenant live is the first and the most expensive decision of such a system, which is called <b>multi-tenant</b> because it has many of them. The picture fails where it is most important. A neighbour in a block cannot walk through the wall by mistake. In software he can, because a wall is often nothing more than one condition in a query, and somebody can forget it.</p>
<h3>Three words for three plans</h3>
<p>If every tenant has everything for itself, for example an own database, this is the <b>silo</b>. If all share everything and only a column says to whom a row belongs, it is the <b>pool</b>. If some parts are shared and others are not, or if large tenants live alone and small ones together, it is the <b>bridge</b>. Most grown systems end up with a bridge, whether they have planned it or not.</p>
<p>In the player you see six customers of very different size. Look at the number of databases, and at how many customers stand still when one database fails.</p>
{viz('sdtmodels')}
<p>With silos there are six databases, and a failure hits one customer. In the pool there is only one, and a failure hits all six. The bridge has three. The two large customers live alone, the four small ones share, and if the shared one fails, four are affected. The line between large and small is a number that you choose, and you can move it later. So you should be able to move a customer from one side to the other, which is the topic of the last lesson.</p>
<h3>The bill, by hand</h3>
{steps('500 customers, of whom 480 are very small', [
    'Silo: a small managed database with a replica costs, let us say, 60 euros a month. 500 × 60 = 30,000 euros.',
    'Pool: one strong pair of machines carries all for 1,500 euros. That is 3 euros for each customer.',
    'Bridge: 20 large ones apart, 20 × 60 = 1,200, plus a smaller pool for 1,000. Together 2,200 euros.',
    'A new column: one migration in the pool, 21 in the bridge, 500 in the silo.',
    'If one migration in 200 fails and needs a person, the silo gives you 2 or 3 bad evenings with every release.'])}
<p>The prices are invented, the proportions are typical. Small customers cost almost nothing in a pool, because most of them are asleep at any given moment, and those who are awake share the machine. In a silo each one keeps a machine warm that has nothing to do. The last two steps are what people forget. Five hundred databases are five hundred backups, five hundred alarms and five hundred versions of a schema that drift apart if you are not careful.</p>
<h3>What the silo gives you for the money</h3>
<p>Some customers will ask for it, and they have reasons. A bank may demand that its data have a key of their own, or that they stay in one country. A silo makes this simple. It also makes other things simple that are hard in a pool. You can restore the backup of one customer without touching the others. You can delete a customer by deleting a database. You can tell exactly what he costs. And one customer cannot fill the memory that another one needs.</p>
<p>The restore deserves a second look, because everybody believes that backups solve it. In a pool the backup contains all customers. If one of them deletes half of his projects by mistake and asks for the state of yesterday, you cannot simply restore the database, since the 499 others have worked in the meantime. You have to load the old backup somewhere else, pick out the rows of one customer and put them back without destroying what is new. If you have never practised this, it takes days.</p>
{story('883 sites in 23 minutes', '5 April 2022', '<p>Atlassian wanted to remove an old app from some customers. The script got the numbers of the sites in place of the numbers of the app, and it deleted 883 sites of 775 customers within 23 minutes. Backups existed. But the data of these customers lay in stores that they shared with others, so a simple restore was not possible. Each site had to be rebuilt in many steps. The first ones came back after days, and the last ones only after almost two weeks. The company then built tools for restoring many customers at the same time and changed deletion so that it first only hides things.</p>', 'https://atlassian.com/engineering/post-incident-review-april-2022-outage')}
<h3>It is not one decision but many</h3>
<p>You can decide for each part of the system. The web servers can be shared by all, because they keep nothing. The database can be a bridge. The files can lie in one bucket with a prefix for each customer. The search index of the largest customer can be its own. For each part ask two questions: what happens if somebody sees too much here, and what happens if one customer uses too much here.</p>
{versus('Where to put a new customer', ['', 'Silo', 'Pool', 'Bridge'], [
    ['Cost of a small customer', 'High', 'Almost nothing', 'Almost nothing'],
    ['A failure hits', 'One', 'All in this pool', 'One, or one pool'],
    ['A forgotten condition', 'Finds nothing foreign', 'Shows foreign rows', 'Shows foreign rows in the pool'],
    ['Restore of one', 'Simple', 'Hard work', 'Depends on the place'],
    ['Changing the schema', 'As often as there are customers', 'Once', 'A few times']],
    'Begin with a pool and the tenant in every key. Give a silo to those who need it and pay for it.')}
<p>In words: start with a pool, since it is the only plan in which a hundred free customers do not ruin you. From the first day build it as if there were several pools, with a small table that says where each customer lives. Then a second pool, a silo for a bank or a pool in another country is only a new line in this table. If you have ten customers who pay a lot each and will never have more than fifty, take silos and enjoy the quiet.</p>
<p>A common belief is that a login already separates the customers. A login says who somebody is. It does not stop a query without a condition from reading all rows. The guide of AWS on this topic says it in one sentence, that authentication and authorization are not the same as isolation. How the condition becomes part of the table itself is shown two lessons from here. For now remember the city: share what is cheap to share, separate what must not fall together, and keep the address of every family in one book.</p>
''', kw=['tenant', 'multi-tenancy', 'SaaS', 'silo', 'pool', 'bridge', 'isolation', 'blast radius', 'per tenant restore', 'tenant catalog'])

K.lesson('context', 'The name on every box: carrying the tenant along', f'''
<h3>A moving company with one lorry</h3>
<p>Three families move on the same day, and one lorry takes everything. Before the first box is carried out, the foreman gives each family a roll of coloured stickers and says: a sticker on every box, no exception. In the evening there is one box without a colour. It contains somebody's passports. Nobody knows whose, so somebody opens it, and now a stranger has seen them. No box was stolen. One sticker was missing.</p>
<p>In a pool every piece of data travels in a common lorry. The tables are only one part of the way. Data also pass through caches, queues, files, search indexes, logs and reports, and at each station the sticker can get lost. The number of the tenant is the sticker. The difference to the lorry is the amount: your system carries a million boxes in an hour, and nobody looks at them. So the sticking must be done by the building and not by the good will of people.</p>
<h3>From where the number comes</h3>
<p>The number has to be found once, at the entrance, from something that cannot be faked. That is the session or the token from the last chapters. It may not come from a field in the request that the client can fill in, because then a customer changes a 1 into a 2. If the address contains the name of the customer, such as <code>north.app.example</code>, compare it with the token. A person who works for two customers chooses one at the login, and the token speaks about this one.</p>
<p>From then on the number travels as <b>tenant context</b>, a small piece of information that belongs to the present request and that every part of the program can read without getting it as a parameter. Most languages have a tool for this. When the request calls another service, the number goes into the inner note that we wrote in the last chapter. When it writes a job into a queue, the number goes into the job.</p>
<h3>Three places where the sticker gets lost</h3>
<p>The program has two customers, called north and south, with a correct table. Still south sees the numbers of north. Watch which key the cache uses, and what happens to the order with the number 1.</p>
{run('keys')}
<p>North asks first, and its total of 40 is stored under the key total. Then south asks and gets 40 as well, although its own total is 970. The query was right and never ran, because the cache answered first. With the tenant in the key both get their own number. In the third line south asks for order 1 and sees the one of north, since both have an order 1. In the last lines a worker runs later. Its job carries the tenant, so it finds the right order. Without the sticker the worker can only guess, and in real systems a worker that guesses takes the first one it finds.</p>
<p>If you change the order in which the customers ask, the mistake moves to the other side. That is the unpleasant part of it. In a test with one customer you will never see it, and with two customers it depends on who comes first.</p>
<h3>The tenant belongs into every key</h3>
{cfg('Tables that cannot mix customers', """
CREATE TABLE customer_order (
  tenant_id int  NOT NULL REFERENCES tenant (id),
  id        int  NOT NULL,
  town      text NOT NULL,
  PRIMARY KEY (tenant_id, id)
);
CREATE TABLE order_item (
  tenant_id int NOT NULL,
  order_id  int NOT NULL,
  line      int NOT NULL,
  cups      int NOT NULL,
  PRIMARY KEY (tenant_id, order_id, line),
  FOREIGN KEY (tenant_id, order_id) REFERENCES customer_order (tenant_id, id)
);
""", {2: 'Every table has this column, also the small ones that could find it by a join.', 5: 'The tenant comes first. All rows of one customer stand together in the index.', 13: 'An item can only belong to an order of the same tenant. The database refuses anything else.'}, lang='sql')}
<p>Three advantages come out of this one habit. The rows of one customer stand side by side in the index, so his queries read few pages. A line of an order can never point to the order of another customer, because the foreign key contains both columns. And if you later divide the table over several machines, the tenant is the natural key for it, and all data of one customer stay together. We saw in the chapter on partitioning how expensive it is to introduce such a key later. A name that must be unique, such as a coupon, should also be unique only together with the tenant, for a reason that the next lesson shows.</p>
{steps('One click and its six stickers, by hand', [
    'The gateway reads the session: person u-17, tenant 42.',
    'The cache is asked for the key <code>42:orders:latest</code>.',
    'The query runs in a transaction that has the tenant 42.',
    'The PDF is written to the file <code>42/invoices/881.pdf</code>.',
    'The job for the mail contains the tenant 42, the number of the invoice and nothing else.',
    'Every line in the log carries tenant=42, so that support can filter for it.'])}
<h3>Places that people forget</h3>
<p>Make a list of all stores of your system and ask for each how it separates customers. The search index needs a filter that is always added. Exports and reports are often built by a script that runs with all rights. Metrics may show the name of a customer to others in a public dashboard. A vector store for the search of a language model holds texts of all customers, and the nearest text can be a foreign one. Error messages and logs contain pieces of data. Links to files that were signed for one customer must not contain only a running number. And there are the tools of your own support, in which somebody opens the wrong customer because two have the same name.</p>
{field('a system in which customers must not meet', [
    ['One customer sees the numbers of another, once', 'Look at the cache first. Search the code for keys without a tenant, and let one function build all keys.'],
    ['It happens only after a job in the night', 'The worker keeps the tenant of the last job. Set it for each job and clear it afterwards.'],
    ['A test never finds it', 'Test with two customers that have the same numbers for orders, and mix their requests.'],
    ['Nobody knows who has seen what', 'Write tenant and person into the log for every access to data of customers.']])}
<h3>Make it hard to do wrong</h3>
<p>Do not ask thirty programmers to think of the sticker each time. Give them one function that builds keys for the cache, and let it stop with an error when no tenant is set. Do the same for the names of files, for jobs and for calls to the search. If the number is missing, the program must fail and never go on without it. A small rule in the build can look for direct calls that avoid these functions.</p>
<p>All of this has a price. The number is written into millions of rows and keys, and for some data it feels silly, because an item belongs to an order and the order belongs to a customer. Pay it. Four bytes for each row are cheaper than one conversation with a customer who has seen foreign data. Only data that truly belong to everybody, such as a list of countries, need no sticker, and these should lie in a place of their own.</p>
<p>Many people think that a separate table for each customer in the same database is a good way in the middle. It works with 50. With 20,000 customers and 100 tables each, the database has to manage 2 million tables, every migration runs 20,000 times, and the programs that list tables become slow. The number in the key scales, and tables do not. So find the tenant once, from proof and not from a wish, stick it on everything, and let every box without a sticker stop the lorry.</p>
''', kw=['tenant context', 'cache key', 'composite key', 'foreign key', 'data leak', 'queue', 'worker', 'context variable', 'tenant_id'])

K.lesson('rls', 'A wall inside the table: row level security', f'''
<h3>The librarian with coloured glasses</h3>
<p>Imagine an archive in which the files of all customers stand on one shelf. A new assistant shall fetch files for customer 1, and somebody tells him each morning to take only the blue ones. One morning nobody says it, and he brings everything. Now give him glasses through which he can see only blue files. You can tell him to bring everything, and he brings what he sees. He cannot make the mistake any more, because for him the others are not there.</p>
<p>These glasses exist in Postgres and are called <b>row level security</b>, short RLS. You attach a rule to a table, a <b>policy</b>, and from then on the database tests every row against it before a query can see it. The assistant is your program, the colour is the number of the tenant, and somebody has to put on the right glasses at the start of each request. The comparison has a gap that we will need later. The manager of the archive wears no glasses, and if your program comes in as the manager, the rule does nothing.</p>
<h3>Why a rule in people's heads fails</h3>
<p>A product with 400 queries has 400 places in which <code>AND tenant_id = 42</code> must stand. Suppose your programmers are excellent and forget it only once in a thousand cases. Then there is still a good chance that one of the 400 is wrong, and more are written every week. Reviews find many of these mistakes and not all. The test with one customer finds none. And in contrast to most errors, nobody complains, because the page shows too much and not too little.</p>
<h3>The policy</h3>
<p>Two statements are needed. The first switches the protection on, and from this moment nobody except the owner and superusers sees anything, as no policy allows it. This is default deny again. The second says which rows may be seen. A policy has two parts. <code>USING</code> decides which existing rows are visible, for reading, changing and deleting. <code>WITH CHECK</code> decides which new or changed rows may be written, so that customer 1 cannot create a row for customer 2.</p>
<p>The database has to know for whom the present request is. Your program tells it with a setting of its own, here called <code>app.tenant</code>, and the policy compares each row with it. Look at the query at the bottom of the code beside the player. It has no condition at all.</p>
{viz('sdtrls')}
<p>Without a policy, the forgotten condition let three foreign rows out. With the policy, the same query returned only the three rows of customer 1. When nobody had set the tenant, the comparison was with nothing, and in SQL nothing is never equal to anything, so no row came out. An empty page is a good kind of failure, because somebody will call you within the hour. The last setting is the trap: the owner of the table sees everything although a policy exists.</p>
<h3>Twelve questions to a real database</h3>
<p>The program creates two roles, one that owns the tables and one for the application, and two tables with policies. Then it asks questions, most of which try to get around the wall. This is how you should test your own wall.</p>
{real('rls', RLS, at(RLS, ("current_setting('app.tenant', true)", 'The word true means: no error if the setting does not exist. After a transaction it can be an empty text, so NULLIF turns that into NULL.'), ('CREATE POLICY own ON invoice', 'USING for what you see, WITH CHECK for what you write.'), ('DEFAULT me()', 'New rows get the tenant of the request by themselves.'), ('SET LOCAL ROLE', 'The application never works as a superuser and never as the owner.'), ("set_config('app.tenant', %s, true)", 'The glasses for this one transaction.'), ('FORCE ROW LEVEL SECURITY', 'Now the policy also counts for the owner of the table.'), ('security_invoker = true', 'The view uses the rights of the one who asks and not of the one who made it.')), needs=('pg',), why='It creates roles and policies in a Postgres.')}
<p>The first lines show what we want. Both customers send the same query and get different rows, and without a tenant the list is empty. Changing the invoices of customer 2 changes 0 rows, without an error, because for customer 1 they do not exist. Writing a row for customer 2 is an error. A row without a tenant gets the right one by itself.</p>
<p>Now the holes. Customer 1 wants to create a coupon with the name SUMMER, which he has never seen, and the answer says that this name exists already. So he has learned something about another customer. Unique keys look at all rows, since otherwise they would not be unique, and the policy does not apply to them. The documentation of Postgres names this a covert channel. The remedy is the key with the tenant in front, as in the table of invoices. The next two lines show the owner, who sees all 4 rows, and only 3 after FORCE. A superuser always sees everything. The view of a superuser reads with his rights, so it hands out all 4 rows to the application, until <code>security_invoker</code> changes that. If you use views, this is the line to remember.</p>
{steps('Which row goes through which test, by hand', [
    'Customer 1 sends UPDATE invoice SET tenant_id = 2 WHERE id = 1.',
    'USING looks at the old row: tenant 1, visible, so it may be changed.',
    'WITH CHECK looks at the new row: tenant 2, not allowed.',
    'The statement ends with an error, and the row stays as it was.',
    'Without WITH CHECK Postgres uses the condition of USING for the new row as well, so this case is safe by default.'])}
<h3>Under the surface</h3>
<p>The policy becomes part of the query before it is planned, so it can use an index like any other condition. Several policies on one table are joined with OR, which surprises people: a second policy that you add for support staff makes more visible and never less. If a rule must hold in any case, declare it as <code>RESTRICTIVE</code>, and it is joined with AND. Some commands do not ask policies at all, for example TRUNCATE, which empties a whole table. So do not give this right to the application.</p>
{story('A policy that remembered too much', '14 November 2024', '<p>The Postgres project repaired a fault with the number CVE-2024-10976. If policies are written for certain roles, and if a query is planned under one role and then used again under another, the old plan could be used with the wrong policy. So rows could be shown or changed that the present role should not have seen. All supported versions got a repair, for example 17.1 and 16.5. Systems with one role for the application and a setting for the tenant, as in this lesson, are not the case described there. The lesson is still general: a wall is software as well, so keep the database up to date.</p>', 'https://www.postgresql.org/support/security/CVE-2024-10976')}
<h3>What it does not do</h3>
<p>RLS protects against mistakes in your queries. It does not protect against somebody who can run any SQL as your application, because he can set <code>app.tenant</code> to 2 himself. For that you need the usual care, above all queries with parameters. It does not help the cache, the queue or the files of the last lesson. And it makes some things harder, for example reports over all customers, which need a role of their own with the right to see everything, used only by that report.</p>
<p>It is said that RLS is slow. A comparison of a number costs almost nothing. What is slow is a policy with a subquery that runs for every row, or a missing index, and the next lesson measures this. Another belief is that with RLS you can leave out the conditions in the queries. You can, and it is better to keep them, because then the reader of the code sees what is meant, and two walls stand where one could have a hole. Let the table itself know to whom each row belongs, connect as a role without special powers, and let a missing tenant mean an empty page.</p>
''', kw=['row level security', 'RLS', 'policy', 'USING', 'WITH CHECK', 'FORCE', 'BYPASSRLS', 'security_invoker', 'covert channel', 'default deny', 'Postgres'])

K.lesson('pool', 'The coat left on the chair: RLS in daily work', f'''
<h3>The shared desk</h3>
<p>In an office without fixed places, people share desks. In the morning Ravi works at desk 4, logs in to the computer there, and goes to lunch without logging out. In the afternoon Mia sits down at the same desk. If she starts her own login, all is well. If she forgets, she writes letters in the name of Ravi, and neither of them notices it for days. The rule of good offices is therefore not that people should remember to log out. The computer logs out by itself when somebody leaves the chair.</p>
<p>The desk is a connection to the database. Opening one takes some milliseconds and some megabytes, so programs keep a few open and lend them to one request after another. This is a <b>connection pool</b>, which we used in the chapter on databases at scale. The login on the computer is the setting <code>app.tenant</code>. The picture is accurate even in its danger, except that your desks change their users a hundred times in a second.</p>
<h3>The setting that stays</h3>
<p>In the last lesson the wall depended on one value that the program sets. In Postgres a value can be set in two ways. <code>SET app.tenant = '7'</code> holds until the connection is closed. The version for one transaction, <code>SET LOCAL</code>, or <code>set_config</code> with <code>true</code> as its last word, disappears by itself when the transaction ends. In a test on your own computer both look the same. With a pool the first one is a coat left on a chair.</p>
<p>The program plays this with one shared connection. The request of customer 7 is followed by one that forgets to set anything, for example because somebody wrote a new address of the API and missed the step.</p>
{real('pool', POOL, at(POOL, ('stays until the connection is closed', 'The careless way. The next request inherits it.'), ("set_config('app.tenant', %s, true)\", (str(tenant),))", 'The careful way. The end of the transaction takes it away, also after an error.'), ('BUFFERS', 'We count pages and not milliseconds, because pages are the same on every machine.'), ('CREATE INDEX ON invoice (tenant_id, id)', 'The tenant comes first, because every query has it.')), needs=('pg',), why='It fills a table with 200,000 rows in a Postgres.')}
<p>In the careless version the second request gets 400 rows of customer 7. The wall stands, the policy works, and the wrong person is behind it. In the careful version the forgetful request gets nothing. The mistake is the same, and only the second one is harmless. If your pool stands outside the program, such as PgBouncer in the mode that lends a connection for one transaction, the first way is forbidden in any case. Its documentation lists SET under the things that never work in this mode, since two statements of the same program can land on two different connections.</p>
<h3>One door for all requests</h3>
<p>So let one single function give out connections. It opens a transaction, sets the tenant from the context of the request, hands over the connection, and ends the transaction. No other code may open one. If there is no tenant in the context, it stops with an error, because an empty page is good and a clear error in the log is better.</p>
{cfg('The only way to the database, as a pattern', """
@contextmanager
def for_tenant():
    tenant = current_tenant.get()
    with pool.connection() as c, c.transaction():
        c.execute("SELECT set_config('app.tenant', %s, true)", (str(tenant),))
        yield c

with for_tenant() as c:
    rows = c.execute("SELECT id, sum FROM invoice ORDER BY id DESC LIMIT 20").fetchall()
""", {3: 'Without a tenant in the context this raises an error, and no query runs.', 4: 'A connection from the pool, and a transaction around everything.', 5: 'The tenant is a parameter and never glued into the text of the SQL.', 9: 'The programmer writes the query as if there were only one customer.'}, lang='text')}
<h3>What the wall costs</h3>
<p>The second half of the output is about speed. The table has 200,000 rows of 500 customers, so each has 400. Without a fitting index Postgres reads the whole table, 1,082 pages of 8 KB, and throws away 499 of 500 rows. With an index on the tenant it reads 404 pages. This is better, but not as much as you may have hoped. The 400 rows of one customer are scattered, nearly each on a page of its own, because the rows of all customers were written in turn.</p>
<p>Real tables have the same problem, since orders of all customers arrive mixed. Three things help. If the query needs only a few columns, put them into the index as well, so that the table is not touched. Ask for the newest 20 and not for all. And for very large tables divide them into partitions by tenant. When a table grows to 100 times this size, the first way reads 100 times as many pages, while the second still reads about 400 for a customer with 400 rows. That is the real gain.</p>
{steps('Is an index enough? By hand', [
    '200 million rows in 1.1 million pages, 50,000 customers with 4,000 rows each.',
    'Without an index: 1.1 million pages of 8 KB are 8.8 GB for each query.',
    'With an index on the tenant, rows scattered: about 4,000 pages, which is 32 MB.',
    'With the newest 20 rows and an index on tenant and time: about 25 pages.',
    'So the index saves a factor of 275, and asking for less saves another 160.'])}
<h3>The planner and the whale</h3>
<p>Postgres plans a query with statistics. Suppose one customer owns 40 percent of the table, and all others have next to nothing. For the whale reading the whole table is right, for the others an index is right. If a plan is made once and used again for everybody, it is wrong for one side. You see this as a query that is fast for all customers except one, or slow for all except one. Look at the plan with the number of the slow customer and not with your own test customer. If nothing else helps, this is one more reason to give the whale a house of its own.</p>
{field('row level security in production', [
    ['A page is empty and should not be', 'The tenant was not set. Raise an error in the function that gives out connections.'],
    ['The migration tool sees no rows', 'It connects as a role to which the policy applies. Give it a role of its own, and keep its password away from the application.'],
    ['A backup is incomplete', 'pg_dump stops with an error if policies would hide rows from it. Use a role that may see everything.'],
    ['One query became slow after the policy came', 'Compare the plans. Often a function in the policy is not marked as STABLE, or the index does not begin with the tenant.']])}
<h3>Test the wall, not only the page</h3>
<p>Write a test that goes through the catalogue of the database and finds every table with a column <code>tenant_id</code> that has no policy or no FORCE. It needs ten lines and runs in every build. The usual accident is not a wrong policy but a new table for which nobody made one. A second test connects as the application, sets no tenant, reads each table and expects zero rows. A third sets customer 1 and tries to write for customer 2. With these three you know that the wall has no gap, today and after the next release.</p>
<p>If you use a database without such policies, build the same with a layer in your program: one place that adds the condition to every query and refuses queries without it. This is weaker, because somebody can go around it, but it is far better than discipline.</p>
<p>One more thing belongs to daily work, namely your own support. Sooner or later somebody has to look at the data of a customer in order to help him. Do not hand out the role that sees everything for this. Let the support tool set the tenant like any other request, for one customer and with the number of the ticket, and write each of these visits into a log that the customer can ask for. Then the wall protects the customers from the mistakes of your colleagues as well.</p>
<p>Many believe that the danger lies in clever attackers. In this part of the system it lies in ordinary things: a connection that was used before, a new table, a view, a script at night. Let the setting die with the transaction, give out connections at one door only, begin each index with the tenant, and let a machine check every week that no table was forgotten.</p>
''', kw=['connection pool', 'SET LOCAL', 'set_config', 'PgBouncer', 'transaction pooling', 'index', 'query plan', 'pages', 'STABLE', 'catalog test'])

K.lesson('quota', 'The neighbour with the drums: quotas and fairness', f'''
<h3>The big order at the copy shop</h3>
<p>In a copy shop with one machine a man puts 3,000 pages on the counter. One minute later a student comes who needs a single page before her exam. A shop with one waiting line lets her stand for an hour. A shop with common sense stops the large job for ten seconds, copies her page and goes on. The man loses ten seconds of an hour and does not even notice it. The shop has done the same amount of work, and one of two people is much happier.</p>
<p>In a pool all customers share machines, and each of them can keep the others from working without wanting to. This is called the <b>noisy neighbour</b>. It is rarely an attack. Somebody imports ten years of old invoices, or a script has an endless loop, or a customer simply has success. A difference to the shop is that you do not see the student. Her request ends in a timeout, the average in your dashboard looks fine because 3,000 pages went well, and she looks for another product.</p>
<h3>First know it, then limit it</h3>
<p>Before you can treat customers fairly, you must see them one by one. Record requests, errors, time and bytes for each tenant, at least for the 50 largest and as a sum for the rest. An alarm on the total does not ring if one customer out of 500 gets nothing but errors. The better question is how many customers have a bad day right now.</p>
<h3>Two kinds of limits</h3>
<p>A limit for the <b>rate</b> says how many requests may come in a second. The token bucket from the chapter on rate limiting does this, with one bucket for each tenant and numbers that depend on the plan. But not all requests are equal. A hundred small ones cost less than one export that runs for five minutes and holds a connection to the database. So you need a second limit for how many expensive things a customer may have running at the same moment, a limit for <b>concurrency</b>. And a third one exists for amounts, such as stored gigabytes or invoices in a month, which is more a matter of the contract than of safety.</p>
<p>The program has both of the first two limits as scripts inside Redis, so that several servers can share them. The small customer has a free plan with 2 requests a second and 1 job, the whale has 20 and 3.</p>
{real('quota', QUOTA, at(QUOTA, ("'burst'" if "'burst'" in QUOTA else '"burst": 4', 'The burst lets somebody be quick for a moment, as when a page loads ten things.'), ("redis.call('ZREMRANGEBYSCORE'", 'Each running job has an end written beside it. If the worker dies, its place becomes free after that.'), ("redis.call('ZCARD'", 'Count and take a place in one step, so that two servers cannot take the last place together.'), ('try again in', 'Tell the client how long to wait, in the header Retry-After.')), needs=('redis',), why='It keeps the limits of all customers in Redis.')}
<p>The whale sends 60 requests at once, and 40 are served, which is its burst. The next is told to come back in 0.1 seconds. In the same moment the small customer still gets its full 4, because the bucket is its own. One second later 2 more are there. Of the four exports of the whale three start and one waits, until the first is finished. The last line is about a worker that died without saying so. Its place is free again after the lease of 300 seconds. Without the end beside each job, the small customer could never export anything again, and support would have to repair it by hand.</p>
<h3>Limits are not yet fairness</h3>
<p>Limits protect the machine. They do not decide who comes next when there is more work than the machine can do, although all customers stay within their limits. For that you need a rule for the waiting line. In the player a large customer brings many jobs, and two small ones come a moment later. Look at the bars for the waiting time.</p>
{viz('sdtfair')}
<p>With one line the small customers waited 7.7 seconds on average and the large one 3.5. With a line for each and one job in turn, the small ones wait 1 second and the large one 6. The machine finished at the same second in both cases. If the large one pays for more, let it have three jobs in its turn, and the small ones still wait only 3.7 seconds. This is called weighted round robin, and it is a promise that you can print on a price list.</p>
<p>Here is the same with a whale of 12 jobs, as a program that you can change.</p>
{run('fair')}
<p>In the common line Asha waits 11 and 12 seconds and Ben 12. In the fair one it is 1, 3 and 2 seconds. The whale waits 7.9 seconds on average in place of 5.5, and its last job starts at second 14 and no longer at 11. That is the price, and it is paid by the one who caused the crowd. If you add five more small customers, the whale waits longer, and none of the small ones feels it much.</p>
{steps('How large may a limit be, by hand', [
    'The shared database can handle 2,000 queries in a second. 500 customers use 1,200 on a normal day.',
    'So 800 are free. If one customer may use up to 400, two whales at the same time still fit.',
    '500 customers × 400 would be 200,000, a hundred times more than exists.',
    'That is allowed, since they never all come together. It is called overcommitment, and airlines sell seats in this way.',
    'For the day on which they do come, the fair line decides, and the alarm rings at 1,600.'])}
<h3>Queues in practice</h3>
<p>A real queue for each of 20,000 customers is heavy in many products. Three cheaper ways come close. Put the jobs of customers who have used up their share into a second, slower queue. Or divide all customers over 16 queues by a hash, so that a whale disturbs only a sixteenth of the others. Or give each customer two random queues out of 16 and put a job into the shorter one, and then hardly any two customers share both. Whatever you take, cut large jobs into small pieces, because a fair line can only step in between two pieces.</p>
<p>Do not forget the resources that nobody counts: connections to the database, memory in the cache, places in a log, and calls to an outside service that has a limit for you as a whole. If one customer uses up your limit at the service for mails, no one can send mails any more.</p>
<h3>Talk about it</h3>
<p>A limit that nobody knows is experienced as a fault. Answer with 429, say which limit it was and when it ends, show the present use in the settings page, and send a message at 80 percent. For a customer who pays well, a person should call before the machine says no. And leave a way to raise a limit for one customer within a minute, without a release, because this will be needed at a weekend.</p>
<p>The usual belief is that enough machines solve the problem and make limits unnecessary. More machines help until the endless loop of a single script has filled them as well. The article of AWS about fairness puts the aim nicely: each customer should have the experience of being alone. You reach it when you count each one separately, limit the rate and the running jobs, serve them in turn, and tell them where they stand.</p>
''', kw=['noisy neighbour', 'quota', 'fairness', 'concurrency limit', 'rate limit', 'round robin', 'weighted', 'lease', '429', 'Retry-After', 'overcommitment', 'shuffle sharding'])

K.lesson('move', 'Moving a large customer while the shop is open', f'''
<h3>A shop changes its address</h3>
<p>A bookshop moves to a larger place across the street, and the owner does not want to close. For a week helpers carry shelf after shelf to the new place, while customers go on buying in the old one. Whenever a book is sold or arrives in the old shop, somebody writes its title on a slip. In the evening they take the slips and correct the new shelves. There are fewer slips each evening, because each round is shorter than the one before. On the last day they lock the door for five minutes, work through the last three slips, count both sides, hang up the sign with the new address and unlock the other door.</p>
<p>This is the whole method for moving a tenant from a pool into a silo, from one pool to another, or to another country. The slips are a list of changes, the counting is a checksum, and the sign is the entry in the table that says where each customer lives. In one respect a database is harder than a bookshop. The customer who stands inside the old shop when the door is locked is a transaction that is still running, and if you do not wait for it, its purchase is lost.</p>
<h3>Why the simple way fails</h3>
<p>You could announce a maintenance window, stop everything for this customer, copy, and start again. For 2 GB this takes minutes and is by far the best way. For a customer with 2 TB it takes many hours, and this customer pays you the most and works around the clock. If you copy without stopping, the rows that change behind the copier are old in the new place. Try it in the player, first with the notes and then without.</p>
{viz('sdtmove')}
<p>With the notes, the three changed rows were brought up to date, two in the catching up and the last one in the short pause. Without them the new house had three old rows, and no step reported an error. The customer would notice a week later that a payment is missing. This is why the comparison before the switch is a step of its own that must be able to say no.</p>
<h3>The five steps</h3>
<p>First, take notes. A trigger can write down the number of each changed row, or you read the log of the database, a method called change data capture that you know from the chapter on delivery. The notes must begin before the copying. Second, copy in small pieces, sorted by the key, with a short pause in between, so that the other customers in the pool do not feel it. Third, catch up again and again until little is left. If the customer writes faster than you catch up, this never ends, so watch whether the rest gets smaller.</p>
<p>Fourth comes the <b>cutover</b>. Stop writing for this one customer, wait for transactions that are still running, bring over the last changes, compare, and change the address. Fifth, keep the old rows for some days. If something is wrong, you need them. Only delete them later, slowly and in small pieces.</p>
{steps('Will it ever end? By hand', [
    '1 TB to copy at 50 MB a second: 20,000 seconds, about 5.6 hours.',
    'The customer changes 2 MB a second. After the copy 40,000 MB have to be caught up.',
    'At 50 MB a second this takes 800 seconds, in which 1,600 MB are new.',
    'The next rounds take 32 seconds, then 1.3 seconds, then almost nothing.',
    'Each round is 25 times shorter than the last. If the customer changed 50 MB a second, it would never end.'])}
<h3>Moving with a shop that never closes</h3>
<p>The program does this with two databases. Three customers with 20,000 rows each live in the shared one. A second thread is the application. It sells one piece after another for customer 2 and does not stop during the whole move. At the end we compare how many pieces it has sold with how many are missing from the stock.</p>
{real('move', MOVE, at(MOVE, ('CREATE TRIGGER note', 'The slips. They are written from the start, before the first row is copied.'), ('FOR SHARE', 'Each sale holds the address of the customer while it runs. Many sales can do this at the same time.'), ('DELETE FROM touched', 'Take the slips and remove them. Those of sales that are still running are not visible yet and come in the next round.'), ('ORDER BY id LIMIT 2000', 'Small pieces with a cursor, as in the chapter on API styles.'), ('FOR UPDATE', 'The locked door. It waits until all running sales are finished, and new ones wait outside.'), ('if a == b', 'Only equal sides allow the switch. Otherwise the door opens again at the old place.'), ('sum(hashint8', 'Number, sum and a fingerprint of all rows.')), needs=('pg',), why='It moves rows between two databases in a Postgres.')}
<p>While 20,000 rows were copied, the shop went on selling. The rest became small, both sides were equal, and the sales continue in the new house. The most important line is the one with the 0: every piece that the application believes to have sold is missing from the stock, not one more and not one less. The slowest sale took less than half a second, and this includes the ones that waited at the locked door. The other two customers still have their 40,000 rows and noticed nothing.</p>
<p>The heart of it is the pair <code>FOR SHARE</code> and <code>FOR UPDATE</code>. Each sale reads the address and holds it until its end. The move wants to change the address, so it has to wait until no sale holds it, and sales that come later wait for the move. If you remove <code>FOR SHARE</code>, a sale can read shared, then the address changes, and then the sale writes into the old house. It is a tiny gap, and with some hundred sales a second it is hit sooner or later.</p>
<h3>The address book</h3>
<p>All this depends on one table that knows where each customer lives, and on every program asking it. Programs keep the answer in memory, so after a move some of them have an old one. In our program the old house itself refuses, because the sale checks the address in the same transaction. Do this in real life, too. The old place must know that a customer has moved away and answer with an error that means ask again. A copy of the address book may be old, and the lock on the old door makes this harmless.</p>
{story('From one database to 480 shards', '6 October 2021', '<p>Notion described how it divided its only Postgres database. The number of the workspace became the key, so that all data of one customer stay together, and there are 480 logical shards on 32 machines, a number that can be divided in many ways. New writes went to the old and the new side through a log. Copying the old data took about three days. Then the team compared the data and for a while also asked the new side in secret with each read and compared the answers. The final switch needed five minutes of maintenance, and users mostly noticed that the product had become faster.</p>', 'https://notion.com/blog/sharding-postgres-at-notion')}
{story('Shops that move without closing', '24 September 2021', '<p>Shopify explained how it balances its databases, which hold many shops each. Every table has the number of the shop, and every shop lives in exactly one database. When some databases have too much to do, a program chooses shops to move. A tool copies the rows in batches and reads the log of the database at the same time. When both sides are almost equal, writing stops for this one shop for a short moment, the last changes go over, and the address in the routing table is changed. The data are verified, and the old rows are removed later. Before, the fullest database had about four times the load of the emptiest, and afterwards about twice.</p>', 'https://shopify.engineering/mysql-database-shard-balancing-terabyte-scale')}
<h3>What is easy to forget</h3>
<p>A customer is more than rows. Files, search index, cache, jobs that wait in a queue, reports in the night and signed links also know the old place. Write a list, and decide for each whether it moves, stays or is built again. Sequences for numbers must start above the highest number that was copied. Permissions and policies must exist in the new place before the first customer arrives. And practise with a small customer of your own first, best your test company, then with a friendly one, and with the whale last.</p>
<h3>Whether to move at all</h3>
<p>Moving takes weeks of preparation, and the machinery must be tested like the product. If you will do it twice, take the maintenance window and an apology. If you run many pools, build it well, because you will use it every week: to empty a machine, to follow a law of a country, to give a growing customer more room. Before that, ask whether the customer is really too large, or whether one bad query makes him look so.</p>
<p>People often think that the copying is the difficult part. Copying is a loop. The difficult part is the second in which the truth changes its address, and the question whether every program has noticed. So take notes before you copy, catch up until little is left, lock the door for a moment, compare before you switch, and keep the old house for a week.</p>
''', kw=['tenant migration', 'cutover', 'change data capture', 'catch up', 'checksum', 'routing table', 'FOR SHARE', 'FOR UPDATE', 'backfill', 'rebalancing', 'Ghostferry'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Models</b>: silo separates, pool saves, bridge does both. Decide for each part, and keep a table of addresses.',
    '<b>Context</b>: find the tenant once from proof, and put it into every key, file, job and log line.',
    '<b>Row level security</b>: a policy in the table. No tenant means no rows. Owners, superusers and views pass it by.',
    '<b>Pools</b>: the setting must end with the transaction. One function gives out connections. Indexes begin with the tenant.',
    '<b>Quotas</b>: limit the rate and the running jobs for each customer, with an end for jobs of dead workers.',
    '<b>Fairness</b>: one line for each customer, served in turn. The total work is the same.',
    '<b>Moving</b>: note, copy, catch up, lock for a moment, compare, switch, and delete much later.'],
    'Next: what a single service must look like inside, so that it starts, serves and stops without losing anything.')}
{ladder('Many families live in one building. Everybody sees only the own flat, nobody may be so loud that others cannot sleep, and a family can move out without a mess.',
        'A tenant column in every table and key, row level security, a setting for each transaction, rate limits for each customer.',
        'A bridge with a routing table, limits on concurrency with leases, fair queues, metrics for each tenant, online moves with verified cutover, restore for one tenant.',
        'Open questions concern exact cost for each tenant in shared systems, isolation inside caches and side channels of shared machines, and fairness across many different resources at once.')}
{setup('the tools of this chapter', [
    ('Postgres 16', 'Windows: the installer from postgresql.org. macOS: <code>brew install postgresql@16</code>. Linux: <code>sudo apt install postgresql</code>. The programs read the connection from <code>SD_PG_DSN</code>.'),
    ('Python packages', 'All systems: <code>python -m pip install "psycopg[binary]" redis</code>.'),
    ('Redis', 'macOS: <code>brew install redis</code>. Linux: <code>sudo apt install redis-server</code>. Windows: inside WSL, or with Docker: <code>docker run -p 6379:6379 redis</code>.'),
    ('A look at the policies', 'In psql, <code>\\d invoice</code> shows the policies of a table at the end of its description.')])}
{lab('a wall with a guard', '<p>Take the program <code>rls.py</code> and add a third table with a column tenant_id, but forget the policy. Then write a query over <code>pg_class</code> and <code>pg_attribute</code> that lists all tables with a column tenant_id whose <code>relrowsecurity</code> or <code>relforcerowsecurity</code> is false. Your new table must appear. Add the policy and FORCE, and the list must be empty. Finally try as customer 1 to read, change, insert and delete rows of customer 2 in all three tables, and write down each answer.</p>')}
{files('Two tasks: find keys that mix customers, and hand out work fairly by weight.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a pool in a system for many customers?', ['Each customer has an own database', 'All customers share the tables, and a column says whose row it is', 'A backup for all', 'A group of support staff'], 1, 'The block of flats.', 'Own databases are the silo. The word pool is also used for shared connections, which is a different thing.')
K.quiz('e', 'Where should the number of the tenant come from?', ['From a hidden field in the form', 'From the address line alone', 'From the session or the checked token', 'From the newest row in the table'], 2, 'What can the client not fake?', 'Fields and addresses are written by the client. They may only be compared with what the token says.')
K.quiz('e', 'A policy exists, and the tenant was not set. What should a query return?', ['All rows', 'No rows', 'The rows of customer 1', 'The rows of the last customer'], 1, 'Compare with nothing.', 'A comparison with NULL is never true. An empty page is noticed quickly, while all rows would be the worst case.')
K.quiz('e', 'What is a noisy neighbour?', ['A customer whose load slows down the others', 'A customer who complains', 'A second database', 'A wrong log level'], 0, 'The drums.', 'He usually does nothing wrong. A shared machine simply has only so much to give.')
K.quiz('m', 'Two customers see the same number on a page, although the query contains the tenant. Where do you look first?', ['In the index', 'In the key of the cache', 'In the password table', 'In the load balancer'], 1, 'Was the query run at all?', 'If the key has no tenant, the first customer fills the cache for all others. A missing index makes things slow and not wrong.')
K.quiz('m', 'An application uses SET app.tenant and a pool of connections. What can go wrong?', ['The next request can inherit the tenant of the last one', 'The policy is deleted', 'The password is changed', 'SET works only for numbers'], 0, 'The coat on the chair.', 'The setting lives as long as the connection. SET LOCAL ends with the transaction, and then a forgotten setting gives an empty page.')
K.quiz('m', 'Your application connects as the owner of the tables. Policies are switched on, but not FORCE. What do the queries see?', ['Nothing', 'Only the rows of the tenant', 'An error', 'All rows'], 3, 'The manager wears no glasses.', 'Owners pass policies by unless FORCE is set. Better still, connect as a role that owns nothing.')
K.quiz('m', 'A whale brings 1,000 jobs, a small customer 1. All jobs take equally long. What changes with one line for each customer?', ['The machine finishes earlier', 'The whale loses half of its jobs', 'The small one is served almost at once, and the last job ends at the same time as before', 'Nothing'], 2, 'The same work in another order.', 'Fair order does not create capacity. It only moves the waiting to the one who caused it.')
K.quiz('h', 'In a table with a policy the column email has a plain unique key. A customer tries to add an address and gets a duplicate key error for a row he cannot see. What has happened?', ['The policy is broken', 'The unique check looks at all rows and tells him that another customer uses this address', 'The index is damaged', 'His own row was hidden'], 1, 'Which checks do not ask the policy?', 'The key must know all rows, or it would not be unique. Make it unique together with tenant_id, if the business allows it.')
K.quiz('h', 'During a move the changes are noted only after the copying is finished. What is lost?', ['Nothing', 'Changes to rows that were already copied while the copying went on', 'The rows of the other customers', 'The first row'], 1, 'When was the slip written?', 'A row that changed behind the copier is old in the new place, and no slip says so. The notes have to begin before the first row is copied.')
K.quiz('h', 'Why must a place for a running job in Redis have an end time?', ['Redis deletes all keys in the night', 'Jobs must not be longer than five minutes', 'A worker that dies does not give its place back', 'The clock of Redis could be wrong'], 2, 'Who says goodbye?', 'Without an end the counter stays full for ever. Long jobs renew their end while they work, as a lease is renewed.')
K.quiz('x', 'One customer of 500 gets errors on every request, all others are fine and equally large. What does your dashboard with a total error rate show, and what do you change?', ['0.2 percent errors, which looks harmless. Count the customers with a bad error rate', '50 percent errors, nothing to change', '0 percent, the errors are not counted. Use a new tool', '2 percent errors. Raise the alarm limit'], 0, 'Divide.', '1 ÷ 500 = 0.2 percent, below nearly every alarm. For this customer the product is down. A number such as customers with more than 5 percent errors shows it at once.')

# ------------------------------------------------------------------------------------------------ calc
K.calc('e', '800 customers. A shared machine for 1,200 euros a month carries the 770 small ones. Each large one needs an own database for 90 euros. What is the monthly bill in euros?', '3900', 'How many are large?', ['800 − 770 = 30 large ones.', '30 × 90 = 2,700 euros.', eq('2,700 + 1,200 = 3,900 euros')], check=3900)
K.calc('e', 'A product has 600 queries. In each, the condition on the tenant is forgotten with a chance of 1 in 1,000. How many wrong queries do you expect? (one digit after the point)', '0.6', 'Multiply.', ['600 × 0.001.', '= 0.6 on average.', eq('0.6, so the chance of at least one is about 45 percent')], check=0.6)
K.calc('m', 'What is the chance in percent that none of the 600 queries from the last problem is wrong? (whole number)', '55', '0.999 for each query.', ['All must be right: 0.999<sup>600</sup>.', '0.999<sup>600</sup> = 0.549.', eq('about 55 percent')], check=55, tol=0.6)
K.calc('m', 'A move copies 600 GB at 40 MB in a second. The customer changes 4 MB in a second. How many MB have to be caught up after the copy (1 GB = 1,000 MB)?', '60000', 'How long does the copy take?', ['600,000 ÷ 40 = 15,000 s.', '15,000 × 4 = 60,000 MB.', eq('60,000 MB, a tenth of the first round')], check=60000)
K.calc('m', 'In the same move each round of catching up runs at 40 MB in a second. You want to lock the door when less than 10 MB are left. After how many rounds of catching up is that?', '4', 'Each round leaves a tenth of the last amount.', ['After the copy 60,000 MB are left.', 'Round 1 leaves 6,000, round 2 leaves 600, round 3 leaves 60, round 4 leaves 6.', eq('after 4 rounds, 6 MB are left')], check=4)
K.calc('m', 'A token bucket gives a customer 10 requests a second with a burst of 30. He sends 50 at once. After how many seconds has the last of them been served, if he repeats the refused ones at the right moment?', '2', 'How many must wait?', ['30 are served at once, 20 remain.', '20 ÷ 10 = 2.', eq('2 seconds')], check=2)
K.calc('h', '16 queues, and each customer has 2 of them, chosen at random. A whale fills both of its queues. What is the chance in percent that another customer has exactly the same two? (one digit after the point)', '0.8', 'How many pairs are there?', ['16 × 15 ÷ 2 = 120 pairs.', 'One of them is the pair of the whale.', eq('1 ÷ 120 = 0.83 percent, about 0.8')], check=0.8, tol=0.05)
K.calc('h', 'A table has 30 million rows with 100 on each page. A customer owns 60,000 of them, scattered over the table, each on another page. How many times fewer pages are read with an index on the tenant than without (ignore the pages of the index)?', '5', 'Pages without, pages with.', ['Without: 30,000,000 ÷ 100 = 300,000 pages.', 'With: 60,000 pages, one for each row.', eq('300,000 ÷ 60,000 = 5 times')], check=5)

# ------------------------------------------------------------------------------------------------ tasks
K.assign('mixed', 'm', 'Which keys mix customers?',
         '<p>Write <code>mixed(log)</code>. <code>log</code> is a list of triples <code>(tenant, action, key)</code> in order of time, where <code>action</code> is <code>"set"</code> or <code>"get"</code>. A key is dangerous if a tenant reads a value that was last set by another tenant. A read of a key that nobody has set is harmless. Return the sorted list of dangerous keys, each once.</p>',
         """
def mixed(log):
    # your code here
    return []
""", [('mixed([("north", "set", "total"), ("south", "get", "total")])', ['total']), ('mixed([("north", "set", "n:total"), ("south", "set", "s:total"), ("north", "get", "n:total"), ("south", "get", "s:total")])', []),
      ('mixed([("north", "set", "a"), ("south", "set", "a"), ("south", "get", "a")])', []), ('mixed([("north", "set", "b"), ("south", "set", "b"), ("north", "get", "b"), ("south", "get", "c"), ("x", "set", "a"), ("y", "get", "a"), ("y", "get", "a")])', ['a', 'b']), ('mixed([])', [])],
         """
def mixed(log):
    last, bad = {}, set()
    for tenant, action, key in log:
        if action == "set":
            last[key] = tenant
        elif key in last and last[key] != tenant:
            bad.add(key)
    return sorted(bad)
""", 'Remember for each key who set it last.', '<p>The third test is interesting. The key a is shared by two customers, and still nothing wrong was read, because each read came right after the own write. In production this is a key that has been lucky so far. A stricter check would report every key that two tenants touch, and for a scan of real logs this stricter rule is the better one, with a short list of allowed common keys.</p>')
K.assign('turns', 'm', 'Fair turns with weights',
         '<p>Write <code>serve(jobs, weight, n)</code>. <code>jobs</code> maps a tenant to the list of its waiting jobs in order. <code>weight</code> maps a tenant to how many jobs it may have in one turn, and a missing tenant has 1. Go round the tenants in alphabetical order again and again. In its turn a tenant gets up to <code>weight</code> jobs. A tenant without jobs is skipped. Stop after <code>n</code> jobs or when none are left. Return the list of jobs in the order in which they are served. Do not change <code>jobs</code>.</p>',
         """
def serve(jobs, weight, n):
    # your code here
    return []
""", [('serve({"w": [1, 2, 3, 4, 5], "a": [10], "b": [20, 21]}, {}, 99)', [10, 20, 1, 21, 2, 3, 4, 5]), ('serve({"w": [1, 2, 3, 4, 5], "a": [10, 11]}, {"w": 3}, 99)', [10, 1, 2, 3, 11, 4, 5]),
      ('serve({"w": [1, 2, 3, 4, 5], "a": [10, 11]}, {"w": 3}, 4)', [10, 1, 2, 3]), ('serve({"a": [], "b": [7]}, {}, 5)', [7]), ('serve({}, {}, 5)', []), ('serve({"a": [1, 2]}, {}, 0)', [])],
         """
def serve(jobs, weight, n):
    left = {tenant: list(line) for tenant, line in sorted(jobs.items())}
    out = []
    while len(out) < n and any(left.values()):
        for tenant, line in left.items():
            for _ in range(weight.get(tenant, 1)):
                if line and len(out) < n:
                    out.append(line.pop(0))
    return out
""", 'Copy the lists first. Then two loops: rounds outside, tenants inside.', '<p>The weight is the number that you can sell. With 3 for the whale and 1 for the others, it gets three quarters of the machine against one busy neighbour, and all of it when nobody else is there. This is an advantage over a hard limit, which leaves the machine idle although work is waiting. If jobs differ in length, count seconds in place of jobs.</p>')

K.must('Three models', 'Silo: own database. Pool: shared tables with tenant_id. Bridge: large ones apart. Keep a table with the address of each tenant.')
K.must('Tenant in every key', 'Primary key, foreign key, unique key, cache key, file name, job, log line. No tenant means an error.')
K.must('Row level security', 'ENABLE and FORCE, USING and WITH CHECK, application role without ownership, security_invoker for views.')
K.must('Setting the tenant', "set_config('app.tenant', x, true) inside a transaction. Never a plain SET with a connection pool.")
K.must('Two limits', 'Rate with a token bucket and concurrency with leases, both for each tenant, with 429 and Retry-After.')
K.must('Fair queue', 'One line for each tenant, served in turn, with weights for larger plans. Cut large jobs into pieces.')
K.must('Moving a tenant', 'Note changes, copy, catch up, lock this tenant, compare, switch the address, delete later. The old place must refuse late writes.')
K.must('Metrics', 'Per tenant, and count the tenants that have a bad day. Totals hide them.')

T = K.topic(
    slug='sd-multi-tenancy', topic='sd-multi-tenancy', step=(1, 'Talking to clients and knowing them', 'sd-e1', 'The interfaces a backend offers, news that is pushed to clients, logins, rights between services, and many customers on one system.', 'Advanced'),
    title='Multi-tenancy: many customers on one system', short='Multi-tenancy', badge='6.5', minutes=150,
    lead='Five hundred companies use the same product, and none of them may ever see a row of another. You choose between houses and shared flats, put a name on every box, build a wall inside a real Postgres table and look for its holes, keep a loud customer from drowning the quiet ones, and move a large customer to a new database while its shop goes on selling.',
    desc='multi-tenancy, SaaS, tenant, silo, pool, bridge, isolation, tenant context, composite key, row level security, RLS, policy, FORCE, security_invoker, connection pool, set_config, noisy neighbour, quota, concurrency limit, fair queue, tenant migration, cutover, routing table',
    summary='Silo, pool and bridge, the tenant in every key, row level security on real Postgres, quotas and fair queues, and moving a large tenant online.',
    keywords=['multi-tenancy', 'tenant isolation', 'row level security', 'RLS', 'noisy neighbour', 'quota', 'fair queue', 'silo', 'pool', 'tenant migration', 'SaaS'],
    recap='<p>Put a name on every box, let the table itself hide foreign rows, serve customers in turn, and move them with a list of changes and a short pause.</p>',
    added='2026-12-25')
