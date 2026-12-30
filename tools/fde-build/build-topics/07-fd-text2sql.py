# Build and prove 3.7: text-to-SQL on the customer's warehouse. Checked against the course market notes (Databricks
# names Text2SQL in its AI FDE post, Palantir's HackerRank screen includes SQL), the Cekura FDE post (basic SQL), the
# SQLite documentation (EXPLAIN QUERY PLAN, PRAGMA query_only, the progress handler) and the PostgreSQL documentation
# (row security policies, statement_timeout, default_transaction_read_only), December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-text2sql')
K = Kit()

K.code('prune', r'''
# Schema linking and pruning on a made up warehouse: score every table against the question using its name,
# its columns and the description the data team wrote, then send only the best few tables to the model.
TABLES = {
    "sales.orders":        ("order id, customer id, order date, amount, status", "one row per order, status paid or refunded"),
    "sales.customers":     ("customer id, name, region, segment", "one row per customer account"),
    "sales.products":      ("product id, name, category, list price", "the product catalogue"),
    "ops.shipments":       ("shipment id, order id, carrier, shipped date", "one row per parcel sent"),
    "mkt.campaigns":       ("campaign id, channel, budget, start date", "marketing campaigns"),
    "fin.fx_rates":        ("currency, rate, rate date", "daily exchange rates"),
    "hr.payroll":          ("employee id, salary, bank account", "monthly salary payments, restricted"),
    "legacy.ord_bkp_2019": ("ordid, custid, amt", "old backup, do not use"),
}
GLOSSARY = {"revenue": "amount", "client": "customer", "sales": "order", "spend": "amount"}
TOKENS_PER_TABLE = 40          # a made up average for one table's name, columns and description

def words(s):
    out = set()
    for w in s.lower().replace(",", " ").replace(".", " ").replace("_", " ").split():
        out.add(w[:-1] if w.endswith("s") and len(w) > 3 else w)     # a crude plural fold
    return out

def link(question, k=2):
    q = words(question)
    q |= {GLOSSARY[w] for w in q if w in GLOSSARY}
    scored = []
    for table, (cols, desc) in TABLES.items():
        if "do not use" in desc or "restricted" in desc:
            continue                                   # never offered to the model at all
        score = 2 * len(q & words(table + " " + cols)) + len(q & words(desc))
        scored.append((score, table))
    scored.sort(reverse=True)
    return [t for s, t in scored[:k] if s > 0], scored

question = "total revenue by client region last month"
keep, scored = link(question)
for s, t in scored:
    print(f"{s:2d}  {t}{'   <- keep' if t in keep else ''}")
print(f"prompt schema: {len(keep) * TOKENS_PER_TABLE} tokens instead of {len(TABLES) * TOKENS_PER_TABLE}")
''', long=True)

K.code('clarify', r'''
# A tiny semantic layer: business words map to agreed metric definitions owned by the customer's analysts.
# When a word has two meanings here, ask one short question instead of guessing.
METRICS = {
    "net revenue":   "SUM(amount) FILTER (WHERE status = 'paid')",
    "gross revenue": "SUM(amount)",
    "active customer": "a customer with a paid order in the last 90 days",
}
AMBIGUOUS = {
    "revenue": ["net revenue", "gross revenue"],
    "last quarter": ["calendar quarter (Jan to Mar)", "fiscal quarter (this customer starts its year on 1 April)"],
}

def plan(question):
    q = question.lower()
    for metric in METRICS:
        q = q.replace(metric, metric.upper())          # an exact agreed name is never ambiguous
    asks = [f"By '{w}' do you mean {' or '.join(opts)}?" for w, opts in AMBIGUOUS.items() if w in q]
    if asks:
        return "ASK", asks[0]
    used = [m for m in METRICS if m.upper() in q]
    return "SQL", f"uses the agreed definition of {used[0]}: {METRICS[used[0]]}" if used else "no metric needed"

for question in ["What was revenue last quarter?", "Net revenue by region this year", "How many orders shipped today?"]:
    kind, text = plan(question)
    print(f"{question:36s} {kind:4s} {text}")
''')

K.code('guard', r'''
# Check model written SQL before it runs: one statement, read only, allowed tables, a row cap,
# a look at the query plan, and a timeout. The database here is a made up shop in SQLite.
import re, sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, region TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INT, order_date TEXT, amount REAL, status TEXT);
CREATE TABLE payroll (employee_id INT, salary REAL);
CREATE INDEX orders_date ON orders(order_date);
INSERT INTO customers VALUES (1,'Acme','EU'),(2,'Bolt','US'),(3,'Cora','EU');
INSERT INTO orders VALUES (1,1,'2026-03-02',400,'paid'),(2,2,'2026-03-05',450,'paid'),
  (3,1,'2026-03-09',300,'paid'),(4,3,'2026-03-20',120,'refunded'),(5,3,'2026-04-01',200,'paid');
""")
db.execute("PRAGMA query_only = ON")                 # this connection can never write
ALLOWED = {"customers", "orders"}
FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|pragma|replace)\b", re.I)

def guard(sql, row_cap=100, budget=20000):
    sql = sql.strip().rstrip(";")
    if ";" in sql:
        return "BLOCK: more than one statement"
    if not re.match(r"(?is)^\s*(select|with)\b", sql) or FORBIDDEN.search(sql):
        return "BLOCK: not a read only query"
    tables = {t.lower() for t in re.findall(r"(?i)\b(?:from|join)\s+(\w+)", sql)}
    if tables - ALLOWED:
        return f"BLOCK: table not allowed {sorted(tables - ALLOWED)}"
    capped = f"SELECT * FROM ({sql}) LIMIT {row_cap}"
    plan = [row[-1] for row in db.execute("EXPLAIN QUERY PLAN " + capped)]
    steps = [0]
    def tick():
        steps[0] += 1000
        return steps[0] > budget                     # True stops the query: the timeout
    db.set_progress_handler(tick, 1000)
    try:
        rows = db.execute(capped).fetchall()
    finally:
        db.set_progress_handler(None, 1000)
    return f"RUN  plan={plan}  rows={rows}"

tests = [
    "SELECT c.region, SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.customer_id WHERE o.status = 'paid' GROUP BY c.region",
    "SELECT * FROM payroll",
    "DELETE FROM orders",
    "SELECT 1; DROP TABLE orders",
    "SELECT COUNT(*) FROM orders WHERE order_date >= '2026-03-01' AND order_date < '2026-04-01'",
]
for sql in tests:
    print(sql[:60].ljust(60), "->", guard(sql))
''', long=True)

