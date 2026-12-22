# Hand over and grow 6.1: handover, training and hypercare. Checked against the GitLab postmortem of the database
# outage of 31 January 2017 (about.gitlab.com), the Anthropic Staff Forward Deployed Engineer post on the General
# Catalyst board (December 2026), a16z, "The Palantirization of everything" (January 2026), and the round 2 field
# challenges on handover to a team with no skills and knowledge loss when FDEs rotate on an account.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-handover')
K = Kit()

K.code('ready', r'''
# Handover readiness: read the handover file and list what still blocks sign off
import json
from datetime import date

HANDOVER = """
{
  "system": "Claims assistant (a made up insurer)",
  "exit_date": "2026-03-27",
  "runbook": {"exists": true, "last_used_by_customer": "2026-03-10"},
  "restore_drill": "2025-11-20",
  "owners": {"app": "Priya", "prompts": "Sam", "eval suite": null, "on call": "Omar"},
  "credentials_rotated": false,
  "fde_accounts_open": ["vpn", "cloud console", "repo admin"]
}
"""

def readiness(h):
    exit_day = date.fromisoformat(h["exit_date"])
    problems = []
    if not h["runbook"]["exists"] or not h["runbook"]["last_used_by_customer"]:
        problems.append("runbook missing or never used by the customer team")
    days = (exit_day - date.fromisoformat(h["restore_drill"])).days
    if days > 90:
        problems.append(f"last restore drill was {days} days before exit, limit is 90")
    for area, person in h["owners"].items():
        if not person:
            problems.append(f"no named owner for: {area}")
    if not h["credentials_rotated"]:
        problems.append("shared credentials not rotated since the FDE had them")
    for acct in h["fde_accounts_open"]:
        problems.append(f"FDE access still open: {acct}")
    return problems

h = json.loads(HANDOVER)
found = readiness(h)
print(h["system"], "exit", h["exit_date"])
for p in found:
    print("  BLOCKS:", p)
print("Ready to sign off" if not found else f"{len(found)} items block sign off")
''')

K.code('busfactor', r'''
# Bus factor: who can do each skill, and what breaks when any one person leaves
skills = {
    "deploy a release":   ["FDE", "Priya"],
    "roll back":          ["FDE"],
    "restore database":   ["FDE"],
    "edit prompts":       ["FDE", "Sam"],
    "run eval suite":     ["FDE"],
    "rotate API keys":    ["Priya", "Omar"],
}

counts = {s: len(p) for s, p in skills.items()}
print("Bus factor of the system:", min(counts.values()))

people = sorted({x for p in skills.values() for x in p})
for person in people:
    broken = [s for s, p in skills.items() if p == [person]]
    print(f"If {person:5s} leaves: {len(broken)} skills break {broken if broken else ''}")

# who on the customer team has the most room to learn
load = {x: sum(x in p for p in skills.values()) for x in people if x != "FDE"}
learner = min(load, key=load.get)
print("Train first:", learner, "who holds", load[learner], "skill(s) today")
''')

K.code('restore', r'''
# A restore drill on SQLite: back up, lose the table, restore, and prove the data is the same
import sqlite3

live = sqlite3.connect(":memory:")
live.execute("CREATE TABLE claims (id INTEGER PRIMARY KEY, amount INTEGER, status TEXT)")
live.executemany("INSERT INTO claims (amount, status) VALUES (?, ?)",
                 [(100 + (i * 37) % 900, "paid" if i % 3 else "open") for i in range(40)])
live.commit()

def fingerprint(db):
    n, total = db.execute("SELECT COUNT(*), SUM(amount) FROM claims").fetchone()
    return n, total

before = fingerprint(live)
print("Before the drill:     rows, total amount =", before)

backup = sqlite3.connect(":memory:")
live.backup(backup)                       # step 1: take the backup
print("Backup taken")

live.execute("DROP TABLE claims")         # step 2: simulate the loss
print("Table dropped, the live database is now empty")

backup.backup(live)                       # step 3: restore from the backup
after = fingerprint(live)
print("After the restore:    rows, total amount =", after)

print("Drill passed" if after == before else "Drill FAILED, the backup does not match")
''')

K.code('aiowner', r'''
# Who owns the AI parts after the FDE leaves, and which re-evals are due
from datetime import date, timedelta

TODAY = date(2026, 6, 1)
artifacts = [
    # name, owner, last eval, cadence in days, pinned model
    ("answer prompt v7",       "Sam",  date(2026, 5, 20), 30, "model-a-2026-01"),
    ("router prompt v3",       None,   date(2026, 3, 2),  30, "model-a-2026-01"),
    ("golden eval set (400)",  "Sam",  date(2026, 4, 1),  90, None),
    ("judge prompt v2",        "Priya", date(2026, 1, 10), 90, "model-b-2025-11"),
]
model_changes = {"model-b-2025-11": date(2026, 7, 1)}  # the provider retires this version

for name, owner, last, cadence, model in artifacts:
    due = last + timedelta(days=cadence)
    flags = []
    if owner is None:
        flags.append("NO OWNER")
    if due < TODAY:
        flags.append(f"re-eval overdue since {due}")
    if model in model_changes:
        flags.append(f"model retires {model_changes[model]}, re-run the suite on a candidate first")
    print(f"{name:22s} owner={str(owner):5s} next={due}  {'; '.join(flags) or 'ok'}")
''')

