# Hand over and grow 6.7: the capstone, a full simulated engagement for a made up insurer. The three phase shape
# (scoping, validation, delivery) follows Colin Jarvis on the FDE role at OpenAI in The Pragmatic Engineer, "Forward
# deployed engineers" (2025). The real stories are the Palantir epoch bug told by Vinoo Ganesh on Latent Space, the
# Morgan Stanley and OpenAI case study, and Moffatt v Air Canada (2024 BCCRT 149). The company, its people, its
# systems, every number in the scenario and every price are made up. No real brand is used in the scenario.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, lab, story, field, script, tmpl, cfg

chapter('fd-capstone')
K = Kit()

K.code('cap1_discover', r'''
# Capstone step 1 of 6: turn discovery notes into numbers and pick the first use case.
# Brightfield Mutual is a made up home insurer. Every name and number here is made up.
import re

NOTES = """
handler Hana: I skim the shared inbox every morning for 2 hours to find urgent claims
handler Ravi: last Tuesday a flood claim sat for 11 days, nobody saw it
team lead Mei: about 2000 claim emails a week, maybe a quarter wait more than 5 days
handler Ravi: I spend 2 hours a day skimming subject lines too
finance Tom: we would love a fraud score one day
team lead Mei: handlers look up the policy wording by hand, 10 minutes a claim
"""

hours = [int(h) for h in re.findall(r"(\d+) hours", NOTES)]
print(f"skimming time named: {hours} hours a day per handler, {sum(hours) * 5} hours a week in total")

CANDIDATES = {  # name: (value 1-5, feasibility 1-5, data ready?)
    "Triage the claims inbox by urgency": (5, 4, True),
    "Suggest the policy wording for each claim": (4, 4, True),
    "Score claims for fraud": (4, 2, False),
}
ranked = sorted(CANDIDATES.items(), key=lambda kv: -(kv[1][0] * kv[1][1]))
for name, (value, feas, ready) in ranked:
    gate = "data ready" if ready else "BLOCKED: no labelled fraud data"
    print(f"{value * feas:3d}  {name:42s} {gate}")
first = next(n for n, (v, f, ready) in ranked if ready)
print("First use case:", first)
''')

K.code('cap2_scope', r'''
# Capstone step 2 of 6: the cost forecast for the model ADR, the acceptance tests and a change request priced.
WEEKS_PER_MONTH = 4.3
emails_per_week = 2000
tokens_low, tokens_high = 2000, 4000      # tokens per email: prompt, retrieved policy text and the answer
price_per_million = 2.0                   # a made up price for the chosen model, in dollars

def monthly(tokens):
    return emails_per_week * WEEKS_PER_MONTH * tokens / 1_000_000 * price_per_million

print(f"monthly model cost: {monthly(tokens_low):.2f} to {monthly(tokens_high):.2f} dollars")

ACCEPTANCE = [  # the tests written into the statement of work
    ("urgency correct on the signed eval set", ">= 90 percent"),
    ("wrong refund or cover advice", "0 cases"),
    ("answer cites a policy section the handler may see", "every answer"),
    ("time to first read in a pilot of 5 handlers", "under 2 days"),
]
for test, bar in ACCEPTANCE:
    print(f"ACCEPT IF {test:52s} {bar}")

# week 5: the sponsor asks for a fraud flag inside the same budget
cr_days, days_left_in_plan, day_rate = 6, 3, 2000
over = cr_days - days_left_in_plan
print(f"change request: {cr_days} days of work, {days_left_in_plan} days of slack, {over} days over")
print(f"options: phase 2 at {cr_days * day_rate:,} dollars, or move go-live by {over} days, or drop another item")
''')

K.code('cap3_build', r'''
# Capstone step 3 of 6: the working core. SQLite stands in for the policy store, a keyword model stands in for the
# LLM, and every search filters by the user's groups BEFORE ranking, so nobody sees a document they may not open.
import re
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE docs (id TEXT PRIMARY KEY, title TEXT, body TEXT, grp TEXT);
INSERT INTO docs VALUES
 ('HOME-4', 'Home policy section 4, flood', 'Flood damage from a river or the sea is covered up to 50000.', 'claims'),
 ('HOME-6', 'Home policy section 6, burst pipes', 'Water from a burst pipe is covered. Heating repairs are covered.', 'claims'),
 ('HOME-7', 'Home policy section 7, excess', 'The excess is 250 for every claim.', 'claims'),
 ('FR-2', 'Fraud team note on flood claims', 'Repeated flood claims in one street are reviewed by the fraud team.', 'fraud');
""")
GROUPS = {"hana": {"claims"}, "omar": {"claims", "fraud"}}   # from the identity provider, by group
STOP = {"the", "a", "is", "my", "and", "in", "of", "to", "i", "it", "from", "our", "has", "no", "by", "one",
        "please", "policy", "home", "section"}

def words(text):
    return set(re.findall(r"[a-z]+", text.lower())) - STOP

def retrieve(question, user, k=2):
    allowed = [r for r in db.execute("SELECT id, title, body, grp FROM docs") if r[3] in GROUPS[user]]
    q = words(question)
    scored = sorted(((len(q & words(r[1] + " " + r[2])), r[0]) for r in allowed), reverse=True)
    return [doc for score, doc in scored[:k] if score > 0]

def fake_llm(email):
    text = email.lower()
    category = "flood" if "flood" in text else "water" if "pipe" in text else "other"
    urgent = any(w in text for w in ("water coming in", "no heating", "today"))
    return category, urgent

emails = [
    "Flood from the river, water coming in to the kitchen now",
    "A pipe burst last night and we have no heating",
    "Please update the address on my policy",
]
for e in emails:
    category, urgent = fake_llm(e)
    print(f"{'URGENT' if urgent else 'normal':6s} {category:6s} cites {retrieve(e, 'hana') or ['none']}  <- {e}")
print("hana searches 'flood claims reviewed':", retrieve("flood claims reviewed", "hana"))
print("omar searches 'flood claims reviewed':", retrieve("flood claims reviewed", "omar"))
''')

K.code('cap4_evals', r'''
# Capstone step 4 of 6: the eval run that decides sign off. Cases were labelled with the claims lead and the bar was
# signed before the build. A critical case is one where a wrong answer could cause harm, such as missing urgency.
def fake_llm(email):
    text = email.lower()
    return any(w in text for w in ("water coming in", "no heating", "today", "roof is open"))

CASES = [  # (email, urgent?, critical?) made up and short, a real set would hold hundreds
    ("water coming in through the ceiling", True, True),
    ("we have no heating and a baby at home", True, True),
    ("the roof is open after the storm", True, True),
    ("please call me today about my claim", True, False),
    ("our cellar flooded last month, now dry", False, False),
    ("update my address please", False, False),
    ("send me a copy of my policy", False, False),
    ("water everywhere, the tank burst", True, True),
    ("question about my excess", False, False),
    ("thank you for paying my claim", False, False),
]
results = [(e, fake_llm(e) == want, crit) for e, want, crit in CASES]
passed = sum(ok for _, ok, _ in results)
critical_fail = [e for e, ok, crit in results if crit and not ok]
rate = passed / len(results)
print(f"passed {passed} of {len(results)} = {rate:.0%}, bar 90%")
for e, ok, crit in results:
    if not ok:
        print(f"  FAIL{' (critical)' if crit else ''}: {e}")
if critical_fail:
    print("Decision: reject. A critical case failed, add the words and examples it missed, then run again.")
elif rate >= 0.9:
    print("Decision: accept")
else:
    print("Decision: more work")
''')