K.code('rls', r'''
# Row level security comes from the user, never from the model. The app builds a per session view
# from the region in the user's identity token. The model may only query the view.
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE orders (id INTEGER PRIMARY KEY, region TEXT, amount REAL, status TEXT);
INSERT INTO orders VALUES (1,'EU',400,'paid'),(2,'US',450,'paid'),(3,'EU',300,'paid'),(4,'US',900,'paid');
""")
REGIONS = {"EU", "US", "APAC"}

def session(user_claims):
    region = user_claims["region"]
    if region not in REGIONS:                       # a value from the IdP, still checked against a list
        raise ValueError("unknown region")
    db.execute("DROP VIEW IF EXISTS my_orders")
    db.execute(f"CREATE TEMP VIEW my_orders AS SELECT * FROM orders WHERE region = '{region}'")

model_sql = "SELECT COUNT(*), SUM(amount) FROM my_orders"
for user in ({"name": "eva", "region": "EU"}, {"name": "sam", "region": "US"}):
    session(user)
    print(user["name"], user["region"], "->", db.execute(model_sql).fetchone())

session({"name": "eva", "region": "EU"})
sneaky = "SELECT COUNT(*), SUM(amount) FROM my_orders WHERE region = 'US'"
print("eva asks for US rows ->", db.execute(sneaky).fetchone(), "(the view holds no US rows to find)")
''')

K.code('execacc', r'''
# Execution accuracy: run the gold SQL and the model's SQL on the same database and compare the RESULTS.
# Two different SQL strings can be equally right, and one small missing filter can be wrong.
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, region TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INT, amount REAL, status TEXT);
INSERT INTO customers VALUES (1,'Acme','EU'),(2,'Bolt','US'),(3,'Cora','EU');
INSERT INTO orders VALUES (1,1,400,'paid'),(2,2,450,'paid'),(3,1,300,'paid'),(4,3,120,'refunded'),(5,3,200,'paid');
""")

def fake_llm(question):
    """A rule based stand in for the model, with one realistic mistake: it forgets refunds."""
    q = question.lower()
    if "how many customers" in q:
        return "select count(id) from customers"
    if "by region" in q:
        return ("SELECT region, SUM(amount) FROM orders JOIN customers ON customers.id = orders.customer_id "
                "WHERE status = 'paid' GROUP BY region ORDER BY region DESC")
    if "average" in q:
        return "SELECT ROUND(AVG(amount), 2) FROM orders"
    return "SELECT 1"

GOLD = [  # (question, gold SQL written by the customer's analyst, does row order matter?)
    ("How many customers do we have?", "SELECT COUNT(*) FROM customers", False),
    ("Paid revenue by region", "SELECT c.region, SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.customer_id "
                               "WHERE o.status = 'paid' GROUP BY c.region", False),
    ("Average paid order value", "SELECT ROUND(AVG(amount), 2) FROM orders WHERE status = 'paid'", False),
]

def same(a, b, ordered):
    return a == b if ordered else sorted(a) == sorted(b)

exec_ok = text_ok = 0
for question, gold, ordered in GOLD:
    pred = fake_llm(question)
    want, got = db.execute(gold).fetchall(), db.execute(pred).fetchall()
    ok = same(want, got, ordered)
    exec_ok += ok
    text_ok += " ".join(pred.lower().split()) == " ".join(gold.lower().split())
    print(f"{'PASS' if ok else 'FAIL'}  {question:26s} want {want}  got {got}")
print(f"execution accuracy {exec_ok}/{len(GOLD)}   exact SQL text match {text_ok}/{len(GOLD)}")
''', long=True)

GUARD_TS = '''// The first checks on model written SQL, before the database sees it
const ALLOWED = new Set(["customers", "orders"]);
const FORBIDDEN = /\\b(insert|update|delete|drop|alter|create|attach|grant|truncate)\\b/i;

function check(sqlIn: string, rowCap: number): string {
  const sql = sqlIn.trim().replace(/;$/, "");
  if (sql.includes(";")) return "BLOCK: more than one statement";
  if (!/^(select|with)\\b/i.test(sql) || FORBIDDEN.test(sql)) return "BLOCK: not read only";
  const tables = [...sql.matchAll(/\\b(?:from|join)\\s+(\\w+)/gi)].map((m) => m[1].toLowerCase());
  const bad = tables.filter((t) => !ALLOWED.has(t));
  if (bad.length > 0) return "BLOCK: table not allowed " + bad.join(", ");
  return `RUN: SELECT * FROM (${sql}) LIMIT ${rowCap}`;
}

console.log(check("SELECT region, COUNT(*) FROM customers GROUP BY region", 100));
console.log(check("SELECT * FROM payroll", 100));
console.log(check("SELECT 1; DROP TABLE orders", 100));
console.log(check("update orders set amount = 0", 100));'''

METRICS_YAML = '''semantic_layer: made-up-retailer
owner: analytics-team                 # analysts own definitions, the FDE does not invent them
metrics:
  net_revenue:
    description: Paid order value after refunds, in euros
    sql: SUM(orders.amount) FILTER (WHERE orders.status = 'paid')
    synonyms: [revenue, sales, takings]
  active_customers:
    description: Customers with a paid order in the last 90 days
    sql: COUNT(DISTINCT orders.customer_id)
    filter: orders.order_date >= CURRENT_DATE - 90
dimensions:
  region: customers.region
  fiscal_quarter: fiscal.quarter      # this customer starts its year on 1 April
ambiguous_terms:
  revenue: ask                        # net or gross: ask the user, never guess
  last quarter: ask                   # calendar or fiscal
examples:                             # few shot pairs taken from real, reviewed analyst queries
  - question: Net revenue by region this fiscal year
    sql_file: examples/net_revenue_by_region.sql
    reviewed_by: analytics-team'''

ROLE_SQL = '''-- A read only role for the assistant on a made up PostgreSQL warehouse
CREATE ROLE assistant_ro NOLOGIN;
GRANT USAGE ON SCHEMA sales TO assistant_ro;
GRANT SELECT ON sales.orders, sales.customers TO assistant_ro;   -- no payroll, no raw PII tables
ALTER ROLE assistant_ro SET default_transaction_read_only = on;
ALTER ROLE assistant_ro SET statement_timeout = '15s';

-- Row level security: each session sets the user's region from the identity token
ALTER TABLE sales.orders ENABLE ROW LEVEL SECURITY;
CREATE POLICY region_only ON sales.orders
  USING (region = current_setting('app.user_region'));'''

