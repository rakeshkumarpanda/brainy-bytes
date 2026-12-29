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
<h3>The village fair</h3>
<p>A village wants to hold a fair on the meadow by the church. The mayor signs and pays for the tent. The baker&rsquo;s wife wants it more than anybody else and phones everyone. Two hundred people will come. And then there is the man from the fire brigade, whom hardly anybody knows, who looks at the plan three days before and says: &ldquo;There is no second exit here.&rdquo; After that there is no fair until there is a second exit.</p>
<p>If you had asked in the village who is important for the fair, everyone would have named the mayor and the baker&rsquo;s wife. Nobody would have thought of the fire brigade.</p>
<p>With each project at a customer there is this cast. The people who can stop you are often precisely the ones who do not come to any meeting.</p>
{table(['Role', 'Who it usually is', 'What they care about', 'What they need from you'], [
    ['Economic buyer', 'The executive who owns the budget', 'Money, risk, the business number', 'Short updates on outcome, risk and any ask'],
    ['Sponsor', 'The leader who owns the problem, often the economic buyer', 'The success measure moving', 'Early bad news with options, and decisions to make'],
    ['Champion', 'A respected insider who wants this to work and can influence decisions', 'Looking good, their team\u2019s pain going away', 'Material they can reuse, wins they can show'],
    ['Coach', 'A friendly power user who cannot make decisions', 'Their own daily work', 'Listening, and credit for their ideas'],
    ['Users', 'The people who do the work', 'A tool that saves them time and does not embarrass them', 'Shadowing, quick fixes, honest training'],
    ['Blocker', 'Someone who loses something if this works', 'Their team, their budget, their system', 'Early involvement and a real role'],
    ['Gatekeepers', 'IT security, procurement, legal, privacy', 'Rules met, risk written down', 'Complete answers in their format, early']])}
