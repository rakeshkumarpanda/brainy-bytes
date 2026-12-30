# The customer's environment 4.5: getting safe access to customer data. Least privilege, data tiers, masking and
# tokenisation, just in time access, query cost guards and the rules for model generated SQL. Data security in full is
# taught in the SQL, Zero Trust, Cyber Security and AI Security subjects. Checked against the PostgreSQL docs (CREATE
# ROLE, GRANT with column lists, CREATE POLICY and row level security, statement_timeout, default_transaction_read_only,
# hot standby query conflicts), the Snowflake docs (masking policies, resource monitors, STATEMENT_TIMEOUT_IN_SECONDS),
# the BigQuery docs (dry run, maximum bytes billed, columnar storage), the Python sqlite3 docs (set_authorizer), Nabeel
# Qureshi, "Reflections on Palantir", and NPR on the 2019 Capital One breach. December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl, script

chapter('fd-dataaccs')
K = Kit()

K.code('accessplan', r'''
# Day one access plan: every request has a named owner, a reason and an expiry, and a dated escalation ladder
from datetime import date, timedelta

TODAY = date(2026, 3, 16)          # a made up Monday, day 10 of the engagement
LADDER = [(3, "polite reminder to the owner"), (7, "ask your customer sponsor to nudge"),
          (12, "raise it in the weekly steering meeting"), (20, "written risk note: the date moves")]

requests_ = [
    # (what, owner, filed, approved, days of access asked for)
    ("Read only role on the claims replica", "Data owner, claims", date(2026, 3, 9), date(2026, 3, 12), 30),
    ("Masked extract of 10,000 claims for dev", "Privacy office", date(2026, 3, 9), None, 60),
    ("Firewall rule from the FDE subnet to the replica", "Network team", date(2026, 3, 2), None, 90),
    ("Service account for the nightly job", "Identity team", date(2026, 3, 13), None, 90),
]

def next_step(days_waiting):
    step = "wait, it is early"
    for limit, action in LADDER:
        if days_waiting >= limit:
            step = action
    return step

for what, owner, filed, approved, days in requests_:
    if approved:
        ends = approved + timedelta(days=days)
        print(f"GRANTED  {what}\n         owner {owner}, expires {ends}, review {ends - timedelta(days=7)}")
    else:
        waiting = (TODAY - filed).days
        print(f"WAITING  {what}\n         owner {owner}, {waiting} days, next: {next_step(waiting)}")
print("Meanwhile: build on synthetic data that has the same columns and types.")
''')

K.code('synth', r'''
# Synthetic claims that keep the shape of the real table: same columns, types, null rate and joins, no real people
import random

rng = random.Random(42)              # a fixed seed, so the whole team gets the same fake data
REGIONS = ["north", "south", "east"]
STATUS = [("paid", 0.70), ("pending", 0.20), ("rejected", 0.10)]

def pick(weighted):
    r, total = rng.random(), 0.0
    for value, w in weighted:
        total += w
        if r < total:
            return value
    return weighted[-1][0]

patients = [{"id": i, "region": rng.choice(REGIONS), "age": rng.randint(18, 90)} for i in range(1, 201)]
claims = []
for c in range(1, 1001):
    p = rng.choice(patients)                       # every claim points at a real synthetic patient
    amount = round(rng.lognormvariate(5, 0.8), 2)  # many small claims, a few large ones, like real money
    note = None if rng.random() < 0.15 else "ok"   # keep the 15 percent null rate the profile showed
    claims.append({"id": c, "patient_id": p["id"], "amount": amount, "status": pick(STATUS), "note": note})

ids = {p["id"] for p in patients}
print("patients", len(patients), "claims", len(claims))
print("every claim joins:", all(c["patient_id"] in ids for c in claims))
print("null notes:", sum(c["note"] is None for c in claims), "of", len(claims))
for s, _ in STATUS:
    print(f"{s:9s}", sum(c["status"] == s for c in claims))
amounts = sorted(c["amount"] for c in claims)
print("median amount", amounts[len(amounts) // 2], "largest", amounts[-1])
''', long=True)

K.code('grants', r'''
# Least privilege in SQLite: an authorizer plays the database role, and a view plays row level security
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE patients (id INTEGER PRIMARY KEY, name TEXT, nhs_no TEXT, region TEXT, age INTEGER);
CREATE TABLE billing (patient_id INTEGER, amount INTEGER);
INSERT INTO patients VALUES (1, 'Ana', '900 000 0001', 'north', 34), (2, 'Ben', '900 000 0002', 'south', 58),
                            (3, 'Cleo', '900 000 0003', 'north', 71), (4, 'Dev', '900 000 0004', 'south', 45);
INSERT INTO billing VALUES (1, 120), (2, 80);
CREATE VIEW north_patients AS SELECT id, name, nhs_no, region, age FROM patients WHERE region = 'north';
""")

ROLE = {"views": {"north_patients"}, "hide": {"nhs_no"}, "write": False}   # the grant for the FDE role

def authorizer(action, arg1, arg2, dbname, source):
    if action in (sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE):
        return sqlite3.SQLITE_OK if ROLE["write"] else sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_READ:
        if arg2 in ROLE["hide"]:
            return sqlite3.SQLITE_IGNORE          # the column reads as NULL, like a masking policy
        if arg1 in ROLE["views"] or source in ROLE["views"]:
            return sqlite3.SQLITE_OK              # an approved view, or the table read through it
        return sqlite3.SQLITE_DENY                # any other table, or the table directly
    return sqlite3.SQLITE_OK

db.set_authorizer(authorizer)
queries = [
    "SELECT name, age FROM north_patients",
    "SELECT name, nhs_no FROM north_patients",
    "SELECT name FROM patients WHERE region = 'south'",
    "SELECT SUM(amount) FROM billing",
    "UPDATE patients SET region = 'east' WHERE id = 1",
]
for q in queries:
    try:
        rows = db.execute(q).fetchall()
        print("ALLOWED", q, "->", rows)
    except sqlite3.DatabaseError as e:
        print("DENIED ", q, "->", e)
''')

K.code('masker', r'''
# Masking and tokenisation: the same patient gets the same token in every table, so joins still work
import hmac, hashlib

KEY = b"pilot-key-kept-in-the-customer-vault"   # a made up key. A real one lives in the customer's secrets manager

def token(value):
    mac = hmac.new(KEY, value.encode(), hashlib.sha256).hexdigest()
    return "tok_" + mac[:12]

def mask_email(email):
    user, domain = email.split("@")
    return user[0] + "***@" + domain

def generalise_dob(dob):
    return dob[:4]                                 # keep the year only

def district(postcode):
    return postcode.split()[0]                     # keep the outward part only

patients = [{"nhs_no": "900 000 0001", "email": "ana@example.com", "dob": "1990-04-12", "postcode": "AB1 2CD"},
            {"nhs_no": "900 000 0002", "email": "ben@example.com", "dob": "1966-11-30", "postcode": "AB3 9ZZ"}]
visits = [{"nhs_no": "900 000 0001", "ward": "cardiology"}, {"nhs_no": "900 000 0001", "ward": "x-ray"},
          {"nhs_no": "900 000 0002", "ward": "dermatology"}]

safe_patients = [{"pid": token(p["nhs_no"]), "email": mask_email(p["email"]), "birth_year": generalise_dob(p["dob"]),
                  "district": district(p["postcode"])} for p in patients]
safe_visits = [{"pid": token(v["nhs_no"]), "ward": v["ward"]} for v in visits]

for p in safe_patients:
    print(p)
joined = [(v["pid"], v["ward"]) for v in safe_visits if v["pid"] in {p["pid"] for p in safe_patients}]
print("visits that still join:", len(joined), "of", len(safe_visits))
print("same input, same token:", token("900 000 0001") == token("900 000 0001"))
''')