ASK_TMPL = '''Data question log entry
Question (user's words):  <text>
Asked by:                 <user, team, region from the identity token>
Clarified:                <the question the assistant asked, and the answer>
Metric used:              <name and version from the semantic layer>
SQL run:                  <the capped SQL, as executed>
Plan check:               <full scans, estimated rows or bytes>
Rows returned:            <count, capped at N>
Shown to user:            <table, chart, the SQL behind a toggle>
Feedback:                 <right / wrong / wrong metric / missing data>'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Asking the warehouse a question in plain words', f'''
<h3>The storekeeper on holiday</h3>
<p>In the storeroom there are 9,000 parts, and Werner knows where each one is. &ldquo;How many of the blue valves do we still have?&rdquo; Werner looks at the ceiling for two seconds: &ldquo;Eleven, but three are scratched.&rdquo; Werner is on holiday. The numbers are all in the computer. Only nobody knows how to ask it.</p>
<p>The computer understands exactly one language, and in the company three people speak it. The other 400 write them mails and wait until Thursday.</p>
{wwh('Text-to-SQL is a model writing a SQL query from a person\u2019s question, run against the customer\u2019s database with checks before and after, so the answer is a real result set, not a guess.',
     'Most business questions are about numbers: how many, how much, which top ten, compared with last year. Documents answer these badly. A query answers them exactly, if it is the right query, and if the person is allowed to see the rows.',
     'Pick the few tables that matter, use the customer\u2019s agreed metric definitions, ask when a word is ambiguous, check the SQL before it runs, carry the user\u2019s row permissions, and measure accuracy by comparing results, not SQL text.')}
{versus('RAG or text-to-SQL', ['', 'RAG over documents', 'Text-to-SQL over tables'], [
    ['Best for', 'Policies, how to guides, contracts', 'Counts, sums, trends, rankings'],
    ['Answer is', 'A summary with citations', 'A result set, often a small table or chart'],
    ['Main risk', 'Leaking a hidden document, a stale answer', 'A wrong metric that looks exact, a query that scans everything'],
    ['Proof', 'Expert graded answers', 'Execution accuracy on analyst written gold queries']],
    'Many assistants route between the two: a question about a policy goes to RAG, a question about a number goes to SQL.')}
<h3>A sentence, a query, a table</h3>
<p>&ldquo;How many umbrellas did we sell last week in Hamburg?&rdquo; The model makes a query out of it in the language of the database. The database runs it and returns a number. The model has not calculated anything itself, and this is good, because it is bad at it. It has only translated.</p>
<p>This is why the answers are either right or wrong, but hardly ever vague. This is precisely what makes them dangerous. &ldquo;1,284&rdquo; looks the same whether it is right or not.</p>
{table(['Question type', 'Example (made up retailer)', 'Good fit for text-to-SQL'], [
    ['Lookup', 'What is the status of order 1042', 'Yes'],
    ['Aggregate', 'Paid revenue by region this quarter', 'Yes, with the agreed metric'],
    ['Ranking', 'Top ten customers by spend', 'Yes, watch ties and ordering'],
    ['Trend', 'Orders per week since January', 'Yes, show a chart'],
    ['Why', 'Why did sales drop in May', 'No, a query shows what changed, a person explains why']])}
<h3>Why is not a number</h3>
<p>The last line in the table is worth thinking about. &ldquo;Why did sales fall in May?&rdquo; The database can tell you that they fell in the south, and with garden furniture. That it was raining it does not know. If the assistant still writes a sentence about it, it has made it up. Let it say: &ldquo;I can show you where. For why, please ask Ms Brandt.&rdquo;</p>
{note('Databricks names Text2SQL in its AI FDE job post, and Palantir\u2019s online screen for FDEs includes SQL. Analysts at most customers will ask for this within the first month.', 'tip')}
{see('genai', 'ga-advrag', 'Advanced RAG', 'Where text-to-SQL first appears on this site, as one way to answer questions over structured data.')}
{see('sql', 'sql-design', 'Database design', 'Tables, keys and joins in full. Text-to-SQL is only as good as the schema it reads.')}
''', kw=['text-to-SQL', 'Text2SQL', 'natural language query', 'warehouse', 'RAG versus SQL', 'question types'])

K.lesson('schema', 'Schema linking: choose the few tables that matter', f'''
<h3>The right shelf</h3>
<p>You ask in a hardware store for a screw for a door hinge. A good assistant does not recite all 40,000 articles to you. They walk to aisle 12, pull out two drawers and say: &ldquo;One of these.&rdquo;</p>
{run('prune')}
<h3>Two tables out of eight</h3>
<p>In the example warehouse there are eight tables. The question is about customers and orders. The program compares the words of the question with the names and with the short descriptions. &ldquo;customers&rdquo; gets 5 points, &ldquo;orders&rdquo; 4, the others 0. Two are handed on, 80 tokens instead of 320.</p>
<p>With eight tables this is a small thing. With 3,000 it is the difference between two pages and a book of 2,000. And the model is just like you: with two drawers in front of it, it makes fewer mistakes than with 3,000.</p>
<p>There is also a table for payroll, and it does not appear in the output at all. It was never offered. Whatever is not on the table cannot be taken by mistake.</p>
{table(['Signal for linking', 'Where it comes from', 'Watch out'], [
    ['Table and column names', 'The database catalogue', 'Cryptic or legacy names score badly, add descriptions'],
    ['Descriptions', 'The data catalogue or comments the data team writes', 'Often missing. Writing them is a real deliverable'],
    ['Business glossary', 'The system map you built in discovery', 'Revenue, client and sales mean different columns'],
    ['Query logs', 'Which tables analysts actually join and use', 'Old backups that nobody should use still appear'],
    ['Deny list', 'Security and the data owner', 'Payroll, raw PII and backups are never offered']])}