READY_TS = '''// Handover readiness check over a plain object, the same rules as the Python program
type Handover = {
  exitDate: string;
  runbookUsedByCustomer: boolean;
  restoreDrill: string;
  owners: Record<string, string | null>;
  credentialsRotated: boolean;
  fdeAccountsOpen: string[];
};

function daysBetween(a: string, b: string): number {
  return Math.round((Date.parse(b) - Date.parse(a)) / 86400000);
}

function readiness(h: Handover): string[] {
  const problems: string[] = [];
  if (!h.runbookUsedByCustomer) problems.push("runbook never used by the customer team");
  const age = daysBetween(h.restoreDrill, h.exitDate);
  if (age > 90) problems.push(`restore drill is ${age} days old`);
  for (const [area, person] of Object.entries(h.owners)) {
    if (!person) problems.push(`no owner for ${area}`);
  }
  if (!h.credentialsRotated) problems.push("credentials not rotated");
  h.fdeAccountsOpen.forEach((a) => problems.push(`FDE access open: ${a}`));
  return problems;
}

const h: Handover = {
  exitDate: "2026-03-27", runbookUsedByCustomer: true, restoreDrill: "2026-03-02",
  owners: { app: "Priya", prompts: "Sam", "eval suite": null }, credentialsRotated: true, fdeAccountsOpen: ["vpn"],
};
const found = readiness(h);
found.forEach((p) => console.log("BLOCKS:", p));
console.log(found.length ? `${found.length} items block sign off` : "Ready to sign off");'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('done', 'What handed over really means', f'''
{talk('When a friend looks after your cat for a week, you do not just hand over the key and leave. You write where the food is, how much to give, which vet to call, and you show them once how the cat flap works. Then you check they can do it while you watch. Handing a system to a customer is the same, only bigger. The FDE built it, so the FDE knows everything about it. Handed over means the customer\u2019s own team can run it, fix it, change it and improve it on a Monday morning when you are on another plane, and you have seen them do it.')}
{wwh('Handover is the planned move of a working system, its knowledge and its duties from the FDE to named people at the customer, proven by those people doing the real tasks alone.',
     'An FDE is one person on a short engagement. If the system only works while that person is in the building, the customer has bought a person, not a product, and it fails the week the FDE leaves.',
     'Agree what handed over means at the start, write the runbooks and the account README as you build, name an owner for every part, train people by shadowing and then reverse shadowing, run a deploy, a rollback and a restore with the customer at the keyboard, support them through a short hypercare period, then close your access.')}
{table(['Exit criterion', 'How you prove it', 'Common gap'], [
    ['Every part has a named owner', 'An ownership matrix signed by the customer lead', 'The eval suite and the prompts have no owner'],
    ['Docs are complete and used', 'The customer team followed the runbook in a drill', 'Docs written in the last week that nobody has read'],
    ['Skills moved', 'Each task done alone by a customer engineer at least once', 'Training was a slide deck and a recording'],
    ['Recovery works', 'A restore and a rollback run by the customer, with timings', 'Backups that were never restored'],
    ['Support is clear', 'A written support model: who answers what, how fast, after the exit date', 'Users keep messaging the FDE directly'],
    ['Access is closed', 'An access removal checklist, signed on the exit day', 'The FDE still has admin rights months later']])}
{versus('Handed off or handed over', ['', 'Handed off', 'Handed over'], [
    ['Last week', 'A long document and a recorded call', 'The customer team runs the system while the FDE watches'],
    ['Owners', '"The IT team"', 'A name per part, with a deputy'],
    ['AI parts', 'Prompts live in the FDE\u2019s notebook', 'Prompts and evals are in the customer\u2019s repo with an owner and a re-eval date'],
    ['After exit', 'Users message the FDE on chat', 'Tickets go to a named queue with an agreed response time'],
    ['Six months later', 'Nobody dares to change anything', 'The customer ships small changes on their own']],
    'Write the exit criteria into the scope at the start, so the last weeks are a test and not a rush.')}
{story('Hand it over for the customer to run', 'December 2026', '<p>Anthropic\u2019s Staff Forward Deployed Engineer post asks the engineer to build agent components and hand them over for the customer to run. a16z, writing about companies that copy the Palantir model, gives the matching advice to document everything so partners can take over. Both treat handover as part of the job from the first week.</p>', 'https://jobs.generalcatalyst.com/companies/anthropic-2-329084eb-3341-4fee-bf5f-ca45f33adaab/jobs/97105001-staff-forward-deployed-engineer')}
{note('Handover, training and documentation appear in 3 of the 12 FDE job posts the course studied. Posts name it less often than building, but every engagement ends with it.', 'tip')}
{see('fde', 'fd-engage', 'The engagement life cycle', 'Handover is the gate between delivery and generalisation. That chapter shows where it sits in the whole engagement.')}
''', kw=['handover', 'handed over', 'exit criteria', 'definition of done', 'knowledge transfer'])

K.lesson('docs', 'Runbooks, architecture docs and the account README', f'''
{talk('A recipe card works because it is short, written in order, and anyone in the family can follow it. A runbook is a recipe card for one job on the system, such as how to roll back a bad release. An architecture document is the map that shows how the pieces fit. And the account README is the notebook for the next engineer from your own company who works with this customer, so they do not start from zero. Write all three while you build, a little every day, because in the last week you will not remember why you made half the choices.')}
{table(['Document', 'What it holds', 'Who reads it', 'Where it lives'], [
    ['Runbook, one per task', 'Trigger, steps, commands, how to check it worked, how to undo it', 'The on call engineer at 2 in the morning', 'The customer\u2019s repo or wiki'],
    ['Architecture doc', 'A diagram, the data flow, every system it touches, the trust boundaries', 'New engineers, security reviewers', 'The customer\u2019s repo, diagram as code'],
    ['Decision log (ADRs)', 'Each big choice, the options, why this one', 'Whoever wants to change it later', 'Next to the code'],
    ['AI notes', 'Prompts, model version, eval set, rubric, known failure cases', 'The prompt and eval owner', 'The customer\u2019s repo'],
    ['Support model', 'Who answers which ticket, how fast, how to escalate', 'Users, the help desk, your support team', 'The help desk and the README'],
    ['Account README', 'People, systems, promises, open risks, history', 'The next FDE and the account team', 'Your company\u2019s account space']])}
{tmpl('Runbook entry', """
Runbook: roll back a bad release of the claims assistant
Owner: Priya (deputy: Omar)          Last run by the customer team: 2026-03-10

When to use it
  Error rate above 2 percent for 10 minutes after a release, or a user report of wrong answers
  that started with the release.

Steps
  1. Announce in the claims-ops channel: "Rolling back release <version>, about 10 minutes."
  2. Find the last good version:   helm history claims-assistant -n claims
  3. Roll back:                    helm rollback claims-assistant <revision> -n claims
  4. Check:                        the health page shows the old version, the error rate falls
  5. Run the smoke eval (20 cases): make smoke-eval   (expect 19 or more to pass)

If it does not work
  Turn the AI feature off with the kill switch (runbook 07) and page the vendor, priority 1.

Done when
  The old version serves traffic, the smoke eval passes, and the ticket says what you saw.
""")}
{deep('Write so the reader can act', '<p>A runbook is read under stress, so every step is one action with the exact command and what you should see next. Put the undo next to the do. Name the owner and the date it was last run, because a runbook nobody has used is a guess. Keep diagrams as code, for example in Mermaid, in the same repo as the system. A picture in a slide deck goes stale the day it is drawn, while a diagram in the repo changes in the same pull request as the code.</p>')}
{tmpl('Account README (for the next FDE from your company)', """
Account: made up insurer, claims assistant              Owner on our side: <account lead>
Last updated: 2026-03-24 by <FDE>

People
  Sponsor:     Head of Claims. Cares about time to pay a claim. Weekly 15 minute check in.
  Champion:    Claims team lead. Runs the power user group.
  Tech owner:  Priya, platform team. Owns deploys and on call.
  Watch out:   Security lead wants 10 working days notice for any new network rule.

Systems
  Claims core (vendor package, read only replica), document store (SFTP drop at 02:00),
  SSO through the customer's identity provider, our app on their Kubernetes cluster.

Promises made (and by whom)
  Arabic documents by Q3 (account lead, in the renewal call, not yet scoped).

Decisions log      see docs/adr/ in the customer repo, 11 records
Open risks         eval suite has no owner yet, model version retires 2026-07-01
History            kickoff 2026-01-12, pilot live 2026-02-20, handover 2026-03-27
""")}
{field('the knowledge you carry', [
    ['A new FDE from your company takes over the account mid year', 'Hand them the account README, then a call where you walk the promises and the open risks'],
    ['The customer asks why a choice was made last spring', 'Point to the decision record, not to your memory'],
    ['A runbook step no longer works after an upgrade', 'Fix the runbook in the same change as the upgrade'],
    ['The only diagram is in a slide deck', 'Redraw it as code in the repo and delete the old one']])}
{see('fde', 'fd-writing', 'Writing for customers and your own team', 'Design docs, ADRs, status notes and the recap email are taught there. This lesson only adds what a handover needs.')}
''', kw=['runbook', 'architecture document', 'ADR', 'decision log', 'account README', 'diagram as code', 'internal handover'])

K.lesson('owners', 'Owners, the ownership matrix and the bus factor', f'''
{talk('Imagine a school where only one teacher knows the code to the fire alarm. Everything is fine until that teacher is ill on the day of a fire drill. Engineers call this the bus factor: how many people would have to be unavailable before the work stops. If the answer is one, and that one person is you, the FDE who is about to leave, then the system is in danger. The cure is simple to say and takes weeks to do. Write down every skill the system needs, write down who can do it, and train until every skill has at least two people at the customer.')}
{table(['Part of the system', 'Responsible (does it)', 'Accountable (answers for it)', 'Consulted', 'Informed'], [
    ['Releases and rollbacks', 'Platform engineer', 'Platform lead', 'FDE until exit', 'Claims team lead'],
    ['Prompts and their changes', 'Prompt owner (a trained analyst)', 'Head of Claims', 'Platform engineer', 'Users through release notes'],
    ['Eval set and re-eval runs', 'Eval owner', 'Head of Claims', 'Subject experts who label', 'Sponsor'],
    ['Data feed from the claims core', 'Data engineer', 'Data platform lead', 'Claims core vendor', 'Platform engineer'],
    ['Access and keys', 'Identity team', 'Security lead', 'Platform lead', 'FDE on exit day'],
    ['User support, first line', 'Help desk', 'Service manager', 'Champion', 'Vendor support']])}
{note('One name in the Accountable column for every row. A row with two accountable people, or with "the IT team", has nobody accountable. Every row also needs a deputy, because people take holidays.', 'warn')}
{cfg('ownership.yaml in the customer repo', """
system: claims-assistant
owners:
  releases:   {responsible: priya, accountable: platform-lead, deputy: omar}
  prompts:    {responsible: sam, accountable: head-of-claims, deputy: priya}
  eval-suite: {responsible: sam, accountable: head-of-claims, deputy: null}
  data-feed:  {responsible: dana, accountable: data-platform-lead, deputy: omar}
  access:     {responsible: identity-team, accountable: security-lead, deputy: identity-team}
review: every quarter, and when anyone in the list changes role
""", {3: 'Every part has a person who does it, a person who answers for it and a deputy.', 5: 'The eval suite has no deputy. The readiness check flags this line.', 8: 'An owner list goes stale when people move, so it has a review date.'})}
{viz('fdhandbus')}
{run('busfactor')}
{field('owners at a real customer', [
    ['Nobody wants to own the prompts', 'Show the sponsor the cost of a wrong answer, then ask them to name a person and give that person time in their plan'],
    ['The owner is a customer engineer who is already full', 'Ask their manager to move work off their plate in writing, or reduce what you hand over'],
    ['A customer engineer is the single point of failure', 'Treat it like your own exit. Train a deputy before you leave'],
    ['A systems integrator will run it after go live', 'Name their people in the matrix and train them the same way']])}