K.code('costguard', r'''
# A query cost guard: estimate the bytes a columnar warehouse would scan, then allow, warn or block
TABLE = {  # a made up claims table: rows, bytes per value for each column, and daily partitions
    "rows": 50_000_000, "days": 1000,
    "cols": {"claim_id": 8, "patient_id": 8, "amount": 8, "status": 10, "notes": 400, "scan_pdf_text": 4000},
}
MAX_BYTES = 5 * 10**9          # this pilot role may scan at most 5 GB per query, like maximum bytes billed

def estimate(columns, days=None):
    cols = TABLE["cols"] if columns == ["*"] else {c: TABLE["cols"][c] for c in columns}
    rows = TABLE["rows"] if days is None else TABLE["rows"] * days // TABLE["days"]
    return rows * sum(cols.values())

def guard(columns, days=None, limit=None):
    scanned = estimate(columns, days)
    verdict = "ALLOW" if scanned <= MAX_BYTES else "BLOCK"
    hint = "" if verdict == "ALLOW" else " (name the columns and filter on the date partition)"
    lim = f", LIMIT {limit} does not reduce the scan" if limit else ""
    return f"{verdict} {scanned / 10**9:8.3f} GB  cols={','.join(columns)} days={days or 'all'}{lim}{hint}"

print(guard(["*"], limit=10))
print(guard(["claim_id", "amount", "status"]))
print(guard(["claim_id", "amount", "status"], days=30))
print(guard(["notes"], days=7))
''')

SQLGUARD_TS = '''// A guard for SQL written by a model: one read only statement, approved schemas only, and a row cap
const ALLOWED_SCHEMAS = ["analytics", "reference"];
const BANNED = ["insert", "update", "delete", "drop", "alter", "grant", "truncate", "create", "copy", "merge"];
const ROW_CAP = 1000;

function guard(sql: string): string {
  const text = sql.trim().replace(/;\\s*$/, "");
  if (text.includes(";")) return "BLOCK: more than one statement";
  const lower = text.toLowerCase();
  if (!/^(select|with)\\b/.test(lower)) return "BLOCK: not a read";
  for (const word of BANNED) {
    if (new RegExp("\\\\b" + word + "\\\\b").test(lower)) return "BLOCK: uses " + word;
  }
  const tables = [...lower.matchAll(/\\b(?:from|join)\\s+([a-z_]+)\\.([a-z_]+)/g)];
  if (tables.length === 0) return "BLOCK: name tables as schema.table";
  for (const t of tables) {
    if (!ALLOWED_SCHEMAS.includes(t[1])) return "BLOCK: schema " + t[1] + " is not approved";
  }
  const m = lower.match(/\\blimit\\s+(\\d+)\\s*$/);
  if (m && Number(m[1]) <= ROW_CAP) return "ALLOW: " + text;
  return "ALLOW: " + text.replace(/\\s+limit\\s+\\d+\\s*$/i, "") + " LIMIT " + ROW_CAP;
}

const asks = [
  "SELECT region, COUNT(*) FROM analytics.claims GROUP BY region",
  "SELECT * FROM hr.salaries",
  "DELETE FROM analytics.claims WHERE amount < 0",
  "SELECT id FROM analytics.claims LIMIT 50; DROP TABLE analytics.claims",
];
for (const a of asks) console.log(guard(a));'''

PG_SQL = '''-- PostgreSQL: a read only, column limited, row filtered role for the pilot
CREATE ROLE fde_reader NOLOGIN;
GRANT USAGE ON SCHEMA clinic TO fde_reader;
GRANT SELECT (id, name, region, age) ON clinic.patients TO fde_reader;
ALTER TABLE clinic.patients ENABLE ROW LEVEL SECURITY;
CREATE POLICY north_only ON clinic.patients
  FOR SELECT TO fde_reader
  USING (region = 'north');
ALTER ROLE fde_reader SET default_transaction_read_only = on;
ALTER ROLE fde_reader SET statement_timeout = '30s';
CREATE ROLE ana_fde LOGIN IN ROLE fde_reader VALID UNTIL '2026-04-30';'''

SNOW_SQL = '''-- Snowflake: a masking policy on a column, and a credit budget with a hard stop
CREATE MASKING POLICY mask_nhs AS (val STRING) RETURNS STRING ->
  CASE WHEN CURRENT_ROLE() IN ('CLINICAL_LEAD') THEN val ELSE '***MASKED***' END;
ALTER TABLE patients MODIFY COLUMN nhs_no SET MASKING POLICY mask_nhs;
CREATE RESOURCE MONITOR fde_pilot WITH CREDIT_QUOTA = 100
  TRIGGERS ON 80 PERCENT DO NOTIFY
           ON 100 PERCENT DO SUSPEND;
ALTER WAREHOUSE fde_wh SET RESOURCE_MONITOR = fde_pilot;
ALTER WAREHOUSE fde_wh SET STATEMENT_TIMEOUT_IN_SECONDS = 600;'''

