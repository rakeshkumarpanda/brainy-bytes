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
<h3>The beekeeper moves away</h3>
<p>A beekeeper has 14 hives at the edge of the forest and is moving to the coast. A young woman from the village wants to take them over. He could give her the key to the hut and a book. In April the bees would swarm, and she would be standing there with the book.</p>
<p>Instead he begins in autumn. She stands next to him. In spring she lifts the frames, and he stands next to her with his hands in his pockets. In June she does it alone, and he drinks coffee on the bench and does not look. In July he moves away. When she calls in September, it is to tell him about the honey.</p>
{wwh('Handover is the planned move of a working system, its knowledge and its duties from the FDE to named people at the customer, proven by those people doing the real tasks alone.',
     'An FDE is one person on a short engagement. If the system only works while that person is in the building, the customer has bought a person, not a product, and it fails the week the FDE leaves.',
     'Agree what handed over means at the start, write the runbooks and the account README as you build, name an owner for every part, train people by shadowing and then reverse shadowing, run a deploy, a rollback and a restore with the customer at the keyboard, support them through a short hypercare period, then close your access.')}
<h3>Two words that sound alike</h3>
<p>To hand something off and to hand something over. The first happens on a day. The second takes a season. You will notice the difference on the first Monday after you have left, at a quarter past nine, when somebody wants to change something and looks around.</p>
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
<h3>Read it from the bottom up</h3>
<p>In the last line it says what it looks like after half a year. &ldquo;Nobody dares to change anything.&rdquo; There are thousands of such systems. They run. Nobody touches them, people walk around them on tiptoe, and at some point somebody buys a new one, since that is easier than understanding this one.</p>
<p>What you built was perhaps very good. But if nobody dares to touch it, it is a statue.</p>
{story('Hand it over for the customer to run', 'December 2026', '<p>Anthropic\u2019s Staff Forward Deployed Engineer post asks the engineer to build agent components and hand them over for the customer to run. a16z, writing about companies that copy the Palantir model, gives the matching advice to document everything so partners can take over. Both treat handover as part of the job from the first week.</p>', 'https://jobs.generalcatalyst.com/companies/anthropic-2-329084eb-3341-4fee-bf5f-ca45f33adaab/jobs/97105001-staff-forward-deployed-engineer')}
{note('Handover, training and documentation appear in 3 of the 12 FDE job posts the course studied. Posts name it less often than building, but every engagement ends with it.', 'tip')}
<h3>The exam at the beginning</h3>
<p>Write down in the first week what somebody has to be able to do at the end without you. Five or six things, each so that one can watch and say &ldquo;yes&rdquo; or &ldquo;no&rdquo;. &ldquo;Priya brings back an old version, alone, in under 15 minutes.&rdquo;</p>
<p>If you do this only in the last week, it becomes a wish. If it is in the contract from the start, then in week three somebody asks: &ldquo;Who is Priya&rsquo;s manager, and does he know that she needs time for this?&rdquo; And this question is the one on which most handovers fail.</p>
{see('fde', 'fd-engage', 'The engagement life cycle', 'Handover is the gate between delivery and generalisation. That chapter shows where it sits in the whole engagement.')}
''', kw=['handover', 'handed over', 'exit criteria', 'definition of done', 'knowledge transfer'])

K.lesson('docs', 'Runbooks, architecture docs and the account README', f'''
<h3>The instructions for the wardrobe</h3>
<p>You are kneeling on the floor among 43 boards. The instructions have pictures, one step per picture, and at the bottom of each a little drawing of what it should look like now. And there is one picture that shows a man who is looking puzzled and a telephone.</p>
<p>Now imagine that instead there were an essay on the history of the wardrobe.</p>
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
<h3>For somebody at two in the morning</h3>
<p>Read these instructions as if you had just been woken up. When do I use this? What do I type? What should I then see? What if I do not see it? It contains no explanation of why the system was built this way. That belongs in a different document, which somebody reads in the daytime with a cup of tea.</p>
<p>The line that is most often missing is &ldquo;Last run by the customer team&rdquo;. If there is a date there, then it is a tool. If nothing is there, it is a guess.</p>
{deep('Write so the reader can act', '<p>A runbook is read under stress, so every step is one action with the exact command and what you should see next. Put the undo next to the do. Name the owner and the date it was last run, because a runbook nobody has used is a guess. Keep diagrams as code, for example in Mermaid, in the same repo as the system. A picture in a slide deck goes stale the day it is drawn, while a diagram in the repo changes in the same pull request as the code.</p>')}
<h3>Let somebody else carry it out</h3>
<p>You cannot test your own instructions. You know that you first have to log in, and so you do not write it down. Give the page to somebody, sit down next to them, and say nothing. It is a torment. At step two they look for something that is obvious to you. Do not help. Write down where they got stuck, and afterwards change the page, not the person.</p>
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
<h3>What cannot be found in any drawing</h3>
<p>The second template is for your own colleagues. Look at the line &ldquo;Watch out&rdquo;: the head of security wants ten working days for each new rule. Whoever knows this saves themselves a bad week. Whoever does not know it sends their request on Thursday and is told off.</p>
<p>And &ldquo;Promises made&rdquo;. This is a line that people prefer to leave out, since it is awkward. Somebody said in a phone call that Arabic documents would come by September. If you do not write it down, the person after you finds out about it in September.</p>
{field('the knowledge you carry', [
    ['A new FDE from your company takes over the account mid year', 'Hand them the account README, then a call where you walk the promises and the open risks'],
    ['The customer asks why a choice was made last spring', 'Point to the decision record, not to your memory'],
    ['A runbook step no longer works after an upgrade', 'Fix the runbook in the same change as the upgrade'],
    ['The only diagram is in a slide deck', 'Redraw it as code in the repo and delete the old one']])}
{see('fde', 'fd-writing', 'Writing for customers and your own team', 'Design docs, ADRs, status notes and the recap email are taught there. This lesson only adds what a handover needs.')}
''', kw=['runbook', 'architecture document', 'ADR', 'decision log', 'account README', 'diagram as code', 'internal handover'])

K.lesson('owners', 'Owners, the ownership matrix and the bus factor', f'''
<h3>The only one who can work the church bells</h3>
<p>In a village one man rings the bells, by hand, with a certain rhythm for each occasion. He has been doing it for 31 years. When he broke his leg, there were no bells for six weeks. Everybody was very sad and sent flowers. Nobody had ever thought of asking him to show somebody.</p>
<p>He had not either. It was his, after all.</p>
{table(['Part of the system', 'Responsible (does it)', 'Accountable (answers for it)', 'Consulted', 'Informed'], [
    ['Releases and rollbacks', 'Platform engineer', 'Platform lead', 'FDE until exit', 'Claims team lead'],
    ['Prompts and their changes', 'Prompt owner (a trained analyst)', 'Head of Claims', 'Platform engineer', 'Users through release notes'],
    ['Eval set and re-eval runs', 'Eval owner', 'Head of Claims', 'Subject experts who label', 'Sponsor'],
    ['Data feed from the claims core', 'Data engineer', 'Data platform lead', 'Claims core vendor', 'Platform engineer'],
    ['Access and keys', 'Identity team', 'Security lead', 'Platform lead', 'FDE on exit day'],
    ['User support, first line', 'Help desk', 'Service manager', 'Champion', 'Vendor support']])}
{note('One name in the Accountable column for every row. A row with two accountable people, or with "the IT team", has nobody accountable. Every row also needs a deputy, because people take holidays.', 'warn')}
<h3>&ldquo;The IT department&rdquo; is not a name</h3>
<p>If it says &ldquo;IT&rdquo; in a field, then everybody in IT thinks that somebody else will do it. Write a name. Then something interesting happens: the person whose name it is calls and says that they did not know anything about this. This is not a mishap. This is exactly what the list was for.</p>
<p>And in the column &ldquo;answers for it&rdquo; only one name. Two people carrying a bucket together each think that the other one has a tight grip.</p>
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
<h3>Six skills, three holes</h3>
<p>In the animation there are six things that somebody has to be able to do. For each it counts how many people can. Deploying: two. Rolling back: one, and that is you. Restoring: one, you. The tests: one, you.</p>
<p>Then you leave, and your name is crossed out everywhere. Three lines are empty. On Saturday night one of these three is needed.</p>
<p>At the end it suggests who should learn what. Type in your own team, with real names, and take somebody away. It is a somewhat unpleasant game, and it takes four minutes.</p>
{run('busfactor')}
<h3>One</h3>
<p>&ldquo;Bus factor of the system: 1.&rdquo; With Omar, Priya and Sam it says &ldquo;0 skills break&rdquo;. Each of the three could stay at home tomorrow. Only with you do three things break. Many people secretly enjoy such a line. It feels as if one were important. In fact it says that the work is not finished yet.</p>
{field('owners at a real customer', [
    ['Nobody wants to own the prompts', 'Show the sponsor the cost of a wrong answer, then ask them to name a person and give that person time in their plan'],
    ['The owner is a customer engineer who is already full', 'Ask their manager to move work off their plate in writing, or reduce what you hand over'],
    ['A customer engineer is the single point of failure', 'Treat it like your own exit. Train a deputy before you leave'],
    ['A systems integrator will run it after go live', 'Name their people in the matrix and train them the same way']])}
