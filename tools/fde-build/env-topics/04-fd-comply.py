# The customer's environment 4.4: privacy and compliance for vendor engineers. The field part only, not legal advice.
# Governance frameworks, data leaks, the EU AI Act and data security are taught in full in the Cyber Security, AI
# Security, Zero Trust and SQL subjects. Checked against GDPR Articles 12, 17, 28 and 33 (EUR-Lex), the HHS pages on
# business associates and the HIPAA breach notification rule, the EU AI Act text on providers and deployers (EUR-Lex),
# the Llama 3.1 Community License (700 million monthly active users clause, Built with Llama notice, acceptable use
# policy), the GNU AGPL version 3 section 13, and OpenAI's Morgan Stanley customer story (zero data retention, evals,
# advisers review outputs). December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl, script

chapter('fd-comply')
K = Kit()

K.code('dsr', r'''
# A data subject request runner: find one person in every store, plan an action per store, dry run first.
import json, sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE customers (id INTEGER PRIMARY KEY, email TEXT, name TEXT);
CREATE TABLE claims (id INTEGER PRIMARY KEY, customer_id INTEGER, amount INTEGER, legal_hold INTEGER);
INSERT INTO customers VALUES (1, 'ana@example.com', 'Ana Silva'), (2, 'ben@example.com', 'Ben Okafor');
INSERT INTO claims VALUES (10, 1, 4000, 0), (11, 1, 900, 1), (12, 2, 1200, 0);
""")
INDEX = ['{"id": "c1", "subject": "ana@example.com", "text": "Ana reports water damage"}',
         '{"id": "c2", "subject": "ben@example.com", "text": "Ben asks about cover"}']
LOGS = ["12-01 chat user=ana@example.com claim=10", "12-02 chat user=ben@example.com claim=12"]
EVALS = [{"case": 7, "subject": "ana@example.com"}]

def plan(email):
    acts = []
    row = db.execute("SELECT id FROM customers WHERE email = ?", (email,)).fetchone()
    if row:
        acts.append(("database", f"customer {row[0]}", "delete"))
        for cid, hold in db.execute("SELECT id, legal_hold FROM claims WHERE customer_id = ?", row):
            acts.append(("database", f"claim {cid}", "retain, legal hold" if hold else "delete"))
    acts += [("vector index", json.loads(d)["id"], "delete chunk") for d in INDEX if email in d]
    acts += [("logs", f"line {i}", "mask email") for i, l in enumerate(LOGS) if email in l]
    acts += [("eval set", f"case {e['case']}", "replace with a synthetic case") for e in EVALS if e["subject"] == email]
    acts.append(("backups", "nightly", "expire in 35 days, re-apply deletions on any restore"))
    return acts

for store, item, action in plan("ana@example.com"):
    print(f"DRY RUN  {store:13s} {item:12s} {action}")
''')

K.code('retention', r'''
# Nightly retention: delete old chat transcripts, but never ones under legal hold. Dry run, then delete.
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE transcripts (id INTEGER, age_days INTEGER, legal_hold INTEGER)")
db.executemany("INSERT INTO transcripts VALUES (?, ?, ?)",
               [(1, 5, 0), (2, 40, 0), (3, 45, 1), (4, 90, 0), (5, 31, 0)])
KEEP_DAYS = 30

due = db.execute("SELECT id FROM transcripts WHERE age_days > ? AND legal_hold = 0", (KEEP_DAYS,)).fetchall()
held = db.execute("SELECT id FROM transcripts WHERE age_days > ? AND legal_hold = 1", (KEEP_DAYS,)).fetchall()
print("Dry run, would delete:", [r[0] for r in due])
print("Past retention but on legal hold, kept:", [r[0] for r in held])
deleted = db.execute("DELETE FROM transcripts WHERE age_days > ? AND legal_hold = 0", (KEEP_DAYS,)).rowcount
left = db.execute("SELECT COUNT(*) FROM transcripts").fetchone()[0]
print(f"Deleted {deleted}, {left} left. Write both numbers to the audit log.")
''')

K.code('sbomlic', r'''
# Check the licences in a software bill of materials against a simple company policy.
COMPONENTS = [
    ("acme-web", "MIT", "package"),
    ("acme-pdf", "AGPL-3.0", "package"),
    ("acme-yaml", None, "package"),
    ("llama-3.1-8b-instruct", "Llama 3.1 Community License", "model"),
    ("mistral-7b-instruct", "Apache-2.0", "model"),
]
POLICY = {
    "MIT": "allowed",
    "Apache-2.0": "allowed, keep the NOTICE file",
    "AGPL-3.0": "blocked for a hosted product until legal approves",
    "Llama 3.1 Community License": "review: acceptable use policy, Built with Llama notice, 700M user clause",
}

for name, lic, kind in COMPONENTS:
    verdict = POLICY.get(lic, "unknown licence, find it before shipping") if lic else "no licence found, do not ship"
    print(f"{kind:8s} {name:24s} {lic or '-':28s} {verdict}")
''')