ACCESS_TMPL = '''Subject: Data access request: <dataset> for <project>, read only, until <date>

Requester: <your name>, <vendor>, working under <MSA / DPA reference>
Data owner (approver): <name, team>
What: <database / schema / tables>, columns: <list>. Not needed: <columns you leave out on purpose>
Rows: <filter, for example region = north, last 12 months>
Access type: read only, through <read replica / view / masked extract>
Where it is used: <customer laptop / customer VPC / vendor tenant in region X>. No copies elsewhere.
Why: <the use case in one line> and the acceptance test it unblocks: <test>
Start: <date>   Expiry: <date, 30 to 90 days>   Review: <7 days before expiry>
Logging: every query is logged under <named account>, not a shared account
Ends with: access removed on <date>, extracts deleted, deletion confirmed in writing
Meanwhile: we build on synthetic data with the same schema, so nothing waits on this'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('wait', 'Why data access is the slowest part of the job', f'''
<h3>The key to the community hall</h3>
<p>You would like to celebrate a birthday in the community hall. The hall is free. The caretaker would open it. But the key is with the council, there somebody has to sign, and she needs a paper from the insurance, and the man at the insurance is on holiday until the 14th. Nobody is against your party. Everybody even says: &ldquo;What a lovely idea!&rdquo; And you are standing in front of a locked door with the cake.</p>
{story('Pilots spent on getting data', 'about 2013 to 2021', '<p>Nabeel Qureshi, a former Palantir engineer, writes that Palantir\u2019s pilots of 8 to 12 weeks spent nearly all of their time negotiating access to data. The product worked. The slow part was getting it to the data. This is still the most common reason a pilot misses its date.</p>', 'https://nabeelqu.substack.com/p/reflections-on-palantir')}
<h3>Nobody gets praised for a yes</h3>
<p>To understand why it takes so long, you have to look at it from the other side. If somebody gives you access and it goes well, nobody notices. If it goes badly, their name is on it. If they say no, or &ldquo;Let us look at it again next week&rdquo;, nothing can happen to them at all.</p>
<p>They are not lazy and they are not against you. They have the job with which one cannot win anything. So make the yes as small and as safe as possible.</p>
{table(['Who must say yes', 'What they worry about', 'What helps them say yes'], [
    ['Data owner (the business team that owns the table)', 'Wrong use of their data, extra work for their team', 'A named use case, the exact columns, and an end date'],
    ['Security team', 'A new path into their network, a broad account, copies leaving', 'Read only access, a named account, logging, the network path drawn'],
    ['Privacy or legal', 'Personal data used without a basis or a contract', 'The signed DPA, masked or synthetic data first, a deletion plan'],
    ['Database administrators', 'A heavy query slowing production', 'A read replica, a timeout and a cost limit on your role'],
    ['Your customer sponsor', 'The pilot date slipping', 'A clear list of what is waiting on whom, every week']])}
<h3>Read the right column as a shopping list</h3>
<p>With every person there is something that helps. The owner wants to know what it is for and until when. Security wants to see that you can only read. The administrators are afraid for their Monday morning, when everything is slow. Bring each of them their own thing. A general letter to everybody with &ldquo;We need access to the data&rdquo; helps nobody.</p>
{run('accessplan')}
<h3>One granted, three waiting</h3>
<p>The program shows a list on the tenth day. One access is there, and next to it is when it ends and when somebody looks at it. Three are waiting, and with each it says for how many days and what the next step is. After three days a friendly reminder. After seven the customer&rsquo;s own person gives it a nudge. After 14 it goes to the meeting where everybody is sitting.</p>
<p>What is good about it is that nobody has to be brave. It was agreed on the first day, it is in the plan, and on day 14 it happens. You do not have to consider whether it might be impolite.</p>
<p>And the last line: in the meantime one builds with invented data.</p>
{steps('The day one access routine', [
    '<b>List</b> every dataset the acceptance tests need, with the exact columns and rows. Leave out what you do not need.',
    '<b>Name</b> the owner who can approve each one, not a shared mailbox.',
    '<b>File</b> every request on day one, with a reason, an access type and an expiry date.',
    '<b>Build</b> on synthetic or sampled data with the same schema while you wait.',
    '<b>Chase</b> on a dated ladder: a reminder, then the sponsor, then the steering meeting, then a written note that the date moves.'])}
{field('getting access', [
    ['The approver is on leave for two weeks', 'Ask who covers for them, and copy your sponsor on the request'],
    ['Security asks for a full list of queries in advance', 'Offer a view or a read only role with logging instead, and show the log after a week'],
    ['Someone offers to email you a spreadsheet of real records', 'Say no thank you, and ask for the access through the normal approval path'],
    ['Access arrives with more rights than you asked for', 'Ask for it to be reduced. Too much access is a finding against you later']])}
<h3>The well-meant shortcut</h3>
<p>On the ninth day a nice colleague comes by. &ldquo;I have the table here, I will quickly send it to you by email.&rdquo; It is Thursday, you have been waiting for a week, and they really mean well.</p>
<p>Say thank you and say no. If you take it, there are now two people who did something forbidden, and one of them is the one who wanted to help you. Say: &ldquo;That is kind, but it would get you into trouble. Can you help me find out who is holding up the request?&rdquo; They almost always can.</p>
{note('Never route around an access control to save time, for example by copying data to your laptop or borrowing a colleague\u2019s login. It breaks the contract and the customer\u2019s trust in one step.', 'warn')}
{see('fde', 'fd-onsite', 'Onsite, travel and ambiguity', 'How to keep a week productive when the access you were promised is not there yet.')}
''', kw=['data access', 'approval', 'data owner', 'escalation ladder', 'access request', 'expiry'])

K.lesson('tiers', 'Data tiers: what you build on while you wait', f'''
<h3>Learning to swim</h3>
<p>First one practises on dry land, on one&rsquo;s stomach on a bench. It looks silly, but the arm movement is right afterwards. Then one goes to the shallow end, where one can stand. And only at the very end into the lake. Nobody would throw a child into the lake because &ldquo;it is realistic there&rdquo;.</p>
{table(['Tier', 'What data may live there', 'Who may reach it', 'What you do there'], [
    ['Local and dev', 'Synthetic data only, or a masked sample the privacy team approved', 'The build team', 'Write code, unit tests, the first demo'],
    ['Staging or test', 'A masked or tokenised copy, refreshed on a schedule', 'Build team and customer testers', 'Integration tests, evals, user tests'],
    ['Production', 'Real data, under the full controls', 'Named people and service accounts only', 'The live system. Debugging only through approved paths']])}
{versus('Three ways to get data for building', ['', 'Synthetic', 'Sampled', 'Masked copy'], [
    ['What it is', 'Made up rows with the same schema and patterns', 'A small slice of real rows', 'Real rows with identifying fields changed'],
    ['Needs approval', 'Usually only the schema', 'Yes, it is real data', 'Yes, and a check that the masking is enough'],
    ['Good for', 'Code, tests, demos from day one', 'Finding real data quality problems', 'Evals and user tests that need realistic text'],
    ['Weak at', 'Real surprises such as odd dates and nulls', 'Rare cases, if the sample is small', 'Free text, which can hide names inside notes']],
    'Start synthetic on day one. Move to a masked copy as soon as it is approved, because real data always has surprises.')}