''', kw=['ownership matrix', 'RACI', 'bus factor', 'single point of failure', 'deputy', 'owner'])

K.lesson('shadow', 'Training that sticks: shadow, then reverse shadow', f'''
<h3>Learning to park</h3>
<p>You cannot learn how to reverse into a parking space from a video. You can watch 20 of them. You understand everything. Then you are sitting in the car, somebody behind you is honking, and left is right.</p>
<p>At some point somebody has to sit next to you and be quiet. And be allowed to pull the handbrake.</p>
{steps('A four week plan, the common shape', [
    '<b>Week 1, shadow</b>: the FDE does each task and talks through it. The customer engineer takes notes into the runbook.',
    '<b>Week 2, reverse shadow</b>: the customer engineer does the easy tasks (deploy, triage). The FDE watches and corrects the runbook.',
    '<b>Week 3, reverse shadow</b>: the hard tasks (restore, rollback, prompt change with re-eval) with the customer at the keyboard.',
    '<b>Week 4, alone</b>: the customer team runs a full drill and a real release alone. The FDE reads the notes and only steps in if asked.'])}
{viz('fdhandshadow')}
<h3>What is missing in the fourth week</h3>
<p>In the animation there are six tasks and four weeks. Each week the customer&rsquo;s team takes something over, first with you next to them, then without. At the end five are done alone. One is not: the tests. It only came in the last week, and nobody has practised it alone.</p>
<p>This is the picture that you should have in front of you in the first week, not in the fourth. You can see at once what has to be moved forward. It is almost always the thing that nobody likes doing and that everybody says about: &ldquo;We will do that at the very end.&rdquo;</p>
{table(['Who', 'What they need', 'How to train them'], [
    ['Platform or IT engineers', 'Deploy, roll back, restore, rotate keys, read the dashboards', 'Reverse shadow on real tasks, then a drill'],
    ['Prompt and eval owners', 'Change a prompt safely, run the eval suite, read the results', 'Pair on two prompt changes, then they make one alone'],
    ['Help desk, first line', 'Known issues, what to ask the user, when to escalate', 'A one page guide and five real tickets worked together'],
    ['End users', 'How the tool fits their task, what it cannot do, how to report a wrong answer', 'Short sessions in their real workflow, led with the champion'],
    ['Champions and power users', 'Deeper use, how to coach others, the feedback route', 'A small group that meets every week during rollout']])}