<h3>The roles one by one</h3>
<p>The economic buyer has the budget. They think in money and risk and will read two lines from you a month.</p>
<p>The sponsor has the problem. If the claims lie around for nine days, they get the phone calls. With small customers it is the same person.</p>
<p>The champion is the most valuable one. They work there, are respected, and want it to succeed. When you are not in the room, they speak for you. A champion needs things they can use: a number, a picture, a sentence that they can say in the next meeting.</p>
<p>A coach is often confused with a champion, and the box below explains the difference. A coach is friendly, tests everything and gives you tips. But if it comes down to it, they cannot decide anything. If you have three coaches and no champion, you feel very welcome, and the project ends all the same.</p>
{note('PostHog\u2019s customer success handbook makes the same split: a friendly power user who cannot make decisions is a coach, not a champion.', 'tip')}
<h3>The one who loses something</h3>
<p>Somewhere there is a person for whom your success is bad news. The one who built the old system. The department whose work will become less. This person will not say &ldquo;I am against it&rdquo;. They will ask very many questions, or not answer for a week.</p>
<p>It hardly ever helps to go around them. Go to them early, ask what will get worse for them, and give them a real part. Whoever built the old system knows better than anybody where the traps are. You need this person.</p>
{wwh('A power and interest grid places each person by how much they can change the outcome (power) and how much they care about it (interest), and gives each corner a way of working with them.',
     'You cannot meet everyone every week. The grid shows where your time is worth most, and who could block the work while you are not looking.',
     'List the people, score power and interest from 0 to 10, place them, give each quadrant its strategy, and make sure every high power person has a named owner on your side.')}
{viz('fdstakegrid')}
<h3>Five people on a field</h3>
<p>In the animation five people from a hospital are placed on a field: how much power, how much interest. The chief nursing officer has 9 and 9, you take care of her closely. The ward nurses have interest 9 and power 3. They get to know everything, but cannot stop anything on their own.</p>
<p>Now the two at the top left. The security lead has power 8 and interest 3, the finance director 8 and 2. They do not write to you, and that is why they are easily forgotten. In the last step you see who has a lot of power and nobody on your side who looks after them. In this example there are two.</p>
<p>Enter a person of your own under &ldquo;Add a person&rdquo;, with power and interest, and tick whether somebody looks after them. Then try the bank. There the danger does not come from the bank at all but from the company that runs its computers.</p>
''', kw=['stakeholder', 'economic buyer', 'sponsor', 'champion', 'coach', 'blocker', 'gatekeeper', 'power interest grid'])

K.lesson('raci', 'RACI and the task nobody owns', f'''
<h3>The bin in the shared kitchen</h3>
<p>In a shared flat with five people the bin is always full. Not because everybody is lazy. Each one thinks: somebody will take it out. When it says on the wall &ldquo;Bin: Jonas&rdquo;, it works. When it says &ldquo;Bin: Jonas and Mara&rdquo;, it is full again, because now each of them is waiting for the other.</p>
<p>This little observation explains an astonishing number of project problems.</p>
<h3>Four letters</h3>
<p>For each task there are four parts. Responsible, the one who does it. Accountable, the one who answers for it and may say yes or no. Consulted, those who are asked beforehand. Informed, those who are told afterwards.</p>
<p>The one that matters is the A. Exactly one person for each task. With none, it is the bin without a name. With two, each can stop it, and nobody can release it.</p>
{cfg('raci.csv', RACI_CSV, {1: 'One column per person, with their role in brackets so the sheet reads on its own.', 4: 'A task can have more than one R, but only one A.', 5: 'Support after go live is the row most often left empty. Fill it before you start building.', 7: 'The sponsor is Accountable for the eval sign off, the data owner is Responsible for the labels.'}, 'text')}
{run('raci')}
<h3>What the program finds</h3>
<p>Six tasks, and four are in order. With &ldquo;Own support after go live&rdquo; there is no A. This is the most frequent gap of all, because at the beginning nobody wants to think about it and it becomes embarrassing later on. With &ldquo;Sign off the evals&rdquo; there are two, Priya and Dr Lee. If the two disagree, everything stands still, two days before the date.</p>
<p>Do it with the sponsor in twenty minutes, on one sheet. For the row on which nobody says anything, wait. Do not write a name down to be helpful, least of all your own. The silence is the result.</p>
{table(['Problem the validator finds', 'What it means in real life', 'Fix'], [
    ['No Accountable', 'Nobody can say yes, so the task waits forever', 'Ask the sponsor to name one owner, in writing'],
    ['Two Accountable', 'Two people can each say no, and they will disagree', 'Pick one A, make the other a C'],
    ['No Responsible', 'Someone owns it, nobody does it', 'Name a doer with time in their week'],
    ['Person with no task', 'They are on the list but have no part', 'Remove them, or find out why they are there']])}
{ts('raci_check.ts', RACI_TS, {2: 'One row per task, with a role letter per person.', 14: 'Collect the letters of one row.', 15: 'Count the Accountable letters.', 17: 'Zero or two Accountable is the most common problem.', 23: 'This prints two problems: support has no owner, and the evals have two.'})}
{see('manual-testing', 'sdlc', 'The software development life cycle', 'Where roles and sign offs sit in the life cycle of a software project.')}
<h3>Do not make it too big</h3>
<p>A table with 60 rows gets filled in once and never opened again. Take the eight to ten tasks at which something could go wrong: giving out access, releasing data, naming the measure, signing off the tests, approving the start, running it afterwards. With each row ask: would there be a quarrel or a standstill here if it were unclear? If not, leave it out.</p>
''', kw=['RACI', 'responsible', 'accountable', 'consulted', 'informed', 'owner', 'unclear ownership'])

K.lesson('gates', 'Gatekeepers: security, procurement and legal', f'''
<h3>The customs officer</h3>
<p>You are standing at a border with a van full of furniture. There are drivers who grumble at the officer because it is taking so long. And there are those who have three copies of the list ready, in the order in which the things are loaded. The second ones are through in ten minutes. The officer has nothing against furniture. They have to be able to answer for what they let through.</p>
<p>Security, purchasing, legal and data protection are customs officers. It is their job to say no until the papers are right. They also have fifty other vans in the queue.</p>
{table(['Gatekeeper', 'What they decide', 'What makes yes easy', 'Mistake to avoid'], [
    ['IT security', 'Whether your system may connect, and how', 'A one page data flow, the security questionnaire answered honestly, named controls', 'Improvising a control you do not have'],
    ['Privacy or data protection', 'Whether personal data may be used, and how', 'What data, why, where it is stored, how long, who can see it', 'Saying anonymised when it is only masked'],
    ['Procurement', 'Whether a contract or order can be signed', 'The right forms, the vendor details, early warning of the timeline', 'Starting real work before the paper allows it'],
    ['Legal', 'Contract terms, liability, ownership of code', 'Clear answers via your own legal team', 'Agreeing contract terms yourself in a meeting'],
    ['Enterprise architecture', 'Whether the design fits their standards', 'A diagram in their notation, and the standards you meet', 'Surprising them at the change board']])}