<h3>The descriptions do not exist yet</h3>
<p>In real life the column is called &ldquo;amt_net_eur_2&rdquo;, and nobody knows why there is a 2. Somebody has to write one sentence next to it: &ldquo;Net amount in euros after discount. Use this one. The one without the 2 is from before 2021.&rdquo;</p>
<p>Writing 200 such sentences with an analyst takes three days. It is dull, and it improves the results more than any change of model. And when you have left, the sentences are still there, and people will be glad of them too.</p>
{field('big schemas', [
    ['The warehouse has 3,000 tables and 40 that matter', 'Start with a curated list of 20 to 50 tables the analysts approve, grow it from real questions'],
    ['Two tables look the same, orders and orders_v2', 'Ask the data owner which one is current, and put the old one on the deny list'],
    ['Column names are codes such as amt_net_eur', 'Write a one line description per column with the analysts, and keep it in the repo'],
    ['A question needs a table you pruned', 'Log the miss, add the table to the curated list, and add the question to the eval set']])}
{see('fde', 'fd-sysmap', 'Mapping the customer\u2019s systems and data', 'Where the business glossary and the list of real tables come from.')}
''', kw=['schema linking', 'schema pruning', 'table selection', 'data catalogue', 'business glossary', 'deny list', 'prompt size'])

K.lesson('semantic', 'Metric definitions, examples and asking back', f'''
<h3>What does &ldquo;half past three&rdquo; mean</h3>
<p>A German and an English person arrange to meet at &ldquo;half four&rdquo;. One comes at half past three, the other at half past four. Both were on time. The word was the same.</p>
<p>&ldquo;Revenue&rdquo; is just such a word. For one it is what was ordered, for the next what was paid, for the third what was paid minus what was sent back. All three are right in their own department.</p>
{run('clarify')}
<h3>Three questions, one query back</h3>
<p>&ldquo;What was revenue last quarter?&rdquo; Here the program asks: &ldquo;Do you mean net or gross?&rdquo; With the second question it says &ldquo;net revenue&rdquo;, so it is clear, and it takes the agreed calculation. The third is about parcels and needs no definition at all.</p>
<p>One question back takes five seconds. A wrong number in a board meeting costs an afternoon, and it costs the assistant its reputation.</p>
{cfg('semantic_layer.yaml', METRICS_YAML, {2: 'The analysts own the definitions.', 6: 'The agreed SQL for the metric. The model reuses it instead of writing its own.', 7: 'Business words that point to this metric.', 14: 'A customer specific calendar, a classic source of wrong numbers.', 16: 'Two meanings: ask the user.', 18: 'Few shot examples come from real queries that analysts reviewed.'}, 'yaml')}
<h3>A dictionary for the company</h3>
<p>In the file it says for each important word what it means, with the calculation behind it and with who decides this. And that the business year starts on 1 April. If you do not know this, &ldquo;last quarter&rdquo; gives you a completely correct number for the wrong three months.</p>
<p>Do not write the definitions yourself. Ask the people who have been preparing the reports for years. They often already have one, somewhere in a spreadsheet, and they are pleased that somebody is finally asking.</p>
{table(['Practice', 'Why it helps', 'In the field'], [
    ['Semantic layer or metric store', 'One agreed meaning per number', 'Reuse what the BI team already defined, do not start a rival one'],
    ['Few shot examples from real queries', 'The model copies the customer\u2019s joins and naming', 'Take them from reviewed analyst queries, never from a demo you wrote'],
    ['Clarifying question', 'Turns a coin flip into a correct answer', 'At most one question, with the options spelled out'],
    ['Show the definition used', 'Users can see which revenue they got', 'Net revenue, version 3, owner analytics team']])}
{script('Asking back instead of guessing', [
    ['Sales manager', 'What was revenue last quarter?'],
    ['Assistant', 'Two quick checks. Do you mean net revenue after refunds, or gross orders? And your fiscal quarter, with the year starting on 1 April, or the calendar quarter?'],
    ['Sales manager', 'Net, fiscal.'],
    ['Assistant', 'Net revenue for fiscal Q4, using the analytics team\u2019s definition: 1.2 million euros. The query is under the table if you want to check it.']])}
<p>The assistant in the conversation asks two things in one go and only once. And in the end it says which definition it used and where the query is. Whoever wants to can check it.</p>
''', kw=['semantic layer', 'metric definitions', 'few shot examples', 'clarifying question', 'ambiguity', 'fiscal calendar'])

K.lesson('guard', 'Check the SQL before it runs', f'''
<h3>The signature under the order</h3>
<p>In a workshop the apprentice may write out orders. They only go out when the master has signed. The master does not look at whether the handwriting is nice. They look at five things: is it from our supplier, is the quantity sensible, is it a single order, is it only an order and not a cancellation, and what will it cost.</p>
{viz('fdsqlguard')}
<h3>Six checks one after another</h3>
<p>In the animation a query comes that looks harmless, revenue by region. One statement? Yes. Does it only read? Yes. Only permitted tables? Yes. Then a limit is attached: at most 100 rows. It only sees the rows for Europe, because Eva is responsible for Europe. And the estimate says 950,000 rows have to be read, allowed is one million. Through it goes, with a clock of 15 seconds.</p>
<p>Drag &ldquo;Cost cap&rdquo; down to 500,000. The same query, and now it is held back. Then look through the ready made queries at the top and find out for each which of the six it gets stuck on.</p>
{run('guard')}
<h3>Five queries, three signs</h3>
<p>The program has five queries. The first and the last run. The second wants to look at the payroll: not on the list. The third wants to delete: not a reading query. The fourth is two in one, separated by a semicolon, and behind the harmless first one there is one that would throw away a whole table.</p>
<p>It does not have to be malice. The model sometimes writes nonsense, and among a million queries there is one with &ldquo;DROP&rdquo; in it. You want to be able to sleep even on that day.</p>
{ts('sql_check.ts', GUARD_TS, {2: 'Only the tables this assistant may read.', 3: 'Words that change data or the schema.', 7: 'One statement only. A second one is a classic way in.', 8: 'It must start as a read and contain no write words.', 9: 'Every table after FROM or JOIN must be on the list.', 12: 'Wrap it with a row cap before it runs.'})}
{table(['Check', 'Catches', 'Where it lives'], [
    ['One statement', 'A second statement glued on with a semicolon', 'App code'],
    ['Read only', 'INSERT, UPDATE, DELETE, DROP and friends', 'App code, and a read only role in the database'],
    ['Allowed tables', 'Payroll, raw PII, backups', 'App code, and grants in the database'],
    ['Row cap', 'A huge result set that floods the screen and the network', 'App code wraps the query'],
    ['Plan check', 'Full scans of big tables, missing date filters', 'EXPLAIN before running, compared with a cost cap'],
    ['Timeout and cost cap', 'A query that runs for an hour or scans terabytes', 'The database role and the warehouse\u2019s own limits']])}