DSR_TS = '''// Plan a data subject request across stores, as a dry run
type Act = { store: string; item: string; action: string };

const customers = [{ id: 1, email: "ana@example.com" }, { id: 2, email: "ben@example.com" }];
const claims = [{ id: 10, customer: 1, hold: false }, { id: 11, customer: 1, hold: true }];
const logs = ["12-01 chat user=ana@example.com claim=10", "12-02 chat user=ben@example.com"];

function plan(email: string): Act[] {
  const acts: Act[] = [];
  const c = customers.find((x) => x.email === email);
  if (c) {
    acts.push({ store: "database", item: `customer ${c.id}`, action: "delete" });
    for (const cl of claims.filter((x) => x.customer === c.id)) {
      acts.push({ store: "database", item: `claim ${cl.id}`, action: cl.hold ? "retain, legal hold" : "delete" });
    }
  }
  logs.forEach((l, i) => { if (l.includes(email)) acts.push({ store: "logs", item: `line ${i}`, action: "mask" }); });
  acts.push({ store: "backups", item: "nightly", action: "expire, re-apply on restore" });
  return acts;
}

for (const a of plan("ana@example.com")) console.log("DRY RUN", a.store.padEnd(9), a.item.padEnd(11), a.action);'''

RET_SQL = '''-- retention.sql: run nightly by the scheduler. The periods are examples, the contract sets the real ones.
-- 1. Chat transcripts older than 30 days, unless under legal hold
DELETE FROM transcripts
WHERE created_at < date('now', '-30 days')
  AND legal_hold = 0;

-- 2. Mask personal fields on claims closed more than 7 years ago
UPDATE claims
SET claimant_name = 'REDACTED', claimant_email = NULL
WHERE closed_at < date('now', '-7 years')
  AND legal_hold = 0;

-- 3. Record what the job did, for the auditor
INSERT INTO retention_runs (run_at, transcripts_deleted, claims_masked)
VALUES (datetime('now'), :deleted, :masked);'''

