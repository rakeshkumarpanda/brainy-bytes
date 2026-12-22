# Discovery and scoping 2.2: mapping the customer's systems and data. Checked against the JPL release on the likely
# cause of the Mars Climate Orbiter loss (30 September 1999), Latent Space "Forward deployed engineer best practices"
# (Vinoo Ganesh on Palantir Phoenix at a bank: blank timestamps, about 2.3 million keyspaces, about 14 TB of RAM) and
# Simon Brown's C4 model (level 1, the system context diagram).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl

chapter('fd-sysmap')
K = Kit()

K.code('dataprof', r'''
# Profile a sample of a customer table before building on it: blanks, epoch zero dates, units and distinct values
import csv, io

sample = """claim_id,policy_no,opened_at,amount,amount_unit,status
C1,P100,2026-03-02,1200,GBP,open
C2,P101,1970-01-01,800,GBP,paid
C3,,2026-03-04,95000,pence,open
C4,P103,,450,GBP,open
C5,P100,1970-01-01,2300,GBP,closed
C6,P104,2026-03-05,700,GBP,Open"""

rows = list(csv.DictReader(io.StringIO(sample)))
print(f"{len(rows)} rows, {len(rows[0])} columns")
for col in rows[0]:
    values = [r[col] for r in rows]
    blank = sum(1 for v in values if v.strip() == "")
    distinct = len(set(values))
    flags = []
    if blank:
        flags.append(f"{blank} blank")
    if any(v.startswith("1970-01-01") for v in values):
        flags.append("epoch zero dates, a blank turned into 1970")
    if col.endswith("_unit") and distinct > 1:
        flags.append("mixed units: " + ", ".join(sorted(set(values))))
    if col == "status" and len({v.lower() for v in values}) < distinct:
        flags.append("same value in different case")
    print(f"{col:12s} distinct={distinct}  {'; '.join(flags) or 'ok'}")
''')

K.code('invcheck', r'''
# Check a data inventory: every source needs an owner, an access path, a freshness and a sensitivity level
import json

inventory = json.loads("""[
  {"name": "claims", "system": "Claims system", "owner": "Claims IT", "access": "read replica",
   "format": "table", "rows": 2000000, "fresh_hours": 24, "sensitivity": "personal", "units": "GBP"},
  {"name": "policies", "system": "Policy system", "owner": "", "access": "api",
   "format": "json", "rows": 400000, "fresh_hours": 1, "sensitivity": "personal", "units": ""},
  {"name": "broker_quotes", "system": "Broker portal", "owner": "Broker team", "access": "ui only",
   "format": "screen", "rows": 0, "fresh_hours": 168, "sensitivity": "internal", "units": "GBP"}
]""")

REQUIRED = ["owner", "access", "sensitivity", "units"]
GOOD_ACCESS = {"api", "read replica", "file drop"}
for src in inventory:
    problems = [f"no {k}" for k in REQUIRED if not src[k]]
    if src["access"] not in GOOD_ACCESS:
        problems.append(f"access is {src['access']}")
    if src["fresh_hours"] > 48:
        problems.append(f"data is {src['fresh_hours']} hours old")
    print(f"{src['name']:14s} {'READY' if not problems else 'ASK: ' + ', '.join(problems)}")
''')

K.code('impulse', r'''
# The Mars Climate Orbiter mistake in four lines: one side wrote pound-force seconds, the other read newton-seconds
LBF_S_TO_N_S = 4.448222  # one pound-force second is about 4.45 newton-seconds

reported = 10.0                    # what the ground software wrote, meant as pound-force seconds
read_as = reported                 # the navigation software took the bare number as newton-seconds
true_value = reported * LBF_S_TO_N_S
print(f"Read as {read_as:.2f} N s, really {true_value:.2f} N s")
print(f"Each push was under counted by a factor of {true_value / read_as:.2f}")
''')

K.code('dqscore', r'''
# Score a sample on the five common data quality dimensions, each as a percent of rows that pass
import csv, io
from datetime import date

sample = """claim_id,policy_no,opened_at,amount,status,loaded_at
C1,P100,2026-03-02,1200,open,2026-03-06
C2,P101,2026-03-03,-50,paid,2026-03-06
C3,,2026-03-04,950,open,2026-03-06
C4,P103,2026-03-04,450,Open,2026-02-20
C1,P100,2026-03-02,1200,open,2026-03-06"""

rows = list(csv.DictReader(io.StringIO(sample)))
n = len(rows)
today = date(2026, 3, 6)
STATUS = {"open", "paid", "closed"}

completeness = sum(all(r[c] for c in r) for r in rows) / n
validity = sum(float(r["amount"]) >= 0 for r in rows) / n
uniqueness = len({r["claim_id"] for r in rows}) / n
consistency = sum(r["status"] in STATUS for r in rows) / n
timeliness = sum((today - date.fromisoformat(r["loaded_at"])).days <= 1 for r in rows) / n

for name, score in [("completeness", completeness), ("validity", validity), ("uniqueness", uniqueness),
                    ("consistency", consistency), ("timeliness", timeliness)]:
    print(f"{name:13s} {score:5.0%}  {'ok' if score >= 0.95 else 'ask the owner'}")
''')