<h3>Hands in your pockets</h3>
<p>The second stage is harder for you than for the other person. They are looking for the right window. You see it. It is at the top left. You take a breath. Say nothing. If you say it, then you have clicked, only with a different finger.</p>
<p>There is a simple rule: only speak up if something is about to break that one cannot put back together. Otherwise count to 30. Mostly they find it at 20, and from then on they know where it is.</p>
{deep('When the customer has nobody to hand over to', '<p>Sometimes the team that should take over has no platform or ML skills, or the people named are already fully booked. Make skills a handover gate in the scope, so a missing team stops the exit instead of being found after it. Then pick one of four moves, and agree it in writing with the sponsor: give the team more time and training, simplify the system to what they can run (fewer moving parts, a managed service instead of a self hosted one), hand it to a partner or systems integrator who will run it, or offer a paid managed support tier from your own company. Leaving anyway is not one of the options.</p>')}
{script('Making skills a gate', [
    ['Sponsor', 'We are short of people this quarter. Can you just leave everything documented?'],
    ['FDE', 'I can, but a document alone will not keep it running. Restores and prompt changes need someone who has done them with me watching.'],
    ['Sponsor', 'Then what do you need?'],
    ['FDE', 'Two engineers for four hours a week during the last three weeks. If that is not possible, I will write up the managed support option and the price for your review.']])}