PAPER_TMPL = '''Questions for the customer's legal and procurement team, sent in week 1
1. Which papers do we need before real data: MSA, DPA, security review, order form, BAA?
2. Who signs each one, and how long does each step usually take here?
3. Is our standard DPA acceptable, or do you use your own template?
4. Which subprocessors must you approve, and how much notice do you need for a new one?
5. Where must the data stay (country or region), and are cross-border transfers allowed under SCCs?
6. What retention periods and legal holds apply to the data we will touch?
7. Does any AI policy or register apply (approved models, a use case review board)?
8. Until signed, may we work on synthetic or public data and on scoping?
Attached: data flow diagram, subprocessor list, our SOC 2 report request form'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('map', 'Which rules apply: a map for engineers', f'''
{talk('Every company that holds people\u2019s data lives under rules. Some are laws, such as Europe\u2019s GDPR or the American health law HIPAA. Some are promises in a contract. Some are audits the customer expects you to pass, such as SOC 2. You are not the lawyer, and you should never act like one. But you are the person whose code copies, stores and deletes the data, so you must know which rules apply and what each one asks your code to do. This chapter is that map, written for engineers.')}
{see('cyber-security', 'cy-grc', 'Governance, risk and compliance', 'Frameworks, controls and audits in full.')}
{see('ai-security', 'as-euact', 'The EU AI Act', 'Risk tiers, obligations and dates, taught in full in the AI Security subject.')}
{wwh('Compliance for a vendor engineer means knowing which laws, contracts and audits cover the data you touch, and building the duties they create into the system: where data lives, how long it stays, who sees it, and how it is deleted.',
     'A deployment that breaks a privacy rule can stop the project, cost the customer fines and end the relationship. The engineer is usually the only person who knows where every copy of the data really is.',
     'Find the rules with the customer\u2019s legal team, map every store that holds personal data, set retention and deletion per store, log access, and write down every decision.')}
{viz('fdcomprules')}
{table(['Rule', 'What it is', 'What it asks of your code'], [
    ['GDPR (EU) and UK GDPR', 'Law for personal data of people in the EU or UK', 'Purpose limits, data subject rights, deletion, breach notice, processor contracts'],
    ['HIPAA (US health)', 'Law for health data held by covered entities and their business associates', 'A BAA before you touch PHI, access controls, audit logs, breach notice'],
    ['SOC 2', 'An audit report against trust services criteria, not a law', 'Access reviews, change management, logging, incident response'],
    ['EU AI Act', 'Law for AI systems placed on or used in the EU market', 'Duties by role and risk: transparency, human oversight, logs'],
    ['PCI DSS', 'Card industry standard for card data', 'Keep card numbers out of your systems, or accept a large audit scope'],
    ['FedRAMP and DoD impact levels', 'US government cloud authorisations', 'Authorised hosting, and staff screening rules at the higher levels'],
    ['Financial record keeping (for example SEC Rule 17a-4)', 'Rules for keeping certain business records', 'Retention periods and records that cannot be altered']])}
{note('This chapter helps you ask the right questions and build the right controls. It is not legal advice. The customer\u2019s counsel and your own company\u2019s legal team decide what applies.', 'warn')}
''', kw=['compliance', 'GDPR', 'HIPAA', 'SOC 2', 'EU AI Act', 'PCI DSS', 'FedRAMP', 'regulations'])

K.lesson('paper', 'The paper path: controller, processor, DPA and procurement', f'''
{talk('Before real data moves, papers get signed, and they take longer than any code you write. The customer is usually the controller: they decide why and how people\u2019s data is used. Your company is the processor: you handle the data only as they instruct. A data processing agreement, the DPA, writes down those instructions and your duties. Around it sit the master agreement, the security review and the order form. A smart FDE learns this path in the first week and keeps building useful things while the papers move.')}
{table(['GDPR Article 28 says the processor must', 'What it means for your build'], [
    ['Process only on the controller\u2019s documented instructions', 'No new use of the data, such as training a model, without written approval'],
    ['Make sure people with access are bound to confidentiality', 'Named access, training, and contracts for your team'],
    ['Take the security measures of Article 32', 'Encryption, access control, testing, as in the security review'],
    ['Use subprocessors only with the controller\u2019s authorisation', 'Every hosting provider, model API and logging service is on the list'],
    ['Help the controller answer data subject requests', 'A working way to find, export and delete one person\u2019s data'],
    ['Delete or return the data when the service ends', 'An exit runbook that covers every store and backup'],
    ['Make information available and allow audits', 'Logs and evidence you can show']])}
{steps('A typical paper path at a large customer', [
    '<b>NDA</b>, so both sides can share details.',
    '<b>Security review</b>, which runs in parallel and often takes the longest.',
    '<b>Master agreement (MSA)</b> with redlines from their legal team, often several rounds.',
    '<b>DPA</b> with the subprocessor list, and a <b>BAA</b> if health data is involved.',
    '<b>Order form or SOW</b>, approved by procurement and finance.',
    '<b>Access to real data</b>, only after the papers above are signed.'])}
{field('waiting for paper', [
    ['Legal says the DPA needs another month', 'Keep building on synthetic data and public documents, and finish scoping and the acceptance tests'],
    ['Their template DPA forbids any subprocessor outside the EU', 'Show legal your data flow and subprocessor list now, and check whether an EU model region exists'],
    ['Procurement runs on quarterly cycles', 'Ask for the calendar on day one and plan the pilot around the signing date'],
    ['Nobody knows who signs', 'Ask your sponsor to name the owner of each paper and put the list in the weekly status']])}
{tmpl('week one legal and procurement questions', PAPER_TMPL)}
{note('Legal steps vary by company and country. No public data gives a standard duration, so ask this customer how long each step took for their last vendor and plan with that.', 'tip')}
''', kw=['controller', 'processor', 'DPA', 'Article 28', 'subprocessors', 'MSA', 'procurement', 'redlines'])

K.lesson('move', 'Where data may live and travel', f'''
{talk('Some customers need their data to stay in one country or region. A German bank may require that customer data never leaves the EU. That covers more than the database. It covers the model API, the logs, the vector index, the backups and the laptop of the engineer debugging it. When data must cross a border, lawyers use approved contract clauses, such as the EU\u2019s standard contractual clauses, SCCs. Your job is to know every place a copy goes, and to keep copies off your own machine unless the customer says yes.')}
{table(['You want to', 'Usually allowed', 'Ask first', 'Usually not allowed'], [
    ['Debug a bug', 'In their environment, through their bastion or virtual desktop', 'Copy a masked sample out', 'Copy production rows to your laptop'],
    ['Build a test set', 'Synthetic data that copies the shape', 'A small masked extract, with an expiry', 'A full table export'],
    ['Share a screenshot', 'With customer data blurred', 'In their own ticket system', 'In your company chat'],
    ['Call a model API', 'In the approved region with agreed retention', 'A new provider or region', 'A personal account on a public chatbot']])}
{story('Zero data retention and advisers in the loop', 'Morgan Stanley and OpenAI', '<p>OpenAI\u2019s customer story on Morgan Stanley Wealth Management says that OpenAI\u2019s zero data retention policy addressed key security concerns, that the firm built an evaluation framework to test every AI use case before deployment, and that advisers review and adjust AI generated outputs before they are final. These are the pieces a compliance team asks for: control over where data stays, proof of quality, and a person in charge of the decision.</p>', 'https://openai.com/index/morgan-stanley/')}
{versus('Three ways to answer a residency demand', ['', 'Regional cloud and model endpoint', 'Customer hosted model', 'Zero data retention terms'], [
    ['Where data is processed', 'In the agreed region', 'In the customer\u2019s own network', 'At the provider, not stored after the call'],
    ['What it fixes', 'Location', 'Location and control', 'Storage, not location'],
    ['What it costs', 'Fewer model choices in some regions', 'Hardware, operations, smaller models', 'Approval from the provider, some features off'],
    ['Check', 'Logs, backups and support access are in the region too', 'Licences of the open weight model', 'What is excluded, such as abuse monitoring']],
    'Residency and retention are different questions. Answer both.')}
{see('zero-trust', 'zt-data', 'Data security', 'Classification, encryption and data loss prevention in the Zero Trust subject.')}
''', kw=['data residency', 'cross-border transfer', 'SCCs', 'zero data retention', 'copying data', 'Morgan Stanley'])

K.lesson('sector', 'Health, payments, government and finance overlays', f'''
{talk('Some industries add their own rules on top of general privacy law. Health data in the United States comes with HIPAA. Card payments come with PCI DSS. Government cloud work comes with FedRAMP and defence impact levels. Banks and brokers must keep some records for years in a form nobody can change. You do not need to master these, but you must spot them early, because each one can change where you may host, who may work on the system and how long data must stay.')}
{table(['Overlay', 'The trigger', 'The first question to ask'], [
    ['HIPAA', 'Your system will create, receive, keep or send protected health information for a covered entity', 'Is a business associate agreement (BAA) signed with us and with each subprocessor that touches PHI'],
    ['PCI DSS', 'Card numbers pass through or are stored in your system', 'Can we keep card data out entirely, for example with tokens from their payment provider'],
    ['FedRAMP or DoD impact levels', 'A US government agency is the customer', 'Which authorisation and level, and is our hosting authorised for it'],
    ['Financial record keeping', 'Your system creates records a regulator expects kept, such as communications with clients', 'Which records, for how long, and in what tamper proof store'],
    ['Employment and credit decisions', 'The AI system helps decide who gets a job or a loan', 'Is this a high risk use under the EU AI Act or local law, and who does the human review']])}
{deep('HIPAA in one paragraph for engineers', '<p>A covered entity, such as a hospital or health plan, may share protected health information with a vendor only under a business associate agreement. The vendor then must protect it with administrative, physical and technical safeguards, such as access control and audit logs, and must report breaches to the covered entity. Under the HHS breach notification rule, affected people must be told without unreasonable delay and no later than 60 days after the breach is discovered. Data that is properly de-identified is not PHI, which is why masked or synthetic data is so useful in a pilot.</p>')}
{note('If you see card numbers, health records or government data in a sample file and nobody told you to expect them, stop, tell your sponsor and the customer\u2019s security contact, and do not copy the file anywhere.', 'warn')}
''', kw=['HIPAA', 'BAA', 'PHI', 'PCI DSS', 'FedRAMP', 'impact levels', 'SEC 17a-4', 'sector rules'])

K.lesson('erase', 'Data subject requests and erasure through the whole AI stack', f'''
{talk('Under GDPR a person can ask a company to show them their data, correct it, or delete it. The company has one month to answer, which can be extended by two more months for hard cases. In a normal app the data sits in one database. In an AI app copies hide everywhere: in the vector index, in prompt logs and traces, in eval sets someone built from real chats, in caches, in backups, and maybe inside a fine tuned model. Your job is to make sure a deletion really reaches every one of them.')}
{viz('fdcompdsr')}
{table(['Store', 'How the person\u2019s data gets there', 'What deletion means'], [
    ['Database', 'The app writes it', 'Delete or anonymise rows, unless a legal hold or another law requires keeping them'],
    ['Vector index', 'Documents and chats are chunked and embedded', 'Delete the chunks by a subject or document ID you stored with each one'],
    ['Logs and traces', 'Prompts, answers and tool results are recorded', 'Mask on write if you can, and keep retention short'],
    ['Eval and test sets', 'Real cases copied to measure quality', 'Replace with synthetic cases, and avoid real data there from the start'],
    ['Caches', 'Answers saved for speed', 'Expire quickly, key them so one person can be purged'],
    ['Backups', 'Nightly copies', 'Let them expire on schedule, and re-apply deletions after any restore'],
    ['Fine tuned model', 'Training on real chats', 'Removing one person usually means retraining, so avoid personal data in training sets']])}
{run('dsr')}
{ts('dsr_plan.ts', DSR_TS, {2: 'Each planned action names the store, the item and what will happen.', 10: 'Find the person first, then everything linked to them.', 14: 'A legal hold beats a deletion request, and the reason is recorded.', 18: 'Backups are handled by expiry, not by editing old snapshots.'})}
{note('Store a subject ID or document ID with every chunk in the vector index from day one. Without it, deleting one person from an index means rebuilding the whole index.', 'tip')}
{see('ai-security', 'as-leak', 'Data leakage in AI systems', 'How personal data leaks through prompts, outputs and training, and how to stop it.')}
''', kw=['data subject request', 'right to erasure', 'GDPR Article 17', 'vector index deletion', 'eval sets', 'backups', 'fine tuned model'])

K.lesson('retain', 'Retention, legal hold and audit logs', f'''
{talk('Keeping data forever feels safe, but it is a risk. Every old record is something that can leak, and privacy law says not to keep data longer than you need it. So each kind of data gets a retention period, and a job deletes it when the time is up. There is one big exception. When a lawsuit or an investigation is expected, the customer\u2019s lawyers can put a legal hold on some records, and then nothing may delete them, not even your retention job. And whatever you do, you write it down in an audit log, so the customer can prove it later.')}
{run('retention')}
{cfg('retention.sql', RET_SQL, {3: 'Delete only what is past retention.', 5: 'Legal hold always wins over retention.', 8: 'Masking keeps the record for its business or legal purpose and removes the person.', 15: 'Every run writes what it did, so an auditor can check it.'}, 'sql')}
{table(['SOC 2 control area an engineer touches', 'What you produce'], [
    ['Access control', 'Named accounts, role mapping, quarterly access reviews, leavers removed'],
    ['Change management', 'Pull requests with review, tested releases, a record of who deployed what'],
    ['Logging and monitoring', 'Audit logs of access to customer data, alerts on unusual access'],
    ['Incident response', 'A runbook, a contact list and a record of each incident'],
    ['Vendor management', 'The subprocessor list kept current']])}
{note('Cohere\u2019s FDE job post puts it as: agents must be reliable, observable, safe, and auditable from day one. Audit logs are cheap to add on day one and very hard to add after an incident.', 'tip')}
{see('sql', 'sql-security', 'SQL security', 'Roles, grants, row level security and auditing in the SQL subject.')}
''', kw=['retention', 'legal hold', 'audit log', 'SOC 2 controls', 'masking', 'deletion job'])

K.lesson('aiact', 'AI Act roles, licences and lines you do not cross', f'''
{talk('Three more questions come up on AI projects. First, who is who under the EU AI Act. The company that builds and sells an AI system is a provider, and the company that uses it is a deployer, and each has different duties. Second, what the licences allow. Open weight models and open source packages come with licences that can limit how you use them. Third, what you will not build. Sometimes a customer asks for a use that breaks your company\u2019s acceptable use policy or the law. A good FDE knows these lines before the meeting, not after.')}
{versus('Provider and deployer at the field level', ['', 'Provider (often your company)', 'Deployer (often the customer)'], [
    ['Who', 'Develops the AI system or has it developed and puts it on the market under its name', 'Uses the AI system under its authority in its work'],
    ['High risk duties', 'Risk management, data governance, technical documentation, conformity assessment', 'Use it as instructed, assign competent human oversight, monitor it, keep the logs it generates'],
    ['Transparency', 'Design systems so people know they talk to an AI', 'Tell people when they are subject to certain AI uses'],
    ['Watch out', 'Changing the purpose or making a big change can make you the provider of a new system', 'A customer who rebrands or retrains the system may become a provider']],
    'The roles decide the duties. Ask the customer\u2019s counsel which role each party has before the use goes live.')}
{run('sbomlic')}
{table(['Licence', 'What to check on its official page'], [
    ['Apache 2.0, MIT, BSD', 'Keep the licence and notice files. Few limits on use'],
    ['GNU AGPL 3.0', 'Section 13: if you modify it and users interact with it over a network, you must offer them the source. Many customers block it in hosted products'],
    ['Llama 3.1 Community License', 'The acceptable use policy, the Built with Llama notice, and a separate licence from Meta above 700 million monthly active users'],
    ['Other open weight model licences', 'Use restrictions, user or revenue limits, attribution, and whether outputs may train other models']])}
{deep('The SBOM with licences', '<p>A software bill of materials lists every package, container layer and model that ships, with its version and licence, in a standard format such as SPDX or CycloneDX. Generate it in the build, not by hand. Customers with on-prem installs often ask for it, and it is how you find an AGPL package or an unknown licence before their legal team does. The chapter on on-prem and air-gapped deployments shows how it travels with an offline install.</p>')}
{see('fde', 'fd-onprem', 'On-prem, private cloud and air-gapped deployments', 'Offline installs, licence files and the SBOM that travels with them.')}
{script('a request you cannot build', [
    ['Customer director', 'Can the assistant also score which employees are likely to quit, from their emails and chats?'],
    ['FDE', 'That is outside what we agreed and outside our acceptable use policy. AI that monitors and evaluates staff behaviour is also a high risk use under the EU AI Act. I will not build it in this engagement.'],
    ['Customer director', 'Our HR team really wants it.'],
    ['FDE', 'I understand. I will write it up for my leadership and your legal team today, with the reasons. If they want to explore a lawful version, such as anonymous survey trends, we can scope that separately.']])}
{field('ethics and acceptable use', [
    ['A use looks like surveillance of staff or customers', 'Stop, check your company\u2019s acceptable use policy, and escalate to your manager and legal'],
    ['An automated yes or no on loans, jobs or benefits', 'Treat it as possibly high risk. Ask for human review and legal sign off before building'],
    ['The customer says it is legal where they are', 'Your company\u2019s policy still applies. Document the request and the decision'],
    ['You feel pressure to agree on the call', 'Say you need to check, and write it down. Nothing is decided in the room']])}
{ladder(
    '<p>Laws and contracts decide what you may do with people\u2019s data. Ask before you copy anything.</p>',
    '<p>Know your role as processor, follow the DPA, and build deletion and retention into every store.</p>',
    '<p>Map regimes per customer, erase through the whole AI stack, keep audit logs, and check licences with an SBOM.</p>',
    '<p>Design deployments that pass any regulator\u2019s questions: residency, provider and deployer duties, and a clear line on uses you will not build.</p>')}
{grow('Explain controller and processor with a shop and a delivery company.', 'Run a dry run data subject request across five stores.', 'Write the compliance section of a multi country deployment plan.')}
{lab('Run a deletion drill', 'Take the dsr program, add a second person and a cache store, and make it print a report with a count per action. Then write the same plan for a prototype you built earlier in this course: list every place a user\u2019s data could be copied, and mark which ones you could not delete today.')}
''', kw=['EU AI Act', 'provider', 'deployer', 'open weight licence', 'AGPL', 'SBOM', 'acceptable use', 'ethics'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Map first</b>: find which laws, contracts and audits apply with the customer\u2019s legal team, and build their duties into the system.',
    '<b>Paper path</b>: you are usually the processor. The DPA sets your instructions, and real data waits for signatures, so build on synthetic data meanwhile.',
    '<b>Residency</b>: every copy counts, including logs, backups and your laptop. Residency and retention are separate answers.',
    '<b>Erasure</b>: a deletion must reach the database, vector index, logs, eval sets, caches, backups and any fine tuned model.',
    '<b>Retention and audit</b>: delete on schedule, never past a legal hold, and log what you did.',
    '<b>Lines</b>: know provider and deployer duties, check licences with an SBOM, and escalate uses that break policy.'],
    'The customer\u2019s environment 4.5: getting safe access to customer data.')}
{files('Two tasks: decide what to do with a record under retention rules, and plan a data subject request across stores.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Under GDPR, which role does a vendor usually have when it handles a customer\u2019s data on their instructions?', ['Controller', 'Processor', 'Regulator', 'Data subject'], 1, 'Acting on instructions.', 'The customer is usually the controller.')
K.quiz('e', 'What is a DPA?', ['A database engine', 'A data processing agreement that sets the processor\u2019s duties', 'A type of firewall', 'A data protection authority fine'], 1, 'A contract.', 'GDPR Article 28 lists what it must contain.')
K.quiz('e', 'Which should you do with production rows you need for debugging?', ['Copy them to your laptop', 'Debug inside the customer\u2019s environment, or ask for a masked sample', 'Post them in team chat', 'Email them to yourself'], 1, 'Copies are risk.', 'Ask first, and prefer working where the data lives.')
K.quiz('m', 'A person asks to be deleted, and one of their claims is under legal hold. What happens to that claim?', ['Delete it anyway', 'Keep it and record the legal hold as the reason', 'Mask it at random', 'Ignore the whole request'], 1, 'Hold beats deletion.', 'Everything else is deleted and the report says why one item was kept.')
K.quiz('m', 'Why store a subject ID with each chunk in the vector index?', ['It makes search faster', 'So one person\u2019s chunks can be found and deleted without rebuilding the index', 'Embeddings need it', 'It is required by HTTP'], 1, 'Find to delete.', 'Erasure must reach the index too.')
K.quiz('m', 'Before a vendor touches protected health information for a US hospital, what must be signed?', ['An NDA only', 'A business associate agreement (BAA)', 'A purchase order only', 'Nothing'], 1, 'HIPAA.', 'Each subprocessor that touches PHI needs one too.')
K.quiz('m', 'How long does GDPR give a company to answer a data subject request, at first?', ['One week', 'One month, extendable by two more for complex cases', 'One year', 'No limit'], 1, 'Article 12.', 'Your deletion runbook must fit inside that window.')
K.quiz('h', 'A provider offers zero data retention. Which statement is true?', ['It also guarantees data stays in the EU', 'It addresses storage at the provider, but residency is a separate question', 'It means no logs anywhere', 'It replaces the DPA'], 1, 'Two questions.', 'Check region, and what ZDR excludes.')
K.quiz('h', 'Your hosted product uses a modified AGPL 3.0 library that users reach over the network. What does section 13 require?', ['Nothing', 'Offering those users the source of the modified version', 'Paying a fee', 'Removing the licence file'], 1, 'Network use.', 'Many customers block AGPL in hosted products for this reason.')
K.quiz('h', 'Under the EU AI Act, which is a deployer duty for a high risk system?', ['Running the conformity assessment', 'Assigning competent human oversight and keeping the logs the system generates', 'Writing the technical documentation', 'Training the model'], 1, 'Using, not building.', 'Providers carry the build side duties.')
K.quiz('h', 'A customer director asks you to build staff attrition scoring from employee chats. The best response is', ['Build it quietly', 'Decline in the room, explain the policy concern, and escalate in writing to your leadership and their legal team', 'Agree and ask for more data', 'Ignore the request'], 1, 'Policy first, in writing.', 'Never decide a policy question alone on a call.')
K.quiz('x', 'Interview: legal says the DPA will take six more weeks. What do you do with the time?', ['Wait', 'Build on synthetic data, finish scoping and acceptance tests, send legal the data flow and subprocessor list, and plan the go live around the signing date', 'Start on real data anyway', 'Escalate to the CEO daily'], 1, 'Keep the work moving safely.', 'Nothing that needs signed paper, everything that does not.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A data subject request arrives on day 0. The first deadline is one month, counted here as 30 days. Your runbook takes 6 days. What is the latest day to start?', '24', 'Work back from the deadline.', ['Deadline: day 30.', 'Work takes 6 days.', eq('30 &minus; 6 = day 24')], check=24)
K.calc('e', 'Chat transcripts are kept 30 days. 400 transcripts a day are created. In steady state how many are stored?', '12000', 'Rate times retention.', ['Each day adds 400 and the oldest 400 are deleted.', 'The store holds 30 days of transcripts.', eq('400 &times; 30 = 12000')], check=12000)
K.calc('m', 'A person\u2019s data sits in 7 stores. The database and index take 2 hours each to clear, the other 5 take 30 minutes each. How many hours in total?', '6.5', 'Add the two groups.', ['Database and index: 2 &times; 2 = 4 hours.', 'Others: 5 &times; 0.5 = 2.5 hours.', eq('4 + 2.5 = 6.5 hours')], check=6.5)
K.calc('m', 'Nightly backups are kept 35 days. A person is deleted today. For how many more days can a copy of them exist in backups?', '35', 'The oldest backup that still holds them.', ['Last night\u2019s backup still has the person.', 'It expires 35 days after it was made.', eq('up to 35 days, which the deletion report must say')], check=35)
K.calc('h', 'Out of 120 transcripts past retention, 9 are on legal hold. The job deletes the rest. What percentage of past retention transcripts are deleted?', '92.5', 'Deleted over total.', ['Deleted: 120 &minus; 9 = 111.', '111 &divide; 120 = 0.925.', eq('92.5 percent')], check=92.5)
K.calc('h', 'Under the HHS breach notification rule, people must be told no later than 60 days after discovery. Your investigation needs 21 days and the letters 10 days to prepare and send. How many days of margin are left?', '29', 'Subtract the work from the limit.', ['Work: 21 + 10 = 31 days.', 'Limit: 60 days.', eq('60 &minus; 31 = 29 days of margin')], check=29)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('keepordel', 'e', 'Keep, delete or hold',
         '<p>Write <code>decide(age_days, keep_days, legal_hold)</code>. Return <code>"hold"</code> when legal_hold is True, otherwise <code>"delete"</code> when age_days is greater than keep_days, otherwise <code>"keep"</code>.</p>',
         '''