K.code('cap5_ship', r'''
# Capstone step 5 of 6: a model version check before release, and the kill switch drill after it.
V1 = {"flood": (48, 50), "water": (45, 50), "glass": (49, 50), "other": (44, 50)}   # the model in production
V2 = {"flood": (49, 50), "water": (46, 50), "glass": (50, 50), "other": (33, 50)}   # the candidate version

def rate(results):
    return sum(p for p, n in results.values()) / sum(n for p, n in results.values())

drop = (rate(V1) - rate(V2)) * 100
print(f"overall: v1 {rate(V1):.0%}, v2 {rate(V2):.0%}, drop {drop:.0f} points")
worst = max(V1, key=lambda s: V1[s][0] / V1[s][1] - V2[s][0] / V2[s][1])
slice_drop = (V1[worst][0] / V1[worst][1] - V2[worst][0] / V2[worst][1]) * 100
print(f"worst slice: {worst}, drop {slice_drop:.0f} points")
print("release v2:", "BLOCKED" if drop > 2 or slice_drop > 5 else "allowed")

# the drill: a wrong urgency rate alert fires one evening, and the on call engineer flips the flag
flags = {"ai_triage": True}
def route(email):
    if not flags["ai_triage"]:
        return "rules queue"            # the fallback the handlers used before the project
    return "ai triage"

timeline = [("18:02", "alert: wrong urgency rate 14 percent in the last hour, limit 10")]
flags["ai_triage"] = False
timeline.append(("18:06", "kill switch: ai_triage set to false, mail goes to the rules queue"))
timeline.append(("18:07", f"check: new email routes to the {route('test email')}"))
timeline.append(("18:30", "status note sent to the claims lead with the next update time"))
for t, what in timeline:
    print(t, what)
''')

K.code('cap6_handover', r'''
# Capstone step 6 of 6: is it ready to hand over, and what goes back to the product team?
from datetime import date

today = date(2026, 6, 26)
handover = {
    "runbook": "docs/runbook.md",
    "service owner": "Mei (claims IT)",
    "prompt and eval owner": "Mei (claims IT)",
    "on call rota": "claims IT, 3 people",
    "restore drill": date(2026, 6, 19),
    "credentials rotated at exit": False,
    "eval suite runs weekly": True,
}
problems = []
for item, value in handover.items():
    if value in ("", None, False):
        problems.append(f"{item}: not done")
if (today - handover["restore drill"]).days > 30:
    problems.append("restore drill: older than 30 days")
print("READY TO HAND OVER" if not problems else "NOT READY:")
for p in problems:
    print("  -", p)

report = f"""Field report, {today}
Customer: Brightfield Mutual (made up). Use case: claims inbox triage.
Evidence: time to first read fell from about 9 days to 1 in an 8 week pilot.
Pattern: third customer this year that needed a shared inbox connector built by hand.
Ask: a product connector for shared inboxes, with group based permissions.
Not a promise to the customer: the roadmap decision sits with the product team."""
print(report)
''')

ACL_TS = '''// Capstone step 3 in TypeScript: filter by the user's groups BEFORE ranking, then rank by shared words
type Doc = { id: string; text: string; group: string };
const DOCS: Doc[] = [
  { id: "HOME-4", text: "flood damage from a river is covered", group: "claims" },
  { id: "HOME-6", text: "water from a burst pipe is covered", group: "claims" },
  { id: "FR-2", text: "repeated flood claims are reviewed by the fraud team", group: "fraud" },
];
const GROUPS: Record<string, string[]> = { hana: ["claims"], omar: ["claims", "fraud"] };

function words(s: string): Set<string> {
  return new Set(s.toLowerCase().match(/[a-z]+/g) ?? []);
}

function retrieve(question: string, user: string, k = 2): string[] {
  const allowed = DOCS.filter((d) => GROUPS[user].includes(d.group));
  const q = words(question);
  return allowed
    .map((d) => ({ id: d.id, score: [...words(d.text)].filter((w) => q.has(w)).length }))
    .filter((x) => x.score > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, k)
    .map((x) => x.id);
}

console.log("hana:", retrieve("flood claims reviewed", "hana"));
console.log("omar:", retrieve("flood claims reviewed", "omar"));'''

DOCKERFILE = '''# Offline friendly image: every dependency comes from wheels shipped in the bundle, nothing from the internet
FROM python:3.12-slim
WORKDIR /app
COPY wheels/ /wheels/
RUN pip install --no-index --find-links=/wheels -r /wheels/requirements.txt
COPY app/ /app/
USER 10001
EXPOSE 8080
CMD ["python", "-m", "triage.server"]'''

COMPOSE = '''services:
  triage:
    image: registry.brightfield.example/triage:1.4.0
    ports:
      - "8080:8080"
    environment:
      HTTPS_PROXY: http://proxy.brightfield.example:3128
      NO_PROXY: localhost,policydb
      AI_TRIAGE_ENABLED: "true"
      MODEL_VERSION: model-v1
    volumes:
      - sftp-drop:/data/inbox:ro
  policydb:
    image: registry.brightfield.example/postgres:16
    volumes:
      - pgdata:/var/lib/postgresql/data
volumes:
  sftp-drop: {}
  pgdata: {}'''

HELM = '''image:
  repository: registry.brightfield.example/triage
  tag: "1.4.0"
replicaCount: 2
env:
  AI_TRIAGE_ENABLED: "true"
  MODEL_VERSION: model-v1
  CANARY_HANDLERS: "hana,ravi,mei,tom,ana"
resources:
  requests: {cpu: 250m, memory: 256Mi}
  limits: {cpu: "1", memory: 512Mi}'''

SEED = '''CREATE TABLE docs (id TEXT PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL, grp TEXT NOT NULL);
INSERT INTO docs VALUES ('HOME-4', 'Home policy section 4, flood', 'Flood damage from a river or the sea is covered up to 50000.', 'claims');
INSERT INTO docs VALUES ('FR-2', 'Fraud team note on flood claims', 'Repeated flood claims in one street are reviewed.', 'fraud');
CREATE INDEX docs_grp ON docs (grp);'''

BUNDLE = '''#!/usr/bin/env bash
# Build the offline bundle that crosses into the customer network on approved media
set -euo pipefail
docker save registry.brightfield.example/triage:1.4.0 -o triage-1.4.0.tar
sha256sum triage-1.4.0.tar wheels/*.whl > SHA256SUMS
tar -czf triage-bundle-1.4.0.tgz triage-1.4.0.tar wheels/ SHA256SUMS runbook.md
echo "bundle ready: $(du -h triage-bundle-1.4.0.tgz | cut -f1)"'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('brief', 'The brief, the people, the systems and the grade', f'''
<h3>The first night alone on duty</h3>
<p>A young doctor has learned for six years. She knows every bone. On her first night alone on duty the telephone rings at half past two, and a voice says: &ldquo;Could you come? He looks strange.&rdquo; In no book does it say what this means. She goes there, and on the stairs all she has read arranges itself in a new order: what first, what afterwards, who do I call?</p>
<p>This chapter is your first night on duty. You know everything that you need. Now it all comes at the same time.</p>
{scene('Brightfield Mutual, a made up home insurer', '<p>Brightfield Mutual has 600 staff and a claims team of 40 handlers. About 2,000 claim emails arrive in one shared inbox every week, and urgent claims, such as water coming through a ceiling, wait for days because nobody sees them. The sponsor is the head of claims, Asha. The claims team lead is Mei. Two handlers, Hana and Ravi, skim the inbox every morning. Tom from finance wants a fraud score. Omar works in the fraud team. You are the FDE, paired with a deployment strategist, for 12 weeks.</p>')}
<h3>Read the names twice</h3>
<p>Six people. Before you think about any technology, ask of each: what do they want, and what are they afraid of? Asha is responsible and has to show something. Mei runs the thing and will still be there when you have gone. Hana and Ravi skim emails for two hours every morning and are wondering whether they are being replaced. Tom wants something different. Omar works with things that others must not see.</p>
<p>Whoever mixes up Tom&rsquo;s wish with Asha&rsquo;s order has lost two weeks.</p>
{table(['System', 'What it is at Brightfield', 'The FDE chapter that covers it'], [
    ['Egress proxy', 'Every outbound call goes through a proxy that inspects TLS. New destinations need a firewall change', 'Customer networks'],
    ['Single sign on', 'The company identity provider. Roles come from groups such as claims and fraud', 'Identity and SSO'],
    ['Policy database', 'A SQL database holding policies. Only a read only replica may be used', 'Reaching the data'],
    ['Document export', 'A nightly export of policy wording as files, some of them scanned', 'Integrations'],
    ['SFTP drop', 'The email archive lands in an SFTP folder every night', 'Data pipelines']])}