<h3>Do not accept a &ldquo;just write it down&rdquo;</h3>
<p>The person in this conversation is not being malicious. They have too few people, and a document sounds like a solution. Look at the answer: no reproach, but a number. Two people, four hours a week, three weeks. That is something one can say yes or no to. And if it is no, there is another way, with a price.</p>
{see('fde', 'fd-adopt', 'Adoption and change management', 'Training end users, recruiting power users and measuring real use are taught there in full.')}
''', kw=['shadow', 'reverse shadow', 'training plan', 'role based training', 'champions', 'skills gate', 'managed support'])

K.lesson('aiown', 'Who owns the prompts and evals after you leave', f'''
<h3>The aquarium</h3>
<p>You can give somebody a cupboard. You put it there, and in ten years it is still standing there. If you give them an aquarium, you also give them a task. The water changes. The fish grow. One day there is something green. Nobody did anything wrong. This is simply what water does.</p>
<p>A program with a model in it is an aquarium. Many customers think that they have bought a cupboard. Tell them.</p>
{table(['AI artifact', 'What the owner does', 'Cadence or trigger'], [
    ['Prompts (system prompt, templates, tool descriptions)', 'Changes them through review, with an eval run before each release', 'On every change'],
    ['Golden eval set', 'Adds new real cases from production samples, retires stale ones, keeps labels agreed with experts', 'For example every month, made up cadence'],
    ['Rubric and judge prompt', 'Checks the judge still agrees with human labels on a sample', 'When the rubric or the judge model changes'],
    ['Pinned model version', 'Watches the provider\u2019s deprecation dates, tests a candidate on the full suite before switching', 'When a retirement date is announced'],
    ['Retrieval index and its sources', 'Checks freshness, re-indexes, removes withdrawn documents', 'Matches the source update schedule'],
    ['Guardrail and kill switch config', 'Keeps blocked topics current, tests the kill switch', 'In every drill']])}
{run('aiowner')}
<h3>Four lines, two problems</h3>
<p>The first: Sam looks after it, next time on 19 June, fine. The second: nobody, and it has been overdue since 1 April. The fourth: Priya, overdue, and on top of that the model that it needs will be switched off on 1 July.</p>
<p>This last thing surprises people the most. A program that you have bought does not usually disappear by itself. A model does. The provider sends an email with a date. To whom? To the address with which somebody registered back then. If this was yours, and you have gone, nobody reads it.</p>
<p>So go through this on the last day: which addresses do messages like this go to? Take a mailbox that several people read.</p>
{field('the AI part after handover', [
    ['Quality falls slowly and nobody notices', 'The eval owner samples production traces into the eval set on a schedule and a drift alert goes to them, not to you'],
    ['The provider announces that the pinned model version retires', 'The owner runs the acceptance suite on a candidate, compares, and tells users before the switch'],
    ['A business team edits the prompt in production to fix one case', 'Prompts live in the repo, changes go through review and an eval run, and the kill switch can roll back'],
    ['The eval set still reflects the pilot users only', 'Add cases from every new team before they go live']])}