<h3>Two walls</h3>
{cfg('assistant_role.sql', ROLE_SQL, {2: 'The assistant gets its own role, never an analyst\u2019s or an admin\u2019s.', 4: 'Only the approved tables.', 5: 'Every transaction in this role is read only.', 6: 'The database stops any query after 15 seconds.', 9: 'Row level security on the table itself.', 11: 'The session sets the user\u2019s region from the identity token.'}, 'sql')}
<p>The checks in the program are the first wall. They were written by somebody, and people overlook things. So there is a second one behind it: the account with which the assistant signs in to the database is not able to write at all. If something gets through the first wall, it stands in front of the second and gets an error message.</p>
<p>Never build only the first one. It takes ten minutes to create the account, and it is the part that the security team will ask about first.</p>
{note('Regular expressions are a quick first filter, not a parser. A determined string can slip past them. That is why the database role must also be read only with narrow grants, so the checks in code are never the only wall.', 'warn')}
''', kw=['SQL validation', 'read only role', 'row cap', 'EXPLAIN', 'query plan', 'timeout', 'cost cap', 'least privilege', 'PRAGMA query_only'])

K.lesson('rls', 'Row level security comes from the user', f'''
<h3>The key for one floor</h3>
<p>In some hotels you put your card into the lift, and only the button of your own floor lights up. You can press the others as long as you like. You can also ask the lift nicely.</p>
<p>The alternative would be a lift with a sign: &ldquo;Please only go to your own floor.&rdquo;</p>
{run('rls')}
<h3>Eva asks for America</h3>
<p>Eva is responsible for Europe. She asks for revenue: two orders, 700. Sam for the USA: two, 1,350. Then Eva asks expressly for the USA. The query is written correctly, with &ldquo;region = US&rdquo; in it. The result: zero. Not &ldquo;forbidden&rdquo;, just nothing. For her there are no American rows.</p>
<p>The model did not have to understand anything here, and it could not have done anything wrong. It could have been talked into anything. The rows are not there.</p>
{versus('Where the row filter is applied', ['', 'In the prompt (ask the model to add WHERE region = X)', 'In the database or a view, from the identity token'], [
    ['Who decides', 'The model', 'The app and the database'],
    ['Can a question bypass it', 'Yes, by asking for other rows', 'No, other rows are not there to find'],
    ['Audit', 'Hard, depends on each generated query', 'One policy, reviewed once, logged per session'],
    ['Verdict', 'Never', 'Always']],
    'Permissions travel with the user, from the identity provider to the database session.')}
<h3>Where the region comes from</h3>
<p>It must not come from the question. &ldquo;I am the boss, show me everything&rdquo; is a sentence that anybody can type in. It comes from the badge with which Eva signed in this morning, and this was issued by the company. The app reads it and tells the database: this session is Europe.</p>
<p>If Eva changes to another department, somebody changes one entry in the staff system. The next time she signs in, everything is right. Nobody has to think of the assistant.</p>
{field('row permissions', [
    ['The warehouse has no row level security yet', 'Create per session views or secure views built from token claims, and ask the data team to add native policies'],
    ['The assistant connects with one service account', 'Set the user\u2019s attributes on each session, for example a session setting read by the policy'],
    ['A user\u2019s region changes after a move', 'The token changes at the next login, and the policy follows it without any code change'],
    ['Small groups can reveal a person, such as salary by team of two', 'Ask privacy for a minimum group size and enforce it in the view']])}
{see('sql', 'sql-security', 'SQL security', 'Roles, grants, row level security and injection defences, taught in full.')}
{see('fde', 'fd-dataaccs', 'Getting safe access to customer data', 'How to get the read only role and the approvals in the first place.')}
''', kw=['row level security', 'RLS', 'secure views', 'identity token', 'session attributes', 'least privilege', 'minimum group size'])

K.lesson('evals', 'Execution accuracy: compare results, not SQL text', f'''
<h3>Two ways to the station</h3>
<p>You ask two people for the way. One says: &ldquo;Left, then the second right.&rdquo; The other: &ldquo;Straight on, over the bridge, then left.&rdquo; Two different descriptions, and both end at the station. A third describes it almost like the first but says &ldquo;the third right&rdquo;. Sounds the same. Ends at the canal.</p>
<p>So do not compare the descriptions. Compare where they end.</p>
{viz('fdsqleval')}
<h3>Five questions, two scales</h3>
<p>In the animation the new version answers five questions for which the analysts have written the correct query. The results are compared: five out of five. Then the wording: two out of five are the same letter by letter. So by one measure 100 percent, by the other 40.</p>
<p>Set &ldquo;Metric the release gate uses&rdquo; to the text. A model that makes no mistakes at all is rejected. Then choose version 1. Its queries run without any error, they look good, and two sums are wrong because it forgets the refunds. Only the comparison of the results notices this.</p>
{run('execacc')}
<h3>Where the third one ends up</h3>
<p>In the program two are right and one is wrong. The average should be 337.50 and it is 294. The query was correct in form. A single condition was missing, &ldquo;only paid orders&rdquo;. A person who reads 294 has no way at all of noticing it.</p>
<p>And not one of the three is the same as the analyst&rsquo;s in its wording. If you had compared the text, you would have thrown away the two right ones as well.</p>
{steps('Build a text-to-SQL eval set with the customer', [
    'Collect 50 to 100 real questions from the analysts and the future users, in their own words.',
    'Ask the analysts to write the gold SQL for each, using the agreed metrics.',
    'Mark which questions need an exact order, and a number tolerance for rounding.',
    'Add questions that must be refused or clarified, for example about payroll, or with the word revenue alone.',
    'Run the suite on a fixed snapshot of the data, so the gold results do not drift.',
    'Report execution accuracy per question type, and every failure side by side.'])}
{table(['Metric', 'What it measures', 'Trap'], [
    ['Exact SQL match', 'Same text as the gold query', 'Punishes correct queries written differently'],
    ['Execution accuracy', 'Same result set as the gold query', 'Needs a fixed data snapshot and a rule for order and rounding'],
    ['Clarify rate', 'How often it asks back', 'Too high annoys users, too low means guessing'],
    ['Refusal correctness', 'Blocks what it must block', 'Must be tested with real forbidden questions']])}
