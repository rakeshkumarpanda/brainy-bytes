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
{talk('This last chapter is a full engagement from the first call to the day you hand over, for a made up company. A learner driver does not pass by reciting the highway code. The examiner watches what they do on a real road. The capstone works the same way. You will meet the people, hit the blockers every customer has, and build a working system in six Python steps. At each stage you produce the artefact a real FDE would leave behind, and each one links back to the chapter that teaches it.')}
{scene('Brightfield Mutual, a made up home insurer', '<p>Brightfield Mutual has 600 staff and a claims team of 40 handlers. About 2,000 claim emails arrive in one shared inbox every week, and urgent claims, such as water coming through a ceiling, wait for days because nobody sees them. The sponsor is the head of claims, Asha. The claims team lead is Mei. Two handlers, Hana and Ravi, skim the inbox every morning. Tom from finance wants a fraud score. Omar works in the fraud team. You are the FDE, paired with a deployment strategist, for 12 weeks.</p>')}
{table(['System', 'What it is at Brightfield', 'The FDE chapter that covers it'], [
    ['Egress proxy', 'Every outbound call goes through a proxy that inspects TLS. New destinations need a firewall change', 'Customer networks'],
    ['Single sign on', 'The company identity provider. Roles come from groups such as claims and fraud', 'Identity and SSO'],
    ['Policy database', 'A SQL database holding policies. Only a read only replica may be used', 'Reaching the data'],
    ['Document export', 'A nightly export of policy wording as files, some of them scanned', 'Integrations'],
    ['SFTP drop', 'The email archive lands in an SFTP folder every night', 'Data pipelines']])}
{table(['Phase (after the OpenAI FDE shape)', 'Weeks', 'Artefacts you hand in'], [
    ['Scoping', '1 to 3', 'Discovery notes, a system and data map, the use case with a business case, a statement of work with acceptance tests, a model choice ADR with a cost forecast'],
    ['Validation', '4 to 8', 'A prototype on real data, a demo, retrieval with permissions, an eval report signed by the customer, security answers with a data flow diagram'],
    ['Delivery and handover', '9 to 12', 'A container image and offline bundle, a canary release with a kill switch, an incident drill, a runbook, a handover plan and a field report']])}
{note('The three phases follow how Colin Jarvis describes FDE work at OpenAI in The Pragmatic Engineer: scoping with days onsite, validation with evals labelled by users, and delivery of the smallest end to end unit. Brightfield Mutual and everyone in it are made up.', 'tip')}
{viz('fdcapsim')}
{see('fde', 'fd-engage', 'The engagement life cycle', 'The phases, gates and the autonomy ladder that this capstone walks through end to end.')}
''', kw=['capstone', 'simulated engagement', 'made up insurer', 'artefacts', 'phases', 'scoping', 'validation', 'delivery'])

K.lesson('discover', 'Weeks 1 and 2: discovery, the system map and the use case', f'''
{talk('On the first Monday Asha says, we need AI for claims. That is not a problem yet, it is a wish. So you do what a good detective does: you watch, you ask about real events and you count. You sit with Hana and Ravi for two mornings and see them skim subject lines for two hours each. Mei tells you about the flood claim that waited 11 days. Tom asks for a fraud score. By Friday you have numbers, a map of the systems and a short list of use cases, and you can say which one to do first and why.')}
{run('cap1_discover')}
{steps('What you hand in at the end of week 2', [
    '<b>Discovery notes</b>: who you met, what you saw, the pains in their words, with the numbers.',
    '<b>System and data map</b>: the inbox, the SFTP drop, the policy database, the document export, the proxy and the identity provider, with an owner for each.',
    '<b>Baseline</b>: about 9 days to first read, 2 handlers spending 2 hours a day skimming, 20 hours a week.',
    '<b>Use case choice</b>: inbox triage first, policy wording second, fraud score parked because there is no labelled fraud data.',
    '<b>Stakeholder map</b>: Asha decides, Mei owns the process, Hana and Ravi are the users, the head of IT security approves access.'])}
{field('the first two weeks', [
    ['Tom keeps pushing the fraud score', 'Write it down, show the data gate it fails, and offer it as a later phase'],
    ['The SFTP drop has no documentation', 'Ask for one night\u2019s file, profile it, and write down the format and the owner'],
    ['The policy database admin offers you his admin login', 'Decline politely and ask for a read only account on the replica'],
    ['The proxy blocks the model endpoint', 'File the firewall change on day one and build against sample data while you wait']])}
{story('Test on real data before you trust it', '2013', '<p>Vinoo Ganesh tells how a Palantir system at a bank met blank timestamps that defaulted to 1970. That created about 2.3 million keyspaces, the system ran out of memory, and a restart would have needed about 14 terabytes of RAM. Nobody had tested on real production data. In the capstone you profile the SFTP drop and the document export in week 1 for exactly this reason.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
{see('fde', 'fd-discover', 'Discovery and shadowing', 'How to run the interviews and the shadowing days behind these notes.')}
{see('fde', 'fd-sysmap', 'Mapping systems and data', 'How to draw the system and data map and profile the data before go-live.')}
{see('fde', 'fd-usecase', 'Choosing a use case worth doing', 'The value and feasibility matrix, the data gate and the business case.')}
''', kw=['discovery', 'baseline', 'system map', 'use case', 'data gate', 'stakeholder map', 'profiling'])

K.lesson('scope', 'Week 3: decomposition, the SOW, the model ADR and a change request', f'''
{talk('Now you turn the chosen use case into a promise both sides can check, like a building plan signed before anyone pours concrete. You split triage into parts: read the email, decide urgency and category, find the policy section, show it to the handler. You write what done means as tests in the statement of work. You pick a model and write down why, with a monthly cost. Two weeks later the sponsor asks for one more thing inside the same budget, and you handle it with numbers, not with a yes or a no.')}
{run('cap2_scope')}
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
{script('The change request in week 5', [
    ['Asha', 'The board loved the demo. Can we add the fraud flag Tom wanted? Same budget, same date.'],
    ['FDE', 'I am glad it landed. The fraud flag is about 6 days of work, and we have 3 days of slack before go-live, so doing it now moves the date by 3 days.'],
    ['FDE', 'There is also no labelled fraud data yet, so we could not prove it works by go-live. I see three options: phase 2 after go-live, priced as a change, or move the date, or drop the policy wording feature.'],
    ['Asha', 'Phase 2 then. Send me the change request.'],
    ['FDE', 'I will send it today with the effort, the price and what data Tom\u2019s team needs to label first.']])}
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
{talk('Now you build. The first version is small: it reads last night\u2019s emails from the SFTP drop, decides which ones are urgent, finds the matching policy section and shows it to the handler. Like a model railway, it has every piece from start to finish, even if each piece is plain. The rule you never break: a handler must only see documents their groups allow. The fraud team\u2019s notes must never appear for a claims handler, even inside an AI answer.')}
{run('cap3_build')}
{ts('retrieve_acl.ts', ACL_TS, {2: 'Each document carries the group allowed to read it.', 8: 'Groups come from the identity provider, never from the user\u2019s request.', 15: 'The permission filter runs before ranking, so a hidden document can never be a result.', 25: 'Hana is only in claims, so the fraud note is not returned for her.', 26: 'Omar is also in fraud, so he sees FR-2 as well.'})}
{table(['Blocker you hit', 'What you do', 'Chapter'], [
    ['The proxy inspects TLS and the model client fails with a certificate error', 'Add the company root certificate to the client trust store, do not turn verification off', 'Customer networks'],
    ['Single sign on returns groups with long names', 'Map the identity provider groups to two app roles, deny by default', 'Identity and SSO'],
    ['The replica account cannot see the policy table', 'Ask the database owner for a grant on that one table and log the request', 'Reaching the data'],
    ['12 percent of the exported policy files are scans with no text', 'Add text recognition for those files and flag low confidence pages', 'Integrations'],
    ['A half written nightly file was read twice', 'Read only files with a matching checksum file, and keep a list of processed names', 'Data pipelines']])}
{note('The 12 percent of scanned files is a made up figure for this scenario. Profile the real export at your customer before you plan.', 'tip')}
{steps('The week 6 demo', [
    '<b>Open with the number</b>: urgent claims wait about 9 days today.',
    '<b>Golden path on their data</b>: last night\u2019s emails, sorted, with the policy section cited.',
    '<b>Show a failure honestly</b>: one email it gets wrong, and what happens then: it goes to a person.',
    '<b>Show permissions</b>: Hana and Omar search the same words and see different documents.',
    '<b>Close with the ask</b>: Mei labels 300 emails by week 7 so the eval can decide sign off.'])}
{see('fde', 'fd-proto', 'Prototype on customer data in days', 'Time boxes, the golden path and the debt register.')}
{see('fde', 'fd-ragfield', 'RAG at a customer', 'Permissions in retrieval, document quality and citations in the field.')}
{see('fde', 'fd-network', 'Customer networks', 'Proxies, TLS inspection and firewall change requests.')}
{see('fde', 'fd-identity', 'Identity and SSO', 'Groups to roles, deny by default, service accounts.')}
{see('fde', 'fd-dataaccs', 'Reaching the data safely', 'Read only replicas, least privilege grants and access logs.')}
{see('fde', 'fd-demo', 'Demos that land', 'The four beat demo and what to do when it breaks live.')}
''', kw=['prototype', 'retrieval', 'permissions', 'ACL', 'proxy', 'SSO', 'SFTP', 'document export', 'demo'])

K.lesson('prove', 'Weeks 7 and 8: evals as sign off and the security review', f'''
{talk('A school does not let a pupil pass because the teacher liked one essay. There is an exam, the marking scheme is agreed before the exam, and the pass mark is written down. Sign off works the same way. Mei labelled the emails before you tuned anything, Asha signed the pass bar, and now the eval run decides. In the same weeks the security team reviews the system: where data goes, who can see it, what the model provider keeps. Both must pass before any handler uses it for real.')}
{run('cap4_evals')}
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
{story('The deployer owns the answer', 'February 2024', '<p>In Moffatt v Air Canada, a tribunal in British Columbia found the airline responsible for what its website chatbot told a customer about a bereavement refund, and rejected the argument that the bot was a separate entity. The airline paid about 812 Canadian dollars. That is why Brightfield\u2019s assistant cites the policy section and leaves the decision to the handler.</p>', 'https://www.mccarthy.ca/en/insights/blogs/techlex/moffatt-v-air-canada-misrepresentation-ai-chatbot')}
{see('fde', 'fd-evals', 'Evals the customer signs', 'Building the labelled set with experts, label agreement and the signed rubric.')}
{see('fde', 'fd-secreview', 'Passing the security review', 'Questionnaires, the data flow diagram, trust boundaries and the LLM questions.')}
{see('fde', 'fd-comply', 'Privacy and compliance', 'Where data may live and travel, processors and retention.')}
{see('agents', 'ag-eval', 'Evaluating agents', 'The AI Agents subject teaches eval design, graders and regression suites in depth.')}
''', kw=['evals', 'sign off', 'critical cases', 'pass bar', 'security review', 'data flow diagram', 'retention', 'deployer liability'])

K.lesson('ship', 'Weeks 9 and 10: package, release, observe and the incident drill', f'''
{talk('Shipping is like opening a new bridge. You do not send every car across on the first morning. You check the load, open one lane for a few cars, watch closely and keep a way to close it in seconds. At Brightfield the system goes into a container image, crosses into the customer network as a checked bundle, and starts with five handlers. A flag can switch the AI off and send every email back to the old queue. Then you practise using that switch, before you ever need it for real.')}
{cfg('Dockerfile', DOCKERFILE, {1: 'The customer network has no internet access for builds, so dependencies come from the bundle.', 5: 'pip installs only from the shipped wheels, never from a public index.', 7: 'Run as a user that is not root.'}, 'dockerfile')}
{cfg('compose.yaml', COMPOSE, {3: 'Images come from the customer\u2019s own registry.', 7: 'Outbound calls go through the company proxy.', 9: 'The kill switch flag, read on every request.', 10: 'The model version is pinned.', 12: 'The SFTP drop is mounted read only.'}, 'yaml')}
{cfg('values.yaml (Helm)', HELM, {4: 'Two copies, so one can restart without downtime.', 6: 'The same kill switch flag as in Compose.', 8: 'The canary: five named handlers use the AI first.'}, 'yaml')}
{cfg('seed.sql', SEED, {1: 'Every document has a group, so permissions can be enforced in one place.', 4: 'An index on the group column keeps the permission filter fast.'}, 'sql')}
{cfg('make_bundle.sh', BUNDLE, {3: 'Stop on the first error.', 5: 'Checksums let the customer verify the bundle after it crosses on approved media.'}, 'bash')}
{run('cap5_ship')}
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
{talk('The project is not finished when it works. It is finished when it keeps working after you leave, the way a good teacher leaves a class that can carry on without them. In the last two weeks Mei\u2019s team runs everything while you watch, then you step back. Someone at Brightfield owns the prompts and the eval suite. Credentials you used are rotated. You check that handlers really use the tool, not just that they were trained. And you write one page to your own product team about what every insurer will need next.')}
{run('cap6_handover')}
{table(['Handover item', 'Done means'], [
    ['Runbook', 'Start, stop, the kill switch, the restore steps and who to call, tested by Mei\u2019s team'],
    ['Owners', 'A named owner for the service, the prompts, the eval suite and the labels'],
    ['Reverse shadow', 'Two weeks where Mei\u2019s team does the work and you only watch'],
    ['Credentials', 'Every account you used is rotated or removed on your last day'],
    ['Adoption', 'Daily use by most handlers, and the time to first read reported each month'],
    ['Field report', 'Evidence, the pattern across customers and a clear ask to product, with no promise to the customer']])}
{viz('fdcapgrade')}
{field('the last two weeks', [
    ['Handlers were trained but two of them still skim the inbox', 'Sit with them, find what is missing, fix the friction that week'],
    ['Nobody wants to own the eval suite', 'Show Mei what breaks without it and agree an hour a week in her plan'],
    ['The customer asks you to stay three more months', 'Point to the handover plan, and pass the extension to the account team as a new piece of work'],
    ['The shared inbox connector took you a week', 'Write it up in the field report with the other customers who needed it']])}
{see('fde', 'fd-handover', 'Handover, training and ownership', 'Runbooks, the ownership matrix, reverse shadowing and the restore drill.')}
{see('fde', 'fd-adopt', 'Adoption and change management', 'Power users, usage telemetry and the value report at renewal.')}
{see('fde', 'fd-feedback', 'The field to product feedback loop', 'Field reports with evidence and cross customer patterns.')}
{see('fde', 'fd-reuse', 'Build vs custom', 'Which parts of this engagement become a product feature, a template or a throwaway.')}
{see('rag', 'rg-project', 'The RAG project', 'The RAG subject\u2019s full project, a good next build after this capstone.')}
''', kw=['handover', 'runbook', 'owners', 'reverse shadow', 'credential rotation', 'adoption', 'field report', 'reuse'])

K.lesson('recap', 'Chapter summary', f'''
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