<h3>Who is allowed to change the prompt</h3>
<p>It is only text. Everybody can write text. And so one day somebody with good intentions adds a sentence so that a certain case is right. The case is right. 30 others no longer are, and nobody notices for three weeks.</p>
<p>A sentence in the prompt is a change to the program. It gets a number, somebody else reads it, and the tests run. If you hand over only one single habit, take this one.</p>
{note('The cadences in the table are examples to agree with the customer, not a standard. What matters is that each line has an owner and a date in their calendar.', 'tip')}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'How the eval set, the rubric and the thresholds are built.')}
{see('fde', 'fd-models', 'Model choice, cost and model change', 'Version pinning, deprecation calendars and the migration runbook.')}
{see('fde', 'fd-observe', 'Observability, SLOs and cost', 'Drift alerts and quality dashboards the customer can read.')}
''', kw=['prompt ownership', 'eval ownership', 're-eval cadence', 'model deprecation', 'drift', 'golden set'])

K.lesson('drills', 'The operational acceptance test and restore drills', f'''
<h3>The spare tyre</h3>
<p>In the boot under the mat there is a spare tyre. You know that. When did you last look at it? On a rainy night on the country road many people find out that it is flat too. Or that the jack is at the brother-in-law&rsquo;s.</p>
{steps('The operational acceptance test, run by the customer team alone', [
    '<b>Deploy</b> a small real release through the normal pipeline and check it.',
    '<b>Roll back</b> that release and confirm the old version serves traffic.',
    '<b>Restore</b> the database from the latest backup into a test copy and compare row counts and totals.',
    '<b>Rotate</b> one shared secret and confirm the system still works.',
    '<b>Kill switch</b>: turn the AI feature off, check the old process works, turn it back on.',
    '<b>Record</b> the time each step took against the recovery targets, and any runbook fixes.'])}
{story('Five ways to back up, none of them working', '31 January 2017', '<p>At GitLab an engineer removed the data directory on the primary database by mistake, about 300 GB. The team then found that the regular backups had been failing for some time: the backup script used an older tool version than the database, and the failure emails were being rejected, so nobody knew. They restored from a copy an engineer had made by hand about six hours earlier. About six hours of data was lost, including at least 5,000 projects and about 700 new user accounts, and the copy took about 18 hours. Regular restore drills would have found the broken backups first.</p>', 'https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/')}
<h3>The email that nobody got</h3>
<p>In this story there is a detail that is easily overlooked. The backup did report that it was not working. It sent emails. These emails were rejected on the way. So everything was quiet, and quiet was taken to be good.</p>
<p>Backups are the only thing that reports nothing when it works and also reports nothing when it is broken. The only way to know is to bring something back. Really. With a clock next to you.</p>
{run('restore')}
<h3>40 rows and 19,360</h3>
<p>The program counts first: 40 rows, sum 19,360. Backs it up. Then it does something that hurts even in an exercise: it deletes the table. Then it brings it back and counts. 40 and 19,360.</p>
<p>Why both numbers? If only the rows were counted, all the amounts could be zero. If only the sum were, there could be a row too few with a different one twice as big. Two numbers that do not know about each other are a good witness.</p>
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
<h3>Two questions for the customer</h3>
<p>How much may be lost: an hour, a day? And how long may it take? Most say spontaneously: &ldquo;Nothing, and at once.&rdquo; Then you show them what this costs, and it becomes &ldquo;four hours and until midday&rdquo;.</p>
<p>Write down both, and then measure during the exercise. If you had promised four hours and it takes nine, then today, on a calm Wednesday, is the best day for finding this out.</p>
{see('linux', 'robust-scripts', 'Robust shell scripts', 'set -euo pipefail, traps and logging for scripts like the drill above.')}
{see('git', 'workflows', 'Git workflows', 'Branches, reviews and tags the customer team will use for releases after you leave.')}
''', kw=['operational acceptance test', 'restore drill', 'rollback', 'RPO', 'RTO', 'kill switch', 'backup'])

K.lesson('exit', 'Hypercare, support after you leave and access removal', f'''
<h3>The last day in the holiday flat</h3>
<p>You strip the beds, you empty the fridge, you put the key in the box. And there is a second key, which you had got made because you were with friends. Do you put this one in too? Of course. But do you think of it?</p>
{versus('Hypercare and steady state', ['', 'Hypercare (a short agreed period)', 'Steady state'], [
    ['Who answers first', 'The FDE and the customer team side by side', 'The customer\u2019s help desk'],
    ['Response time', 'Faster than the normal support terms', 'The normal support terms in the contract'],
    ['Daily check', 'A short daily review of errors, tickets and usage', 'A weekly or monthly review'],
    ['Changes', 'Small fixes ship fast with the customer watching', 'Normal release process'],
    ['Ends when', 'Exit criteria are met, for example two quiet weeks, written in the scope', 'The contract ends']],
    'Agree the length and the end test of hypercare in the scope. Without an end test, hypercare quietly becomes the FDE as permanent support.')}
<h3>The weeks afterwards</h3>
<p>For a few weeks after the start you are still close by. This has a name, and more importantly it has an end. &ldquo;Two weeks without a severe error, then normal support begins.&rdquo; Write this sentence down beforehand. Without it nobody is ever offended and nobody ever says stop, and in October you are still answering messages at the weekend.</p>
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
<h3>Six things in the way</h3>
<p>The program looks at whether one is allowed to leave. The answer: no. The last restore exercise was 127 days ago. The tests belong to nobody. A password that you know is still the same. And you still have three open doors: network, cloud, code.</p>
<p>It feels strange to insist that somebody takes away your own access. Do it anyway. If something happens there in half a year, one looks at who could get in. You want to be able to say: &ldquo;Not me, since 27 March, here is the confirmation.&rdquo;</p>
{ts('handover_ready.ts', READY_TS, {2: 'The handover facts as one typed object.', 16: 'Each check adds a plain sentence to the list of blockers.', 19: 'A restore drill older than 90 days blocks sign off.', 21: 'A part with no owner blocks sign off.', 30: 'This sample has one missing owner and one open account, so two items block.'})}
{field('the weeks after the exit', [
    ['Users keep messaging the FDE directly', 'Reply once with the ticket link and the help desk route, and copy the service manager'],
    ['A new request arrives during hypercare', 'Log it as a change request or a field note, not a quiet fix'],
    ['A shared password was never rotated', 'Rotate it now, and add rotation to the exit checklist for next time'],
    ['The customer asks the FDE to stay on longer', 'Bring the account lead in and price an extension or a managed support tier']])}