<h3>What invented data can do and what it cannot</h3>
<p>With invented data you can start on the first day, show it to everybody, lose it on the train. What it does not contain are the surprises. You make up a date of birth, and it is a sensible date. In the real data there is a patient born on 1 January 1900, 4,000 times, because somebody had to fill in the field in 2009.</p>
<p>So start with invented data and do not stay with it for too long. As soon as a masked copy is permitted, change over.</p>
{run('synth')}
<h3>Invented, but with the right shape</h3>
<p>The program makes 200 patients and 1,000 claims. Look at what it has thought of. Every claim belongs to a patient who exists. 178 of the notes are empty, that is just under 18 percent, as with the real ones roughly every seventh is missing. Most are paid, a few rejected. The middle amount is 148, the largest 1,454: many small ones, few large ones.</p>
<p>This is work, and it pays off. If all amounts were 100 and no field were empty, your program would run wonderfully, up to the first real day.</p>
{deep('Sampling without breaking the data', '<p>A random 1 percent of claims and a random 1 percent of patients will not join, because most sampled claims point at patients you did not pick. Sample the parent first, then take every child row of the parents you picked. If some groups are rare, such as rejected claims, sample within each group so they still show up. This is called stratified sampling. Fix the random seed so every engineer gets the same sample and test results can be compared.</p>')}
{note('Free text is where masking fails most often. A notes column can hold names, phone numbers and diagnoses typed by staff. Treat free text as sensitive until a scan or a person has checked it.', 'warn')}
''', kw=['data tiers', 'synthetic data', 'sampling', 'stratified sample', 'masked copy', 'dev staging production'])

K.lesson('least', 'Least privilege: read only roles, replicas, views and row level security', f'''
<h3>The key card for the cleaner</h3>
<p>In a hotel the cleaner&rsquo;s card opens the rooms on the third floor, from nine to three. It does not open the safe, the office or the fourth floor. It is not a sign of mistrust. If she loses it at the bus stop, somebody can at worst get into 22 rooms until three o&rsquo;clock. The manager does not even have to change the locks.</p>
{table(['Control', 'What it limits', 'Where you find it'], [
    ['Read only role', 'No inserts, updates or deletes', 'GRANT SELECT only, and default_transaction_read_only in PostgreSQL'],
    ['Read replica', 'Load on the live database', 'A copy that follows the primary, often seconds behind'],
    ['Column grants', 'Which columns you can read', 'GRANT SELECT (col, col) in PostgreSQL, secure views elsewhere'],
    ['Views', 'Which rows and columns appear, with logic inside', 'Every SQL database'],
    ['Row level security', 'Which rows each role sees, enforced by the database', 'PostgreSQL policies, row access policies in Snowflake, row level security in BigQuery'],
    ['Expiry', 'How long the access lasts', 'The access request, the IdP group, or the database login']])}
{viz('fdaccgrant')}
<h3>Six questions at the counter</h3>
<p>In the animation your access can read two tables, only the north, without the number of the health service, and at most 1,000 rows. Then six queries come. Name and age: yes, 400 rows, all from the north. Name and number: no. All visits: there would be 2,000, you get 1,000. Bills: no. Changing something: no.</p>
<p>Three of six went through. And all six are in the log, also the refused ones, with your name. Add a table or take away the row filter and see how much more suddenly goes through. Then ask yourself if you would like to be responsible for this card if it is lying at the bus stop.</p>
{cfg('A pilot role in PostgreSQL', PG_SQL, {2: 'NOLOGIN: this role only holds rights. People get their own login roles that join it.', 4: 'A column list in GRANT: the role cannot read nhs_no at all.', 5: 'Row level security must be switched on per table.', 8: 'USING is the row filter. Rows where it is false are invisible to this role.', 9: 'Every transaction for this role starts read only.', 10: 'A runaway query is cancelled after 30 seconds.', 11: 'VALID UNTIL stops the password from working after that date. Also remove the role on the day the work ends.'}, 'sql')}
{run('grants')}
<h3>Two ways of saying no</h3>
<p>Look closely at the second line. With the number no error comes. Ana is there, and next to her is &ldquo;None&rdquo;. The column looks empty. In the third line on the other hand it says clearly: forbidden.</p>
<p>Both are common, and the first can mislead you. You sit there and think: &ldquo;Strange, nobody has a number.&rdquo; The data is not missing. You are just not allowed to see it. If a column is completely empty, ask first about the rights and only then about the quality of the data.</p>
{story('One role that could read too much', 'July 2019', '<p>An outsider used a misconfigured firewall at Capital One to get credentials for a cloud role, and that role could read storage holding data on about 100 million people in the US. The weakness was not one bug. It was a role with far more read access than its job needed. Every grant you ask for should be small enough that losing it would not be a headline.</p>', 'https://www.npr.org/2019/07/30/746475401/woman-charged-as-hacker-of-capital-one-data-that-exposes-over-100-million-custom')}
<h3>Losing it must not be a headline</h3>
<p>This is a good yardstick for every access that you ask for. Imagine it is stolen tomorrow. What would be in the newspaper? If the answer is &ldquo;nothing worth printing&rdquo;, it is small enough.</p>
{deep('Read replicas have their own surprises', '<p>A replica follows the primary database, usually seconds behind and sometimes minutes during heavy load, so a record written a moment ago may not be there yet. Tell users which numbers can lag. In PostgreSQL a long query on a hot standby can also be cancelled when it conflicts with changes arriving from the primary, so keep analytical queries short or ask for a dedicated reporting replica. Never point a write path at a replica.</p>')}
{see('sql', 'sql-security', 'SQL security', 'Roles, grants, views and injection are taught in full in the SQL subject.')}
''', kw=['least privilege', 'read only role', 'read replica', 'column grants', 'views', 'row level security', 'CREATE POLICY', 'Capital One'])

K.lesson('mask', 'Masking, tokenisation and pseudonymised copies', f'''
<h3>The school play without names</h3>
<p>A teacher wants to show her colleague how the class has developed. She does not write any names. She writes &ldquo;Pupil 17&rdquo;, and in all the lists it is the same 17. The colleague can see that 17 is getting better in maths and worse in sport. Who it is she does not know.</p>
<p>But if it said next to it &ldquo;17, born on 29 February, comes from the farm on the hill&rdquo;, everybody in the village would know.</p>
{table(['Method', 'Example', 'Joins still work', 'Can be reversed'], [
    ['Redact or drop', 'nhs_no removed', 'No', 'No'],
    ['Partial mask', 'a***@example.com', 'No', 'No'],
    ['Keyed hash token (HMAC)', '900 000 0001 becomes tok_5c1e...', 'Yes, same input gives the same token', 'Only by someone holding the key and the input list'],
    ['Vault token', 'A random token, with the real value kept in a lookup vault', 'Yes, through the vault', 'Yes, by the vault owner only'],
    ['Generalise', '1990-04-12 becomes 1990, AB1 2CD becomes AB1', 'Partly', 'No'],
    ['Dynamic masking', 'The database shows the value to some roles and stars to others', 'Yes, for roles that see it', 'Not by the masked role']])}
{viz('fdaccmask')}
<h3>Three patients and three visits</h3>
<p>In the animation the columns are changed one after another. The number becomes a token, always the same for the same person. The name disappears. Of the email one letter is left. The date of birth becomes a year, the postcode a district. Then the check: do the three visits still find their patients? Yes, three of three.</p>
<p>Now choose the weak copy. The names are gone, it looks good. But the number was replaced by something random, a different one each time, and nobody can find their visits any more. And the email is in full there. So it is useless and dangerous at the same time. This happens when somebody &ldquo;quickly makes it anonymous&rdquo;.</p>
{run('masker')}
<h3>The same in, the same out</h3>
<p>In the output Ana has become <code>tok_dc55c66f0253</code>, 1990, AB1. All her visits carry the same token. &ldquo;same input, same token: True&rdquo; is the sentence on which everything depends.</p>
{deep('Why a plain hash is not enough', '<p>An NHS number or a phone number has a small, known format, so anyone can hash every possible value and build a lookup table that reverses a plain SHA-256 in minutes. A keyed hash such as HMAC-SHA256 with a secret key kept in the customer\u2019s secrets manager stops that, because the attacker would need the key. Keep the key on the customer side, rotate it per project so tokens from two projects cannot be linked, and remember that tokenised data is still personal data under GDPR. It is pseudonymised, not anonymous.</p>')}
<h3>Why one needs a secret for it</h3>
<p>If you only run the number through a calculation that everybody knows, somebody can do the same with all possible numbers and compare. There are ten digits, that is quick. With a secret in it they cannot. This secret stays with the customer. You do not even want to have it.</p>
<p>And be honest: with this it is not anonymous. Somebody with the key can go back. So all the agreed rules still apply. It is only less bad if it gets lost.</p>
{note('Quasi identifiers re-identify people. A full birth date, a postcode and a sex together point to one person surprisingly often. Generalise at least one of them in any copy that leaves production.', 'warn')}
{cfg('Masking and a credit budget in Snowflake', SNOW_SQL, {2: 'The policy is a small function: who sees the real value and who sees stars.', 4: 'Attach it to the column. Every query through any role now goes through the policy.', 5: 'A credit quota for the pilot warehouse.', 7: 'At 100 percent the warehouse is suspended, so a runaway loop cannot spend the budget.', 9: 'Statements longer than 10 minutes are cancelled.'}, 'sql')}
{see('ai-security', 'as-leak', 'Data leakage in AI systems', 'How sensitive data leaks through prompts, logs and outputs, and how to stop it.')}
''', kw=['masking', 'tokenisation', 'HMAC', 'pseudonymisation', 'dynamic data masking', 'quasi identifiers', 'generalisation'])

K.lesson('jit', 'Just in time access, break glass and access logs', f'''
<h3>The spare key at the neighbours&rsquo;</h3>
<p>If a plumber comes on Tuesday, you can give them a key for ever. Or you can tell the neighbour: &ldquo;On Tuesday between ten and twelve somebody called Mr Horvat is coming, please let him in.&rdquo; On Wednesday he is standing there again and nobody opens. Not because he is a bad person. But because it is Wednesday.</p>
{versus('Standing access and just in time access', ['', 'Standing access', 'Just in time access'], [
    ['How long', 'Until someone remembers to remove it', 'Hours or days, ends by itself'],
    ['How you get it', 'One request at the start', 'A short request per task, often approved in a tool'],
    ['Risk if a laptop is stolen', 'Everything the role can read, any day', 'Only what is open right now'],
    ['Audit question', 'Why did this account read this table in June', 'This ticket opened access for this task at this time']],
    'Ask for standing read access to masked data and just in time access to real data.')}