K.code('piiscan', r'''
# Tag columns that may hold personal data before any copy leaves the customer, by name and by sample values
import re

NAME_HINTS = ["name", "email", "phone", "dob", "birth", "address", "postcode", "iban"]
VALUE_RULES = {
    "an email": re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I),
    "a date": re.compile(r"^\d{4}-\d{2}-\d{2}$"),
}
PHONE_IN_TEXT = re.compile(r"\+?\d[\d ]{9,}")

columns = {
    "claim_id": ["C1", "C2", "C3"],
    "holder": ["Ann Example", "Bo Sample", "Cy Test"],
    "contact": ["ann@example.com", "bo@example.org", "cy@example.net"],
    "dob": ["1980-01-01", "1975-06-30", "1990-12-12"],
    "notes": ["call back on +44 20 7946 0000", "ok", "paid"],
    "amount": ["1200", "800", "950"],
}

for col, values in columns.items():
    tags = [h for h in NAME_HINTS if h in col.lower()]
    for kind, rule in VALUE_RULES.items():
        if sum(1 for v in values if rule.match(v)) * 2 > len(values):
            tags.append("values look like " + kind)
    if any(PHONE_IN_TEXT.search(v) for v in values):
        tags.append("text holds a phone number")
    print(f"{col:9s} {'SENSITIVE: ' + ', '.join(tags) if tags else 'no sign of personal data'}")
print("holder was missed: a name in values needs a list of known names or a human check")
''')

PROF_TS = '''// Profile a sample table: count blanks, spot epoch zero dates and mixed units (the twin of the Python profiler)
const sample = `claim_id,policy_no,opened_at,amount,amount_unit
C1,P100,2026-03-02,1200,GBP
C2,P101,1970-01-01,800,GBP
C3,,2026-03-04,95000,pence
C4,P103,,450,GBP`;

const [head, ...lines] = sample.split("\\n");
const cols = head.split(",");
const rows = lines.map((l) => l.split(","));
for (let i = 0; i < cols.length; i++) {
  const values = rows.map((r) => r[i]);
  const flags: string[] = [];
  const blank = values.filter((v) => v.trim() === "").length;
  if (blank) flags.push(`${blank} blank`);
  if (values.some((v) => v.startsWith("1970-01-01"))) flags.push("epoch zero dates");
  const distinct = new Set(values);
  if (cols[i].endsWith("_unit") && distinct.size > 1) flags.push("mixed units: " + [...distinct].sort().join(", "));
  console.log(cols[i].padEnd(12), `distinct=${distinct.size}`, flags.join("; ") || "ok");
}'''