<h3>One question in the second week</h3>
<p>Go to each of these people early and ask: &ldquo;What do you need from us so that you can say yes?&rdquo; This question surprises them, as most people only come when it is urgent. You get a list, and often it is shorter than you feared.</p>
<p>And answer in their form. If they have a table with 140 questions, fill in the table, and do not send your nice brochure with &ldquo;It&rsquo;s all in there&rdquo;. If you do not have something, write &ldquo;No, planned for the third quarter&rdquo;. An honest no in a questionnaire is a point to discuss. A discovered untruth is the end.</p>
{field('the gatekeepers', [
    ['The security review has not started after three weeks', 'Ask the security lead what is missing, and offer a 30 minute walk through of the data flow'],
    ['Procurement says the order form needs a new vendor number', 'Ask your account team to send the forms today, and tell the sponsor the date at risk'],
    ['Legal asks who owns the code you write onsite', 'Do not answer from memory. Pass the question to your own legal team and note it in the decision log'],
    ['Architecture wants their diagram style', 'Redraw it in their style, it costs an hour and saves a meeting']])}
<h3>Three sentences you should not say</h3>
<p>&ldquo;The data is anonymous&rdquo;, if only the names are missing. With date of birth, place and illness a person can be found quickly, and whoever works in data protection hears immediately that you do not know the difference.</p>
<p>&ldquo;That&rsquo;s just a formality.&rdquo; Perhaps for you. For them it is their job.</p>
<p>&ldquo;Of course the code belongs to you.&rdquo; This is a legal question worth a lot of money. Say: &ldquo;I will pass this on to our legal department, and you will have an answer by Thursday.&rdquo; Then write it down and make sure that the answer comes on Thursday.</p>
{see('fde', 'fd-secreview', 'Passing the customer\u2019s security review', 'The customer\u2019s environment part shows the security review and the questionnaire in depth.')}
''', kw=['gatekeeper', 'IT security', 'procurement', 'legal', 'privacy', 'enterprise architecture', 'security questionnaire'])

K.lesson('threads', 'Many threads, and the champion who leaves', f'''
<h3>A rope of many threads</h3>
<p>A climbing rope consists of many thin threads. If one of them tears, nothing happens. If you hang on a single wire, you are safe exactly as long as the wire holds, and you do not see beforehand when it will stop.</p>
<p>In many projects everything hangs on one person. They made the first call, opened all the doors, know everybody. And one Tuesday they write that they are leaving at the end of the month.</p>
{run('threads')}
<h3>Three customers, three states</h3>
<p>The program counts with whom there was contact in the last month, and from which team. The insurer has three people in three teams, a low risk. The hospital has one, a high one. The shop is interesting: two people, but both from the same team. If this team is moved or cut, both are gone at once.</p>
<p>So it is not about the number but about the different places. One person from the department, one from IT, one from management. Three threads that do not tear at the same time.</p>
{story('When a champion leaves', 'PostHog handbook', '<p>PostHog\u2019s customer success handbook gives a short process. Flag the account as a churn risk if no other champion remains. Run a handover check, because things tied to one person break without warning when that person leaves: the owner of the organisation, the billing email, personal API keys, integrations, exports and alerts. Find a new champion among active users and admins, and then build a second champion in another team. Close the loop when the checklist is done.</p>', 'https://posthog.com/handbook/customer-success/champion-leaves')}
<h3>What hangs on the name</h3>
<p>The list from the handbook is worth copying. Often access is registered on the person who left. The invoice goes to their email address. An automatic report runs with their key. On the day on which their account is closed, things stop that nobody connects with them.</p>
<p>So look through this list as long as they are still there. One afternoon with them is enough, and it is easy to ask for, because people who leave usually like to leave things tidy.</p>
{steps('Re-onboarding a new champion', [
    '<b>Day 1</b>: ask for 30 minutes. Listen first: what do they want from this work, and what worries them.',
    '<b>Day 2</b>: send a one page history: the problem, the measure, the results in their numbers, the decisions made and by whom.',
    '<b>Week 1</b>: check everything tied to the old champion: accounts, keys, alerts, meeting invites, approvals.',
    '<b>Week 2</b>: agree what stays, what changes and the next review date. Update the RACI and the account plan.',
    '<b>Week 3</b>: introduce them to the users who get value today, so they hear it first hand.'])}