<h3>If they still write to you</h3>
<p>In the second week a message comes. &ldquo;Quick question…&rdquo; You know the answer, it would take 20 seconds. If you answer, tomorrow there will be another one. And the person who is now responsible never finds out that there was a question.</p>
<p>Answer, but with the way: &ldquo;Omar is looking after this now, I have forwarded it to him, he will be in touch today.&rdquo; The first two times this feels unfriendly. By the third time they write to Omar.</p>
{see('fde', 'fd-incident', 'Debugging and incidents at a customer site', 'Support tiers, triage and the kill switch in depth.')}
{see('fde', 'fd-identity', 'SSO, provisioning and service accounts', 'Deprovisioning and service accounts the customer owns.')}
''', kw=['hypercare', 'support model', 'L1 L2 L3', 'access removal', 'credential rotation', 'deprovisioning', 'exit checklist'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What a missing handover costs</h3>
<p>An example calculation. Afterwards the customer calls you three times a week, each time half an hour, plus as much again to get back into it. Three hours a week, at 120 euros: 360. Over a year a good 18,000. In addition the new customer, for whom you are not really there on three days a week.</p>
<p>The four weeks with a proper handover cost you 40 hours, 4,800 euros. And the calculation leaves out the most important thing: at the end the customer has people who can do it.</p>
<h3>A second example: the tomato farmers of Gozo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Maltese island of Gozo a cooperative of 70 farmers sorts tomatoes and capers. Maria Camilleri had set up a program for them over five months that reads delivery notes and sorts complaints. Her last day was 30 April, and she had written this date on the first page of her notebook, in January.</p>
<p>Next to it were six sentences. &ldquo;Joe brings back the old version alone.&rdquo; &ldquo;Doris restores the data alone.&rdquo; &ldquo;Karmenu changes a sentence in the prompt and runs the tests alone.&rdquo; And so on. In February she showed the page to the manager, Mr Vella. He read it and asked who was supposed to do Karmenu&rsquo;s work in the meantime. She said that this was exactly the question. It took two weeks until there was an answer.</p>
<p>In March Joe sat at the keyboard. He was a man who does everything slowly and nothing twice. She sat next to him on her hands, literally. He read each line of the instructions aloud. At the fourth he stopped. &ldquo;Here it says &rsquo;the usual server&rsquo;. Which is that?&rdquo; She had never noticed. In the end 19 lines had been changed.</p>
<p>The restore was Doris&rsquo;s turn. The clock was running. After 40 minutes the data was back, with one row too few. They searched. Somebody had delivered something while the backup was running. It was not a mistake, but now they knew that one starts it at night and not at noon.</p>
<p>On 14 April Karmenu changed a sentence. Three old cases were no longer right. He was mortified. Maria was delighted, for he had seen it in the tests and not in an angry farmer&rsquo;s complaint.</p>
<p>On the last day the man from the security department went through her list with her. Seven accounts. An eighth occurred to her in the car park: the mailbox to which the provider sends its messages. She went back.</p>
<p>In September she was sent a message with a photo. Joe, Doris and Karmenu in front of a screen, on it a version that she did not know. They had added capers in brine. Underneath it said: &ldquo;We did not ask you. We hope that is all right.&rdquo;</p>
<h3>A wrong belief: it is a compliment if they cannot manage without you</h3>
<p>It feels good. The phone rings, only you know the answer, and everybody is grateful. For a while one could mistake this for success.</p>
<p>But look at it from the outside. The customer has paid for something they cannot use alone. If you are ill, it stands still. If you go on holiday, they are afraid. And you do not get to the next, more interesting task because you are the only person who knows what is going on in the old one.</p>
<p>The best compliment is a different one. They have changed something, and you hear about it by chance.</p>
<h3>What you should take with you</h3>
<p>Handing over takes a season, so begin in the first weeks and write down what somebody has to be able to do alone at the end. Instructions for two in the morning, tested by somebody else. A name in every field and two people for each skill. Hands in your pockets. An aquarium needs somebody who looks after the water. Bring something back, with a clock. And give back the second key too.</p>
<p>Something for today: think of a thing in your family or in your team that only you can do. Show it to somebody this week, with your hands in your pockets.</p>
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