def decide(age_days, keep_days, legal_hold):
    # your code here
    return "keep"
''', [('decide(40, 30, False)', 'delete'), ('decide(40, 30, True)', 'hold'), ('decide(10, 30, False)', 'keep'), ('decide(30, 30, False)', 'keep'), ('decide(5, 30, True)', 'hold')],
         '''
def decide(age_days, keep_days, legal_hold):
    if legal_hold:
        return "hold"
    return "delete" if age_days > keep_days else "keep"
''', 'Check the legal hold first, because it beats everything else.', '<p>The order of the checks is the whole rule: legal hold, then retention.</p>')
K.assign('dsrplan', 'm', 'Plan a data subject request',
         '<p>Write <code>dsr_plan(email, stores)</code>. stores is a dictionary from store name to a list of records, each a dictionary with keys <code>"id"</code>, <code>"email"</code> and <code>"hold"</code> (True or False). Return a list of strings, one per matching record, in store order and then record order, in the form <code>"store:id:delete"</code>, or <code>"store:id:hold"</code> when hold is True. Records of other people are skipped.</p>',
         '''
def dsr_plan(email, stores):
    # your code here
    return []
''', [('dsr_plan("ana@x.com", {"db": [{"id": 1, "email": "ana@x.com", "hold": False}, {"id": 2, "email": "ben@x.com", "hold": False}]})', ['db:1:delete']),
      ('dsr_plan("ana@x.com", {"db": [{"id": 1, "email": "ana@x.com", "hold": True}], "logs": [{"id": 7, "email": "ana@x.com", "hold": False}]})', ['db:1:hold', 'logs:7:delete']),
      ('dsr_plan("zoe@x.com", {"db": [{"id": 1, "email": "ana@x.com", "hold": False}]})', [])],
         '''