<h3>What you say when somebody asks</h3>
<p>After half a year somebody calls. &ldquo;Your account read the table with the salaries on 11 June at 22:40. Why?&rdquo; With permanent access you say: &ldquo;Um, I would have to look.&rdquo; With temporary access there is a slip of paper: this task, this ticket, open from 22:00 to 24:00, approved by.</p>
<p>You do not only do this for the customer. It protects you too. Without the slip you would have to prove that you did nothing.</p>
{table(['Part of the access story', 'What a reviewer expects to see'], [
    ['Named accounts', 'One login per person, never a shared team account'],
    ['Expiry', 'Every grant has an end date, and a review a week before it'],
    ['Break glass', 'A sealed emergency account, an alert when used, a written review within days'],
    ['Query logs', 'Who ran what, when, from where, kept for the agreed time'],
    ['Leaver process', 'Access ends the day a person leaves the project, not at the next audit'],
    ['End of engagement', 'Roles removed, extracts deleted, deletion confirmed in writing']])}
<h3>The glass</h3>
<p>For the night on which everything stands still there is a key behind glass. You may break it. Then an alarm goes off, and in the next few days somebody asks what happened. If it is never broken, that is good. If it is broken every week, then it is no longer an emergency key but the ordinary way in, and something is wrong with the ordinary way.</p>
{tmpl('data access request', ACCESS_TMPL)}
{script('Asking for access on day one', [
    ['FDE', 'For the first acceptance test I need read access to three claims tables, nine columns, the last twelve months, north region only. I have written the request with an end date of 30 April.'],
    ['Data owner', 'Why not the whole table, so you do not have to ask again?'],
    ['FDE', 'A small grant is quicker for your security team to approve, and it is safer for both of us. If a new test needs more, I will ask again with a reason.'],
    ['Data owner', 'Fine. Send it and I will approve it today.']])}
<p>Did you hear the most generous offer in this conversation? &ldquo;Why not the whole table?&rdquo; It is tempting. The FDE says no and explains why this is quicker for everybody. And the approval comes on the same day. Whoever asks for less than they are offered rarely has to wait long the second time.</p>
{see('zero-trust', 'zt-aws', 'Zero trust on AWS', 'Short lived credentials, roles and policies for cloud data access.')}
''', kw=['just in time access', 'break glass', 'standing access', 'access log', 'audit', 'named accounts', 'expiry'])

K.lesson('cost', 'Query cost guards in warehouses', f'''
<h3>The taxi that waits</h3>
<p>You are quickly dropping something off, and the taxi waits with the meter running. You start chatting. Coffee? With pleasure. After an hour you go down again and the driver is smiling very kindly.</p>
{table(['Warehouse', 'What drives the cost', 'The guard to set'], [
    ['BigQuery', 'Bytes read by each query (on demand pricing) or reserved slots', 'Maximum bytes billed per query, a dry run first to see the estimate, partitioned and clustered tables'],
    ['Snowflake', 'Credits used while a virtual warehouse runs, by size and time', 'A resource monitor with a credit quota, a small warehouse, auto suspend, STATEMENT_TIMEOUT_IN_SECONDS'],
    ['Databricks', 'Compute time of clusters and SQL warehouses', 'Cluster policies, auto termination, budgets'],
    ['PostgreSQL or another database', 'Load on shared hardware', 'statement_timeout, a read replica, a connection limit per role']])}
{run('costguard')}
<h3>221 gigabytes for ten rows</h3>
<p>The first query wants ten rows: <code>LIMIT 10</code>. It sounds modest. The program estimates: 221.7 gigabytes. Because &ldquo;all columns&rdquo; means that every shelf has to be emptied completely, and only at the end are ten put on the table and the rest is put away again.</p>
<p>With three columns it is 1.3 gigabytes, with three columns and the last 30 days 0.039. That is under a five thousandth of it, for the same question. You did not have to buy anything. You only said what you want.</p>
{deep('Why SELECT star with LIMIT 10 is not cheap', '<p>Warehouses such as BigQuery store each column separately. A query reads every column it names, across every partition it cannot skip, and LIMIT only cuts the rows returned at the end. So <code>SELECT * FROM claims LIMIT 10</code> can read the whole table. Name only the columns you need and filter on the partition column, usually a date, so the engine can skip most of the table. Use the dry run or the query plan to see the estimate before you press run.</p>')}
<h3>The loop in the night</h3>
<p>A person who asks something expensive notices at the latest when it takes a long time. A program does not notice. It asks 400 times in an hour, politely, evenly, through the night. This is why the limit does not belong in a guideline but in the database: &ldquo;With this access no more than this much per query, no more than this much per day.&rdquo;</p>
{field('cost at a customer', [
    ['A dashboard refreshes every minute and scans a big table', 'Cache the result or build a small summary table that refreshes hourly'],
    ['An agent loops and runs 400 queries in an hour', 'A per role budget that suspends work, plus a cap on queries per task in your code'],
    ['Nobody knows what the pilot spent', 'Tag every query with the project name and send a weekly cost note to the sponsor'],
    ['The finance team asks for a forecast', 'Measure a typical day in the pilot and multiply, and say which assumptions could change it']])}
{note('Prices per byte or per credit differ by contract, region and edition, and they change. Read them from the customer\u2019s own billing console, never from memory.', 'tip')}
''', kw=['query cost', 'BigQuery maximum bytes billed', 'dry run', 'Snowflake resource monitor', 'credits', 'statement timeout', 'partition pruning'])

K.lesson('agents', 'When a model writes the SQL: read only, allow lists and gates', f'''
<h3>The trainee with the company card</h3>
<p>The trainee is to buy cake for the farewell party. You give her the company card. You do not give her the one without a limit. You give her one with 50 euros on it that only works in the bakery. She is reliable. But if she loses it, or if somebody talks her into buying something on the way, at worst there is a lot of cake.</p>
{table(['Rule', 'Why'], [
    ['Connect with a read only role, never the app\u2019s main account', 'A prompt injection or a bad query then cannot change or delete anything'],
    ['Allow list schemas and tables', 'The model sees only the data the use case needs, such as an analytics schema'],
    ['One statement, SELECT or WITH only', 'Stops stacked statements such as a SELECT followed by a DROP'],
    ['A row cap and a timeout', 'Stops huge results that leak data or cost money'],
    ['Run as the asking user where possible', 'Row level security then applies to each person, not to a powerful service account'],
    ['Writes go through a gate', 'The model proposes, a person or a fixed rule approves, and the write is logged and reversible'],
    ['Log the question, the SQL and the row count', 'So a wrong answer can be traced and the customer can audit use']])}
