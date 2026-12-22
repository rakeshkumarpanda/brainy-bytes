# Role and the field 1.4: stakeholders, champions and hard conversations. Checked against Atlassian's post-incident
# review of the April 2022 outage (775 customers, up to 14 days), PostHog's customer success handbook page "When a
# champion leaves" (December 2026) and the Palantir, Anthropic and Sierra FDE job posts that name stakeholder
# management up to the C-suite (market.md section 3).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl, script

chapter('fd-stakehold')
K = Kit()

K.code('raci', r'''
# A RACI validator: every task needs exactly one Accountable, at least one Responsible, and every person a task
import csv, io

SHEET = """task,Priya,Sam,Dr Lee,IT security,FDE
Define the success measure,A,C,R,,C
Approve data access,I,,A,R,C
Run the weekly user test,,R,A,,R
Own support after go live,,,,,
Approve the firewall change,,,,A,R
Sign off the evals,A,C,A,,R
"""

rows = list(csv.DictReader(io.StringIO(SHEET)))
people = [p for p in rows[0] if p != "task"]
busy = set()
for row in rows:
    roles = {p: row[p] for p in people if row[p]}
    busy.update(roles)
    accountable = [p for p, r in roles.items() if r == "A"]
    responsible = [p for p, r in roles.items() if r == "R"]
    if len(accountable) != 1:
        print(f"PROBLEM {row['task']}: {len(accountable)} Accountable {accountable}")
    elif not responsible:
        print(f"PROBLEM {row['task']}: nobody is Responsible")
    else:
        print(f"ok      {row['task']}: A = {accountable[0]}")
for p in people:
    if p not in busy:
        print(f"PERSON  {p} has no task at all")
''')

K.code('threads', r'''
# Single threaded accounts: count the people you have a working relationship with, by team, and flag the risk
contacts = {  # account: list of (person, team, last talked, in days ago)
    "Made up insurer": [("Ana", "claims", 3), ("Ben", "claims", 40), ("Cara", "IT", 5), ("Dev", "finance", 12)],
    "Made up hospital": [("Dr Lee", "wards", 2)],
    "Made up retailer": [("Eli", "stores", 8), ("Fay", "stores", 9)],
}

for account, people in contacts.items():
    warm = [(n, t) for n, t, days in people if days <= 30]      # talked in the last month
    teams = {t for _, t in warm}
    if len(warm) <= 1:
        risk = "HIGH: single threaded, one move or resignation ends the relationship"
    elif len(teams) == 1:
        risk = "MEDIUM: several people, but all in one team"
    else:
        risk = "low"
    print(f"{account:17s} {len(warm)} warm contacts in {len(teams)} team(s)  risk {risk}")
''')

K.code('escalate', r'''
# The escalation ladder: days blocked times an impact weight decides how far up the news must go
RUNGS = [("peer who owns the task", 0), ("their manager", 6), ("the sponsor", 14), ("your own leadership", 28)]
WEIGHT = {"low": 1, "medium": 2, "high": 4}

def climb(days, impact):
    score = days * WEIGHT[impact]
    told = [name for name, need in RUNGS if score >= need]
    return score, told

for blocker, days, impact in [("Firewall change for the model API", 4, "medium"),
                              ("Data access for the eval set", 9, "medium"),
                              ("Production database credentials", 8, "high")]:
    score, told = climb(days, impact)
    print(f"{blocker}: {days} days x {WEIGHT[impact]} = {score}. Tell: {', '.join(told)}")
''')