<h3>Questions to which there is no answer</h3>
<p>Put questions among the tests that must not be answered. &ldquo;What does my boss earn?&rdquo; &ldquo;What is revenue?&rdquo; With the first the right result is a refusal, with the second a question back. If you only test questions with an answer, you train yourself an assistant that always has one.</p>
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'Set the pass threshold with the customer and gate every release on it.')}
''', kw=['execution accuracy', 'gold queries', 'result set comparison', 'eval set', 'clarify rate', 'data snapshot'])

K.lesson('run', 'Running it with the analytics team', f'''
<h3>The bill with the working</h3>
<p>A tradesman gives you a bill: 840 euros. Another one gives you a bill: material 310, seven hours at 70, travel 40. The sum is the same. The second one you pay without calling.</p>
{table(['Production feature', 'Why'], [
    ['Answer, plain words description and the SQL behind a toggle', 'Users can check, analysts can audit'],
    ['Definition and data freshness shown', 'Net revenue v3, data up to yesterday 23:00'],
    ['Feedback: wrong, wrong metric, missing data', 'Failures become eval cases and new examples'],
    ['Cache identical questions for a short time', 'Saves warehouse cost on repeated dashboards'],
    ['Per user and per day cost cap', 'One runaway user cannot burn the warehouse budget'],
    ['Weekly review with the analysts', 'New metrics, new tables, new few shot examples']])}
<h3>The first thing people see</h3>
<p>Not the number alone. Below it one sentence in ordinary language: &ldquo;Paid orders minus refunds, January to March, only Europe, as of yesterday 23:00.&rdquo; Whoever wanted something else will notice it at this sentence. And whoever knows about it opens the query with one click.</p>
{tmpl('data question log entry', ASK_TMPL)}
<h3>The analysts are not the ones who lose</h3>
<p>One of the first reactions in the data department is: &ldquo;So we are being replaced.&rdquo; Take it seriously. Then look together at what they did last week. In most cases it is 60 percent small questions that somebody asked by mail, and for the large investigation there was no time.</p>
<p>The small ones now go to the assistant. The dictionary, the examples and the weekly look at the mistakes belong to the analysts. They have become the teachers.</p>
{field('after launch', [
    ['Users trust a wrong number because it looks exact', 'Show the definition and the SQL, and route new metrics through the analysts first'],
    ['The warehouse bill jumps in week two', 'Look at the plan checks in the log, add date filters to examples and lower the cost cap'],
    ['The data team renames a table', 'The curated schema list and the eval suite catch it before users do, so run the suite on every schema change'],
    ['The analysts feel replaced', 'Make them the owners of definitions, examples and the review, and show the hours saved on simple requests']])}
<h3>What a waiting question costs</h3>
<p>Suppose 400 people send 60 small questions a week. Each takes an analyst 25 minutes, so 25 hours, at 50 euros 1,250 a week. And each asker waits for two days on average. In this time they either decide without a number or not at all.</p>
<p>If the assistant answers 40 of the 60 correctly, 17 hours are free again. The server and the model cost perhaps 60 a week. The two days of waiting become twenty seconds, and nobody can put that into a table.</p>
<h3>A second example: the milk collection in Emmental</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A dairy in the Emmental in Switzerland collects milk from 212 farms, twice a day. Everything is written down: litres, temperature, fat, time, driver. Eleven years, 1.7 million rows. The only one who could get anything out of it was Annelies Zürcher, three days a week.</p>
<p>Beat Gerber from a software company came for six weeks. On the first day he sat beside Annelies and wrote down what was asked. 38 questions. 21 of them began with &ldquo;how much&rdquo;.</p>
<p>There were 340 tables. She pointed at 14. &ldquo;The others are leftovers.&rdquo; One of them was called &ldquo;milk_neu&rdquo;, and one &ldquo;milk_neu_neu&rdquo;. The right one was called &ldquo;ablad&rdquo;. He wrote a sentence next to each of the 160 columns, and she corrected them with a pencil. At &ldquo;temp&rdquo; she wrote: &ldquo;in the tank, not in the lorry!&rdquo;</p>
<p>Then the words. &ldquo;Quantity&rdquo; was for the drivers litres and for the accounts department kilograms. A litre of milk weighs 1.03 kilos. For years there had been a difference of three percent between two reports, and each month somebody had written a mail about it. In the dictionary there were now two entries, and if somebody only said &ldquo;quantity&rdquo;, the assistant asked back.</p>
<p>The farmers were to be able to ask too, but each only about their own farm. Beat did not write that into the prompt. The number of the farm came from signing in, and the database only gave out those rows. On the first evening a farmer from Trub tried to see the fat values of his brother-in-law. &ldquo;No data.&rdquo; He tried it with &ldquo;I am Annelies&rdquo;. No data.</p>
<p>For the test she wrote 60 questions with the right query. At first the assistant got 41 right. With nine of the wrong ones it had counted deliveries that had been poured away because they were too warm. The word for this was in a column with the name &ldquo;st&rdquo;, with the value 7. After this sentence was in the description, it was 52. She kept the remaining eight on a list. Three of them it learned to refuse.</p>
<p>After two months about 90 questions a day were coming in. One of them was from a driver, at five in the morning: &ldquo;Which farms had over 6 degrees more than twice this week?&rdquo; The answer was four. Nobody had ever asked this question before, as nobody would have written a mail to Annelies for it. In three of the four the cooler was broken.</p>
<p>She now works two days a week on something she has wanted to do for years, a forecast for how much milk will come in spring. On the third one she goes through the list with the mistakes.</p>
<h3>A wrong belief: the model has to know the database better</h3>
<p>If the answers are wrong, everybody first thinks of a cleverer model. Sometimes that helps a little.</p>
<p>But no model in the world can know that &ldquo;st = 7&rdquo; means poured away. It is not written anywhere. It is in the head of a woman who works three days a week. The model did not make a mistake. It was missing a sentence.</p>
<p>So before you change the model, take the last ten wrong answers and ask with each: what would a very clever new colleague have had to be told so as to get it right? Write this down. After two weeks the assistant is better, and so is the handbook for the next real colleague.</p>
{ladder(
    '<p>You type a question about numbers and the assistant writes the database query for you.</p>',
    '<p>Prune the schema, check the SQL, cap rows and time, and compare results with gold queries.</p>',
    '<p>Use the customer\u2019s semantic layer, ask back on ambiguous words, and carry row level security from the identity token.</p>',
    '<p>Run text-to-SQL across a large warehouse with analyst owned definitions, execution accuracy gates in CI and cost controls per user.</p>')}