<h3>Why the instruction is not enough</h3>
<p>One could write to the model: &ldquo;Please only read, and do not change anything.&rdquo; Usually it keeps to it. But it has read a text in which it says something else, or it has misunderstood something, and then it writes a DELETE in good faith.</p>
<p>If the access can only read, then the database says no. It does not discuss it, and nobody can talk it round. This is the first line. Everything else comes after it.</p>
{ts('sql_guard.ts', SQLGUARD_TS, {2: 'Only these schemas may be read.', 3: 'Any of these words blocks the query, even inside a longer statement.', 7: 'Drop one trailing semicolon.', 8: 'Any semicolon left means a second statement.', 10: 'The query must start with SELECT or WITH.', 14: 'Find every schema.table after FROM or JOIN.', 20: 'Keep a smaller LIMIT the model already wrote.', 21: 'Otherwise add the row cap.'})}
<h3>Four suggestions</h3>
<p>In the output of the program one goes through, with a limit of 1,000 rows added. The second wants something from the personnel table: &ldquo;schema hr is not approved&rdquo;. The third wants to change something. The fourth is two commands in one, with something after the semicolon. Three times no, each time with a reason, and all four into the log together with the question the person had asked.</p>
{note('A text filter like this one is a second line of defence. The first line is the database role itself: read only, limited to approved schemas, with a timeout. A filter can miss tricks, and the role cannot be talked out of its grants.', 'warn')}
{see('fde', 'fd-text2sql', 'Text to SQL on the customer\u2019s warehouse', 'The full treatment of letting a model query the warehouse: schema context, evals and the business glossary.')}
{see('fde', 'fd-agentint', 'Agents inside the company', 'Tools, approvals and reversible actions when an agent works in real systems.')}
{see('cyber-security', 'cy-cloud', 'Cloud security', 'Identity and access, logging and data protection in the cloud.')}
''', kw=['model generated SQL', 'read only', 'allow list', 'row cap', 'approval gate', 'prompt injection', 'audit log'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What waiting costs</h3>
<p>An example calculation. Three people wait six weeks for data and in the meantime do &ldquo;something&rdquo;. At 800 euros a day this is 72,000. If the request is submitted on the first day, small and with an end date, and two weeks pass until the first yes, during which they build with invented data, the waiting costs almost nothing. The invented data costs three days, so 2,400.</p>
<p>Of all the things in this course this one has the best ratio of effort to effect: a page, on the first day.</p>
<h3>A second example: the lung clinic near Poprad</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the High Tatras in Slovakia, not far from Poprad, there is a clinic for lung diseases. Zuzana Hudáková was to build a program which recognises early on who should stay longer than planned. Three months. A colleague had said to her: &ldquo;Expect to spend two of them on the data.&rdquo;</p>
<p>On the first morning she asked the head of the ward, Dr Novotný, which three questions the program should be able to answer. From these she worked out what she needed: eleven columns from two tables, the last three years, no names, no addresses. She filled in the form on the same day, with an end date in June.</p>
<p>The hospital&rsquo;s administrator, Mr Kováč, called. He sounded suspicious. &ldquo;Only eleven?&rdquo; The last company had wanted everything, and that had dragged on for five months and then come to nothing. She told him what for. He said that he could imagine it, but that the data protection officer was in the spa until the 20th. Zuzana asked who was standing in for her. There was silence. He had never been asked this. It turned out to be he himself.</p>
<p>In the meantime she invented patients. 500 of them, with the wrong things in them that she knew from other hospitals: discharge before admission, weight in the wrong unit. Dr Novotný looked at the first list on this basis and laughed. &ldquo;The one with 7.4 kilos we really had. It was 74.&rdquo;</p>
<p>After 16 days the copy came. The numbers of the patients were tokens, the date of birth a year. The secret for it was in Mr Kováč&rsquo;s safe. On the second day she noticed that the column with the note from the doctor on duty was completely empty. She was about to report poor data quality. Then she asked about the rights. He had hidden it on purpose, because names of relatives are often in it. &ldquo;Do you need it?&rdquo; She thought about it. No.</p>
<p>In week seven she needed the real data for a single afternoon, as one figure did not add up. She wrote four lines. He opened it from 13:00 to 17:00. At 15:10 she had found it: a department that had recorded its patients twice since a move. At 17:00 the door was closed, and she was glad about it.</p>
<p>At the end of June her access expired. She got an automatic message and wrote to Mr Kováč that everything on her side had been deleted, with a list. He answered with one sentence. In autumn the clinic in the next valley called her. He had given them her number, together with her form as a template.</p>
<h3>A wrong belief: more access is more convenient</h3>
<p>At the beginning it seems so. With full access you never have to ask again. You save three emails.</p>
<p>But from this day on you are on the list if something gets lost. Every audit asks about you. Every strange query at night could have been yours. If your laptop is stolen, it is not a laptop but an incident with a reporting obligation, and in the hall people look at you.</p>
<p>A small access is not a sign that they do not trust you. It is what lets you sleep.</p>
<h3>What you should take with you</h3>
<p>Ask for access on the first day, small, with a name and an end. Bring everybody what takes away their worry. Build with invented data that has the right shape. Read only, only what is necessary, in the best case only when necessary. Tokens with a secret that stays with the customer. An empty column can be a right that is missing. Limits belong in the database, for people and all the more for programs. And never take the friendly email with the table.</p>
<p>Something for today: look at which apps on your phone may see your photos, your location or your contacts. Take one right away from three of them. Write down whether you notice anything over the coming week.</p>
{recap([
    '<b>Access is slow</b>: file every request on day one with an owner, a reason and an expiry, chase on a dated ladder, and build on synthetic data meanwhile.',
    '<b>Tiers</b>: synthetic data in dev, masked copies in staging, real data only in production under full controls.',
    '<b>Least privilege</b>: a read only role on a replica, only the columns and rows you need, through views or row level security.',
    '<b>Masking</b>: keyed tokens keep joins, generalising cuts re-identification, and pseudonymised data is still personal data.',
    '<b>Just in time</b>: short lived access, named accounts, break glass with an alert, and query logs.',
    '<b>Cost and models</b>: guard bytes and credits, and give model written SQL a read only role, an allow list, a row cap and a gate for writes.'],
    'The customer\u2019s environment 4.6: enterprise integrations with APIs, webhooks, files and legacy systems.')}
{ladder(
    '<p>Customer data belongs to someone. Ask for only what you need, and build with fake data first.</p>',
    '<p>Write a precise access request, use a read only role, and mask what leaves production.</p>',
    '<p>Design tiers, row level security, keyed tokens, cost guards and logging for a whole pilot.</p>',
    '<p>Set the data access pattern for every deployment: just in time access, model query guards and an audit trail any regulator can follow.</p>')}
{grow('Explain least privilege with a hotel key card.', 'Write the grant, view and expiry for a pilot role on one table.', 'Design the data tiers, masking and cost guards for a hospital pilot with an agent that queries the warehouse.')}
{lab('Run the guards yourself', 'Add billing to the views set in the grants program and run the five queries again. Then take nhs_no out of the hide set and watch the real numbers come back, which is why the hidden list matters. Then give the cost guard a new column of 2,000 bytes and find the largest number of days you can scan it under the 5 GB limit.')}
{files('Two tasks: mask an email address, and decide whether a model written query may run.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does least privilege mean for your database access?', ['Ask for admin so you never get blocked', 'Only the tables, columns, rows and time the task needs', 'Share one account across the team', 'Read access to every schema'], 1, 'As small as possible.', 'A small grant is also faster to approve.')
K.quiz('e', 'What should you build on while real data access is waiting?', ['Nothing, wait', 'Synthetic data with the same schema', 'A spreadsheet a friendly user emailed you', 'Production data copied to your laptop'], 1, 'Same shape, no people.', 'Synthetic data lets the build start on day one without any risk.')
K.quiz('e', 'Which data may live in a local dev environment?', ['Real production rows', 'Synthetic data or an approved masked sample', 'Any data you can download', 'Backups of production'], 1, 'Lowest tier.', 'Real data stays in production under full controls.')
K.quiz('m', 'Why use a keyed hash (HMAC) instead of a plain SHA-256 to tokenise NHS numbers?', ['It is shorter', 'A plain hash of a small known format can be reversed by hashing every possible value', 'HMAC is reversible by anyone', 'SHA-256 is broken'], 1, 'Small input space.', 'The secret key, kept by the customer, stops the lookup table attack.')
K.quiz('m', 'You tokenise patient IDs with the same key in the patients and visits tables. What still works?', ['Nothing', 'Joining visits to patients by token', 'Reading the real IDs', 'Sorting by real name'], 1, 'Same input, same token.', 'Deterministic tokens keep joins while hiding the value.')
K.quiz('m', 'In PostgreSQL, what does a row level security policy with USING (region = \u2019north\u2019) do for that role?', ['Deletes other rows', 'Makes rows where region is not north invisible', 'Masks the region column', 'Nothing until a trigger runs'], 1, 'A row filter.', 'Row level security must also be enabled on the table.')
K.quiz('m', 'Why can SELECT * FROM claims LIMIT 10 be expensive in BigQuery?', ['LIMIT is ignored', 'The engine reads every column across all partitions it cannot skip, and LIMIT only cuts the output', 'Stars cost extra', 'It runs ten times'], 1, 'Columnar storage.', 'Name columns and filter on the partition column.')
K.quiz('m', 'What is the point of a break glass account?', ['Daily admin work', 'Emergency access that raises an alert and is reviewed afterwards', 'A shared login for the team', 'Skipping the security review'], 1, 'Emergency only.', 'Its use must be rare, loud and explained in writing.')
K.quiz('h', 'A model writes SQL for users. Which control matters most?', ['A longer prompt', 'A read only database role limited to approved schemas, with a row cap and timeout', 'A regex filter alone', 'Running it as the database owner'], 1, 'The role cannot be talked out of its grants.', 'Text filters are a second line of defence.')
K.quiz('h', 'A random 1 percent of claims and a random 1 percent of patients are sampled. What goes wrong?', ['Nothing', 'Most sampled claims point at patients that were not sampled, so joins break', 'The sample is too large', 'Dates change'], 1, 'Parents and children.', 'Sample parents first, then take all their child rows.')
K.quiz('h', 'An access grant arrives with write rights you did not ask for. What do you do?', ['Use it carefully', 'Ask for it to be reduced to what you requested', 'Tell nobody', 'Share it with the team'], 1, 'Extra rights are a risk to you too.', 'Over broad access becomes a finding in the next review.')
K.quiz('h', 'Why can a query on a read replica return slightly old data?', ['Replicas are broken', 'A replica follows the primary with some lag, seconds or more under load', 'Replicas only hold yesterday', 'Indexes are missing'], 1, 'Replication lag.', 'Tell users which numbers can lag, and never write to a replica.')
K.quiz('x', 'Interview: the pilot is in week three and you still have no data access. Walk us through what you do.', ['Wait for the customer', 'Show the dated list of requests and owners, escalate to the sponsor and steering meeting, keep building on synthetic data, and write a risk note if the date moves', 'Copy data from a friendly user', 'Restart the project'], 1, 'Visible, dated, still building.', 'Interviewers look for ownership without shortcuts around controls.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A grant is approved on 1 March for 30 days. On which day of March does it expire?', '31', 'Add the days.', ['Start: 1 March.', '1 + 30 = 31.', eq('31 March')], check=31)
K.calc('e', 'An access request was filed 9 days ago. The ladder steps are at 3, 7, 12 and 20 days. How many steps have you already reached?', '2', 'Count the steps at or below 9.', ['3 is at most 9.', '7 is at most 9, 12 is not.', eq('2 steps: reminder and sponsor')], check=2)
K.calc('m', 'A table has 50 million rows. A query reads 3 columns of 8, 8 and 10 bytes. How many GB does it scan (1 GB = 1,000,000,000 bytes)?', '1.3', 'Rows times bytes per row.', ['Bytes per row: 8 + 8 + 10 = 26.', '50,000,000 &times; 26 = 1,300,000,000 bytes.', eq('1.3 GB')], check=1.3)
K.calc('m', 'The same table has 1,000 daily partitions. The query filters to the last 30 days. How many GB now?', '0.039', 'Scale by the share of partitions.', ['Share: 30 / 1,000 = 0.03.', '1.3 GB &times; 0.03.', eq('0.039 GB')], check=0.039)
K.calc('m', 'A resource monitor has a quota of 100 credits and notifies at 80 percent. After how many credits does the first alert fire?', '80', 'Percent of the quota.', ['80 percent is 0.80.', '100 &times; 0.80.', eq('80 credits')], check=80)
K.calc('h', 'A SELECT star reads 6 columns of 8, 8, 8, 10, 400 and 4,000 bytes on 50 million rows. How many GB does it scan?', '221.7', 'Add the bytes per row first.', ['Bytes per row: 8 + 8 + 8 + 10 + 400 + 4,000 = 4,434.', '50,000,000 &times; 4,434 = 221,700,000,000 bytes.', eq('221.7 GB')], check=221.7)
K.calc('h', 'A synthetic table has 1,000 claims and a 15 percent null rate in notes. About how many notes are null?', '150', 'Percent of a number.', ['15 percent is 0.15.', '1,000 &times; 0.15.', eq('150 null notes')], check=150)
K.calc('h', 'A role may scan 5 GB per query. A column holds 400 bytes per row in a table of 50 million rows over 1,000 days. What is the largest number of whole days you can scan?', '250', 'Bytes per day first.', ['Rows per day: 50,000,000 / 1,000 = 50,000.', 'Bytes per day: 50,000 &times; 400 = 20,000,000.', eq('5,000,000,000 / 20,000,000 = 250 days')], check=250)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('maskmail', 'e', 'Mask an email address',
         '<p>Write <code>mask_email(email)</code>. Keep the first letter of the part before the @, replace the rest of that part with <code>***</code>, and keep the domain. For example <code>"ana@example.com"</code> becomes <code>"a***@example.com"</code>. If there is no @ in the text, return <code>"***"</code>.</p>',
         '''