INV_YAML = '''# data-inventory.yaml: one entry per source the engagement needs (made up insurer)
sources:
  - name: claims
    system: Claims system
    system_of: record
    owner: Claims IT (named person in the RACI)
    access: read replica
    format: table
    rows: 2000000
    fresh_hours: 24
    sensitivity: personal
    units:
      amount: GBP
      opened_at: UTC date
  - name: policies
    system: Policy system
    system_of: record
    owner: ""
    access: api
    format: json
    rows: 400000
    fresh_hours: 1
    sensitivity: personal
    units: {}
  - name: broker_quotes
    system: Broker portal
    system_of: engagement
    owner: Broker team
    access: ui only
    format: screen
    rows: 0
    fresh_hours: 168
    sensitivity: internal
    units:
      premium: GBP'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('context', 'Draw the map before you build', f'''
{talk('Before a road trip you look at a map: which roads exist, which are closed, where the bridges are. A customer\u2019s company is the same. Data lives in many systems, flows between them by many routes, and each route has an owner who can open or close it. A system map is one picture of all of that. You draw your future tool in the middle, the systems around it, and an arrow for every flow of data, labelled with how it travels and who owns it. Drawing it takes an afternoon. Not drawing it can cost the whole project.')}
{wwh('A system map is a simple diagram of the systems around your work, the data flowing between them, how each flow travels and who owns it. A data inventory is the table behind it.',
     'Most deployments stall on reaching the data, not on the model. You need to know early which flows are documented APIs and which are someone copying numbers by hand.',
     'Start with a system context diagram: your tool, the people who use it and the systems it talks to. Label each arrow with its kind and owner. Then fill an inventory row per data source and profile a sample of the real data.')}
{viz('fdsysmap')}
{table(['Arrow kind', 'What it means', 'Main risk', 'Question to ask'], [
    ['API', 'A documented interface', 'Rate limits, versions, auth', 'Is there a test account and a change calendar?'],
    ['Database', 'You read tables directly', 'Load on a live system, schema changes', 'Can we read from a replica?'],
    ['File drop', 'A file arrives on a schedule', 'Late or broken files', 'Who fixes a bad file, and how fast?'],
    ['Manual', 'A person copies or types it', 'Errors and delays', 'How often, and how many mistakes?'],
    ['UI only', 'Data is only on a screen', 'No reliable way to read it', 'Can we get an export or an API?']])}
{note('C4 is a common way to draw software at four zoom levels. Level 1, the system context diagram, is the one to draw in discovery: one box for your tool, boxes for the people and the systems around it, and labelled arrows. Leave the inside of each system for later.', 'tip')}
''', kw=['system map', 'system context diagram', 'C4 level 1', 'data flow', 'access path'])

K.lesson('record', 'Systems of record and access paths', f'''
{talk('Some systems are the official truth, like the bank\u2019s ledger. If the ledger says you have 100 pounds, you have 100 pounds. These are systems of record. Other systems are where people work and talk, like a sales tool or a chat app. They show copies of the truth, which may be old. These are systems of engagement. When two systems disagree, the system of record wins. Your tool should read facts from the system of record, through the safest door the owner will open.')}
{versus('Two kinds of system', ['', 'System of record', 'System of engagement'], [
    ['Holds', 'The official value of a fact', 'Copies, notes, conversations'],
    ['Example', 'Ledger, policy system, patient record', 'CRM screens, email, chat, spreadsheets'],
    ['If they disagree', 'This one wins', 'This one is out of date'],
    ['Change control', 'Strict, often a change board', 'Looser'],
    ['For your tool', 'Read facts from here', 'Useful for context and history']],
    'Find out which system owns each fact before you trust a number.')}
{table(['Access path, safest first', 'Good for', 'Watch out for'], [
    ['Documented API with a service account', 'Live reads and writes', 'Rate limits, token expiry'],
    ['Read replica or warehouse view', 'Bulk reads, analytics', 'It lags the primary by minutes or hours'],
    ['Scheduled file export', 'Nightly batches', 'Format changes nobody tells you about'],
    ['Change data capture', 'Near real time copies', 'Needs the database team\u2019s help'],
    ['Screen scraping a UI', 'Last resort only', 'Breaks on every UI change, may break the terms of use']])}
{table(['How does the source tell you something changed?', 'What you can build', 'Ask the owner'], [
    ['A change data capture log (the database\u2019s own change log)', 'Near real time sync of inserts, updates and deletes', 'Can we read the log or a CDC stream, and who runs it?'],
    ['An updated_at column on every row', 'Pull rows changed since the last run', 'Is it set on every update, and are deletes kept as soft deletes?'],
    ['A webhook or event', 'Push on change, often in seconds', 'Retries, order of events, and how to replay missed ones?'],
    ['Nothing', 'Full copies and a compare, nightly at best', 'Can a column or an export be added, and when?']])}
{note('Ask this question in discovery, because the answer decides the pipeline design much later. A source that emits nothing can only be copied whole and compared, which is slow and misses deletes.', 'tip')}
{field('access paths', [
    ['The only path is a nightly CSV by email', 'Ask for a file share with a fixed name and a checksum, then automate it'],
    ['Someone offers the admin password to the live database', 'Decline. Ask for a read only account on a replica'],
    ['The API exists but needs a six week approval', 'Start the approval on day one, build on a sample meanwhile'],
    ['Two systems give different totals', 'Find the system of record for that number and write it down']])}