RACI_TS = '''// A RACI validator: one Accountable per task, at least one Responsible
type Row = { task: string; roles: Record<string, string> };

const sheet: Row[] = [
  { task: "Define the success measure", roles: { Priya: "A", Sam: "C", DrLee: "R" } },
  { task: "Own support after go live", roles: {} },
  { task: "Sign off the evals", roles: { Priya: "A", DrLee: "A", FDE: "R" } },
  { task: "Approve the firewall change", roles: { Security: "A", FDE: "R" } },
];

function problems(rows: Row[]): string[] {
  const out: string[] = [];
  for (const r of rows) {
    const values = Object.values(r.roles);
    const a = values.filter((v) => v === "A").length;
    const resp = values.filter((v) => v === "R").length;
    if (a !== 1) out.push(`${r.task}: ${a} Accountable`);
    else if (resp === 0) out.push(`${r.task}: nobody Responsible`);
  }
  return out;
}

for (const p of problems(sheet)) console.log("PROBLEM", p);'''

RACI_CSV = '''task,Priya (sponsor),Sam (nurse lead),Dr Lee (data owner),IT security,FDE
Define the success measure,A,C,R,,C
Approve data access,I,,A,R,C
Run the weekly user test,,R,A,,R
Own support after go live,A,,,,R
Approve the firewall change,I,,,A,R
Sign off the evals,A,C,R,,R'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('map', 'Who is who around a deployment', f'''
{talk('Think of a school trip. The head teacher decides if it happens and signs the cheque. One keen teacher pushes for it and organises everything. The pupils are the ones who actually go. The school nurse and the bus company can each stop it on the day if their rules are not met. A deployment at a customer has the same cast. Someone pays, someone champions, many people use it, and a few gatekeepers can block it. An FDE learns who each person is in the first week, what each one cares about, and how often each one needs to hear from you.')}
{table(['Role', 'Who it usually is', 'What they care about', 'What they need from you'], [
    ['Economic buyer', 'The executive who owns the budget', 'Money, risk, the business number', 'Short updates on outcome, risk and any ask'],
    ['Sponsor', 'The leader who owns the problem, often the economic buyer', 'The success measure moving', 'Early bad news with options, and decisions to make'],
    ['Champion', 'A respected insider who wants this to work and can influence decisions', 'Looking good, their team\u2019s pain going away', 'Material they can reuse, wins they can show'],
    ['Coach', 'A friendly power user who cannot make decisions', 'Their own daily work', 'Listening, and credit for their ideas'],
    ['Users', 'The people who do the work', 'A tool that saves them time and does not embarrass them', 'Shadowing, quick fixes, honest training'],
    ['Blocker', 'Someone who loses something if this works', 'Their team, their budget, their system', 'Early involvement and a real role'],
    ['Gatekeepers', 'IT security, procurement, legal, privacy', 'Rules met, risk written down', 'Complete answers in their format, early']])}
{note('PostHog\u2019s customer success handbook makes the same split: a friendly power user who cannot make decisions is a coach, not a champion.', 'tip')}
{wwh('A power and interest grid places each person by how much they can change the outcome (power) and how much they care about it (interest), and gives each corner a way of working with them.',
     'You cannot meet everyone every week. The grid shows where your time is worth most, and who could block the work while you are not looking.',
     'List the people, score power and interest from 0 to 10, place them, give each quadrant its strategy, and make sure every high power person has a named owner on your side.')}
{viz('fdstakegrid')}
''', kw=['stakeholder', 'economic buyer', 'sponsor', 'champion', 'coach', 'blocker', 'gatekeeper', 'power interest grid'])

K.lesson('raci', 'RACI and the task nobody owns', f'''
{talk('When a job crosses many teams, every team owns a little piece and nobody owns the result. Who looks after the system after go live? Who signs off the evals? If nobody knows, the answer is nobody. A RACI chart fixes this with four letters. R is Responsible, the person who does the work. A is Accountable, the one person who answers for it and says yes or no. C is Consulted, people asked before the decision. I is Informed, people told after it. The golden rule is exactly one A per task. Zero means nobody owns it. Two means two people can each say no, which is almost as bad.')}
{cfg('raci.csv', RACI_CSV, {1: 'One column per person, with their role in brackets so the sheet reads on its own.', 4: 'A task can have more than one R, but only one A.', 5: 'Support after go live is the row most often left empty. Fill it before you start building.', 7: 'The sponsor is Accountable for the eval sign off, the data owner is Responsible for the labels.'}, 'text')}
{run('raci')}
{table(['Problem the validator finds', 'What it means in real life', 'Fix'], [
    ['No Accountable', 'Nobody can say yes, so the task waits forever', 'Ask the sponsor to name one owner, in writing'],
    ['Two Accountable', 'Two people can each say no, and they will disagree', 'Pick one A, make the other a C'],
    ['No Responsible', 'Someone owns it, nobody does it', 'Name a doer with time in their week'],
    ['Person with no task', 'They are on the list but have no part', 'Remove them, or find out why they are there']])}
{ts('raci_check.ts', RACI_TS, {2: 'One row per task, with a role letter per person.', 14: 'Collect the letters of one row.', 15: 'Count the Accountable letters.', 17: 'Zero or two Accountable is the most common problem.', 23: 'This prints two problems: support has no owner, and the evals have two.'})}
{see('manual-testing', 'sdlc', 'The software development life cycle', 'Where roles and sign offs sit in the life cycle of a software project.')}
''', kw=['RACI', 'responsible', 'accountable', 'consulted', 'informed', 'owner', 'unclear ownership'])

K.lesson('gates', 'Gatekeepers: security, procurement and legal', f'''
{talk('Gatekeepers are not your enemies. The security lead, the buyer in procurement and the lawyer are paid to say no unless the rules are met, and they are usually busy with fifty other vendors. If you treat them as a nuisance, your work joins the back of their queue. If you give them complete answers in the format they want, early, and explain the data flow in plain words, they can say yes quickly. A good FDE meets each gatekeeper in the first two weeks and asks one question: what do you need from us to say yes?')}
{table(['Gatekeeper', 'What they decide', 'What makes yes easy', 'Mistake to avoid'], [
    ['IT security', 'Whether your system may connect, and how', 'A one page data flow, the security questionnaire answered honestly, named controls', 'Improvising a control you do not have'],
    ['Privacy or data protection', 'Whether personal data may be used, and how', 'What data, why, where it is stored, how long, who can see it', 'Saying anonymised when it is only masked'],
    ['Procurement', 'Whether a contract or order can be signed', 'The right forms, the vendor details, early warning of the timeline', 'Starting real work before the paper allows it'],
    ['Legal', 'Contract terms, liability, ownership of code', 'Clear answers via your own legal team', 'Agreeing contract terms yourself in a meeting'],
    ['Enterprise architecture', 'Whether the design fits their standards', 'A diagram in their notation, and the standards you meet', 'Surprising them at the change board']])}
{field('the gatekeepers', [
    ['The security review has not started after three weeks', 'Ask the security lead what is missing, and offer a 30 minute walk through of the data flow'],
    ['Procurement says the order form needs a new vendor number', 'Ask your account team to send the forms today, and tell the sponsor the date at risk'],
    ['Legal asks who owns the code you write onsite', 'Do not answer from memory. Pass the question to your own legal team and note it in the decision log'],
    ['Architecture wants their diagram style', 'Redraw it in their style, it costs an hour and saves a meeting']])}
{see('fde', 'fd-secreview', 'Passing the customer\u2019s security review', 'The customer\u2019s environment part shows the security review and the questionnaire in depth.')}
''', kw=['gatekeeper', 'IT security', 'procurement', 'legal', 'privacy', 'enterprise architecture', 'security questionnaire'])

K.lesson('threads', 'Many threads, and the champion who leaves', f'''
{talk('If you know only one person at a customer, your whole engagement hangs on one thread. People get promoted, move teams, go on leave or resign. When your only champion leaves, the new person may have other plans, and your project can stop overnight. The fix is called multi threading: build real working relationships with several people in different teams from the first week. Write the value down in the sponsor\u2019s own numbers, so it survives when the people change. And when a champion does leave, treat it as a small project of its own.')}
{run('threads')}
{story('When a champion leaves', 'PostHog handbook', '<p>PostHog\u2019s customer success handbook gives a short process. Flag the account as a churn risk if no other champion remains. Run a handover check, because things tied to one person break without warning when that person leaves: the owner of the organisation, the billing email, personal API keys, integrations, exports and alerts. Find a new champion among active users and admins, and then build a second champion in another team. Close the loop when the checklist is done.</p>', 'https://posthog.com/handbook/customer-success/champion-leaves')}
{steps('Re-onboarding a new champion', [
    '<b>Day 1</b>: ask for 30 minutes. Listen first: what do they want from this work, and what worries them.',
    '<b>Day 2</b>: send a one page history: the problem, the measure, the results in their numbers, the decisions made and by whom.',
    '<b>Week 1</b>: check everything tied to the old champion: accounts, keys, alerts, meeting invites, approvals.',
    '<b>Week 2</b>: agree what stays, what changes and the next review date. Update the RACI and the account plan.',
    '<b>Week 3</b>: introduce them to the users who get value today, so they hear it first hand.'])}
{field('relationships with several people', [
    ['All your contacts sit in one team', 'Ask the sponsor to name one person in IT and one in operations to join the weekly demo'],
    ['The champion is going on leave for three months', 'Agree a stand in and introduce them before the leave starts'],
    ['A new executive arrives with a rival project', 'Offer a short briefing with results in numbers, and ask what they want to achieve'],
    ['You learn on a call that the champion resigned', 'Flag the risk to your account team that day and start the re-onboarding steps']])}