def mask_email(email):
    # your code here
    pass
''', [('mask_email("ana@example.com")', 'a***@example.com'), ('mask_email("b@clinic.org")', 'b***@clinic.org'), ('mask_email("not an email")', '***'), ('mask_email("zoe.ng@made-up.co.uk")', 'z***@made-up.co.uk')],
         '''
def mask_email(email):
    if "@" not in email:
        return "***"
    user, domain = email.split("@", 1)
    return user[0] + "***@" + domain
''', 'Split once on the @ sign.', '<p>A partial mask keeps a value readable for support staff while hiding most of it.</p>')
K.assign('sqlgate', 'm', 'Gate a model written query',
         '<p>Write <code>gate(sql, schemas, cap)</code>. Lower case and strip the text, and drop one trailing semicolon. Return <code>"BLOCK"</code> if a semicolon is still left, if it does not start with <code>select</code>, or if any word <code>insert</code>, <code>update</code>, <code>delete</code> or <code>drop</code> appears as a whole word. Find every <code>schema.table</code> written after <code>from</code> or <code>join</code>. Return <code>"BLOCK"</code> if there is none or any schema is not in the list <code>schemas</code>. Otherwise return the lower cased query with <code>" limit "</code> and the cap added at the end, unless it already ends with a limit.</p>',
         '''