''', kw=['ownership matrix', 'RACI', 'bus factor', 'single point of failure', 'deputy', 'owner'])

K.lesson('shadow', 'Training that sticks: shadow, then reverse shadow', f'''
{talk('You learned to ride a bike in three stages. First a grown up rode while you watched. Then you rode while they ran beside you holding the seat. Then they let go, and you rode alone while they watched from the gate. Handover training works the same way. First the customer engineer shadows you while you deploy, restore and fix. Then you reverse it: they do the work and you shadow them, saying nothing unless something is about to break. Last, they do it alone, and you only read the notes afterwards. A slide deck or a recorded call skips the two stages that matter.')}
{steps('A four week plan, the common shape', [
    '<b>Week 1, shadow</b>: the FDE does each task and talks through it. The customer engineer takes notes into the runbook.',
    '<b>Week 2, reverse shadow</b>: the customer engineer does the easy tasks (deploy, triage). The FDE watches and corrects the runbook.',
    '<b>Week 3, reverse shadow</b>: the hard tasks (restore, rollback, prompt change with re-eval) with the customer at the keyboard.',
    '<b>Week 4, alone</b>: the customer team runs a full drill and a real release alone. The FDE reads the notes and only steps in if asked.'])}
{viz('fdhandshadow')}
{table(['Who', 'What they need', 'How to train them'], [
    ['Platform or IT engineers', 'Deploy, roll back, restore, rotate keys, read the dashboards', 'Reverse shadow on real tasks, then a drill'],
    ['Prompt and eval owners', 'Change a prompt safely, run the eval suite, read the results', 'Pair on two prompt changes, then they make one alone'],
    ['Help desk, first line', 'Known issues, what to ask the user, when to escalate', 'A one page guide and five real tickets worked together'],
    ['End users', 'How the tool fits their task, what it cannot do, how to report a wrong answer', 'Short sessions in their real workflow, led with the champion'],
    ['Champions and power users', 'Deeper use, how to coach others, the feedback route', 'A small group that meets every week during rollout']])}
{deep('When the customer has nobody to hand over to', '<p>Sometimes the team that should take over has no platform or ML skills, or the people named are already fully booked. Make skills a handover gate in the scope, so a missing team stops the exit instead of being found after it. Then pick one of four moves, and agree it in writing with the sponsor: give the team more time and training, simplify the system to what they can run (fewer moving parts, a managed service instead of a self hosted one), hand it to a partner or systems integrator who will run it, or offer a paid managed support tier from your own company. Leaving anyway is not one of the options.</p>')}
{script('Making skills a gate', [
    ['Sponsor', 'We are short of people this quarter. Can you just leave everything documented?'],
    ['FDE', 'I can, but a document alone will not keep it running. Restores and prompt changes need someone who has done them with me watching.'],
    ['Sponsor', 'Then what do you need?'],
    ['FDE', 'Two engineers for four hours a week during the last three weeks. If that is not possible, I will write up the managed support option and the price for your review.']])}
{see('fde', 'fd-adopt', 'Adoption and change management', 'Training end users, recruiting power users and measuring real use are taught there in full.')}
''', kw=['shadow', 'reverse shadow', 'training plan', 'role based training', 'champions', 'skills gate', 'managed support'])

K.lesson('aiown', 'Who owns the prompts and evals after you leave', f'''
{talk('A garden does not stay nice after the gardener leaves. Weeds grow, seasons change, and plants need cutting back. The AI part of a system is like that. The documents change, users ask new kinds of questions, and the model provider releases new versions and retires old ones. A prompt that scored 95 percent on the eval set in March can quietly drop by June with nobody touching it. So handing over an AI system means handing over the gardening: a named person who owns the prompts, the eval set and the schedule for checking quality again.')}
{table(['AI artifact', 'What the owner does', 'Cadence or trigger'], [
    ['Prompts (system prompt, templates, tool descriptions)', 'Changes them through review, with an eval run before each release', 'On every change'],
    ['Golden eval set', 'Adds new real cases from production samples, retires stale ones, keeps labels agreed with experts', 'For example every month, made up cadence'],
    ['Rubric and judge prompt', 'Checks the judge still agrees with human labels on a sample', 'When the rubric or the judge model changes'],
    ['Pinned model version', 'Watches the provider\u2019s deprecation dates, tests a candidate on the full suite before switching', 'When a retirement date is announced'],
    ['Retrieval index and its sources', 'Checks freshness, re-indexes, removes withdrawn documents', 'Matches the source update schedule'],
    ['Guardrail and kill switch config', 'Keeps blocked topics current, tests the kill switch', 'In every drill']])}
{run('aiowner')}
{field('the AI part after handover', [
    ['Quality falls slowly and nobody notices', 'The eval owner samples production traces into the eval set on a schedule and a drift alert goes to them, not to you'],
    ['The provider announces that the pinned model version retires', 'The owner runs the acceptance suite on a candidate, compares, and tells users before the switch'],
    ['A business team edits the prompt in production to fix one case', 'Prompts live in the repo, changes go through review and an eval run, and the kill switch can roll back'],
    ['The eval set still reflects the pilot users only', 'Add cases from every new team before they go live']])}
{note('The cadences in the table are examples to agree with the customer, not a standard. What matters is that each line has an owner and a date in their calendar.', 'tip')}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'How the eval set, the rubric and the thresholds are built.')}
{see('fde', 'fd-models', 'Model choice, cost and model change', 'Version pinning, deprecation calendars and the migration runbook.')}
{see('fde', 'fd-observe', 'Observability, SLOs and cost', 'Drift alerts and quality dashboards the customer can read.')}
''', kw=['prompt ownership', 'eval ownership', 're-eval cadence', 'model deprecation', 'drift', 'golden set'])

K.lesson('drills', 'The operational acceptance test and restore drills', f'''
{talk('A fire drill is not about the alarm. It is about finding out, on a calm day, that the back door is locked. A restore drill is the same for data. Everyone has backups until they try to restore one. The operational acceptance test, or OAT, is a short list of drills the customer team runs alone before they sign that the system is handed over: deploy a release, roll it back, restore the database from backup, rotate a key, and turn the AI feature off with the kill switch. You time each one and write the result down.')}
{steps('The operational acceptance test, run by the customer team alone', [
    '<b>Deploy</b> a small real release through the normal pipeline and check it.',
    '<b>Roll back</b> that release and confirm the old version serves traffic.',
    '<b>Restore</b> the database from the latest backup into a test copy and compare row counts and totals.',
    '<b>Rotate</b> one shared secret and confirm the system still works.',
    '<b>Kill switch</b>: turn the AI feature off, check the old process works, turn it back on.',
    '<b>Record</b> the time each step took against the recovery targets, and any runbook fixes.'])}
{story('Five ways to back up, none of them working', '31 January 2017', '<p>At GitLab an engineer removed the data directory on the primary database by mistake, about 300 GB. The team then found that the regular backups had been failing for some time: the backup script used an older tool version than the database, and the failure emails were being rejected, so nobody knew. They restored from a copy an engineer had made by hand about six hours earlier. About six hours of data was lost, including at least 5,000 projects and about 700 new user accounts, and the copy took about 18 hours. Regular restore drills would have found the broken backups first.</p>', 'https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/')}
{run('restore')}
{cfg('restore-drill.sh, run by the customer team', """
#!/usr/bin/env bash
set -euo pipefail
BACKUP="${1:?usage: restore-drill.sh <backup-file>}"
TEST_DB="/tmp/restore-drill-$(date +%Y%m%d).db"

start=$(date +%s)
sqlite3 "$TEST_DB" ".restore '$BACKUP'"
rows=$(sqlite3 "$TEST_DB" "SELECT COUNT(*) FROM claims;")
total=$(sqlite3 "$TEST_DB" "SELECT SUM(amount) FROM claims;")
secs=$(( $(date +%s) - start ))

echo "restored $rows rows, total $total, in $secs seconds"
echo "$(date -I),restore,$rows,$total,$secs" >> drills.csv
rm -f "$TEST_DB"
""", {2: 'Stop on the first error, on an unset variable and on a failed pipe.', 3: 'The backup file is a required argument.', 7: 'Restore into a throwaway copy, never over the live database.', 8: 'Compare these numbers with the live system to prove the backup is whole.', 13: 'Keep a log, so the readiness check can see the date of the last drill.'}, lang='bash')}
{table(['Recovery target', 'Plain meaning', 'How the drill checks it'], [
    ['RPO, recovery point objective', 'How much recent data you can afford to lose', 'The age of the newest backup that restored cleanly'],
    ['RTO, recovery time objective', 'How long the system may be down', 'The time from start to a working restored system']])}
{see('linux', 'robust-scripts', 'Robust shell scripts', 'set -euo pipefail, traps and logging for scripts like the drill above.')}
{see('git', 'workflows', 'Git workflows', 'Branches, reviews and tags the customer team will use for releases after you leave.')}
''', kw=['operational acceptance test', 'restore drill', 'rollback', 'RPO', 'RTO', 'kill switch', 'backup'])

K.lesson('exit', 'Hypercare, support after you leave and access removal', f'''
{talk('When a patient leaves hospital after an operation, the doctors do not forget them. There is a check up a week later and a number to call if something feels wrong. Hypercare is that check up period for software. For a few weeks after go live or handover, support is faster and closer than normal, the FDE is still on hand, and every problem is fixed and written into the runbook. Then support moves to its normal shape, with clear rules about who answers which ticket. On the last day, you also hand back every key, account and copy of data you were given.')}
{versus('Hypercare and steady state', ['', 'Hypercare (a short agreed period)', 'Steady state'], [
    ['Who answers first', 'The FDE and the customer team side by side', 'The customer\u2019s help desk'],
    ['Response time', 'Faster than the normal support terms', 'The normal support terms in the contract'],
    ['Daily check', 'A short daily review of errors, tickets and usage', 'A weekly or monthly review'],
    ['Changes', 'Small fixes ship fast with the customer watching', 'Normal release process'],
    ['Ends when', 'Exit criteria are met, for example two quiet weeks, written in the scope', 'The contract ends']],
    'Agree the length and the end test of hypercare in the scope. Without an end test, hypercare quietly becomes the FDE as permanent support.')}
{table(['Ticket type', 'First line', 'Second line', 'Third line', 'Example response target (made up)'], [
    ['How do I', 'Customer help desk with the user guide', 'Champion', 'none', 'Next working day'],
    ['Wrong or harmful answer', 'Help desk logs it with the trace id', 'Prompt and eval owner', 'Vendor support', '4 working hours'],
    ['System down or kill switch used', 'Customer on call', 'Platform owner', 'Vendor support, priority 1', '1 hour'],
    ['Feature request', 'Help desk', 'Service manager', 'Vendor account team', 'Reviewed monthly']])}
{steps('Access removal on the exit day', [
    'List every account, group, VPN profile, key and token the FDE was given. The list starts on day one.',
    'Remove the FDE from customer groups and disable their customer accounts. The customer\u2019s identity team does it and confirms in writing.',
    'Rotate every shared secret the FDE ever saw, then check the system still works.',
    'Delete local copies of customer data and sample files, and record what was deleted and when.',
    'Move any personal vendor accounts used in the build to a service account the customer owns.',
    'Sign the checklist with the customer\u2019s security lead and file it in the account README.'])}
{run('ready')}
{ts('handover_ready.ts', READY_TS, {2: 'The handover facts as one typed object.', 16: 'Each check adds a plain sentence to the list of blockers.', 19: 'A restore drill older than 90 days blocks sign off.', 21: 'A part with no owner blocks sign off.', 30: 'This sample has one missing owner and one open account, so two items block.'})}
{field('the weeks after the exit', [
    ['Users keep messaging the FDE directly', 'Reply once with the ticket link and the help desk route, and copy the service manager'],
    ['A new request arrives during hypercare', 'Log it as a change request or a field note, not a quiet fix'],
    ['A shared password was never rotated', 'Rotate it now, and add rotation to the exit checklist for next time'],
    ['The customer asks the FDE to stay on longer', 'Bring the account lead in and price an extension or a managed support tier']])}
{see('fde', 'fd-incident', 'Debugging and incidents at a customer site', 'Support tiers, triage and the kill switch in depth.')}
{see('fde', 'fd-identity', 'SSO, provisioning and service accounts', 'Deprovisioning and service accounts the customer owns.')}
''', kw=['hypercare', 'support model', 'L1 L2 L3', 'access removal', 'credential rotation', 'deprovisioning', 'exit checklist'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Handed over</b>: the customer team runs, fixes and changes the system alone, and you have seen them do it.',
    '<b>Docs</b>: runbooks with the undo next to the do, an architecture doc with diagrams as code, a decision log, and an account README for the next FDE.',
    '<b>Owners</b>: one accountable name and a deputy per part. Aim for a bus factor of 2 or more once you leave.',
    '<b>Training</b>: shadow, then reverse shadow, then alone. Make skills a gate, and if nobody can take it, simplify, use a partner or offer managed support.',
    '<b>AI parts</b>: prompts, eval set, judge and model version each get an owner and a re-eval date.',
    '<b>Proof</b>: an operational acceptance test with deploy, rollback, restore, key rotation and kill switch, run by the customer.',
    '<b>Exit</b>: hypercare with an end test, a written support model, and access removed and signed on the last day.'],
    'Hand over and grow 6.2: adoption and change management, so that people really use what you handed over.')}
{ladder(
    '<p>Before you leave, show the customer how to run the system, and check they can do it alone.</p>',
    '<p>Write runbooks, an owner list and a four week shadow plan, then run a restore drill with the customer.</p>',
    '<p>Hand over the AI parts with owners and re-eval dates, run a full operational acceptance test and close every access.</p>',
    '<p>Design handover into the scope from day one, choose between training, simplifying, partners and managed support, and keep accounts healthy across FDE rotations.</p>')}
{grow('Explain handover with the cat sitter story.', 'Run a four week reverse shadow plan and a restore drill.', 'Set the handover standard for every engagement in your team.')}
{lab('Hand over something you built', 'Pick a small project of your own. Write one runbook entry with the undo next to the do, an ownership list with a deputy for each part, and a bus factor count. Ask a friend to follow the runbook alone while you watch in silence, then fix every step where they stopped.')}
{files('Two tasks: compute the bus factor of a team, and list what blocks a handover sign off.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does handed over mean for a system an FDE built?', ['The FDE sent a long document', 'The customer team can run, fix and change it alone, and has shown it', 'The contract has ended', 'The demo went well'], 1, 'Proven by doing.', 'A document or a call is not proof. The customer doing the tasks alone is.')
K.quiz('e', 'What is the bus factor?', ['The number of buses to the office', 'How many people must be unavailable before the work stops', 'A cost metric', 'A network setting'], 1, 'People, not vehicles.', 'A bus factor of 1 means one absent person stops the system.')
K.quiz('e', 'In reverse shadowing, who does the task?', ['The FDE while the customer watches', 'The customer engineer while the FDE watches', 'Nobody, it is recorded', 'The vendor support team'], 1, 'Reverse.', 'First you shadow the FDE, then the FDE shadows you.')
K.quiz('m', 'Which document should the next FDE from your own company read first on an account?', ['The account README', 'The sales deck', 'The customer\u2019s org chart from the web', 'The source code only'], 0, 'People, systems, promises.', 'It holds the people, systems, promises made and open risks.')
K.quiz('m', 'A runbook step is best written as', ['A paragraph about the design', 'One action with the exact command, what you should see, and the undo', 'A link to a slide deck', 'A screenshot only'], 1, 'Read under stress.', 'The reader must be able to act without thinking at 2 in the morning.')
K.quiz('m', 'Which drill is part of an operational acceptance test?', ['A sales demo', 'A restore from backup run by the customer team', 'A code review of the FDE', 'A user survey'], 1, 'Recovery.', 'Deploy, rollback, restore, key rotation and kill switch, run by the customer alone.')
K.quiz('m', 'Why did GitLab lose about six hours of data in January 2017?', ['A hacker deleted it', 'The regular backups had been failing unnoticed, so they restored from an older manual copy', 'The cloud provider lost it', 'A disk was full'], 1, 'Untested backups.', 'A restore drill would have shown the backups were broken.')
K.quiz('h', 'An ownership matrix row lists "the IT team" as accountable. What is wrong?', ['Nothing', 'Nobody is accountable. Name one person and a deputy', 'IT should be informed instead', 'The row should be deleted'], 1, 'One name.', 'A team or two names in the Accountable column means nobody answers for it.')
K.quiz('h', 'The provider announces the pinned model version retires in two months. Who acts after handover?', ['The FDE who left', 'The named eval and prompt owner, who runs the acceptance suite on a candidate before switching', 'Nobody, the provider switches it', 'The help desk'], 1, 'Owners and triggers.', 'Model retirement is a trigger in the AI ownership table.')
K.quiz('h', 'The customer has no engineers free to take over. What is NOT a sound option?', ['More time and training as a gate', 'Simplify the system to what they can run', 'A paid managed support tier', 'Leave on the planned date and hope'], 3, 'Leaving anyway.', 'Agree one of the real options with the sponsor in writing.')
K.quiz('h', 'What should end a hypercare period?', ['The FDE gets bored', 'An exit test written in the scope, for example two quiet weeks', 'The first ticket', 'Nothing, it runs forever'], 1, 'An end test.', 'Without one, hypercare turns into the FDE as permanent support.')
K.quiz('m', 'On exit day, which step comes with removing the FDE\u2019s accounts?', ['Rotating every shared secret the FDE saw', 'Deleting the runbook', 'Turning off monitoring', 'Sending the code to a personal repo'], 0, 'Keys too.', 'An account removal without rotation leaves known secrets in use.')
K.quiz('x', 'Interview: how do you make sure a system you built keeps working after you leave the customer?', ['Write a long document in the last week', 'Name owners with deputies, train by shadow and reverse shadow, run an operational acceptance test with the customer at the keyboard, hand over prompts and evals with re-eval dates, then close access', 'Stay on call forever', 'Make the code so simple no docs are needed'], 1, 'Owners, skills, proof, exit.', 'A strong answer covers people, proof by drills, the AI parts and the exit.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Six skills are known by 2, 1, 3, 2, 1 and 2 people. What is the bus factor of the system?', '1', 'The smallest count.', ['List the counts: 2, 1, 3, 2, 1, 2.', 'Take the smallest.', eq('bus factor = 1')], check=1)
K.calc('e', 'In a drill the customer team did 15 of the 20 runbook steps without help. What percent is that?', '75', 'Part over whole.', ['15 / 20 = 0.75.', '0.75 &times; 100.', eq('75 percent')], check=75)
K.calc('m', 'Backups run every 4 hours. The target says you may lose at most 1 hour of data. How many backups a day are needed to meet it?', '24', 'One per hour.', ['A loss of at most 1 hour needs a backup at least every hour.', '24 hours / 1 hour.', eq('24 backups a day, six times today\u2019s 4')], check=24)
K.calc('m', 'An eval suite runs once a month plus once for each model change. There are 2 model changes in a year. How many runs a year?', '14', 'Add the two kinds.', ['Monthly: 12 runs.', 'Model changes: 2 runs.', eq('12 + 2 = 14 runs')], check=14)
K.calc('h', 'Hypercare tickets start at 40 in week 1 and halve each week. How many tickets in total over 4 weeks?', '75', 'Add each week.', ['Weeks: 40, 20, 10, 5.', '40 + 20 = 60, 60 + 10 = 70.', eq('70 + 5 = 75 tickets')], check=75)
K.calc('h', 'On exit day 3 FDE accounts exist on each of 4 customer systems, plus 2 shared keys to rotate. How many checklist items?', '14', 'Accounts plus keys.', ['Accounts: 3 &times; 4 = 12.', 'Keys: 2.', eq('12 + 2 = 14 items')], check=14)
K.calc('m', 'A restore took 35 minutes in a drill. The recovery time target is 60 minutes. How many minutes of margin are left?', '25', 'Target minus actual.', ['Target: 60 minutes.', 'Actual: 35 minutes.', eq('60 &minus; 35 = 25 minutes of margin')], check=25)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('busf', 'e', 'Bus factor of a team',
         '<p>Write <code>bus_factor(skills)</code>. <code>skills</code> is a dictionary from a skill name to a list of people who can do it. Return the smallest number of people for any one skill. A skill with an empty list counts as 0.</p>',
         '''