''', kw=['system of record', 'system of engagement', 'read replica', 'change data capture', 'service account', 'updated_at', 'webhook'])

K.lesson('inventory', 'The data inventory', f'''
{talk('A map shows the roads. An inventory is the list of what is in each warehouse. For every data source you need, write one row: what system it lives in, who owns it, how you can reach it, what format it is in, how many rows, how fresh it is, how sensitive it is, and what units the numbers use. Empty cells are not a failure, they are your list of questions. A good inventory turns a vague feeling that data might be a problem into five specific emails to five named people.')}
{cfg('data-inventory.yaml', INV_YAML, {1: 'One entry per data source the work needs.', 5: 'Record or engagement, so everyone knows which one wins.', 6: 'A named owner who can say yes to access.', 11: 'How sensitive it is, which decides the review it needs.', 22: 'An empty owner is the first question to ask.', 26: 'UI only means there is no safe way to read it yet.'})}
{run('invcheck')}
{table(['Column', 'Why it matters'], [
    ['Owner', 'The only person who can approve access and explain odd values'],
    ['Access', 'Decides if you can start this week or in two months'],
    ['Volume and freshness', 'Decides batch or stream, and how big the system must be'],
    ['Sensitivity', 'Decides the security and privacy review, and where the data may go'],
    ['Units and meaning', 'Stops the same number being read two ways']])}
{table(['Data source or decision', 'Responsible', 'Accountable (one name)', 'Consulted', 'Informed'], [
    ['Claims feed', 'Claims IT developer', 'Head of claims IT', 'Data protection officer', 'FDE team'],
    ['Policy API access', 'Platform team', '<b>empty</b>', 'Security', 'Claims team'],
    ['Meaning of an open claim', 'Claims team lead', 'Head of claims', 'Finance', 'FDE team'],
    ['Go live date', 'FDE team', 'Sponsor', 'Claims IT, security', 'All users']])}
{note('A RACI lists who is Responsible, who is Accountable, who is Consulted and who is Informed. Each row needs exactly one accountable name. An empty accountable cell means nobody can say yes, so raise it with the sponsor within the week and write down the date you raised it.', 'warn')}
{run('piiscan')}
{note('Scan column names and a few sample values inside the customer\u2019s environment, then record the result as a sensitivity tag in the inventory. The scan decides what may be copied. Free text columns such as notes often hold phone numbers and names even when the column name looks harmless, and a pattern scan misses plain names, so a person still reviews the result.', 'tip')}
{see('sql', 'sql-design', 'Designing a database', 'Keys, types and constraints: the vocabulary you need to read a customer\u2019s schema.')}
''', kw=['data inventory', 'owner', 'freshness', 'sensitivity', 'volume', 'data catalogue', 'RACI', 'PII discovery'])

K.lesson('units', 'Units, meanings and data contracts', f'''
{talk('The number 10 means nothing on its own. Ten what? Ten pounds or ten pence? Ten minutes or ten hours? When two teams use the same number with different units, things break, sometimes very expensively. A data contract is a short written promise between the team that sends data and the team that reads it. It says what each field is called, what type it is, what unit it uses, what blank means, and who to call when it changes. It is the most boring document in the project and one of the most useful.')}
{story('A spacecraft lost to units', 'September 1999', '<p>NASA lost the Mars Climate Orbiter as it reached Mars. JPL reported that one team\u2019s software gave a key navigation number in English units while the other team expected metric units. The spacecraft\u2019s small thruster pushes were recorded in pound-force seconds and read as newton-seconds, so each push counted for less than it was, and the orbit came in far too low.</p>', 'https://www.jpl.nasa.gov/news/mars-climate-orbiter-team-finds-likely-cause-of-loss/')}
{run('impulse')}
{tmpl('data contract', """Data contract: claims feed (made up example)
Producer: Claims IT (owner: named person). Consumer: claims assistant (FDE team).
Delivery: read replica view claims_v1, refreshed every 24 hours by 06:00 UTC.

Field        Type      Unit or meaning                    Blank means
claim_id     text      unique, never reused               never blank
policy_no    text      current policy number              claim not yet matched
opened_at    date      UTC date the claim was received    unknown, never 1970-01-01
amount       decimal   GBP, two decimal places            not yet assessed
status       text      one of open, paid, closed (lower)  never blank

Changes: 30 days notice in the shared channel. New fields may be added, none removed without a v2.
Quality: under 1 percent blank policy_no. Breaches reported within one working day.""")}
{tmpl('business glossary entry', """Term: active customer (made up example)
Definition: a policy holder with at least one policy in force on the last day of the month.
Not counted: lapsed policies in their 30 day grace period, test accounts, staff accounts.
Source of truth: policy system, table policies, status = in_force.
Owner: head of customer analytics. Agreed with: finance, claims.
Used in: monthly board pack, the claims assistant's answers, the acceptance tests.
Known trap: the CRM counts anyone who logged in during the month, so its number is higher.""")}
{note('Two teams often mean different things by the same word, such as active customer, open claim or revenue. Write the agreed definition before any dashboard, question answering tool or eval uses the term, because a model or a SQL query cannot guess which meaning is right.', 'tip')}
{deep('Lineage', '<p>Lineage is the path a number took to reach you: which system created it, which jobs copied and changed it, and when. When a total looks wrong, lineage tells you where to look. You do not need a lineage tool on day one. Add a line to your inventory for each copy step you know about, and ask the owner of each step what it changes.</p>')}
''', kw=['units', 'semantics', 'data contract', 'lineage', 'Mars Climate Orbiter', 'schema', 'business glossary', 'metric definition'])

K.lesson('profile', 'Test on real data before go live', f'''
{talk('Made up data is tidy. Real data is not. Real tables have blank dates, the same status spelled three ways, amounts in pounds in one row and pence in the next, and a date of 1 January 1970 wherever a computer turned a blank into a zero. A profiler is a short program that reads a sample of the real data and reports these surprises before your system meets them in production. Run it on the first day you get access, and again on every new load.')}
{story('The 1970 timestamps', 'Palantir Phoenix, 2013', '<p>Vinoo Ganesh tells Latent Space about a system Palantir deployed at a bank. Blank timestamps in the real data defaulted to the 1970 epoch, which created about 2.3 million keyspaces. The system ran out of memory, and a restart would have needed about 14 TB of RAM. Nobody had tested on real production data before go live.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
{run('dataprof')}
{ts('profile_sample.ts', PROF_TS, {8: 'Split the header from the data rows.', 11: 'Look at one column at a time.', 14: 'Count blank cells in the column.', 16: 'A date of 1970-01-01 is usually a blank that became zero.', 18: 'A unit column with more than one value means mixed units.'})}
{table(['Quality dimension', 'Question it answers', 'Example rule'], [
    ['Completeness', 'Are the values there?', 'policy_no is not blank'],
    ['Validity', 'Do values follow the rules?', 'amount is 0 or more, dates are real dates'],
    ['Uniqueness', 'Is each thing recorded once?', 'claim_id appears once'],
    ['Consistency', 'Do values agree across rows and systems?', 'status is one of open, paid, closed in lower case'],
    ['Timeliness', 'Is the data fresh enough?', 'loaded within the last day']])}
{run('dqscore')}
{table(['Profiler check', 'What it catches', 'Example'], [
    ['Blank count per column', 'Missing keys and values', 'policy_no blank on 3 percent of rows'],
    ['Epoch zero and far future dates', 'Blanks turned into 1970 or 9999', '1970-01-01 in opened_at'],
    ['Distinct values and case', 'The same value spelled two ways', 'open and Open'],
    ['Min, max and outliers', 'Wrong units or typos', '95,000 that is really pence'],
    ['Row counts against yesterday', 'Missing or doubled loads', 'Half the usual rows arrived']])}
''', kw=['data profiling', 'real data', 'epoch zero', 'data quality', 'nulls', 'cardinality', 'completeness', 'validity', 'uniqueness', 'consistency', 'timeliness'])

K.lesson('ready', 'Is the data ready?', f'''
{talk('Now you put it together. For each data source, ask five questions. Can we reach it safely? Is it fresh enough? Is it clean enough? Are we allowed to use it? Do we know what the numbers mean? Give each a score of 0, 1 or 2. A high total means go. But a zero on any one question means wait, however good the rest is, because a single blocker can stop the whole project. Waiting here is cheaper than finding the blocker in week six.')}
{viz('fdsysdata')}
{steps('Turning a wait into a go', [
    '<b>Access zero</b>: file the access request on day one, name the approver, build on a small approved sample meanwhile.',
    '<b>Freshness zero</b>: ask for a more frequent export, or agree the use case works with older data.',
    '<b>Quality zero</b>: share the profiler report with the owner and agree which fixes are theirs and which are yours.',
    '<b>Sensitivity zero</b>: start the privacy and security review, or use a masked or synthetic copy.',
    '<b>Units zero</b>: write the data contract with the owner, field by field.'])}
{field('data readiness', [
    ['The sponsor says all the data is in the warehouse', 'Profile a sample before you agree any date'],
    ['A field is called amount with no unit', 'Ask the owner, then write the unit into the contract'],
    ['The owner left the company', 'Find who approves access now and write the name in the inventory'],
    ['Personal data is not yet approved', 'Build on synthetic or masked data until the review passes']])}
''', kw=['data readiness', 'go or wait', 'blocker', 'access request', 'synthetic data'])

K.lesson('alive', 'Keeping the map alive', f'''
{talk('A map drawn in week one and never touched is wrong by week six. New systems appear, owners change, a file format moves. Keep the map and the inventory in the project repository next to the code, as text files that anyone can edit. Review them at each milestone. When you hand the project over, the map is one of the most useful things you leave behind, because the next engineer will not have to rediscover it.')}
{table(['When', 'Update the map with'], [
    ['Every new data source', 'A new inventory row and arrow, with owner'],
    ['Every access approval', 'The access path and the approval reference'],
    ['Every incident caused by data', 'The flow involved and the check you added'],
    ['Each milestone', 'A review with the customer\u2019s owners'],
    ['Handover', 'A final version linked from the runbook']])}
{ladder(
    '<p>Draw your tool in the middle and every system it talks to, with arrows.</p>',
    '<p>Label each arrow with its kind and owner, fill a data inventory and profile real samples.</p>',
    '<p>Write data contracts with units and meanings, score readiness and track lineage.</p>',
    '<p>Run the map for a whole account, spot cross team risks early and make the inventory part of handover.</p>')}
{grow('Draw a system context diagram for a shop you know.', 'Fill an inventory and profile a real sample with the profiler program.', 'Write a data contract with a customer team and keep the map live through a deployment.')}
{lab('Map a school or office system', 'Pick a process you know, such as school lunch payments. Draw every system involved with the map animation, mark each flow as api, db, file, manual or ui, and name the owners you know. Write one inventory row per data source in YAML, then list the questions you would ask each owner.')}
{see('rag', 'rg-ingest', 'Ingesting documents for RAG', 'When the data is documents rather than tables, the same inventory questions decide how ingestion works.')}
{see('fde', 'fd-usecase', 'Choosing the use case and the business case', 'The next chapter: use the map and the readiness scores to pick the first use case.')}
''', kw=['living documentation', 'handover', 'architecture as code', 'review'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>System map</b>: your tool in the middle, systems around it, every flow labelled with its kind and owner.',
    '<b>Record vs engagement</b>: the system of record owns the fact and wins any disagreement.',
    '<b>Access paths</b>: API or replica first, screen scraping last, never the live admin account.',
    '<b>Inventory</b>: owner, access, format, volume, freshness, sensitivity and units for every source.',
    '<b>Units and contracts</b>: write what each field means, its unit and what blank means.',
    '<b>Profile real data</b>: blanks, 1970 dates, mixed units and case before go live.',
    '<b>Quality dimensions</b>: completeness, validity, uniqueness, consistency and timeliness, each scored.',
    '<b>Owners and terms</b>: one accountable name per row in the RACI, personal data tagged before any copy, and a glossary for words like active customer.'],
    'Discovery and scoping 2.3: choosing the use case and the business case.')}
{files('Two tasks: flag risky data flows, and score a data source for readiness.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a system map?', ['A list of staff', 'A diagram of systems, data flows between them, how they travel and who owns them', 'A network cable plan', 'A sales forecast'], 1, 'Systems and arrows.', 'It shows where data lives and how it moves.')
K.quiz('e', 'Which access path is the riskiest?', ['A documented API', 'A read replica', 'Screen scraping a UI', 'A scheduled file'], 2, 'Breaks on every change.', 'Scraping is a last resort.')
K.quiz('e', 'Which system wins when two systems disagree on a balance?', ['The newest one', 'The system of record', 'The one with the nicer screen', 'The CRM'], 1, 'The official truth.', 'The system of record owns the fact.')
K.quiz('m', 'A date column shows 1970-01-01 on many rows. What is the likely cause?', ['Very old data', 'Blank values turned into the epoch zero date', 'A time zone bug only', 'Correct data'], 1, 'Zero seconds.', 'Many systems store dates as seconds since 1970, so a blank becomes zero.')
K.quiz('m', 'What does a data contract record?', ['Prices', 'Field names, types, units, what blank means and how changes are announced', 'Staff holidays', 'The demo script'], 1, 'Producer and consumer agree.', 'It stops one number being read two ways.')
K.quiz('m', 'An admin offers you the live database password. What do you do?', ['Use it, it is faster', 'Decline and ask for a read only account on a replica', 'Share it with the team', 'Save it in the code'], 1, 'Safest door.', 'Never load or risk the live primary, and never hold admin rights you do not need.')
K.quiz('m', 'Why did the Mars Climate Orbiter fail?', ['An engine exploded', 'One team used English units and the other expected metric', 'A virus', 'Bad weather'], 1, 'Units.', 'Pound-force seconds were read as newton-seconds.')
K.quiz('h', 'A source scores 9 of 10 but access is 0. Go or wait?', ['Go, 9 is high', 'Wait, a zero is a blocker whatever the total', 'Go and fix it later', 'Cancel the project'], 1, 'Any zero.', 'A single blocker can stop everything.')
K.quiz('h', 'In the Phoenix story, what would have prevented the outage?', ['A bigger server', 'Testing on real production data and checking for blank timestamps', 'A new UI', 'More staff'], 1, 'Real data.', 'A profiler would have shown the 1970 dates.')
K.quiz('h', 'Where should the system map live during the project?', ['In one person\u2019s head', 'In the project repository as text, reviewed at each milestone', 'On a whiteboard photo only', 'Nowhere'], 1, 'Next to the code.', 'A living map survives handover.')
K.quiz('e', 'Which data quality dimension asks whether each thing is recorded only once?', ['Completeness', 'Uniqueness', 'Timeliness', 'Validity'], 1, 'Once.', 'Duplicates break counts and totals.')
K.quiz('m', 'A source has no change log, no updated_at column and no webhook. What follows for the pipeline?', ['Nothing', 'You can only copy it whole and compare, which is slow and misses deletes', 'Real time sync is easy', 'You must scrape the UI'], 1, 'It emits nothing.', 'Ask for an updated_at column or CDC early.')
K.quiz('m', 'The accountable cell for the policy API in the RACI is empty. What do you do?', ['Approve it yourself', 'Raise it with the sponsor this week and record the date', 'Wait until someone notices', 'Use a personal account'], 1, 'One name per row.', 'An empty row means nobody can say yes.')
K.quiz('h', 'A column called notes looks harmless. Why scan its values for personal data?', ['Free text often holds phone numbers and names', 'Notes are always empty', 'Scanning is required by every law', 'It speeds up queries'], 0, 'Free text.', 'Name based checks miss what people type into text fields.')
K.quiz('h', 'Finance and the CRM report different numbers of active customers. What is missing?', ['A faster database', 'An agreed business glossary definition with an owner', 'More dashboards', 'A new CRM'], 1, 'Same word, two meanings.', 'Write the definition, the source of truth and the owner before anyone builds on it.')
K.quiz('x', 'Interview: you join a customer and must build on their data next week. What do you do first?', ['Start coding on the sample from sales', 'Draw the system map, list each source with owner, access and sensitivity, profile a real sample, and raise blockers on day one', 'Ask for admin access to everything', 'Wait for the data team to call'], 1, 'Map, inventory, profile.', 'Interviewers look for early risk finding and named owners.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A map has 6 flows: 3 API, 1 file, 1 manual and 1 UI only. How many are risky (manual or UI only)?', '2', 'Count the risky kinds.', ['Manual: 1.', 'UI only: 1.', eq('1 + 1 = 2 risky flows')], check=2)
K.calc('e', 'A column has 40 blank cells in 2,000 rows. What percent is blank?', '2', 'Part over whole.', ['40 / 2,000 = 0.02.', '0.02 &times; 100.', eq('2 percent')], check=2)
K.calc('m', 'A thruster push is reported as 20 pound-force seconds. One pound-force second is about 4.45 newton-seconds. How many newton-seconds is it?', '89', 'Multiply by the factor.', ['20 &times; 4.45.', '= 89.', eq('89 newton-seconds, not 20')], check=89)
K.calc('m', 'Scores: access 2, freshness 1, quality 2, sensitivity 1, units 2. What is the total, and is it a go at 7 with no zero?', '8', 'Add, then check for zeros.', ['2 + 1 + 2 + 1 + 2.', '= 8, and no score is 0.', eq('8, a go')], check=8)
K.calc('h', 'A replica lags the primary by 15 minutes and refreshes are read every 30 minutes. What is the oldest a value can be when read?', '45', 'Add the lag and the wait.', ['Replica lag: 15 minutes.', 'Worst wait until the next read: 30 minutes.', eq('15 + 30 = 45 minutes')], check=45)
K.calc('h', 'A file of 1,000,000 rows has 1,200 rows dated 1970-01-01 and 800 blank policy numbers, with no row having both. What percent of rows has a problem?', '0.2', 'Add the bad rows.', ['1,200 + 800 = 2,000 bad rows.', '2,000 / 1,000,000 = 0.002.', eq('0.2 percent')], check=0.2)

K.calc('m', 'A 5 row sample has 4 distinct claim_id values. What is the uniqueness score in percent?', '80', 'Distinct over rows.', ['Distinct ids: 4.', 'Rows: 5.', eq('4 / 5 = 80 percent')], check=80)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('risky', 'e', 'Flag risky flows',
         '<p>Write <code>risky(flows)</code>. flows is a list of <code>(src, dst, kind, owner)</code> tuples. Return a list of <code>"src -> dst"</code> strings, in order, for every flow whose kind is <code>"manual"</code> or <code>"ui"</code> or whose owner is an empty string.</p>',
         '''
def risky(flows):
    # your code here
    pass
''', [('risky([("A", "B", "api", "IT")])', []), ('risky([("A", "B", "manual", "IT"), ("B", "C", "api", "")])', ['A -> B', 'B -> C']), ('risky([("Portal", "Claims", "ui", "Brokers"), ("Claims", "Pay", "db", "Finance")])', ['Portal -> Claims'])],
         '''
def risky(flows):
    out = []
    for src, dst, kind, owner in flows:
        if kind in ("manual", "ui") or not owner:
            out.append(f"{src} -> {dst}")
    return out
''', 'Loop once and test both rules with or.', '<p>Each risky flow is a question for a named person in week one.</p>')
K.assign('ready', 'm', 'Go or wait',
         '<p>Write <code>ready(access, age_hours, null_pct, sens, units_known)</code>. Score access <code>"api"</code> 2, <code>"file"</code> 1, anything else 0. Freshness 2 if age_hours is 24 or less, 1 if 168 or less, else 0. Quality 2 if null_pct is 5 or less, 1 if 20 or less, else 0. Sensitivity <code>"public"</code> or <code>"internal"</code> 2, <code>"personal"</code> 1, anything else 0. Units 2 if units_known else 0. Return <code>"go"</code> when the total is 7 or more and no score is 0, otherwise <code>"wait"</code>.</p>',
         '''
def ready(access, age_hours, null_pct, sens, units_known):
    # your code here
    pass
''', [('ready("api", 24, 3, "personal", True)', 'go'), ('ready("ui", 1, 0, "public", True)', 'wait'), ('ready("file", 100, 10, "personal", True)', 'wait'), ('ready("file", 2, 4, "internal", True)', 'go'), ('ready("api", 1, 1, "internal", False)', 'wait')],
         '''
def ready(access, age_hours, null_pct, sens, units_known):
    s = [
        {"api": 2, "file": 1}.get(access, 0),
        2 if age_hours <= 24 else 1 if age_hours <= 168 else 0,
        2 if null_pct <= 5 else 1 if null_pct <= 20 else 0,
        {"public": 2, "internal": 2, "personal": 1}.get(sens, 0),
        2 if units_known else 0,
    ]
    return "go" if sum(s) >= 7 and 0 not in s else "wait"
''', 'Build a list of the five scores, then check the sum and look for a zero.', '<p>A written rule means everyone on the team reads the same data the same way.</p>')

K.must('System map', 'Your tool in the middle, the systems around it, each flow labelled with its kind (API, DB, file, manual, UI) and owner.')
K.must('System of record', 'The system that owns a fact. It wins when systems disagree, so read facts from it.')
K.must('Inventory', 'One row per source: owner, access, format, volume, freshness, sensitivity and units. Empty cells are your questions.')
K.must('Units', 'Write the unit and the meaning of blank for every field. Mars Climate Orbiter was lost to a units mismatch.')
K.must('Profile real data', 'Check blanks, 1970 dates, mixed units and case on a real sample before go live.')

T = K.topic(
    slug='fd-sysmap', topic='fd-sysmap', step=(1, 'Find the real problem', 'fd-d1', 'Discovery and shadowing, mapping systems and data, and choosing a use case worth doing.', 'Beginner'),
    title='Mapping the customer\u2019s systems and data', short='Systems and data map', badge='2.2', minutes=50,
    lead='A living map of the customer\u2019s systems, data sources, owners, freshness, sensitivity and access paths, drawn before any code: context diagrams, systems of record, data inventories, units and data contracts, profiling real data and a go or wait readiness score.',
    desc='system context diagram, C4, data inventory, system of record, access path, change data capture, RACI, PII discovery, business glossary, data contract, units, lineage, data quality dimensions, data profiling, data readiness, FDE',
    summary='A living map of systems, data sources, owners, freshness, sensitivity and access paths before writing code.',
    keywords=['system map', 'data inventory', 'data contract', 'profiling', 'readiness'],
    recap='<p>Draw the systems, name every owner, write down the units and test on real data before go live.</p>',
    added='2026-12-19')