def dsr_plan(email, stores):
    out = []
    for store, records in stores.items():
        for r in records:
            if r["email"] == email:
                out.append(f"{store}:{r['id']}:{'hold' if r['hold'] else 'delete'}")
    return out
''', 'Loop over stores, then records, and build each string with an f-string.', '<p>A plan that lists every store, including the ones with nothing to do, is what turns a deletion promise into proof.</p>')

K.must('Roles', 'The customer is usually the controller and you the processor. The DPA sets your instructions, and Article 28 lists your duties.')
K.must('Paper first', 'Real data waits for the MSA, DPA, security review and any BAA. Build on synthetic data meanwhile.')
K.must('Every copy', 'Residency and erasure cover the database, index, logs, traces, eval sets, caches, backups, models and laptops.')
K.must('Retention', 'Delete on schedule, never past a legal hold, and write every run to an audit log.')
K.must('Lines and licences', 'Know provider and deployer duties, check every licence in the SBOM, and escalate uses that break policy in writing.')

T = K.topic(
    slug='fd-comply', topic='fd-comply', step=(1, 'Networks, identity and reviews', 'fd-e1', 'Get through the network, the identity provider, the security review and the privacy rules.', 'Intermediate'),
    title='Privacy and compliance for vendor engineers', short='Privacy and compliance', badge='4.4', minutes=55,
    lead='The field part of compliance: which rules cover the data you touch, the paper path from NDA to DPA, residency and copies, sector overlays, erasure through the whole AI stack, retention with legal hold, EU AI Act roles, licences and the uses you will not build.',
    desc='GDPR, controller, processor, DPA, Article 28, subprocessors, data residency, SCCs, zero data retention, HIPAA BAA, PCI DSS, FedRAMP, data subject request, right to erasure, retention, legal hold, audit log, EU AI Act deployer, open weight licence, AGPL, SBOM, acceptable use',
    summary='Know which privacy rules apply, follow the paper path, erase through the whole AI stack, keep retention and audit logs, and check licences and ethical lines.',
    keywords=['GDPR', 'DPA', 'erasure', 'retention', 'EU AI Act'],
    recap='<p>Know every copy of the data, act only on signed instructions, delete it everywhere on time, and write down every decision.</p>',
    added='2026-12-19')