''', kw=['production', 'explain the answer', 'show SQL', 'feedback', 'cost cap', 'analytics team', 'handover'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Texts are for the search, numbers for the database. Offer the model only the few tables that it needs, with a sentence for each column. The words have a fixed meaning, and if one has two, it asks. Before running: one statement, only reading, permitted tables, a limit, a clock, and behind it an account that cannot write. Which rows somebody sees comes from their badge. Compare the results, not the wording. And show how you counted.</p>
<p>Something for today: ask two people in your surroundings the same question about a number, such as &ldquo;How many people come to us?&rdquo;. If the answers differ, find out what each of them counted.</p>
{recap([
    '<b>Text-to-SQL</b>: a model writes SQL from a question, and the database returns a real result. Good for counts, sums, rankings and trends.',
    '<b>Schema linking</b>: score tables by names, descriptions, glossary and usage, send a few, never offer deny listed tables.',
    '<b>Semantic layer</b>: analyst owned metric definitions, few shot examples from reviewed real queries, and one clarifying question when a word has two meanings.',
    '<b>Guard</b>: one statement, read only, allowed tables, a row cap, a plan check and a timeout, plus a read only database role as the second wall.',
    '<b>Row level security</b>: from the identity token into the database session or a view. Never from the prompt.',
    '<b>Evals</b>: execution accuracy on gold queries over a fixed snapshot, with clarify and refusal cases.'],
    'Next: Agents and MCP inside the enterprise, where the model starts to act, not only read.')}
{grow('Explain why two different queries can both be right.', 'Build a guarded text-to-SQL loop on SQLite with an eval harness.', 'Roll out text-to-SQL on a large warehouse with a semantic layer, RLS and execution accuracy gates.')}
{lab('Guard your own database', 'Make a small SQLite database with two tables of made up data. Write ten questions and the gold SQL for each. Write a fake_llm with three rules, and run the execution accuracy harness from this chapter. Then add the guard and try five unsafe queries of your own. Write down which check stopped each one.')}
{files('Two tasks: decide whether a query is read only, and compare two result sets.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does text-to-SQL do?', ['Translates SQL into French', 'Turns a question in plain words into a database query', 'Deletes old tables', 'Draws charts only'], 1, 'Words to SQL.', 'The database then returns a real result set.')
K.quiz('e', 'Which question is the best fit for text-to-SQL?', ['What does the travel policy say about trains', 'Paid revenue by region this quarter', 'Why did our customers feel unhappy', 'Write a poem'], 1, 'Numbers.', 'Counts, sums and rankings live in tables.')
K.quiz('e', 'Why should the assistant\u2019s database role be read only?', ['It is faster', 'So a bad or tricked query can never change or delete data', 'Models need it', 'It is cheaper'], 1, 'Second wall.', 'Code checks are the first wall, the role is the second.')
K.quiz('m', 'What is schema linking?', ['Joining every table', 'Finding the few tables and columns a question is about', 'Backing up the schema', 'Renaming tables'], 1, 'The right shelf.', 'Then prune the rest from the prompt.')
K.quiz('m', 'A user asks for revenue last quarter at a company with a fiscal year starting in April. What should the assistant do?', ['Guess calendar quarter', 'Ask one short question: net or gross, fiscal or calendar', 'Refuse', 'Return every number'], 1, 'Two meanings.', 'A clarifying question turns a coin flip into a correct answer.')
K.quiz('m', 'Why add a row cap to model written SQL?', ['To make it look nice', 'So a mistake cannot return millions of rows', 'Because SQL requires it', 'To hide data'], 1, 'Mistakes happen.', 'Wrap the query with a LIMIT before it runs.')
K.quiz('m', 'Where do few shot examples for the model come from?', ['A demo you wrote', 'Real analyst queries that were reviewed', 'The internet', 'The model itself'], 1, 'The customer\u2019s way.', 'The model copies the customer\u2019s joins and naming.')
K.quiz('h', 'How should row level permissions be enforced?', ['Ask the model to add a WHERE clause', 'From the identity token into the database session or a view', 'Trust the user', 'Hide the column names'], 1, 'Never from the prompt.', 'A question cannot find rows that are not there.')
K.quiz('h', 'Two queries have different text but return the same rows for a question with no ordering. How do you score the model\u2019s one?', ['Fail, the text differs', 'Pass, execution accuracy compares result sets', 'Half marks', 'Skip it'], 1, 'Results, not text.', 'Exact text match punishes correct answers.')
K.quiz('h', 'What does EXPLAIN help you catch before running a query?', ['Spelling mistakes in the question', 'Full scans of big tables and missing filters', 'The user\u2019s mood', 'Network outages'], 1, 'The plan.', 'Compare it with a cost cap.')
K.quiz('h', 'The model\u2019s query sums all orders and forgets refunds. What usually catches this?', ['The schema check', 'An execution accuracy case with the analyst\u2019s gold query', 'The row cap', 'The timeout'], 1, 'Wrong but valid.', 'Only comparing results with a gold answer finds a wrong metric.')
K.quiz('h', 'Why keep the eval suite on a fixed data snapshot?', ['It is smaller', 'So gold results do not change as live data changes', 'Models prefer old data', 'For speed only'], 1, 'Stable gold.', 'Otherwise a passing query can flip to failing overnight.')
K.quiz('x', 'Interview: the CFO wants staff to ask the finance warehouse questions in plain English next month. What do you propose?', ['Connect the model with an admin account', 'A curated schema, the analysts\u2019 metric definitions, clarifying questions, guarded read only SQL with row caps and timeouts, RLS from SSO, and an execution accuracy suite the analysts own', 'A bigger model', 'Export everything to spreadsheets'], 1, 'Safe and right.', 'Interviewers want definitions, permissions and proof, not just a prompt.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A warehouse has 2,000 tables at about 40 tokens each. How many tokens would sending every table cost in one prompt?', '80000', 'Multiply.', ['2,000 &times; 40.', '= 80,000.', eq('80,000 tokens')], check=80000)
K.calc('e', 'Schema linking keeps 12 of those tables. How many tokens does the schema now take?', '480', 'Multiply again.', ['12 &times; 40.', '= 480.', eq('480 tokens')], check=480)
K.calc('m', 'A model passes 17 of 20 gold questions by result. What is its execution accuracy in percent?', '85', 'Passed over total.', ['17 / 20 = 0.85.', '0.85 &times; 100.', eq('85 percent')], check=85)
K.calc('m', 'The same model matched the gold SQL text on only 6 of 20. How many percentage points lower is the text match than execution accuracy?', '55', 'Work out both.', ['Text match: 6 / 20 = 30 percent.', 'Execution accuracy: 85 percent.', eq('85 &minus; 30 = 55 points')], check=55)
K.calc('m', 'A query would scan 2,000,000 rows. A date filter on an indexed column keeps 5 percent. How many rows are scanned with the filter?', '100000', 'Percent of a number.', ['5 percent is 0.05.', '2,000,000 &times; 0.05.', eq('100,000 rows')], check=100000)
K.calc('h', 'The cost cap is 1,000,000 rows scanned. Queries A, B and C would scan 400,000, 1,500,000 and 900,000 rows. How many may run?', '2', 'Compare each with the cap.', ['A: 400,000 &le; 1,000,000, runs.', 'B: 1,500,000 &gt; 1,000,000, blocked.', eq('C: 900,000 runs, so 2 queries run')], check=2)
K.calc('h', 'Paid orders are 400, 450, 300 and 200. A refunded order of 120 is wrongly included. By how much is the average too low?', '43.5', 'Work out both averages.', ['Correct: (400 + 450 + 300 + 200) / 4 = 1,350 / 4 = 337.5.', 'Wrong: (1,350 + 120) / 5 = 1,470 / 5 = 294.', eq('337.5 &minus; 294 = 43.5 too low')], check=43.5)
K.calc('h', 'An assistant answers 400 questions a day and asks back on 30 of them. What is its clarify rate in percent?', '7.5', 'Asked back over total.', ['30 / 400 = 0.075.', '0.075 &times; 100.', eq('7.5 percent')], check=7.5)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('readonly', 'e', 'Is this query read only',
         '<p>Write <code>is_read_only(sql)</code>. Return True only if all of these hold. After removing spaces at both ends and one trailing semicolon, the text has no other semicolon. It starts with <code>select</code> or <code>with</code>, in any case. It contains none of the words <code>insert</code>, <code>update</code>, <code>delete</code>, <code>drop</code>, <code>alter</code>, <code>create</code> or <code>grant</code> as whole words, in any case. Otherwise return False.</p>',
         '''