<h3>The new one is not the old one</h3>
<p>The most frequent mistake with a new contact is to go on as before. You explain to them what was decided. But they did not decide it. They have their own boss, who expects something new of them.</p>
<p>So begin by listening. What do they want to achieve in their first half year. And then show them how your project helps with it, in their words and not in those of the person before. Sometimes this means that something changes. That is cheaper than somebody who politely goes along for three months and then drops it.</p>
{field('relationships with several people', [
    ['All your contacts sit in one team', 'Ask the sponsor to name one person in IT and one in operations to join the weekly demo'],
    ['The champion is going on leave for three months', 'Agree a stand in and introduce them before the leave starts'],
    ['A new executive arrives with a rival project', 'Offer a short briefing with results in numbers, and ask what they want to achieve'],
    ['You learn on a call that the champion resigned', 'Flag the risk to your account team that day and start the re-onboarding steps']])}
''', kw=['multi threading', 'champion leaves', 'single threaded', 're-onboarding', 'relationships', 'churn risk'])

K.lesson('steer', 'Steering committees, decision logs and three sentence updates', f'''
<h3>Asking the captain</h3>
<p>On a big ship the officers do not report everything to the captain that has been measured during the night. They say: &ldquo;We are on course. In front of us there is fog. Shall we slow down or go round it to the south? I recommend the south.&rdquo; The captain asks one question and decides.</p>
<p>If they reported all the readings, the captain would have a lot of paper, and the ship would be in the fog.</p>
{tmpl('Steering committee agenda (45 minutes)', """Chair: claims director (sponsor)      Notes and decision log: FDE
Sent 2 days ahead, with the status note attached

1. Outcome so far (5 min)     time to first read 9 days -> 2 days on 40 percent of claims
2. Decisions needed (20 min)
   D1. Widen to motor claims in May?          options A, B, recommendation A
   D2. Who owns support after go live?        options: platform team or claims ops
3. Risks and asks (10 min)    data access for motor claims, 2 weeks late
4. Next review date (5 min)
5. Any other business (5 min)""")}
<h3>How a meeting becomes a decision</h3>
<p>Look at the times in the agenda. Of 45 minutes, 20 are for decisions, and the report has 5. In most meetings it is the other way round. There the report takes 40 minutes, and the decision is postponed to the next one because of lack of time.</p>
<p>A decision is prepared in such a way that one can say A or B, with a recommendation. &ldquo;How shall we go on with the motor claims?&rdquo; is not a question that eight people can answer in ten minutes. &ldquo;Widen in May, or wait for the tests? We recommend May&rdquo; is one.</p>
<p>And it goes out two days beforehand. Whoever is surprised in the meeting says no as a precaution, or &ldquo;We&rsquo;ll have to think about it&rdquo;.</p>
{tmpl('Decision log', """ID   Date        Decision                                   Decided by        Options considered
D1   2026-04-14  Widen to motor claims from 12 May          Steering, chair   A: widen now  B: wait for evals
D2   2026-04-14  Platform team owns support after go live   Sponsor           platform team, claims ops
D3   2026-04-28  Keep human approval on all refunds         Sponsor, legal    full auto, sample review, all review""")}
<h3>Why the rejected options are listed as well</h3>
<p>In the log there is a column on the right with the options that were considered. It looks superfluous. But in four months somebody will ask: &ldquo;Why didn&rsquo;t you just automate everything?&rdquo; Then it says there that this was discussed on 28 April, that legal was in the room, and that it was decided that a person looks at each refund.</p>
<p>Without this column you hold the discussion a second time.</p>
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
<h3>Three sentences in the lift</h3>
<p>Outcome, risk, request. &ldquo;The claims are now read in 2 days instead of 9, with 40 percent of them. The risk is the motor claims, where the access is two weeks late. I need a word from you to the data owner this week.&rdquo;</p>
<p>Practise this until it takes twenty seconds. You always need it, and always without warning: in the corridor, at the coffee machine, at the end of a call when somebody has only one more minute. Whoever is not prepared says &ldquo;Quite well, really&rdquo;, and the chance is gone.</p>
{see('fde', 'fd-writing', 'Writing for customers and your own team', 'The next part of this step covers the written side: status notes, memos and recap emails.')}
''', kw=['steering committee', 'agenda', 'chair', 'decision log', 'executive communication', 'outcome risk ask'])

K.lesson('ownside', 'Your own side, and other vendors in the room', f'''
<h3>Two waiters and one table</h3>
<p>In a restaurant one waiter promises the guests that the kitchen can do the fish without the sauce. The second knows that the sauce is already on it. If he says at the table &ldquo;My colleague doesn&rsquo;t know what he&rsquo;s talking about&rdquo;, the evening is over for everyone. If he goes to his colleague, they agree on something, and come back together, with an apology and a suggestion, the guests will tell the story with a smile.</p>
{steps('Fixing an over-promise from your own sales team', [
    '<b>Check the facts</b>: what exactly was promised, to whom, and in writing or out loud.',
    '<b>Talk to the account executive privately</b>: show what is possible by when, with the evidence.',
    '<b>Agree one plan</b>: what you can deliver, by when, and what moves to a later phase.',
    '<b>Reset with the customer together</b>: the account executive opens, you explain the plan and the reasons.',
    '<b>Write it down</b>: update the scope, the decision log and the next review date.'])}