''', kw=['multi threading', 'champion leaves', 'single threaded', 're-onboarding', 'relationships', 'churn risk'])

K.lesson('steer', 'Steering committees, decision logs and three sentence updates', f'''
{talk('Busy leaders meet once or twice a month in a steering committee to make the big decisions on a project. If the meeting is a long slide show, nothing gets decided and everyone leaves annoyed. A good steering meeting has a short agenda sent in advance, one chair who runs it, decisions the group is asked to make, and a decision log that records each one. When you speak to executives, say three things in three sentences: the outcome so far, the main risk, and what you need from them. Engineers want the how. Executives want the so what.')}
{tmpl('Steering committee agenda (45 minutes)', """Chair: claims director (sponsor)      Notes and decision log: FDE
Sent 2 days ahead, with the status note attached

1. Outcome so far (5 min)     time to first read 9 days -> 2 days on 40 percent of claims
2. Decisions needed (20 min)
   D1. Widen to motor claims in May?          options A, B, recommendation A
   D2. Who owns support after go live?        options: platform team or claims ops
3. Risks and asks (10 min)    data access for motor claims, 2 weeks late
4. Next review date (5 min)
5. Any other business (5 min)""")}
{tmpl('Decision log', """ID   Date        Decision                                   Decided by        Options considered
D1   2026-04-14  Widen to motor claims from 12 May          Steering, chair   A: widen now  B: wait for evals
D2   2026-04-14  Platform team owns support after go live   Sponsor           platform team, claims ops
D3   2026-04-28  Keep human approval on all refunds         Sponsor, legal    full auto, sample review, all review""")}
{versus('The same news for an executive and for an engineer', ['', 'Executive', 'Engineer'], [
    ['Opening', 'Outcome: claims now get a first read in 2 days instead of 9', 'What changed: the triage service runs on 40 percent of claims'],
    ['Risk', 'Motor claims may slip two weeks because data access is late', 'The motor claims table needs a read grant and a schema change'],
    ['Ask', 'Please ask the data owner to approve access by Friday', 'Please review pull request 214 and the grant script'],
    ['Length', 'Three sentences', 'As long as the detail needs']],
    'Same facts, different first sentence. Lead with what the reader decides or does.')}
{script('Three sentences in the corridor', [
    ['Sponsor', 'How is it going?'],
    ['FDE', 'Claims now get a first read in 2 days instead of 9, on 40 percent of volume. The risk is motor claims, where data access is two weeks late. The ask is a word from you to the data owner this week.'],
    ['Sponsor', 'I will message her today.']])}
{see('fde', 'fd-writing', 'Writing for customers and your own team', 'The next part of this step covers the written side: status notes, memos and recap emails.')}
''', kw=['steering committee', 'agenda', 'chair', 'decision log', 'executive communication', 'outcome risk ask'])

K.lesson('ownside', 'Your own side, and other vendors in the room', f'''
{talk('Not every hard conversation is with the customer. Sometimes the person who promised too much sits on your own side, such as an account executive who told the customer the system would do everything by June. Correct it, but never in front of the customer and never by blaming a colleague. Talk to your account team first, agree the honest plan together, and then reset it with the customer as one team. Other companies may also be in the room. A systems integrator, a firm the customer pays to run its technology, may see you as a threat to its billable work. Give them a real role, such as running the system after go live, and the threat becomes a partner.')}
{steps('Fixing an over-promise from your own sales team', [
    '<b>Check the facts</b>: what exactly was promised, to whom, and in writing or out loud.',
    '<b>Talk to the account executive privately</b>: show what is possible by when, with the evidence.',
    '<b>Agree one plan</b>: what you can deliver, by when, and what moves to a later phase.',
    '<b>Reset with the customer together</b>: the account executive opens, you explain the plan and the reasons.',
    '<b>Write it down</b>: update the scope, the decision log and the next review date.'])}
{script('Resetting a promise as one team', [
    ['Account executive', 'We want to update the plan we shared in January. We have learned a lot from your data.'],
    ['FDE', 'Claims triage will be live for home and travel claims in June, as agreed. Motor claims need a data change on your side, so we propose August for those.'],
    ['Customer', 'We were told everything in June.'],
    ['FDE', 'I understand. June for all three would mean skipping the evals on motor claims, and we will not put an untested system in front of your handlers. Here is what each option means for your team.']])}
{table(['Who else is in the room', 'What they want', 'How an FDE works with them'], [
    ['Systems integrator that runs the customer\u2019s stack', 'Keep its contract and billable work', 'Give it a role: it runs and supports the system after go live. Keep interfaces clean and documented'],
    ['A rival AI vendor on another project', 'Win more of the account', 'Stay professional, focus on your measured results, never speak badly of them'],
    ['The customer\u2019s own internal AI team', 'Not be replaced, get credit', 'Build with them, share the code they will own, and name them in every win'],
    ['An outside consultancy writing the strategy', 'Their recommendation to be followed', 'Share data early so their slides match the results']])}
{note('Negotiation and saying no get their own chapter next. This lesson is about whose side you are on. The answer is the customer\u2019s outcome, delivered honestly with your own team.', 'tip')}
{see('fde', 'fd-pushback', 'Saying no, negotiation and expectations', 'How to say no, trade scope for time and reset expectations after a slip.')}
''', kw=['account executive', 'over-promise', 'own side', 'systems integrator', 'other vendors', 'internal team'])

K.lesson('badnews', 'Bad news early, with options, and the escalation ladder', f'''
{talk('Bad news does not get better with age. If the go live date will slip, the sponsor would much rather hear it three weeks early with two options than the night before with an apology. Good bad news has four parts: what happened, what it means for them, the options with your recommendation, and what you need from them. When a blocker does not move, you climb a ladder one rung at a time: first the person who owns the task, then their manager, then the sponsor, then your own leadership. How fast you climb depends on how long you have been blocked and how much damage it does.')}
{story('A long outage and slow communication', 'April 2022', '<p>In April 2022 a maintenance script at Atlassian deleted sites for 775 customers, and some were without their products for up to 14 days. The script also deleted customer contact data, so many customers could not file support tickets and Atlassian lacked reliable contacts. Its post-incident review says the company should have started broader communication much earlier.</p>', 'https://www.atlassian.com/engineering/post-incident-review-april-2022-outage')}
{viz('fdstakeesc')}
{run('escalate')}
{tmpl('Bad news email (send the day you know)', """Subject: Motor claims go live will move from 12 May, two options inside

What happened: the motor claims table needs a schema change on your side, and the change
board meets on 20 May.
What it means: motor claims cannot go live on 12 May. Home and travel claims are on track.
Options:
  A. Go live on home and travel on 12 May, motor on 3 June after the change board. (recommended)
  B. Hold everything until 3 June and launch together.
What I need from you: a decision on A or B by Friday, and a word to the change board chair.
Next update: Friday 4pm, whatever you decide.""")}
{field('escalating without burning bridges', [
    ['You want to go over someone\u2019s head', 'Tell them first: I will raise this with the sponsor on Thursday unless we unblock it'],
    ['The sponsor is angry about the slip', 'Listen, restate the impact in their words, then walk through the options'],
    ['Your own leadership needs to know', 'Send the same three sentences: outcome, risk, ask, plus what you are doing about it'],
    ['The blocker clears', 'Tell everyone you escalated to, and thank the person who unblocked it']])}
{see('cyber-security', 'cy-incident', 'Incident response', 'How security teams communicate during an incident, including who is told and when.')}
''', kw=['bad news', 'escalation ladder', 'options', 'recommendation', 'Atlassian outage', 'communication'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Cast</b>: economic buyer, sponsor, champion, coach, users, blockers and gatekeepers. Place them on a power and interest grid.',
    '<b>RACI</b>: exactly one Accountable per task. Zero or two means trouble.',
    '<b>Gatekeepers</b>: meet them early and ask what they need to say yes.',
    '<b>Many threads</b>: relationships in several teams, and a re-onboarding plan when a champion leaves.',
    '<b>Steering</b>: an agenda, a chair, decisions and a decision log. Speak to executives in three sentences: outcome, risk, ask.',
    '<b>Your own side</b>: fix over-promises privately first, then reset with the customer as one team. Give integrators a real role.',
    '<b>Bad news</b>: early, with options and a recommendation. Climb the escalation ladder one rung at a time.'],
    'Role and the field 1.5: saying no, negotiation and expectations.')}
{ladder(
    '<p>Know who pays, who champions, who uses and who can block the work.</p>',
    '<p>Keep a RACI and a power grid, and send bad news early with options.</p>',
    '<p>Run a steering committee with a decision log, and keep several threads into every account.</p>',
    '<p>Lead an account through a champion loss, an over-promise and a rival vendor without losing trust.</p>')}
{grow('Name the seven roles around a deployment.', 'Build a RACI for a real project and fix every row the validator flags.', 'Run a steering committee and keep its decision log for a quarter.')}
{lab('Map a real group', 'Pick a group project, a club or a team at work. List six people, score their power and interest, place them on the grid in the animation, and write a RACI for three tasks. Run it through the validator and fix every problem it finds.')}
{files('Two tasks: give each person a strategy on the grid, and find the problems in a RACI.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'In RACI, what does the A stand for?', ['Assistant', 'Accountable', 'Approved', 'Absent'], 1, 'The one who answers for it.', 'Exactly one person is Accountable for each task.')
K.quiz('e', 'Who is a champion?', ['Anyone who likes the tool', 'A respected insider who wants the work to succeed and can influence decisions', 'The vendor\u2019s salesperson', 'The IT security lead'], 1, 'Influence plus enthusiasm.', 'A friendly user who cannot influence decisions is a coach.')
K.quiz('e', 'A person has high power and low interest. Which strategy fits?', ['Manage closely', 'Keep satisfied', 'Keep informed', 'Monitor'], 1, 'Powerful but busy.', 'Short updates, no surprises.')
K.quiz('m', 'A RACI row has two people marked A. What is the problem?', ['None', 'Two people can each say no, so decisions stall', 'Nobody does the work', 'It is too short'], 1, 'One owner.', 'Pick one A and make the other a C.')
K.quiz('m', 'Your only contact at the customer resigns. What should you have done earlier?', ['Nothing', 'Built relationships with several people in different teams from the first week', 'Signed a longer contract', 'Asked them not to leave'], 1, 'Multi threading.', 'One thread is one point of failure.')
K.quiz('m', 'What are the three sentences for an executive update?', ['Background, method, details', 'Outcome, risk, ask', 'Hello, update, goodbye', 'Code, tests, deploy'], 1, 'So what for them.', 'Lead with what the reader decides or does.')
K.quiz('m', 'Your account executive over-promised a June date. Where do you raise it first?', ['In front of the customer at the steering committee', 'Privately with the account executive, then reset with the customer together', 'On social media', 'Never'], 1, 'One team.', 'Never blame a colleague in front of the customer.')
K.quiz('h', 'A systems integrator sees your work as a threat to its contract. Best move?', ['Ignore it', 'Give it a real role, such as running the system after go live, and keep interfaces clean', 'Complain to the customer', 'Hide the code from it'], 1, 'Turn a threat into a partner.', 'Map its incentives and make success good for it too.')
K.quiz('h', 'Which bad news email is best?', ['A long apology the night before go live', 'Sent the day you know, with what happened, what it means, options with a recommendation and the ask', 'A vague note that things are fine', 'No email, wait and see'], 1, 'Early and with options.', 'The sponsor can only choose if they know in time.')
K.quiz('h', 'What does a decision log record?', ['Every chat message', 'The decision, the date, who decided and the options considered', 'Only failures', 'Code changes'], 1, 'Decisions and owners.', 'It stops the same decision being argued again.')
K.quiz('x', 'Interview: tell us about a time a stakeholder blocked your work. What did you do?', ['I waited until they changed their mind', 'I found out what they needed to say yes, gave it to them early, and escalated one rung at a time with options when it still did not move', 'I went straight to their CEO', 'I built a workaround around their control'], 1, 'Understand, then escalate in steps.', 'Interviewers look for empathy, written options and a calm escalation path.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A RACI has 8 tasks. 5 have exactly one A, 2 have none and 1 has two. How many rows need fixing?', '3', 'Count the rows that are not exactly one A.', ['Good rows: 5.', 'Bad rows: 2 + 1.', eq('3 rows to fix')], check=3)
K.calc('e', 'You are blocked for 5 days on a medium impact item (weight 2). What is the escalation score?', '10', 'Days times weight.', ['Days: 5.', 'Weight for medium: 2.', eq('5 &times; 2 = 10')], check=10)
K.calc('m', 'With rungs at 0, 6, 14 and 28, how many rungs are told for a high impact blocker (weight 4) after 4 days?', '3', 'Score first, then count rungs at or below it.', ['Score: 4 &times; 4 = 16.', 'Rungs at most 16: 0, 6 and 14.', eq('3 rungs: peer, their manager and the sponsor')], check=3)
K.calc('m', 'An account has 6 contacts. 2 have not talked to you for over 30 days. What percent of contacts are warm?', '66.7', 'Warm divided by all.', ['Warm: 6 &minus; 2 = 4.', '4 / 6 = 0.667.', eq('about 66.7 percent')], check=66.7, tol=0.05)
K.calc('h', 'A steering committee of 5 leaders meets for 45 minutes. 30 minutes of it are slides. How many leader minutes go to slides?', '150', 'Minutes times people.', ['Slide minutes: 30.', 'Leaders: 5.', eq('30 &times; 5 = 150 leader minutes')], check=150)
K.calc('h', 'A go live slips by 3 weeks. Telling the sponsor the day you know gives them 21 days to adjust. Telling them 2 days before the old date gives 2. How many more days does early news give?', '19', 'Subtract.', ['Early news: 21 days.', 'Late news: 2 days.', eq('21 &minus; 2 = 19 more days')], check=19)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('strategy', 'e', 'A strategy for each stakeholder',
         '<p>Write <code>strategy(power, interest)</code>. Both are scores from 0 to 10. A score of 6 or more counts as high. Return <code>"manage closely"</code> for high power and high interest, <code>"keep satisfied"</code> for high power and low interest, <code>"keep informed"</code> for low power and high interest, and <code>"monitor"</code> otherwise.</p>',
         '''
