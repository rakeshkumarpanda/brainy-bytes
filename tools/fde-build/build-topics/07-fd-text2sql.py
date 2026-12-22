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
{talk('Imagine a shop owner who wants to know how many umbrellas sold last week in rainy towns. The numbers sit in the shop\u2019s computer, but only one person knows how to ask it, and she is on holiday. Text-to-SQL lets the owner type the question in plain words. A model turns it into SQL, the database runs it, and the answer comes back as a small table. It sounds simple. At a real customer the warehouse has thousands of tables, words like revenue mean different things to different teams, and some rows are secret. This chapter is about making it safe and right inside a company.')}
{see('genai', 'ga-advrag', 'Advanced RAG', 'Where text-to-SQL first appears on this site, as one way to answer questions over structured data.')}
{see('sql', 'sql-design', 'Database design', 'Tables, keys and joins in full. Text-to-SQL is only as good as the schema it reads.')}
{wwh('Text-to-SQL is a model writing a SQL query from a person\u2019s question, run against the customer\u2019s database with checks before and after, so the answer is a real result set, not a guess.',
     'Most business questions are about numbers: how many, how much, which top ten, compared with last year. Documents answer these badly. A query answers them exactly, if it is the right query, and if the person is allowed to see the rows.',
     'Pick the few tables that matter, use the customer\u2019s agreed metric definitions, ask when a word is ambiguous, check the SQL before it runs, carry the user\u2019s row permissions, and measure accuracy by comparing results, not SQL text.')}
{versus('RAG or text-to-SQL', ['', 'RAG over documents', 'Text-to-SQL over tables'], [
    ['Best for', 'Policies, how to guides, contracts', 'Counts, sums, trends, rankings'],
    ['Answer is', 'A summary with citations', 'A result set, often a small table or chart'],
    ['Main risk', 'Leaking a hidden document, a stale answer', 'A wrong metric that looks exact, a query that scans everything'],
    ['Proof', 'Expert graded answers', 'Execution accuracy on analyst written gold queries']],
    'Many assistants route between the two: a question about a policy goes to RAG, a question about a number goes to SQL.')}
{table(['Question type', 'Example (made up retailer)', 'Good fit for text-to-SQL'], [
    ['Lookup', 'What is the status of order 1042', 'Yes'],
    ['Aggregate', 'Paid revenue by region this quarter', 'Yes, with the agreed metric'],
    ['Ranking', 'Top ten customers by spend', 'Yes, watch ties and ordering'],
    ['Trend', 'Orders per week since January', 'Yes, show a chart'],
    ['Why', 'Why did sales drop in May', 'No, a query shows what changed, a person explains why']])}
{note('Databricks names Text2SQL in its AI FDE job post, and Palantir\u2019s online screen for FDEs includes SQL. Analysts at most customers will ask for this within the first month.', 'tip')}
''', kw=['text-to-SQL', 'Text2SQL', 'natural language query', 'warehouse', 'RAG versus SQL', 'question types'])

K.lesson('schema', 'Schema linking: choose the few tables that matter', f'''
{talk('If you ask a librarian for a book about volcanoes, she does not read you the whole catalogue first. She walks to the right shelf. A real warehouse can have thousands of tables, many with cryptic names like ord_bkp_2019. Sending all of them to the model makes the prompt huge, slow and costly, and the model gets confused by look alike tables. Schema linking finds the tables and columns a question is about, using their names, the descriptions the data team wrote, and a glossary of business words. Pruning sends only those few to the model. Some tables, such as payroll, are never offered at all.')}
{run('prune')}
{table(['Signal for linking', 'Where it comes from', 'Watch out'], [
    ['Table and column names', 'The database catalogue', 'Cryptic or legacy names score badly, add descriptions'],
    ['Descriptions', 'The data catalogue or comments the data team writes', 'Often missing. Writing them is a real deliverable'],
    ['Business glossary', 'The system map you built in discovery', 'Revenue, client and sales mean different columns'],
    ['Query logs', 'Which tables analysts actually join and use', 'Old backups that nobody should use still appear'],
    ['Deny list', 'Security and the data owner', 'Payroll, raw PII and backups are never offered']])}
{field('big schemas', [
    ['The warehouse has 3,000 tables and 40 that matter', 'Start with a curated list of 20 to 50 tables the analysts approve, grow it from real questions'],
    ['Two tables look the same, orders and orders_v2', 'Ask the data owner which one is current, and put the old one on the deny list'],
    ['Column names are codes such as amt_net_eur', 'Write a one line description per column with the analysts, and keep it in the repo'],
    ['A question needs a table you pruned', 'Log the miss, add the table to the curated list, and add the question to the eval set']])}
{see('fde', 'fd-sysmap', 'Mapping the customer\u2019s systems and data', 'Where the business glossary and the list of real tables come from.')}
''', kw=['schema linking', 'schema pruning', 'table selection', 'data catalogue', 'business glossary', 'deny list', 'prompt size'])

K.lesson('semantic', 'Metric definitions, examples and asking back', f'''
{talk('Ask three people in a company what revenue was last quarter and you may get three numbers. Finance means money after refunds. Sales means orders booked. And last quarter might mean January to March, or the company\u2019s own fiscal quarter that starts in April. A model cannot know which one is right here. So the customer\u2019s analysts write down the agreed meaning of each important number, a semantic layer, and the model uses those definitions instead of inventing its own. When a word still has two meanings, the assistant asks one short question back, like a good waiter asking whether you want still or sparkling water.')}
{run('clarify')}
{cfg('semantic_layer.yaml', METRICS_YAML, {2: 'The analysts own the definitions.', 6: 'The agreed SQL for the metric. The model reuses it instead of writing its own.', 7: 'Business words that point to this metric.', 14: 'A customer specific calendar, a classic source of wrong numbers.', 16: 'Two meanings: ask the user.', 18: 'Few shot examples come from real queries that analysts reviewed.'}, 'yaml')}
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
''', kw=['semantic layer', 'metric definitions', 'few shot examples', 'clarifying question', 'ambiguity', 'fiscal calendar'])

K.lesson('guard', 'Check the SQL before it runs', f'''
{talk('A new cook may write a great order for the kitchen, but the head chef reads it before the stove is lit. Model written SQL gets the same check. Is it one statement? Does it only read, never change or delete? Does it touch only the tables this assistant may use? Then the app adds a row cap so a mistake cannot return ten million rows, asks the database for its plan to see whether it would scan a huge table, and runs it with a timeout. Underneath, the database account itself can only read. The checks in code are the first wall, the database permissions are the second.')}
{viz('fdsqlguard')}
{run('guard')}
{ts('sql_check.ts', GUARD_TS, {2: 'Only the tables this assistant may read.', 3: 'Words that change data or the schema.', 7: 'One statement only. A second one is a classic way in.', 8: 'It must start as a read and contain no write words.', 9: 'Every table after FROM or JOIN must be on the list.', 12: 'Wrap it with a row cap before it runs.'})}
{cfg('assistant_role.sql', ROLE_SQL, {2: 'The assistant gets its own role, never an analyst\u2019s or an admin\u2019s.', 4: 'Only the approved tables.', 5: 'Every transaction in this role is read only.', 6: 'The database stops any query after 15 seconds.', 9: 'Row level security on the table itself.', 11: 'The session sets the user\u2019s region from the identity token.'}, 'sql')}
{table(['Check', 'Catches', 'Where it lives'], [
    ['One statement', 'A second statement glued on with a semicolon', 'App code'],
    ['Read only', 'INSERT, UPDATE, DELETE, DROP and friends', 'App code, and a read only role in the database'],
    ['Allowed tables', 'Payroll, raw PII, backups', 'App code, and grants in the database'],
    ['Row cap', 'A huge result set that floods the screen and the network', 'App code wraps the query'],
    ['Plan check', 'Full scans of big tables, missing date filters', 'EXPLAIN before running, compared with a cost cap'],
    ['Timeout and cost cap', 'A query that runs for an hour or scans terabytes', 'The database role and the warehouse\u2019s own limits']])}
{note('Regular expressions are a quick first filter, not a parser. A determined string can slip past them. That is why the database role must also be read only with narrow grants, so the checks in code are never the only wall.', 'warn')}
''', kw=['SQL validation', 'read only role', 'row cap', 'EXPLAIN', 'query plan', 'timeout', 'cost cap', 'least privilege', 'PRAGMA query_only'])

K.lesson('rls', 'Row level security comes from the user', f'''
{talk('In a bank, a branch manager in Paris may see Paris accounts, not Tokyo ones. If she asks the assistant for all accounts, she must get only Paris, no matter how the question is worded. The model must never be the one deciding which rows she may see, because a clever question can talk a model into anything. Instead the app takes her region from her login, the identity token, and the database or a view only ever holds her rows. Then even a query that asks for Tokyo rows finds nothing to return.')}
{run('rls')}
{versus('Where the row filter is applied', ['', 'In the prompt (ask the model to add WHERE region = X)', 'In the database or a view, from the identity token'], [
    ['Who decides', 'The model', 'The app and the database'],
    ['Can a question bypass it', 'Yes, by asking for other rows', 'No, other rows are not there to find'],
    ['Audit', 'Hard, depends on each generated query', 'One policy, reviewed once, logged per session'],
    ['Verdict', 'Never', 'Always']],
    'Permissions travel with the user, from the identity provider to the database session.')}
{field('row permissions', [
    ['The warehouse has no row level security yet', 'Create per session views or secure views built from token claims, and ask the data team to add native policies'],
    ['The assistant connects with one service account', 'Set the user\u2019s attributes on each session, for example a session setting read by the policy'],
    ['A user\u2019s region changes after a move', 'The token changes at the next login, and the policy follows it without any code change'],
    ['Small groups can reveal a person, such as salary by team of two', 'Ask privacy for a minimum group size and enforce it in the view']])}
{see('sql', 'sql-security', 'SQL security', 'Roles, grants, row level security and injection defences, taught in full.')}
{see('fde', 'fd-dataaccs', 'Getting safe access to customer data', 'How to get the read only role and the approvals in the first place.')}
''', kw=['row level security', 'RLS', 'secure views', 'identity token', 'session attributes', 'least privilege', 'minimum group size'])

K.lesson('evals', 'Execution accuracy: compare results, not SQL text', f'''
{talk('Two pupils can solve a sum in different ways and both get 42. Marking only the pupil who wrote the steps exactly like the teacher would be unfair. SQL is the same. Two queries with different words can return the same rows, and one query that looks almost right can miss a single filter and return a wrong total. So text-to-SQL is measured by execution accuracy: run the analyst\u2019s gold query and the model\u2019s query on the same data, and compare the result sets. Order only counts when the question asks for an order, such as a top ten.')}
{viz('fdsqleval')}
{run('execacc')}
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
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'Set the pass threshold with the customer and gate every release on it.')}
''', kw=['execution accuracy', 'gold queries', 'result set comparison', 'eval set', 'clarify rate', 'data snapshot'])

K.lesson('run', 'Running it with the analytics team', f'''
{talk('A calculator that shows only the final number makes people nervous. One that shows the working makes them trust it. A text-to-SQL assistant in production shows the answer as a table or chart, says in plain words what it counted, and keeps the SQL one click away for anyone who wants to check. Every question, the query and the user\u2019s feedback are logged, so the analytics team can see what people ask, fix definitions and add examples. In the end the analytics team owns it, not you.')}
{table(['Production feature', 'Why'], [
    ['Answer, plain words description and the SQL behind a toggle', 'Users can check, analysts can audit'],
    ['Definition and data freshness shown', 'Net revenue v3, data up to yesterday 23:00'],
    ['Feedback: wrong, wrong metric, missing data', 'Failures become eval cases and new examples'],
    ['Cache identical questions for a short time', 'Saves warehouse cost on repeated dashboards'],
    ['Per user and per day cost cap', 'One runaway user cannot burn the warehouse budget'],
    ['Weekly review with the analysts', 'New metrics, new tables, new few shot examples']])}
{tmpl('data question log entry', ASK_TMPL)}
{field('after launch', [
    ['Users trust a wrong number because it looks exact', 'Show the definition and the SQL, and route new metrics through the analysts first'],
    ['The warehouse bill jumps in week two', 'Look at the plan checks in the log, add date filters to examples and lower the cost cap'],
    ['The data team renames a table', 'The curated schema list and the eval suite catch it before users do, so run the suite on every schema change'],
    ['The analysts feel replaced', 'Make them the owners of definitions, examples and the review, and show the hours saved on simple requests']])}
{ladder(
    '<p>You type a question about numbers and the assistant writes the database query for you.</p>',
    '<p>Prune the schema, check the SQL, cap rows and time, and compare results with gold queries.</p>',
    '<p>Use the customer\u2019s semantic layer, ask back on ambiguous words, and carry row level security from the identity token.</p>',
    '<p>Run text-to-SQL across a large warehouse with analyst owned definitions, execution accuracy gates in CI and cost controls per user.</p>')}
''', kw=['production', 'explain the answer', 'show SQL', 'feedback', 'cost cap', 'analytics team', 'handover'])

K.lesson('recap', 'Chapter summary', f'''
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