<h3>In front of the customer there is one team</h3>
<p>The salesperson who promised too much is usually not a bad person. They wanted to win, did not know better, and somebody in the meeting nodded. Perhaps it was even you.</p>
<p>First get the facts: what was said, was it in writing. Then talk alone. Not &ldquo;What on earth did you promise there&rdquo; but &ldquo;By June I can do home and travel. For motor I need until August, and here is the reason. How do we put this to them?&rdquo; Salespeople are good at finding a way for this, once they know the truth.</p>
{script('Resetting a promise as one team', [
    ['Account executive', 'We want to update the plan we shared in January. We have learned a lot from your data.'],
    ['FDE', 'Claims triage will be live for home and travel claims in June, as agreed. Motor claims need a data change on your side, so we propose August for those.'],
    ['Customer', 'We were told everything in June.'],
    ['FDE', 'I understand. June for all three would mean skipping the evals on motor claims, and we will not put an untested system in front of your handlers. Here is what each option means for your team.']])}
<p>Look at who speaks first in the conversation. The person who made the promise opens. Then you explain. When the customer says &ldquo;We were told everything in June&rdquo;, nobody says that this was a mistake by sales. You say what June for everything would mean, namely going without the tests.</p>
{table(['Who else is in the room', 'What they want', 'How an FDE works with them'], [
    ['Systems integrator that runs the customer\u2019s stack', 'Keep its contract and billable work', 'Give it a role: it runs and supports the system after go live. Keep interfaces clean and documented'],
    ['A rival AI vendor on another project', 'Win more of the account', 'Stay professional, focus on your measured results, never speak badly of them'],
    ['The customer\u2019s own internal AI team', 'Not be replaced, get credit', 'Build with them, share the code they will own, and name them in every win'],
    ['An outside consultancy writing the strategy', 'Their recommendation to be followed', 'Share data early so their slides match the results']])}