<h3>Five systems, five surprises</h3>
<p>Each of these rows has cost somebody a week at some point. The gatekeeper that opens every letter. The groups with strange names. The database that you may only look into. The files, some of which are only pictures. The folder into which something falls at night.</p>
<p>On the right it says in which chapter it was covered. If you have forgotten one, then go back before you go on. That is not a weakness. In real life you would look it up too.</p>
{table(['Phase (after the OpenAI FDE shape)', 'Weeks', 'Artefacts you hand in'], [
    ['Scoping', '1 to 3', 'Discovery notes, a system and data map, the use case with a business case, a statement of work with acceptance tests, a model choice ADR with a cost forecast'],
    ['Validation', '4 to 8', 'A prototype on real data, a demo, retrieval with permissions, an eval report signed by the customer, security answers with a data flow diagram'],
    ['Delivery and handover', '9 to 12', 'A container image and offline bundle, a canary release with a kill switch, an incident drill, a runbook, a handover plan and a field report']])}
{note('The three phases follow how Colin Jarvis describes FDE work at OpenAI in The Pragmatic Engineer: scoping with days onsite, validation with evals labelled by users, and delivery of the smallest end to end unit. Brightfield Mutual and everyone in it are made up.', 'tip')}
{viz('fdcapsim')}
<h3>60 days, and ten doors</h3>
<p>In the animation you go through the whole twelve weeks. You have 60 working days, trust starts at 50, and risk at 20. The building itself takes 28 days. At each of the ten doors there are several ways, and one of them is always quicker today.</p>
<p>By the book it ends with 58 of 60 days, trust 100, risk 0. Two days to spare. This is tight, and it is meant to be.</p>
<p>Now choose the shortcut at every gate. Each saves something. Watch the days nevertheless. The tunnel through the gatekeeper is found, somebody shuts everything down, and you spend a week on explaining. At the end you have needed more days than the one who took none.</p>
<p>And then the realistic mix. This is the one that hurts, since each single decision would have been understandable.</p>
{see('fde', 'fd-engage', 'The engagement life cycle', 'The phases, gates and the autonomy ladder that this capstone walks through end to end.')}
''', kw=['capstone', 'simulated engagement', 'made up insurer', 'artefacts', 'phases', 'scoping', 'validation', 'delivery'])

K.lesson('discover', 'Weeks 1 and 2: discovery, the system map and the use case', f'''
<h3>Monday, a quarter past nine</h3>
<p>Asha gives you a coffee and says: &ldquo;We need AI for the claims.&rdquo; You say thank you for the coffee. For the rest you say: &ldquo;Could I sit next to Hana for a morning?&rdquo;</p>
<p>Hana has a system. She looks at the subject line, and if there is an exclamation mark in it, she opens it. &ldquo;Water!!!&rdquo; yes. &ldquo;Enquiry regarding policy 4471&rdquo; no. Behind the second one there was a ceiling that had come down, and it lay there for eleven days. Ravi has a different system. He begins at the bottom.</p>
<p>You do not say anything about it. You write it down.</p>
{run('cap1_discover')}
<h3>Two hours, 20 hours, three ideas</h3>
<p>The program does nothing magic. It reads your notes. Two people, two hours a day each: 20 hours a week. This is the price of today, and without it nobody will know later whether anything has got better.</p>
<p>Then the three ideas. Triage: 20 points. Finding the policy wording: 16. Fraud: 8, and behind it stands BLOCKED. Not because it is a bad idea. There is nobody who has marked which old cases were fraud. Without this a computer cannot learn it, and you could not prove that it is right.</p>
{steps('What you hand in at the end of week 2', [
    '<b>Discovery notes</b>: who you met, what you saw, the pains in their words, with the numbers.',
    '<b>System and data map</b>: the inbox, the SFTP drop, the policy database, the document export, the proxy and the identity provider, with an owner for each.',
    '<b>Baseline</b>: about 9 days to first read, 2 handlers spending 2 hours a day skimming, 20 hours a week.',
    '<b>Use case choice</b>: inbox triage first, policy wording second, fraud score parked because there is no labelled fraud data.',
    '<b>Stakeholder map</b>: Asha decides, Mei owns the process, Hana and Ravi are the users, the head of IT security approves access.'])}