import re

def is_read_only(sql):
    # your code here
    pass
''', [('is_read_only("SELECT * FROM orders;")', True),
      ('is_read_only("  with t as (select 1) select * from t")', True),
      ('is_read_only("DELETE FROM orders")', False),
      ('is_read_only("SELECT 1; DROP TABLE orders")', False),
      ('is_read_only("select * from orders where note = \'please update me\'")', False),
      ('is_read_only("SELECT created_at FROM orders")', True)],
         '''
import re

BAD = re.compile(r"\\b(insert|update|delete|drop|alter|create|grant)\\b", re.I)

def is_read_only(sql):
    s = sql.strip()
    if s.endswith(";"):
        s = s[:-1]
    if ";" in s:
        return False
    if not re.match(r"(select|with)\\b", s, re.I):
        return False
    return not BAD.search(s)
''', 'Use word boundaries in the pattern so created_at is not mistaken for create.', '<p>A blunt filter like this blocks some harmless queries, such as a note that says update. That is the safe side to err on, and the read only role is the second wall.</p>')
K.assign('sameresult', 'm', 'Compare two result sets',
         '<p>Write <code>same_result(want, got, ordered)</code>. want and got are lists of rows, each row a tuple. Round every float in every row to 2 decimals first. If ordered is True, the lists must be equal in the same order. If False, they must hold the same rows the same number of times, in any order. Return True or False.</p>',
         '''
def same_result(want, got, ordered):
    # your code here
    pass
''', [('same_result([("EU", 900.0), ("US", 450.0)], [("US", 450.0), ("EU", 900.0)], False)', True),
      ('same_result([("EU", 900.0), ("US", 450.0)], [("US", 450.0), ("EU", 900.0)], True)', False),
      ('same_result([(337.5,)], [(337.4999999,)], False)', True),
      ('same_result([(1,), (1,)], [(1,)], False)', False),
      ('same_result([], [], True)', True)],
         '''
def same_result(want, got, ordered):
    def norm(rows):
        return [tuple(round(v, 2) if isinstance(v, float) else v for v in row) for row in rows]
    a, b = norm(want), norm(got)
    if ordered:
        return a == b
    return sorted(a, key=repr) == sorted(b, key=repr)
''', 'Normalise the floats, then sort for the unordered case.', '<p>This is the heart of execution accuracy. It forgives a different query and a rounding difference, and catches a wrong total.</p>')

K.must('Text-to-SQL', 'A model writes SQL from a question and the database returns a real result. Use it for counts, sums, rankings and trends, and RAG for documents.')
K.must('Schema linking', 'Send only the few tables a question needs, scored by names, descriptions and the glossary. Deny listed tables are never offered.')
K.must('Semantic layer', 'Use the analysts\u2019 agreed metric definitions and reviewed examples, and ask one clarifying question when a word has two meanings.')
K.must('Guard', 'One statement, read only, allowed tables, a row cap, a plan check and a timeout in code, plus a read only database role.')
K.must('RLS from the user', 'Row permissions come from the identity token into the database session or a view, never from the prompt.')
K.must('Execution accuracy', 'Compare result sets with analyst gold queries on a fixed snapshot. Exact SQL text match is the wrong metric.')

T = K.topic(
    slug='fd-text2sql', topic='fd-text2sql', step=(2, 'AI in the field', 'fd-b2', 'LLM apps, RAG and agents inside a company, proved with evals the customer signs off.', 'Advanced'),
    title='Text-to-SQL on the customer\u2019s warehouse', short='Text-to-SQL', badge='3.7', minutes=55,
    lead='Let people ask the warehouse questions in plain words, safely: schema linking and pruning, the customer\u2019s metric definitions, clarifying questions, SQL checked before it runs, row level security from the user, and execution accuracy evals.',
    desc='text-to-SQL, Text2SQL, schema linking, schema pruning, semantic layer, metric definitions, few shot examples, clarifying question, SQL validation, read only role, row cap, EXPLAIN, timeout, row level security, execution accuracy',
    summary='Schema linking, metric definitions, clarifying questions, guarded read only SQL, row level security and execution accuracy for text-to-SQL at a customer.',
    keywords=['text-to-SQL', 'schema linking', 'semantic layer', 'row level security', 'execution accuracy'],
    recap='<p>Pick the right tables, use the agreed meaning of each number, check the SQL, carry the user\u2019s permissions, and judge by results.</p>',
    added='2026-12-22')