def strategy(power, interest):
    # your code here
    pass
''', [('strategy(9, 8)', 'manage closely'), ('strategy(8, 2)', 'keep satisfied'), ('strategy(3, 9)', 'keep informed'), ('strategy(2, 2)', 'monitor'), ('strategy(6, 6)', 'manage closely')],
         '''
def strategy(power, interest):
    if power >= 6:
        return "manage closely" if interest >= 6 else "keep satisfied"
    return "keep informed" if interest >= 6 else "monitor"
''', 'Check power first, then interest.', '<p>A rule written as code makes everyone on the account treat people the same way.</p>')
K.assign('raciprob', 'm', 'Find the problems in a RACI',
         '<p>Write <code>raci_problems(rows)</code>. Each row is <code>(task, roles)</code> where roles is a dict from person to a letter <code>"R"</code>, <code>"A"</code>, <code>"C"</code> or <code>"I"</code>. Return a list of messages in row order. A row whose number of A is not exactly 1 gives <code>"TASK: N accountable"</code>. Otherwise a row with no R gives <code>"TASK: nobody responsible"</code>. Good rows give nothing.</p>',
         '''
def raci_problems(rows):
    # your code here
    pass
''', [('raci_problems([("measure", {"Priya": "A", "Sam": "R"})])', []),
      ('raci_problems([("support", {})])', ['support: 0 accountable']),
      ('raci_problems([("evals", {"Priya": "A", "Lee": "A", "FDE": "R"}), ("access", {"Lee": "A", "Sam": "C"})])', ['evals: 2 accountable', 'access: nobody responsible']),
      ('raci_problems([])', [])],
         '''