import re

def gate(sql, schemas, cap):
    # your code here
    pass
''', [('gate("SELECT id FROM analytics.claims", ["analytics"], 100)', 'select id from analytics.claims limit 100'),
      ('gate("select * from hr.pay", ["analytics"], 100)', 'BLOCK'),
      ('gate("select 1 from analytics.a; drop table analytics.a", ["analytics"], 100)', 'BLOCK'),
      ('gate("delete from analytics.claims", ["analytics"], 100)', 'BLOCK'),
      ('gate("select id from analytics.claims limit 5;", ["analytics"], 100)', 'select id from analytics.claims limit 5'),
      ('gate("select count(*) from claims", ["analytics"], 100)', 'BLOCK')],
         '''
import re

def gate(sql, schemas, cap):
    q = sql.strip().lower()
    if q.endswith(";"):
        q = q[:-1].strip()
    if ";" in q or not q.startswith("select"):
        return "BLOCK"
    if re.search(r"\\b(insert|update|delete|drop)\\b", q):
        return "BLOCK"
    found = re.findall(r"\\b(?:from|join)\\s+([a-z_]+)\\.([a-z_]+)", q)
    if not found or any(s not in schemas for s, t in found):
        return "BLOCK"
    if re.search(r"\\blimit\\s+\\d+$", q):
        return q
    return f"{q} limit {cap}"
''', 'Do the cheap checks first, then use re.findall for schema.table pairs.', '<p>The same checks, in this order, are what a real guard runs before a model\u2019s query reaches the warehouse.</p>')

K.must('Day one', 'File every access request on day one with a named owner, a reason and an expiry, and chase on a dated ladder.')
K.must('Tiers', 'Synthetic data in dev, masked copies in staging, real data only in production under full controls.')
K.must('Least privilege', 'A read only role on a replica, only the columns and rows you need, through views or row level security.')
K.must('Tokens', 'Keyed tokens keep joins and hide values. Pseudonymised data is still personal data.')
K.must('Guards', 'Cap bytes, credits and rows, and give model written SQL a read only role, an allow list and a gate for writes.')

T = K.topic(
    slug='fd-dataaccs', topic='fd-dataaccs', step=(2, 'Data and systems', 'fd-e2', 'Reach the data safely and connect to old and new systems with reliable pipelines.', 'Advanced'),
    title='Getting safe access to customer data', short='Safe data access', badge='4.5', minutes=55,
    lead='How to reach a customer\u2019s data without delay or risk: the day one access routine, data tiers and synthetic data, least privilege with read only roles, replicas, views and row level security, masking and tokenisation, just in time access and logs, warehouse cost guards, and the rules for SQL written by a model.',
    desc='data access, least privilege, read only role, read replica, row level security, CREATE POLICY, views, column grants, masking, tokenisation, HMAC, pseudonymisation, synthetic data, stratified sampling, data tiers, just in time access, break glass, access logs, BigQuery maximum bytes billed, Snowflake resource monitor, statement timeout, model generated SQL, Capital One',
    summary='File access on day one, build on synthetic data, ask for least privilege, mask and tokenise copies, use short lived access with logs, and guard cost and model written SQL.',
    keywords=['data access', 'least privilege', 'row level security', 'masking', 'tokenisation'],
    recap='<p>Ask early for only what you need, build on fake data while you wait, and leave a trail that shows every query.</p>',
    added='2026-12-19')