<h3>The company that was there before</h3>
<p>Often there is already another company that looks after the customer&rsquo;s computers and is paid by the hour. For them you are a danger. They will not say so. They will say that the interface cannot be opened before autumn.</p>
<p>Think about what they could gain. Somebody has to run your system later, and you do not want to do it. If you offer them this, in front of the customer, their income goes up through your success. After that, interfaces open surprisingly quickly.</p>
{note('Negotiation and saying no get their own chapter next. This lesson is about whose side you are on. The answer is the customer\u2019s outcome, delivered honestly with your own team.', 'tip')}
{see('fde', 'fd-pushback', 'Saying no, negotiation and expectations', 'How to say no, trade scope for time and reset expectations after a slip.')}
''', kw=['account executive', 'over-promise', 'own side', 'systems integrator', 'other vendors', 'internal team'])

K.lesson('badnews', 'Bad news early, with options, and the escalation ladder', f'''
<h3>The train that is running late</h3>
<p>There are two announcements at a station. &ldquo;The train to Leeds is delayed.&rdquo; And: &ldquo;The train to Leeds is 40 minutes late. If you want to go to York, take the one from platform 4 in ten minutes. We will tell you more at a quarter past.&rdquo; The delay is the same. With the first one people stand around and are angry. With the second half of them go to platform 4.</p>
<p>Bad news makes people less angry than not knowing what to do.</p>
{story('A long outage and slow communication', 'April 2022', '<p>In April 2022 a maintenance script at Atlassian deleted sites for 775 customers, and some were without their products for up to 14 days. The script also deleted customer contact data, so many customers could not file support tickets and Atlassian lacked reliable contacts. Its post-incident review says the company should have started broader communication much earlier.</p>', 'https://www.atlassian.com/engineering/post-incident-review-april-2022-outage')}
<h3>What the story shows</h3>
<p>The deletion was an accident. This can happen to anybody. What people talked about for years was that some customers heard hardly anything for days. On top of it there was a trap that you should check at your own place: the addresses of the customers were deleted together with the data, and the tickets could only be opened by people who had an account. The way to report the problem depended on the thing that was broken.</p>
<p>So keep the most important telephone numbers in a second place. On paper, if necessary.</p>
{tmpl('Bad news email (send the day you know)', """Subject: Motor claims go live will move from 12 May, two options inside

What happened: the motor claims table needs a schema change on your side, and the change
board meets on 20 May.
What it means: motor claims cannot go live on 12 May. Home and travel claims are on track.
Options:
  A. Go live on home and travel on 12 May, motor on 3 June after the change board. (recommended)
  B. Hold everything until 3 June and launch together.
What I need from you: a decision on A or B by Friday, and a word to the change board chair.
Next update: Friday 4pm, whatever you decide.""")}
<h3>Four parts in ten lines</h3>
<p>What happened. What it means for you. What can be chosen, with a recommendation. What we need. And at the bottom the line that calms people most: when the next message will come, no matter what.</p>
<p>This last line must then be kept. If you promise Friday at four and there is nothing new, you write on Friday at four that there is nothing new. Nothing builds trust in difficult times as cheaply as a message that comes when it was announced.</p>
{viz('fdstakeesc')}
<h3>The ladder</h3>
<p>In the animation the blockage gets points: days times weight. Nine days with medium weight are 18. The first rung, the person responsible, always applies. From 6 the person above them, from 14 the sponsor, from 28 your own management. 18 reaches three rungs.</p>
<p>Move &ldquo;Days blocked&rdquo; to 2 and see that the first rung is enough. Then raise the impact, and you will see that with a serious blockage four days bring more than nine with a light one. The rule behind it is more important than the numbers: one rung after the other, and nobody is skipped.</p>
{run('escalate')}
<p>The program calculates three cases. The firewall comes to 8 and goes to the superior. The data access comes to 18 and also goes to the sponsor. The missing credentials for the production database, 8 days with the weight 4, come to 32 and go to everybody, including your own management.</p>
{field('escalating without burning bridges', [
    ['You want to go over someone\u2019s head', 'Tell them first: I will raise this with the sponsor on Thursday unless we unblock it'],
    ['The sponsor is angry about the slip', 'Listen, restate the impact in their words, then walk through the options'],
    ['Your own leadership needs to know', 'Send the same three sentences: outcome, risk, ask, plus what you are doing about it'],
    ['The blocker clears', 'Tell everyone you escalated to, and thank the person who unblocked it']])}