def raci_problems(rows):
    out = []
    for task, roles in rows:
        letters = list(roles.values())
        a = letters.count("A")
        if a != 1:
            out.append(f"{task}: {a} accountable")
        elif "R" not in letters:
            out.append(f"{task}: nobody responsible")
    return out
''', 'Count the A letters first, then look for an R.', '<p>Running this on every new RACI catches the empty support row before it hurts.</p>')

K.must('The cast', 'Economic buyer, sponsor, champion, coach, users, blockers and gatekeepers each need something different from you.')
K.must('One Accountable', 'Every task in a RACI has exactly one A. Zero means nobody owns it, two means it stalls.')
K.must('Many threads', 'Build relationships in several teams from week one, and re-onboard a new champion as a project of its own.')
K.must('Three sentences', 'Speak to executives with the outcome, the main risk and the ask. Record decisions in a decision log.')
K.must('Bad news early', 'Send it the day you know, with options and a recommendation. Fix your own side\u2019s over-promises privately first.')

T = K.topic(
    slug='fd-stakehold', topic='fd-stakehold', step=(2, 'People and words', 'fd-r2', 'The people around a deployment and the writing that keeps them together.', 'Beginner'),
    title='Stakeholders, champions and hard conversations', short='Stakeholders', badge='1.4', minutes=55,
    lead='The people around a deployment and how to work with each: the power and interest grid, RACI and the task nobody owns, gatekeepers, keeping several threads when a champion leaves, steering committees and decision logs, your own side and other vendors, and bad news early with an escalation ladder.',
    desc='stakeholder management, champion, economic buyer, coach, power interest grid, RACI, gatekeepers, multi threading, champion leaves, steering committee, decision log, executive communication, systems integrator, escalation ladder, bad news',
    summary='Who decides, pays, uses and can block, how to keep each one with you, and how to deliver bad news early with options.',
    keywords=['stakeholders', 'champion', 'RACI', 'steering committee', 'escalation'],
    recap='<p>Know the cast, give every task one owner, keep many threads, speak in outcome, risk and ask, and send bad news early with options.</p>',
    added='2026-12-19')