def bus_factor(skills):
    # your code here
    pass
''', [('bus_factor({"deploy": ["FDE", "Priya"], "restore": ["FDE"]})', 1), ('bus_factor({"deploy": ["A", "B"], "restore": ["B", "C"]})', 2), ('bus_factor({"evals": []})', 0), ('bus_factor({"a": ["x", "y", "z"]})', 3)],
         '''
def bus_factor(skills):
    return min(len(people) for people in skills.values())
''', 'Take the length of each list, then the minimum.', '<p>One number tells the sponsor how fragile the team is.</p>')
K.assign('blocks', 'm', 'What blocks sign off',
         '<p>Write <code>blockers(h)</code>. <code>h</code> is a dictionary with <code>runbook_used</code> (True or False), <code>drill_age_days</code> (a number), <code>owners</code> (a dictionary from part to a name or None) and <code>open_accounts</code> (a list). Return a list of strings in this order: <code>"runbook"</code> if the runbook was not used, <code>"drill"</code> if the drill is more than 90 days old, <code>"owner:PART"</code> for each part with no owner in the order given, and <code>"access:NAME"</code> for each open account. Return an empty list when nothing blocks.</p>',
         '''
def blockers(h):
    # your code here
    pass
''', [('blockers({"runbook_used": True, "drill_age_days": 10, "owners": {"app": "Priya"}, "open_accounts": []})', []),
      ('blockers({"runbook_used": False, "drill_age_days": 120, "owners": {"app": "Priya", "evals": None}, "open_accounts": ["vpn"]})', ['runbook', 'drill', 'owner:evals', 'access:vpn']),
      ('blockers({"runbook_used": True, "drill_age_days": 90, "owners": {"a": None, "b": None}, "open_accounts": []})', ['owner:a', 'owner:b'])],
         '''