<h3>Do not go behind anyone&rsquo;s back</h3>
<p>Before you go one step further up, tell the person below. &ldquo;I am going to mention this to Dr Lee on Thursday, since otherwise the date will not hold. If we can solve it before then, all the better.&rdquo; In half of the cases it is solved on Wednesday.</p>
<p>And if you do have to go up, they are prepared and not put on the spot. You will need this person for another four months.</p>
{see('cyber-security', 'cy-incident', 'Incident response', 'How security teams communicate during an incident, including who is told and when.')}
<h3>What an unknown gatekeeper costs</h3>
<p>Four people work on a project, 32,000 euros a week. Everything is ready, only the approval of data protection is missing, and nobody knew that it is needed. The next session is in five weeks.</p>
<p>During this time two people can do something else, two keep themselves busy. 5 weeks times 16,000 is 80,000 euros, and the date has gone too. The conversation in the second week that would have prevented it takes an hour.</p>
<p>It is worth drawing the field with the five people for this one hour alone. And it is worth asking everyone at the end: &ldquo;Who else could say no, whom I have not thought of yet?&rdquo;</p>
<h3>A second example: the tram depot in Košice</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zuzana Hudáková was sent to the transport company in Košice, in the east of Slovakia. Her company had a system that hears from the noise of the wheels when a tram needs to go to the workshop. The technical director, Mr Baran, had ordered it. He was enthusiastic, answered each message within the hour, and Zuzana thought that she had never had such an easy customer.</p>
<p>In the second week she drew the field all the same. Baran at the top right, 9 and 9. Then she did not know what to write next. She asked the woman at the gate who else had something to say here. &ldquo;Without Vojto nothing moves&rdquo;, said the woman.</p>
<p>Vojto was the foreman of the workshop, 41 years with the company. He recognised by ear which tram had a flat spot on the wheel. Nobody had told him that there would be a machine for it from now on. He had read it in the company newsletter.</p>
<p>Zuzana went to him in the evening with two coffees. She did not ask what he thought of the system. She asked what a flat spot sounds like. He took her along to the track, and they stood there for an hour in the cold. In the end he said: &ldquo;And what does your thing do when it&rsquo;s raining?&rdquo; She did not know. Nobody had thought of it.</p>
<p>She gave him a real part. Vojto listened to 200 recordings and said what was wrong. In the table he became the one who answers for the labels. Without him the system would have been useless in rain.</p>
<p>In the seventh week Mr Baran wrote that he had accepted a job in Bratislava. Four weeks before, this would have been the end. Now there were three threads: Vojto, the head of IT, and a planner who made the rosters from the results. Zuzana wrote a page for the successor: 31 percent fewer trams that break down during the day, measured by the workshop itself, the names of those who had helped, the five decisions made up to now.</p>
<p>The successor was a calm woman called Dr Šimková. She read the page, and then she said that she would first like to talk to somebody from the workshop. Zuzana sent her to Vojto. After half an hour Dr Šimková came back and asked when the second depot would get it.</p>
<p>There was also some bad news. In the ninth week it came out that the sensors for the older trams would be delivered three weeks late. Zuzana phoned on the same afternoon, with two options. Later Dr Šimková told her that it had been this call, and not the 31 percent, that had convinced her.</p>
<h3>A wrong belief: politics is something for others</h3>
<p>Many engineers say: &ldquo;I don&rsquo;t take part in politics here. I just do good work.&rdquo; It sounds modest, and what they mean by it is that they do not want to intrigue. That is right.</p>
<p>But finding out who is affected, whom one has forgotten and who is afraid of losing something is not intrigue. It is care. Vojto had not been against the system. Nobody had spoken to him.</p>
<p>Whoever takes no notice of this does not stay out of it. They only find out later what has been decided about them.</p>
''', kw=['bad news', 'escalation ladder', 'options', 'recommendation', 'Atlassian outage', 'communication'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Draw the field in the first week, and look for the ones at the top left who do not write to you. For each task there is exactly one name that answers for it. Ask the gatekeepers what they need before they have to say no. Let the project hang on three threads and not on one. Say outcome, risk and request in three sentences. And bad news goes out on the same day, with two options and the time of the next message.</p>
<p>Something for today: take a project you are working on and write down five people with their power and their interest. Then ask a colleague who is missing. The sixth person is the one the exercise was for.</p>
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