<h3>Tom</h3>
<p>He will ask again. In the corridor, at lunch, in an email with Asha in copy. Do not say: &ldquo;This is not possible.&rdquo; Say: &ldquo;For this I need 300 old cases in which somebody has written down whether it was fraud. Who in your team could do that?&rdquo; Either he finds somebody, and then in half a year it is a good project. Or it becomes quiet.</p>
{field('the first two weeks', [
    ['Tom keeps pushing the fraud score', 'Write it down, show the data gate it fails, and offer it as a later phase'],
    ['The SFTP drop has no documentation', 'Ask for one night\u2019s file, profile it, and write down the format and the owner'],
    ['The policy database admin offers you his admin login', 'Decline politely and ask for a read only account on the replica'],
    ['The proxy blocks the model endpoint', 'File the firewall change on day one and build against sample data while you wait']])}
{story('Test on real data before you trust it', '2013', '<p>Vinoo Ganesh tells how a Palantir system at a bank met blank timestamps that defaulted to 1970. That created about 2.3 million keyspaces, the system ran out of memory, and a restart would have needed about 14 terabytes of RAM. Nobody had tested on real production data. In the capstone you profile the SFTP drop and the document export in week 1 for exactly this reason.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
<h3>Fetch a file from last night on the first day</h3>
<p>This story is about a clock which wrote 1970 when it did not know what time it was. Nobody had looked at a real file. In your case there is a folder into which something falls every night. Fetch one. Open it. Count how many rows there are, how many are empty, what the dates look like.</p>
<p>It takes two hours. Of all the hours in these twelve weeks these are the two with the greatest effect.</p>
{see('fde', 'fd-discover', 'Discovery and shadowing', 'How to run the interviews and the shadowing days behind these notes.')}
{see('fde', 'fd-sysmap', 'Mapping systems and data', 'How to draw the system and data map and profile the data before go-live.')}
{see('fde', 'fd-usecase', 'Choosing a use case worth doing', 'The value and feasibility matrix, the data gate and the business case.')}
''', kw=['discovery', 'baseline', 'system map', 'use case', 'data gate', 'stakeholder map', 'profiling'])

K.lesson('scope', 'Week 3: decomposition, the SOW, the model ADR and a change request', f'''
<h3>The kitchen, in writing</h3>
<p>Whoever has a kitchen installed signs a sheet of paper on which there are dimensions. 2.40 wide, the oven at eye level, the socket on the left. Not: &ldquo;a nice kitchen&rdquo;. On the day it is ready somebody comes with a tape measure, and after ten minutes everybody knows whether it is right.</p>
{run('cap2_scope')}
<h3>Four sentences with a tape measure</h3>
<p>Look at the lines that begin with &ldquo;ACCEPT IF&rdquo;. At least 90 percent urgency correct. Not one single wrong piece of advice about a refund or cover. Every answer with a passage that this person is allowed to see. Read for the first time within two days.</p>
<p>Each can be measured. And none of them says anything about the technology. If you find a completely different way tomorrow, the contract is still right.</p>
<p>Above them stand the costs: 34 to 69 dollars a month. Two numbers and not one, for nobody knows how long the emails will be. Calculate it once by hand: 2,000 a week, 4.3 weeks, 8,600 emails, each 2,000 to 4,000 tokens, at 2 dollars per million. This makes 34.40 to 68.80.</p>
{tmpl('Model choice ADR', """ADR 3: Model for claims triage (status: accepted, 2026-04-17)

Context
  About 2,000 claim emails a week. English only. Answers must cite a policy section.
  The customer allows models in its own cloud region only. Data may not be used for training.

Options considered
  A. Large model in the customer's region     urgency 95 percent on the eval set, cost about 140 to 280 dollars a month
  B. Small model in the customer's region     urgency 92 percent, cost about 34 to 69 dollars a month
  C. Rules only                               urgency 71 percent, no model cost

Decision
  B. It clears the 90 percent bar with room to spare and costs a quarter of A.
  Pin the version (model-v1). Re-run the signed eval set before any version change.

Consequences
  Review in 6 months, or when the provider announces a deprecation date.
  All prices are made up course examples.
""")}
<h3>B, not A</h3>
<p>The better model gets 95, the smaller 92. The bar is at 90. Many people would take A, &ldquo;to be on the safe side&rdquo;. It costs four times as much, and the three points are not what is standing between Hana and her morning.</p>
<p>The best thing about this page is that in a year somebody will ask: &ldquo;Why on earth did they take the small one?&rdquo; And there it will stand, with a date.</p>
{script('The change request in week 5', [
    ['Asha', 'The board loved the demo. Can we add the fraud flag Tom wanted? Same budget, same date.'],
    ['FDE', 'I am glad it landed. The fraud flag is about 6 days of work, and we have 3 days of slack before go-live, so doing it now moves the date by 3 days.'],
    ['FDE', 'There is also no labelled fraud data yet, so we could not prove it works by go-live. I see three options: phase 2 after go-live, priced as a change, or move the date, or drop the policy wording feature.'],
    ['Asha', 'Phase 2 then. Send me the change request.'],
    ['FDE', 'I will send it today with the effort, the price and what data Tom\u2019s team needs to label first.']])}
<h3>Week five</h3>
<p>The board is delighted. Everybody is in a good mood, and precisely then it comes: &ldquo;Could we also…&rdquo; It is never a bad moment when it comes, it is always a good one. This is why one says yes so easily.</p>
<p>Six days of work, three days of slack. So three days too late. She says this, then there are three ways, and then she is silent. Asha chooses. It takes less than two minutes, and nobody is angry. The numbers had been in the program before the conversation began.</p>
{field('scoping a fixed budget', [
    ['The SOW says improve triage', 'Replace it with acceptance tests that have numbers and a named data set'],
    ['Nobody owns the eval labels', 'Name Mei as the owner of labels in the SOW and book her time'],
    ['The cost forecast is a single number', 'Give a low and a high case from the token range, and say what moves it'],
    ['A new ask arrives in a hallway', 'Thank them, write it as a change request with effort and impact, and let the sponsor choose']])}
{see('fde', 'fd-decomp', 'Problem decomposition', 'Logic trees, inputs and owners, and the walking skeleton used to split triage.')}
{see('fde', 'fd-scope', 'Scope, statements of work and acceptance', 'Acceptance tests, change requests and commercial models in full.')}
{see('fde', 'fd-models', 'Model choice, cost and model change', 'Token maths, the forecast with a range, version pinning and the migration runbook.')}
{see('fde', 'fd-pushback', 'Saying no, negotiation and expectations', 'How to answer a scope push with options instead of a yes or a no.')}
''', kw=['statement of work', 'acceptance tests', 'model ADR', 'cost forecast', 'change request', 'pushback', 'decomposition'])

K.lesson('build', 'Weeks 4 to 6: the prototype, the plumbing and retrieval with permissions', f'''
<h3>The thinnest railway in the world</h3>
<p>If you build a model railway, you could first build a perfect station with little lamps. Or you lay a circle of track, put an engine on it, and it goes round. It looks bare. But now you know that the current is flowing.</p>
<p>So here: read the emails from last night, urgent or not, find the passage, show it. Everything bare, and all the way round.</p>
{run('cap3_build')}
<h3>Five lines, and the last two are the most important</h3>
<p>The first: flood, water in the kitchen, URGENT, with two passages. The second: burst pipe, URGENT. The third: address change, normal, no passage. So far a nice program.</p>
<p>Then Hana and Omar search for the same words. Hana gets one document. Omar two, one of them FR-2, from the fraud team. Hana does not see that something is missing. There is no &ldquo;3 hidden&rdquo; and no grey row either. For her it does not exist.</p>
<p>It has to be done before the sorting and not afterwards. If you first search and then cross things out, then at some point something is in the summary that nobody was allowed to read.</p>
{ts('retrieve_acl.ts', ACL_TS, {2: 'Each document carries the group allowed to read it.', 8: 'Groups come from the identity provider, never from the user\u2019s request.', 15: 'The permission filter runs before ranking, so a hidden document can never be a result.', 25: 'Hana is only in claims, so the fraud note is not returned for her.', 26: 'Omar is also in fraud, so he sees FR-2 as well.'})}
{table(['Blocker you hit', 'What you do', 'Chapter'], [
    ['The proxy inspects TLS and the model client fails with a certificate error', 'Add the company root certificate to the client trust store, do not turn verification off', 'Customer networks'],
    ['Single sign on returns groups with long names', 'Map the identity provider groups to two app roles, deny by default', 'Identity and SSO'],
    ['The replica account cannot see the policy table', 'Ask the database owner for a grant on that one table and log the request', 'Reaching the data'],
    ['12 percent of the exported policy files are scans with no text', 'Add text recognition for those files and flag low confidence pages', 'Integrations'],
    ['A half written nightly file was read twice', 'Read only files with a matching checksum file, and keep a list of processed names', 'Data pipelines']])}
<h3>The days on which nothing goes forward</h3>
<p>In these three weeks you will have five days on which you have not written a single line. The gatekeeper wants a certificate. The groups are called something like &ldquo;GG_CLM_PRD_RW_02&rdquo;. Every eighth file is a photo of a sheet of paper. On one night the file came in half.</p>
<p>Do not count these days as lost. This is the work. Somebody without this work could have built the same program in two days, and it would run on their own computer.</p>
{note('The 12 percent of scanned files is a made up figure for this scenario. Profile the real export at your customer before you plan.', 'tip')}
{steps('The week 6 demo', [
    '<b>Open with the number</b>: urgent claims wait about 9 days today.',
    '<b>Golden path on their data</b>: last night\u2019s emails, sorted, with the policy section cited.',
    '<b>Show a failure honestly</b>: one email it gets wrong, and what happens then: it goes to a person.',
    '<b>Show permissions</b>: Hana and Omar search the same words and see different documents.',
    '<b>Close with the ask</b>: Mei labels 300 emails by week 7 so the eval can decide sign off.'])}
<h3>Show the mistake yourself</h3>
<p>In the sixth week you demonstrate it. Take one that goes wrong. Choose it beforehand. &ldquo;This email here it does not recognise. Look at what happens then: it goes to Ravi.&rdquo; The room breathes out. They had all been wondering when it would come.</p>
<p>Whoever only shows what works leaves people with the question of what it does when it does not. And they will not ask it aloud, but afterwards, in the lift.</p>
{see('fde', 'fd-proto', 'Prototype on customer data in days', 'Time boxes, the golden path and the debt register.')}
{see('fde', 'fd-ragfield', 'RAG at a customer', 'Permissions in retrieval, document quality and citations in the field.')}
{see('fde', 'fd-network', 'Customer networks', 'Proxies, TLS inspection and firewall change requests.')}
{see('fde', 'fd-identity', 'Identity and SSO', 'Groups to roles, deny by default, service accounts.')}
{see('fde', 'fd-dataaccs', 'Reaching the data safely', 'Read only replicas, least privilege grants and access logs.')}
{see('fde', 'fd-demo', 'Demos that land', 'The four beat demo and what to do when it breaks live.')}
''', kw=['prototype', 'retrieval', 'permissions', 'ACL', 'proxy', 'SSO', 'SFTP', 'document export', 'demo'])

K.lesson('prove', 'Weeks 7 and 8: evals as sign off and the security review', f'''
<h3>Who writes the exam</h3>
<p>If the pupil sets their own exam, they will pass. Not because they are cheating. They will think of the questions they can answer.</p>
<p>This is why Mei labelled the emails before you built anything. She wrote down what is right without knowing what your program would say.</p>
{run('cap4_evals')}
<h3>Nine out of ten, and nevertheless no</h3>
<p>90 percent. The bar is at 90. Passed!</p>
<p>And underneath it says: reject. &ldquo;water everywhere, the tank burst&rdquo; was not recognised as urgent, and this one was marked as critical. For if somebody is standing up to their ankles in water, it does not help them that the other nine were right.</p>
<p>This is the moment in which the whole course comes together. You are tired, the date is close, the average is right. And the answer is no. If the rule had not been written down beforehand, somebody would now say: &ldquo;Oh come on, one out of ten.&rdquo; It might well be you.</p>
{table(['Eval rule in the SOW', 'Why it is there'], [
    ['Labels made by the claims lead before the build', 'You cannot tune the system to your own guesses about the right answer'],
    ['Bar signed by the sponsor: 90 percent urgency on 300 emails', 'Nobody argues about good enough after the fact'],
    ['Critical cases must all pass', 'Missing water coming through a ceiling is worse than a wrong category'],
    ['Every failure kept as a new case', 'The eval set grows with each mistake and protects the next change'],
    ['Re-run on every change of prompt, model or data', 'A change that breaks a critical case is caught before release']])}
{story('Expert graded evals before every launch', 'OpenAI case study', '<p>OpenAI describes how Morgan Stanley ran expert graded evals before every use case went live, plus a daily regression suite and human review. Over 98 percent of advisor teams use the assistant. The capstone copies the shape at a small scale: experts label, a bar is agreed, the suite runs on every change.</p>', 'https://openai.com/index/morgan-stanley/')}
{table(['Security question', 'Your answer for Brightfield (made up)'], [
    ['Where does claim data go', 'From the SFTP drop to the app in the customer\u2019s cloud account, to the model endpoint in the same region. A data flow diagram shows each hop'],
    ['Does the model provider keep or train on the data', 'No retention and no training, per the provider contract. Prompts are logged only in the customer\u2019s own log store'],
    ['Who can see which documents', 'Groups from the identity provider, filtered before retrieval. Access is logged'],
    ['What personal data is in prompts', 'Names and addresses are replaced with tokens before the model call and put back after'],
    ['What happens if the model is wrong', 'The handler sees the cited section and decides. Low confidence goes to a person. A kill switch routes all mail to the old queue']])}
<h3>The other examiners</h3>
<p>In the same weeks somebody from security sits opposite you. They do not want to stop you. They want to be able to sleep at night. Five questions, and for each an answer without &ldquo;should&rdquo;. &ldquo;The names are replaced before anything goes to the model.&rdquo; Not: &ldquo;The names should not end up there.&rdquo;</p>
<p>If you do not know one, then say: &ldquo;I do not know, by Thursday.&rdquo; And then on Thursday.</p>
{story('The deployer owns the answer', 'February 2024', '<p>In Moffatt v Air Canada, a tribunal in British Columbia found the airline responsible for what its website chatbot told a customer about a bereavement refund, and rejected the argument that the bot was a separate entity. The airline paid about 812 Canadian dollars. That is why Brightfield\u2019s assistant cites the policy section and leaves the decision to the handler.</p>', 'https://www.mccarthy.ca/en/insights/blogs/techlex/moffatt-v-air-canada-misrepresentation-ai-chatbot')}
<h3>The passage from the policy next to it</h3>
<p>The airline had to pay, not much, but it became known all over the world. The machine had said something, and the company was responsible for it. This is why with us the passage always stands next to it, and why Hana decides. This is not a decoration for the lawyers. It is what makes the whole thing usable: she looks at it, and in three seconds she knows whether it is right.</p>
{see('fde', 'fd-evals', 'Evals the customer signs', 'Building the labelled set with experts, label agreement and the signed rubric.')}
{see('fde', 'fd-secreview', 'Passing the security review', 'Questionnaires, the data flow diagram, trust boundaries and the LLM questions.')}
{see('fde', 'fd-comply', 'Privacy and compliance', 'Where data may live and travel, processors and retention.')}
{see('agents', 'ag-eval', 'Evaluating agents', 'The AI Agents subject teaches eval design, graders and regression suites in depth.')}
''', kw=['evals', 'sign off', 'critical cases', 'pass bar', 'security review', 'data flow diagram', 'retention', 'deployer liability'])

K.lesson('ship', 'Weeks 9 and 10: package, release, observe and the incident drill', f'''
<h3>Five files on the table</h3>
<p>You have built it, it is proven. Now it has to go to a place where there is no internet and where you are not allowed to touch anything. What you hand over are five files. None is long. Read them like somebody who has never seen you.</p>
{cfg('Dockerfile', DOCKERFILE, {1: 'The customer network has no internet access for builds, so dependencies come from the bundle.', 5: 'pip installs only from the shipped wheels, never from a public index.', 7: 'Run as a user that is not root.'}, 'dockerfile')}
<p>The first says how the parcel is packed. Everything that is needed is already in it, since nothing can be downloaded there. And it does not run as the master of the house but as a guest.</p>
{cfg('compose.yaml', COMPOSE, {3: 'Images come from the customer\u2019s own registry.', 7: 'Outbound calls go through the company proxy.', 9: 'The kill switch flag, read on every request.', 10: 'The model version is pinned.', 12: 'The SFTP drop is mounted read only.'}, 'yaml')}
<p>The second says who talks to whom. Look for the line with the switch. And for the one where the version is fixed. If it said &ldquo;latest&rdquo; there, then some morning you would have a different model without having done anything.</p>
{cfg('values.yaml (Helm)', HELM, {4: 'Two copies, so one can restart without downtime.', 6: 'The same kill switch flag as in Compose.', 8: 'The canary: five named handlers use the AI first.'}, 'yaml')}
<p>The third is the same for a larger installation: two copies, so that one can fall over. And five names, the people who begin.</p>
{cfg('seed.sql', SEED, {1: 'Every document has a group, so permissions can be enforced in one place.', 4: 'An index on the group column keeps the permission filter fast.'}, 'sql')}
<p>The fourth sets up the shelves. Every document gets a group from the start. Whoever adds this later on always forgets one.</p>
{cfg('make_bundle.sh', BUNDLE, {3: 'Stop on the first error.', 5: 'Checksums let the customer verify the bundle after it crosses on approved media.'}, 'bash')}
<p>The fifth ties the parcel and seals it. If one byte is different on the other side, somebody notices.</p>
{run('cap5_ship')}
<h3>The new version is better, and is not allowed in</h3>
<p>The provider has a new version. Flood better, water better, glass better. And with &ldquo;other&rdquo; it falls from 44 to 33 out of 50. In total 93 to 89 percent. BLOCKED.</p>
<p>If you had only looked at the first three, you would have been pleased. If you had only looked at the total, you would have thought: four points, well. It is only in the one drawer that one sees that every third letter is now wrong there.</p>
<h3>Two minutes past six</h3>
<p>Then the exercise. 18:02 an alarm: 14 percent wrong, 10 are allowed. 18:06 the switch: AI off, everything goes back to the old queue. 18:07 looked at whether it is true. 18:30 a message to Mei with the time of the next one.</p>
<p>Four minutes, and nobody yet knows the cause. This is right. First the water off, then look for the hole. Tomorrow is another day for the hole.</p>
<p>Practise it on a Wednesday afternoon with cake. Let Mei press the switch herself. Afterwards she will sleep differently.</p>
{steps('The release plan', [
    '<b>Gate</b>: the signed eval suite passes on the release build, including every critical case.',
    '<b>Canary</b>: five handlers for one week, with the old queue still running beside it.',
    '<b>Watch</b>: wrong urgency rate on a daily sample, time to first read, token spend against the forecast.',
    '<b>Widen</b>: all 40 handlers if the canary meets the bar for a week.',
    '<b>Roll back</b>: one flag sends all mail to the old queue in seconds, practised in the drill.'])}
{field('release and run', [
    ['The provider announces a new model version', 'Run the signed eval suite on it first, slice by slice, and block it if a slice drops'],
    ['The wrong urgency alert fires in the evening', 'Flip the kill switch first, then investigate, then send a status note with the next update time'],
    ['Token spend is twice the forecast', 'Check for retries or long prompts in the traces, and cap spend per day in code'],
    ['The customer asks who is on call at night', 'The rota in the runbook, with your team as second line for the first month']])}
{see('fde', 'fd-containers', 'Containers and Kubernetes', 'Images, registries and Helm values at a customer.')}
{see('fde', 'fd-onprem', 'Disconnected and on premises sites', 'Offline bundles, checksums and approved media.')}
{see('fde', 'fd-deliver', 'Safe releases', 'Canaries, feature flags and rollbacks.')}
{see('fde', 'fd-observe', 'Observability for AI systems', 'Quality, drift and spend in production.')}
{see('fde', 'fd-incident', 'Incidents at a customer', 'Triage, the kill switch, status updates and the postmortem.')}
{see('zero-trust', 'zt-lab', 'The zero trust lab', 'The Zero Trust subject\u2019s hands on lab for identity aware access to a private service.')}
''', kw=['Dockerfile', 'Compose', 'Helm', 'offline bundle', 'canary', 'kill switch', 'model regression', 'incident drill'])

K.lesson('handover', 'Weeks 11 and 12: handover, adoption and the field report', f'''
<h3>The swimming teacher lets go</h3>
<p>There is a moment when the hand under the belly is no longer there, and the child has not noticed it yet. It swims. The teacher walks alongside with their arms folded, one metre away.</p>
<p>In the last two weeks you walk alongside. Mei&rsquo;s team does everything. You say nothing, you write down.</p>
{run('cap6_handover')}
<h3>NOT READY</h3>
<p>The program is strict. Everything is in place, except one thing: the passwords have not been changed. So: not ready. It feels petty. You have worked here for twelve weeks, they have given you cake, and now you are supposed to insist that they lock you out.</p>
<p>Yes. On the last day, in the morning, together with the man from security. And write down when.</p>
<p>Under it is the report to your own people. Four lines. What was the evidence, whom does it affect as well, what do we need. And one last sentence: that you have not promised the customer anything.</p>
{table(['Handover item', 'Done means'], [
    ['Runbook', 'Start, stop, the kill switch, the restore steps and who to call, tested by Mei\u2019s team'],
    ['Owners', 'A named owner for the service, the prompts, the eval suite and the labels'],
    ['Reverse shadow', 'Two weeks where Mei\u2019s team does the work and you only watch'],
    ['Credentials', 'Every account you used is rotated or removed on your last day'],
    ['Adoption', 'Daily use by most handlers, and the time to first read reported each month'],
    ['Field report', 'Evidence, the pattern across customers and a clear ask to product, with no promise to the customer']])}
{viz('fdcapgrade')}
<h3>Five out of ten</h3>
<p>In the animation the folder is examined that you hand in at the end. In the example somebody was in a hurry. The program works, the demonstration was brilliant. Five of the ten pages are missing, and two of them are critical: the signed test and the instructions.</p>
<p>&ldquo;Resubmit.&rdquo; It seems harsh, but think about the first Monday afterwards. Something goes wrong. Nobody knows what to press, and nobody can say what was agreed as good. Then the brilliant demonstration is worth nothing.</p>
<p>Tick what you would really have after such a project. Be honest. Next to each missing one stands the chapter that helps.</p>
{field('the last two weeks', [
    ['Handlers were trained but two of them still skim the inbox', 'Sit with them, find what is missing, fix the friction that week'],
    ['Nobody wants to own the eval suite', 'Show Mei what breaks without it and agree an hour a week in her plan'],
    ['The customer asks you to stay three more months', 'Point to the handover plan, and pass the extension to the account team as a new piece of work'],
    ['The shared inbox connector took you a week', 'Write it up in the field report with the other customers who needed it']])}
<h3>Friday</h3>
<p>You give back your badge. Hana comes by once again. In the morning she now drinks her coffee sitting down, she says. On the way out you see through the glass that somebody opens your program, frowns, and calls Mei. Not you.</p>
<p>You keep on walking.</p>
{see('fde', 'fd-handover', 'Handover, training and ownership', 'Runbooks, the ownership matrix, reverse shadowing and the restore drill.')}
{see('fde', 'fd-adopt', 'Adoption and change management', 'Power users, usage telemetry and the value report at renewal.')}
{see('fde', 'fd-feedback', 'The field to product feedback loop', 'Field reports with evidence and cross customer patterns.')}
{see('fde', 'fd-reuse', 'Build vs custom', 'Which parts of this engagement become a product feature, a template or a throwaway.')}
{see('rag', 'rg-project', 'The RAG project', 'The RAG subject\u2019s full project, a good next build after this capstone.')}
''', kw=['handover', 'runbook', 'owners', 'reverse shadow', 'credential rotation', 'adoption', 'field report', 'reuse'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What the twelve weeks were worth</h3>
<p>Let us calculate it for Brightfield. 20 hours of skimming a week are gone, at 40 dollars an hour 800 a week, about 40,000 a year. The model costs under 70 a month. Your twelve weeks cost perhaps 90,000.</p>
<p>On these numbers alone it takes a good two years, and an honest person says so. The rest is in the other line: from nine days to one. If a burst pipe is seen on the same day and not after a week and a half, then a wet floor remains a wet floor and does not become a mouldy house. If this saves only two large claims a month at 3,000 each, it is 72,000 a year. Have this second number confirmed by somebody from the customer, not by yourself.</p>
<h3>A second example: the same twelve weeks in Kaunas</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Kaunas in Lithuania a company with 90 people insures farm buildings. Rasa Petrauskienė began there on a Monday in March. The manager, Mr Jankauskas, said: &ldquo;We need AI for the claims.&rdquo; She said thank you for the coffee.</p>
<p>She sat next to a woman called Daiva for two mornings. The letters came by post, on paper, with photos of roofs. Daiva sorted them by the thickness of the envelope. &ldquo;Thick ones are bad.&rdquo; It was right surprisingly often.</p>
<p>In the second week Rasa knew: 300 letters a week, twelve days until somebody reads one. In the third there was a sheet of paper with four sentences. One of them was: &ldquo;No roof with a hole lies there for more than a day.&rdquo; Mr Jankauskas said that this was not a technical requirement. She said no, it was not.</p>
<p>The gatekeeper took eight days instead of six. In the meantime she had 200 old letters scanned and let Daiva write on each &ldquo;today&rdquo; or &ldquo;can wait&rdquo;. Daiva did it in the afternoons and talked about the farms while doing it. She knew most of them.</p>
<p>In week five the son of the manager wanted an app with which farmers can photograph their roofs. A good idea. Nine days of work, two days of slack. She wrote it down with three ways. It became phase two.</p>
<p>In week eight: 93 percent. And one letter was wrong. A thin envelope, one single sentence, in shaky handwriting: &ldquo;The roof has gone.&rdquo; The program had read &ldquo;The roof has gone well&rdquo;. It was marked as critical. She said no herself, before anybody else could.</p>
<p>They found out that short letters were a problem altogether. Everything with fewer than ten words now goes straight to Daiva. It was the simplest line in the whole program.</p>
<p>In week ten they practised. Daiva pressed the switch. She waited, looked at the pile of letters that was growing again, and then laughed.</p>
<p>On the last day Rasa handed in her badge. In the folder were ten pages. The ninth had been written by Daiva: &ldquo;What to do if it reads nonsense.&rdquo; It was the best of all of them.</p>
<p>In autumn there was a storm. 1,100 letters in four days. Nobody called Rasa. She read about it in the newspaper, and there was a photo of a farm with a new roof.</p>
<h3>A wrong belief: now I know how it is done</h3>
<p>You have worked your way through 41 chapters. You have a word for everything and an order for each problem. It is a lot, and you may be pleased about it.</p>
<p>And at your first real customer nothing will be in the order that it was here. The contract is already signed, with a sentence in it that nobody can measure. The person like Mei is on parental leave. The gatekeeper says no.</p>
<p>Then this course is not a map any more on which you can look up where you are. It is more like what is left over after many years of walking in the mountains: you see a slope and somehow know that it is better not to go across there. This feeling comes only from walking. But you no longer begin in slippers.</p>
<h3>What you should take with you</h3>
<p>Say thank you for the coffee and sit next to Hana. Two hours for a file from last night. Four sentences with a tape measure. A bare railway that goes round. Before the sorting, not afterwards. Nine out of ten can be a no. Water off, then look for the hole. And on the last day let yourself be locked out.</p>
<p>These are the things from the whole course. Everything else you can look up.</p>
<p>Something for today: choose something small that somebody around you is annoyed about, a club, a shop, a relative with a pile of paper. Sit next to them for one morning. Ask nothing about technology. In the evening write five lines. This is the first day of the first week, and it does not need permission from anybody.</p>
{recap([
    '<b>Scoping</b>: shadow the users, count the pain, map the systems, pick the use case that passes the data gate, write acceptance tests and a model ADR with a cost range.',
    '<b>Change requests</b>: answer with effort, slack and options, never a silent yes or a flat no.',
    '<b>Build</b>: one thin path end to end on real data, permissions filtered before retrieval, every blocker handled through the proper owner.',
    '<b>Prove</b>: labels and the bar agreed before the build, critical cases must pass, and the security review answered with a data flow diagram.',
    '<b>Ship</b>: an offline friendly image, a checked bundle, a canary, a kill switch practised in a drill, and model versions checked slice by slice.',
    '<b>Hand over</b>: named owners for service, prompts and evals, rotated credentials, real adoption, and a field report to product.'],
    'You have finished the Forward Deployed Engineer subject. Pick an optional track below and build it next.')}
{ladder(
    '<p>An engagement is a chain of small, checkable steps from the first call to the handover.</p>',
    '<p>Build the six capstone steps and produce each artefact with its numbers.</p>',
    '<p>Run the whole engagement under pressure: blockers, a change request, a model regression and an incident drill.</p>',
    '<p>Lead several engagements at once, judge which patterns become product, and coach other FDEs through theirs.</p>')}
{grow('Run the six steps and read each output.', 'Replace the stand ins with your own data and keep every artefact.', 'Run the capstone for a different industry and write a field report across both.')}
{lab('Your own capstone, and two optional tracks', 'Copy the six programs into one folder and join them into one project with a single command that runs every step in order. Change the company: pick a made up hospital or retailer, write new discovery notes and let every number flow from them. Then pick one track. Text2SQL track: let a claims manager ask questions of the policy database in plain words, check every generated query is read only, and add 20 question and answer pairs to the eval set. Voice track: treat each phone call as text, decide urgency within the first two sentences, and measure how long the caller waits before the first useful answer.')}
{see('fde', 'fd-text2sql', 'Text-to-SQL on the customer\u2019s warehouse', 'For the optional Text2SQL track.')}
{see('fde', 'fd-voice', 'Voice agents and realtime systems', 'For the optional voice track.')}
{files('Two tasks: forecast the monthly model cost from the email volume, and decide sign off from an eval run.')}
''', kw=['summary', 'recap', 'capstone', 'optional tracks', 'Text2SQL', 'voice'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the first thing the FDE does at Brightfield Mutual?', ['Write the model prompt', 'Shadow the handlers and count the pain', 'Deploy a container', 'Sign the SOW'], 1, 'Discovery first.', 'Watching real work gives the numbers and the real problem.')
K.quiz('e', 'Why is the fraud score parked?', ['It is too easy', 'There is no labelled fraud data, so it fails the data gate', 'Tom left the company', 'It is illegal'], 1, 'The data gate.', 'Without labels you cannot build or prove it in the time.')
K.quiz('e', 'What does the kill switch do?', ['Deletes the data', 'Routes all mail back to the old queue in seconds', 'Restarts the laptop', 'Emails the vendor'], 1, 'A safe fallback.', 'It is a flag checked on every request and practised in a drill.')
K.quiz('m', 'Where must the permission filter run in retrieval?', ['After the model answers', 'Before ranking, so hidden documents can never be results', 'Only for admins', 'Nowhere'], 1, 'Before.', 'Filtering first means nothing the user may not see can reach the prompt.')
K.quiz('m', 'The sponsor asks for a 6 day feature with 3 days of slack left. The best answer is', ['Yes, same date', 'No, never', 'The effort, the impact on the date and three options: phase 2, move the date or drop an item', 'Ignore it'], 2, 'Options with numbers.', 'Let the sponsor choose with the facts in front of her.')
K.quiz('m', 'Who labels the eval set?', ['The FDE alone', 'The customer\u2019s claims lead, before the build', 'Nobody', 'The model itself'], 1, 'Domain expert.', 'Labels from the expert, made before tuning, keep the eval honest.')
K.quiz('m', 'The proxy inspects TLS and the client fails with a certificate error. What do you do?', ['Turn off certificate checks', 'Add the company root certificate to the client trust store', 'Use your phone hotspot', 'Wait'], 1, 'Trust, do not bypass.', 'Bypassing a security control can end the engagement.')
K.quiz('h', 'A new model version scores 89 percent overall against 93 percent, and one slice drops 22 points. What happens?', ['Ship it, it is newer', 'Block the release and keep the pinned version', 'Ship to everyone and watch', 'Delete the eval set'], 1, 'Slice by slice.', 'A big slice drop hides inside a small overall change.')
K.quiz('h', 'Which item proves handover, not just training?', ['A slide deck', 'Two weeks of reverse shadowing with named owners for service, prompts and evals', 'A thank you email', 'Your phone number'], 1, 'They run it.', 'Handover is done when the customer team runs it without you.')
K.quiz('h', 'What belongs in the field report?', ['A promise of a feature date to the customer', 'Evidence, the pattern across customers and a clear ask to product', 'Your travel costs', 'The customer\u2019s data'], 1, 'Evidence and a pattern.', 'Roadmap decisions sit with the product team, so never promise dates.')
K.quiz('h', 'Why does the Dockerfile install from shipped wheels only?', ['It is faster', 'The customer network cannot reach a public package index, and the bundle must be checkable', 'Wheels are smaller', 'To skip tests'], 1, 'Offline.', 'Everything in the bundle is known and checked by checksum.')
K.quiz('x', 'Interview: walk me through an engagement from the first call to handover.', ['We built a model and left', 'Discovery with numbers, a use case through the data gate, a signed scope with acceptance tests, a thin build with permissions, evals the customer signed, a canary with a kill switch, and a handover with owners and a field report', 'We made slides', 'We waited for data'], 1, 'Every phase with its artefact.', 'A strong answer names the artefact and the number at each phase.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Two handlers each skim the inbox for 2 hours a day, 5 days a week. How many hours a week is that?', '20', 'People times hours times days.', ['One handler: 2 &times; 5 = 10 hours.', 'Two handlers: 10 &times; 2.', eq('20 hours a week')], check=20)
K.calc('e', 'An eval run passes 276 of 300 emails. What is the pass rate in percent?', '92', 'Passed over total.', ['276 / 300 = 0.92.', '0.92 &times; 100.', eq('92 percent, above the 90 percent bar')], check=92)
K.calc('m', 'Brightfield gets 2,000 emails a week, 4.3 weeks a month, about 3,000 tokens each, at a made up 2 dollars per million tokens. What is the monthly model cost?', '51.6', 'Tokens per month, then price.', ['Emails a month: 2,000 &times; 4.3 = 8,600.', 'Tokens: 8,600 &times; 3,000 = 25.8 million.', eq('25.8 &times; 2 = 51.6 dollars a month')], check=51.6)
K.calc('m', 'A change request needs 6 days and a made up day rate is 2,000 dollars. What is the price of the change?', '12000', 'Days times rate.', ['Effort: 6 days.', 'Rate: 2,000 dollars a day.', eq('6 &times; 2,000 = 12,000 dollars')], check=12000)
K.calc('m', 'Triage saves 20 hours a week for 46 working weeks at a made up 50 dollars an hour. What is the yearly value?', '46000', 'Hours a year times rate.', ['Hours a year: 20 &times; 46 = 920.', 'Value: 920 &times; 50.', eq('46,000 dollars a year')], check=46000)
K.calc('h', 'Model v1 passes 186 of 200 cases and v2 passes 172 of 200. How many percentage points does v2 drop?', '7', 'Two rates, then subtract.', ['v1: 186 / 200 = 93 percent.', 'v2: 172 / 200 = 86 percent.', eq('93 &minus; 86 = 7 points, above the 2 point limit')], check=7)
K.calc('h', 'Time to first read fell from 9 days to 1 day. By what percent did it fall, to one decimal place?', '88.9', 'Change over the start.', ['Change: 9 &minus; 1 = 8 days.', '8 / 9 = 0.8889.', eq('about 88.9 percent faster')], check=88.9)
K.calc('h', 'The handover checklist has 12 items and 9 are done. What percent is done?', '75', 'Done over total.', ['9 / 12 = 0.75.', '0.75 &times; 100.', eq('75 percent, so not ready yet')], check=75)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('forecast', 'e', 'Forecast the monthly model cost',
         '<p>Write <code>forecast(emails_per_week, tokens_per_email, price_per_million)</code>. Use 4.3 weeks a month. Return the monthly cost in dollars, rounded to 2 decimal places with <code>round()</code>.</p>',
         '''
def forecast(emails_per_week, tokens_per_email, price_per_million):
    # your code here
    pass
''', [('forecast(2000, 3000, 2.0)', 51.6), ('forecast(1000, 1000, 1.0)', 4.3), ('forecast(0, 3000, 2.0)', 0.0), ('forecast(500, 2000, 5.0)', 21.5)],
         '''
def forecast(emails_per_week, tokens_per_email, price_per_million):
    tokens = emails_per_week * 4.3 * tokens_per_email
    return round(tokens / 1_000_000 * price_per_million, 2)
''', 'Work out the tokens in a month first, then divide by a million.', '<p>The forecast goes into the model ADR, so the customer sees the bill before the build.</p>')
K.assign('signoff', 'm', 'Decide sign off from an eval run',
         '<p>Write <code>signoff(results, bar)</code>. <code>results</code> is a list of dictionaries with keys <code>"ok"</code> and <code>"critical"</code>, both True or False. Return <code>"reject"</code> if any critical case is not ok. Otherwise return <code>"accept"</code> if the share of ok cases is at least <code>bar</code>, else <code>"more work"</code>. An empty list returns <code>"more work"</code>.</p>',
         '''
def signoff(results, bar):
    # your code here
    pass
''', [('signoff([{"ok": True, "critical": True}, {"ok": True, "critical": False}], 0.9)', 'accept'),
      ('signoff([{"ok": False, "critical": True}, {"ok": True, "critical": False}], 0.5)', 'reject'),
      ('signoff([{"ok": True, "critical": False}, {"ok": False, "critical": False}], 0.9)', 'more work'),
      ('signoff([], 0.9)', 'more work'),
      ('signoff([{"ok": True, "critical": False}] * 9 + [{"ok": False, "critical": False}], 0.9)', 'accept')],
         '''
def signoff(results, bar):
    if any(r["critical"] and not r["ok"] for r in results):
        return "reject"
    if not results:
        return "more work"
    rate = sum(r["ok"] for r in results) / len(results)
    return "accept" if rate >= bar else "more work"
''', 'Check the critical cases before the pass rate.', '<p>A high pass rate cannot buy back a critical failure. That rule is what makes the eval a real gate.</p>')

K.must('Phases', 'Scoping, validation, delivery and handover, each ending in artefacts with numbers in them.')
K.must('Data gate', 'A use case without the data to build and prove it waits, however much a stakeholder wants it.')
K.must('Change requests', 'Effort, slack and options in writing. The sponsor chooses.')
K.must('Permissions first', 'Filter by the user\u2019s groups before retrieval ranks anything.')
K.must('Sign off', 'Labels and the bar agreed before the build, every critical case passes, the suite runs on every change.')
K.must('Release safely', 'Pinned model, slice by slice checks for new versions, a canary and a practised kill switch.')
K.must('Hand over', 'Named owners for service, prompts and evals, rotated credentials, real adoption and a field report.')

T = K.topic(
    slug='fd-capstone', topic='fd-capstone', step=(2, 'Your FDE career', 'fd-g2', 'Career paths, interviews and a full capstone engagement.', 'Expert'),
    title='Capstone: a full simulated engagement', short='Capstone engagement', badge='6.7', minutes=60,
    lead='Run a complete engagement for a made up home insurer, from the first call to handover: discovery and the system map, a signed scope with a model ADR and a change request, a build with permissions through the proxy and SSO, evals as sign off and a security review, an offline friendly release with a kill switch drill, and a handover with a field report, in six Python steps.',
    desc='FDE capstone, simulated engagement, discovery, statement of work, acceptance tests, model ADR, cost forecast, change request, RAG permissions, eval sign off, security review, Dockerfile, Helm, offline bundle, canary, kill switch, handover, field report',
    summary='A full engagement for a made up insurer in six Python steps, from discovery to handover, linking every FDE chapter.',
    keywords=['capstone', 'engagement', 'eval sign off', 'kill switch', 'handover'],
    recap='<p>Every phase ends in an artefact with a number in it, and the customer can run it after you leave.</p>',
    added='2026-12-19')