def blockers(h):
    out = []
    if not h["runbook_used"]:
        out.append("runbook")
    if h["drill_age_days"] > 90:
        out.append("drill")
    for part, person in h["owners"].items():
        if not person:
            out.append("owner:" + part)
    for acct in h["open_accounts"]:
        out.append("access:" + acct)
    return out
''', 'Check each rule in order and append a short code for every failure.', '<p>A checklist the program enforces is a checklist nobody forgets on a busy exit day.</p>')

K.must('Handed over', 'The customer team runs, fixes and changes the system alone, and has done it while you watched.')
K.must('Bus factor', 'The fewest people who know any one skill. Aim for 2 or more after the FDE leaves, with a named deputy per part.')
K.must('Shadow then reverse', 'You do it while they watch, they do it while you watch, then they do it alone.')
K.must('AI ownership', 'Prompts, the eval set, the judge and the model version each get a named owner and a re-eval date or trigger.')
K.must('Prove and exit', 'Run an operational acceptance test with deploy, rollback, restore, rotation and kill switch, end hypercare on a written test, and remove all access.')

T = K.topic(
    slug='fd-handover', topic='fd-handover', step=(1, 'Hand over and feed back', 'fd-g1', 'Leave the customer in good hands and turn field lessons into product.', 'Advanced'),
    title='Handover, training and hypercare', short='Handover', badge='6.1', minutes=55,
    lead='Leave a system the customer can run without you: what handed over means, runbooks and the account README, owners and the bus factor, shadow then reverse shadow, who owns prompts and evals, restore drills, hypercare and the exit checklist.',
    desc='handover, runbook, account README, ownership matrix, RACI, bus factor, reverse shadow, training, prompt ownership, eval ownership, operational acceptance test, restore drill, hypercare, access removal',
    summary='Hand the system to named owners at the customer, train them by reverse shadowing, prove it with drills, support them through hypercare and close your access.',
    keywords=['handover', 'runbook', 'bus factor', 'reverse shadow', 'hypercare'],
    recap='<p>Name the owners, move the skills, prove it with drills, then leave cleanly.</p>',
    added='2026-12-19')
