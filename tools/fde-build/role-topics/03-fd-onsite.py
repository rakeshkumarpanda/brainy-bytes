# Role and the field 1.3: onsite work, travel and ambiguity. Checked against Nabeel Qureshi, "Reflections on Palantir"
# (Airbus in Toulouse, "get on a plane first", pilots spent nearly all their time on data access), the Palantir,
# OpenAI, Anthropic, Cohere and Databricks FDE job posts (travel figures, December 2026), KDnuggets on the FDE role
# and The Pragmatic Engineer, "Is the FDE role becoming less desirable" (March 2026). The Cohere Dubai FDE post asks
# for English and Arabic. LeadDev and PostHog describe context switching across accounts.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl, script

chapter('fd-onsite')
K = Kit()

K.code('assume', r'''
# An assumptions log: every guess you make onsite gets a status, an owner and a date. Print the stale open ones.
from datetime import date

LOG = [  # (assumption, status, who can confirm, date written)
    ("Dates in the export are in UTC", "confirmed", "Data team", date(2026, 3, 2)),
    ("A late discharge means after 11am", "open", "Ward manager", date(2026, 3, 3)),
    ("Only day shift nurses use the planner", "wrong", "Head nurse", date(2026, 3, 3)),
    ("The bed table updates every 15 minutes", "open", "IT platform team", date(2026, 3, 9)),
    ("We may keep test data for 30 days", "open", "Privacy officer", date(2026, 3, 1)),
]

def stale(log, today, days):
    rows = []
    for text, status, owner, written in log:
        age = (today - written).days
        if status == "open" and age > days:
            rows.append((age, text, owner))
    return sorted(rows, reverse=True)

today = date(2026, 3, 12)
counts = {}
for _, status, _, _ in LOG:
    counts[status] = counts.get(status, 0) + 1
print("Status counts:", counts)
print("Open for more than 5 days, chase these first:")
for age, text, owner in stale(LOG, today, 5):
    print(f"  {age:2d} days  {text}  (ask: {owner})")
''')

K.code('batch', r'''
# Context switching across two accounts: count how often you change account in one day, before and after batching
day = ["bank", "clinic", "bank", "clinic", "bank", "bank", "clinic", "bank"]   # one entry per working hour

def switches(hours):
    return sum(1 for a, b in zip(hours, hours[1:]) if a != b)

batched = sorted(day, key=lambda account: account != "bank")   # bank in the morning, clinic after lunch
print("As booked:", " ".join(day))
print("Switches:", switches(day))
print("Batched:  ", " ".join(batched))
print("Switches:", switches(batched))
''')

K.code('travel', r'''
# What a posted travel range means in days away from home, for a year of 230 working days
WORKING_DAYS = 230
posts = {
    "Palantir FDSE": (0.25, 0.50),
    "OpenAI FDE": (0.00, 0.50),
    "Cohere FDE": (0.20, 0.40),
}
for name, (low, high) in posts.items():
    print(f"{name:14s} {low * WORKING_DAYS:5.0f} to {high * WORKING_DAYS:5.0f} days a year away")
weeks = 52
print("Databricks, one trip every 4 to 8 weeks:", weeks // 8, "to", weeks // 4, "trips a year")
''')

ASSUME_TS = '''// Assumptions log: count each status and list open items older than a number of days
type Item = { text: string; status: string; owner: string; day: number };

const log: Item[] = [
  { text: "Dates in the export are in UTC", status: "confirmed", owner: "Data team", day: 2 },
  { text: "A late discharge means after 11am", status: "open", owner: "Ward manager", day: 3 },
  { text: "Only day shift nurses use the planner", status: "wrong", owner: "Head nurse", day: 3 },
  { text: "We may keep test data for 30 days", status: "open", owner: "Privacy officer", day: 1 },
];

function stale(items: Item[], today: number, days: number): Item[] {
  return items.filter((i) => i.status === "open" && today - i.day > days);
}

const counts: Record<string, number> = {};
for (const i of log) counts[i.status] = (counts[i.status] ?? 0) + 1;
console.log("Status counts:", JSON.stringify(counts));
for (const i of stale(log, 12, 5)) {
  console.log(`${12 - i.day} days open: ${i.text} (ask ${i.owner})`);
}'''

TRIP_SH = '''#!/usr/bin/env bash
# trip-prep.sh: run the night before you fly to a customer site
set -u
missing=0
need() { if [ -e "$1" ]; then echo "ok       $1"; else echo "MISSING  $1  ($2)"; missing=$((missing + 1)); fi; }

need "$HOME/offline-docs"            "docs you can read with no network"
need "$HOME/offline-docs/runbook.md" "the customer runbook so far"
need "$HOME/stubs/fake_llm.py"       "a local model stand in for demos without network"
need "$HOME/.ssh/config"             "jump host settings, no keys for customer systems on this laptop"
need "$HOME/trip/contacts.txt"       "sponsor, IT contact and badge office numbers"

if [ "$missing" -gt 0 ]; then echo "$missing item(s) missing, fix before you fly"; exit 1; fi
echo "Ready to travel"'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('plane', 'Why FDEs get on the plane', f'''
<h3>The leak that nobody mentioned</h3>
<p>A house owner phones a roofer: there is a damp patch in the bedroom. The roofer asks questions, and the owner answers as well as they can. Yes, old tiles. No, no storm. On the phone everything points to a broken tile.</p>
<p>Then the roofer comes and looks at the patch. It is not under the roof at all. It is under the bathroom of the neighbours. The owner had not mentioned the neighbours, since nobody had asked about them, and it would never have occurred to them that they could matter.</p>
<p>This is the reason why people still get into aeroplanes although there are video calls. It is not about friendliness. The important thing is mostly what the other person does not mention, because it is a matter of course for them.</p>
{wwh('Onsite work means spending days inside the customer\u2019s building, calendar and systems, with the people who will use what you build.',
     'Real workflows, workarounds and politics only show up in person. Trust also grows faster face to face, which speeds up access and decisions.',
     'Plan each trip with a goal, arrive with access requests already filed, shadow real work, build something small that week, and leave a written note.')}
<h3>What one sees and nobody says</h3>
<p>You are sitting beside somebody in the office of a hospital. On the screen there is the system that the project is about. Beside it there is a sheet of paper with a list in pencil. You ask what it is. &ldquo;Oh, that&rsquo;s only for me. The system doesn&rsquo;t show who was moved during the night.&rdquo;</p>
<p>With this sentence the project has become a different one. No workshop would have brought it to light, because for this person the pencil list is not a problem but the solution.</p>
<p>So look for such things: slips of paper on the edge of the screen, an open spreadsheet, a telephone that is picked up although there is a button for it. Each one marks a place where the system lets people down.</p>
{story('A year in an aircraft factory', 'around 2015', '<p>Nabeel Qureshi spent about a year onsite in Airbus\u2019s factory in Toulouse, building software for A350 production. He describes Palantir\u2019s culture as \u201cget on a plane first, ask questions later\u201d, and notes that early pilots spent nearly all their time negotiating access to data.</p>', 'https://nabeelqu.substack.com/p/reflections-on-palantir')}
{versus('Remote and onsite', ['', 'Remote', 'Onsite'], [
    ['What you learn', 'How people say the work happens', 'How the work really happens'],
    ['Access', 'Requests by email, slow', 'Walk to the IT desk, still slow but visible'],
    ['Trust', 'Built over weeks of calls', 'Built over lunch and a shared problem'],
    ['Cost', 'Cheap, flexible', 'Travel, time away, tiredness'],
    ['Best for', 'Steady build and review', 'Discovery, first week, demos, go live, handover']],
    'Go onsite for the moments that need it, and work remotely in between.')}
<h3>When it is worth going</h3>
<p>Travelling is tiring and expensive. Two days on the road for a meeting that could have been a phone call annoy everybody. There are five occasions on which presence is worth a great deal: the first week, the first time you show something, the first day of real operation, the handover, and when something has gone badly wrong. In between it is quieter and quicker to work from home.</p>
''', kw=['onsite', 'travel', 'get on a plane', 'shadowing', 'trust', 'Airbus'])

K.lesson('firstweek', 'The first week and the first 90 days', f'''
<h3>The first week at a new school</h3>
<p>A child changes school. In the first week they do not know where the toilets are, whom to ask and who sits where. Whoever only waits to be shown everything stands around for a week. Whoever asks for the timetable, finds the caretaker and sits down next to somebody at lunch belongs by Friday.</p>
<p>At a customer you are the new child. Nobody has prepared anything, or something has been prepared that does not work. The question is what you make of it.</p>
{viz('fdonsweek')}
<h3>Fifteen tasks, and only six need access</h3>
<p>In the animation you have five days and a guest badge with which you get into the lobby and no further. No access to any data. It sounds like a wasted week.</p>
<p>Now count along. On Monday three things work, on Tuesday two, on Wednesday one, on Thursday one, on Friday two. That is nine that were done, and six had to wait. The nine are exactly the ones that matter most in the first week: sitting with people, drawing a map of the systems, building something with invented data, showing it, and agreeing on the measure.</p>
<p>Set &ldquo;Access you have&rdquo; to reading rights, and look at which tasks become possible. Then set &ldquo;Days onsite this week&rdquo; to 2. Now you have to choose. The conversations and the watching belong on these two days, since you can write code from home.</p>
{tmpl('First week checklist', """Before you fly
  [ ] access requests filed for accounts, data, network and a customer laptop
  [ ] sponsor, IT contact and badge office numbers saved offline
  [ ] offline copy of docs and a local model stub for demos
Day 1   kickoff, badge, laptop, file anything still missing
Day 2   shadow three users, time each step, note every workaround
Day 3   map systems and data on one page, prototype on synthetic data
Day 4   show the prototype to users, write down what they change
Day 5   agree the success measure, send the week note with open assumptions""")}
<h3>The day before is part of the week</h3>
<p>The first block of the list lies before the flight, and it decides more than all the others. An application that you send off on Monday is approved on Thursday if you are lucky. If you send it off two weeks before, you have access on Monday.</p>
<p>And save three telephone numbers where you can get at them without the internet. At eight in the morning you will be standing at a gate, the company&rsquo;s network does not let you in, and the person who invited you is in a meeting.</p>
{field('the first week', [
    ['Your badge only opens the lobby', 'Ask your sponsor to walk you in, and book a room near the users'],
    ['The customer laptop arrives on Thursday', 'Do discovery and paper maps until then, build on your own laptop with synthetic data only'],
    ['Users are too busy to talk', 'Ask to sit beside them during real work and stay quiet, then ask three questions at the end'],
    ['The sponsor cancels the Friday review', 'Send the week note anyway and book the next slot before you leave']])}
<h3>The note on Friday</h3>
<p>At the end of the week you write half a page. What we saw. What we assume and who can confirm it. What we need and from whom. What happens next week.</p>
<p>This note is worth more than it looks. It forces you to say clearly what you have understood, and the customer reads it and writes back: &ldquo;That is not quite right, the export only runs at night.&rdquo; This is just the sentence you need. So write it even if the meeting on Friday is cancelled. All the more then.</p>
{table(['Long embed', 'Goal', 'Trust you are earning', 'Proof at the end'], [
    ['Days 1 to 30', 'Learn the work and the people', 'You listen, you are careful with data, you deliver small things on time', 'A system map, an assumptions log, a prototype users have touched'],
    ['Days 31 to 60', 'Ship the first real slice', 'Your code runs on their systems without breaking anything', 'The smallest end to end unit live for a few users, with a rollback plan'],
    ['Days 61 to 90', 'Widen and hand over parts', 'Their team trusts your judgement and starts to run what you built', 'A measured result, a runbook, a named owner and the next use case']])}
{note('Some embeds last a year or more, like Qureshi’s time at Airbus. Repeat the 30, 60 and 90 day review every quarter, so the customer sees steady progress and you see when the work has drifted from the outcome.', 'tip')}
<h3>Three months and three kinds of trust</h3>
<p>In the first month they check whether you listen and whether you are careful. In the second whether your things run without breaking anything of theirs. Only in the third do they ask for your opinion.</p>
<p>You cannot swap these around. Whoever explains to people in the first week how they should work may be right about everything, and still nobody will help them in the second month.</p>
''', kw=['first week', '30 60 90 day plan', 'playbook', 'kickoff', 'access request', 'shadowing', 'week note'])

K.lesson('access', 'Working with partial access', f'''
<h3>The new tenant without a key</h3>
<p>You are moving into a flat, but the key will only come on Thursday. You could stand on the pavement until then. Or you could measure the furniture, register the electricity, look at which bakery is nearby, and ask the neighbour through the window whether the cellar is damp.</p>
<p>Waiting for access is the most frequent reason for lost weeks. Rarely because there was nothing to do. Mostly because people said &ldquo;We cannot begin yet&rdquo;.</p>
{table(['Access level', 'What you can do', 'What to chase'], [
    ['None, guest badge', 'Interviews, shadowing, system maps, prototype on synthetic data', 'Accounts, laptop, data request with a named approver'],
    ['Read only on a sample', 'Profile columns, check assumptions, run the prototype on real shapes', 'Read access to the full tables, a dev space'],
    ['Full in a dev space', 'Deploy, run evals on real cases, demo on real data', 'The path to production: change process, reviews, on call'],
    ['Production', 'Run for real users', 'Monitoring, support owner, handover']])}
<h3>Something useful at each stage</h3>
<p>With nothing: talking, watching, drawing, building with invented data. With reading rights for a sample: look at whether the columns contain what their names say. It is never quite so. In the column &ldquo;discharge&rdquo; there may be the planned time, the real one or the one at which somebody found time to enter it.</p>
<p>With full rights in a trial area: let it run on real cases. And only at the end real operation.</p>
<p>Write down which stage you are on and what is missing for the next one, with a name behind it. &ldquo;Waiting for access&rdquo; is not a status. &ldquo;Reading rights for the bed table, requested on Monday, Dr Lee has to agree, asked again on Wednesday&rdquo; is one.</p>
{script('Chasing an access request kindly', [
    ['FDE', 'Hi Sam, the read access request for the bed table went in on Monday. Is there anything missing from it?'],
    ['Sam', 'It needs the data owner to approve. That is Dr Lee, and she is in theatre most mornings.'],
    ['FDE', 'Thanks. I will write a three line summary she can approve from her phone, and copy you. Is after 2pm a good time to ask?'],
    ['Sam', 'Yes, try after 2pm.']])}
<h3>Making it easy to say yes</h3>
<p>Look at what happens in the conversation. Nobody complains. The FDE asks whether something is missing. They learn who really has to decide, and it is a doctor who is in the operating theatre in the morning. Then they do not ask Sam to pass it on. They write three lines that can be answered with &ldquo;yes&rdquo; on a phone, and they ask when is a good time.</p>
<p>The person who has to approve you has forty other things to do and is liable if something goes wrong. Everything that makes it shorter for them, and that shows what is not being asked for, brings you forward. &ldquo;Reading only, only this one table, only until 30 April, no names.&rdquo;</p>
{versus('Where your code runs at a strict customer', ['', 'Customer issued laptop', 'Virtual desktop (VDI)', 'Jump host'], [
    ['What it is', 'A laptop the customer owns, set up by their IT', 'A desktop that runs in their data centre, seen through a window on your screen', 'One hardened server you log in to, then reach inner systems from there'],
    ['What you may install', 'Only their approved software list', 'Usually nothing, or a short approved list', 'Usually nothing, tools must be approved and copied in'],
    ['Typical pain', 'No admin rights, blocked package downloads', 'Lag, no copy and paste out, small screens', 'Every tool and package needs a ticket'],
    ['How to cope', 'Ask for your tool list on day one, use their package mirror', 'Keep notes inside the desktop, never copy data out', 'Prepare an offline bundle of approved packages and scripts in advance']])}
<h3>Working through a keyhole</h3>
<p>At strict customers you do not even get to work on your own computer. In the middle column there is the most frequent case, a desktop that runs in their data centre while you only see its picture. Each keystroke travels there and back. Copying does not work, on purpose.</p>
<p>Whoever knows this can prepare. A list of your tools on the first day. A bundle with all the packages that have been checked beforehand. Notes that stay inside. The worst thing is to find out on site that not even the programming language is installed.</p>
{field('your own tools are blocked', [
    ['Your favourite editor is not on the approved list', 'Use what is approved this week and file a request with the reason, not a workaround'],
    ['pip and npm cannot reach the internet', 'Ask for the customer’s internal package mirror, or send a list of packages for review'],
    ['Copy and paste out of the virtual desktop is disabled', 'That control is deliberate. Write notes inside it, and share only what is approved'],
    ['Your own chat and AI tools are blocked', 'Do not paste customer text into personal tools from your phone. Use only tools the customer approved']])}
{note('Never work around a control to save time. Copying real customer data to your own laptop, a personal cloud drive or a chat tool can end the engagement and break the law. Build on synthetic data until the approved access arrives.', 'warn')}
<h3>The shortcut that ends everything</h3>
<p>At some point somebody friendly will say: &ldquo;I&rsquo;ll just send you the table by email, then you don&rsquo;t have to wait.&rdquo; This is meant kindly. If you accept it, there are real patients in your letter box, and neither you nor this person was allowed to do that.</p>
<p>Say thank you and decline. &ldquo;That&rsquo;s kind, but I&rsquo;m not allowed to have it, and I don&rsquo;t want to get you into trouble.&rdquo; This sentence costs you three days. The other way costs the contract, and possibly this person their job.</p>
{see('fde', 'fd-network', 'Corporate networks, proxies and certificates', 'The customer’s environment part shows how proxies, certificates and offline bundles work in detail.')}
{see('fde', 'fd-dataaccs', 'Getting safe access to customer data', 'The customer\u2019s environment part teaches the access patterns themselves: read replicas, masking and service accounts.')}
''', kw=['partial access', 'synthetic data', 'access request', 'customer laptop', 'VDI', 'jump host', 'data owner'])

K.lesson('ambiguity', 'Acting under ambiguity: ask, assume and label, escalate', f'''
<h3>The recipe with the gap</h3>
<p>You are cooking from your grandmother&rsquo;s recipe. &ldquo;Some salt.&rdquo; You take a pinch, taste, and add more. &ldquo;Mushrooms from the wood.&rdquo; Here you do not guess. You ask somebody who knows about them. And if it says &ldquo;leave out the medicine on this day&rdquo;, you do not ask the neighbour but the doctor.</p>
<p>Three gaps in the same recipe, and three ways of dealing with them. It depends on what happens if you are wrong.</p>
{viz('fdonsask')}
<h3>Three moments in the hospital</h3>
<p>The animation has two bars, trust and speed, and both begin at 5.</p>
<p>First moment: a column with a date has no time zone. That is salt. You assume that it is local time, write this down and go on. Trust 6, speed 7.</p>
<p>Second moment: two ward managers mean something different by a late discharge. One means after eleven, the other after two. Here you ask. It costs time, speed 6, but trust goes to 8. If you had guessed, every number in the whole evaluation would be wrong for one of the two.</p>
<p>Third moment: somebody wants to email you the complete table of patients. This goes to the one who is responsible for the rule, in writing. Trust 10, speed 5.</p>
<p>Now choose &ldquo;assume&rdquo; for all three moments. You become fast, and at the third everything collapses. After that try the bank and escalate everything. Nothing goes wrong, and nothing gets finished. Neither of the two is careful. Both have simply stopped looking at the individual case.</p>
{table(['Situation', 'Move', 'Why'], [
    ['A small choice you can undo later', 'Assume and label', 'Speed matters, and the log keeps it honest'],
    ['A business word with two meanings', 'Ask the owner', 'A wrong meaning breaks every number after it'],
    ['A rule about data, money or safety', 'Escalate in writing', 'You do not own the rule, and the choice may be one way'],
    ['Two managers disagree', 'Escalate to the sponsor with both options', 'The sponsor owns the trade off']])}
{run('assume')}
<h3>The list of assumptions</h3>
<p>An assumption that nobody knows about is a trap. One that is written down is a tool. Behind each there is who could confirm it and since when it has been open.</p>
<p>The program looks for those that have been open for more than five days, and there are two. That test data may be kept for 30 days has been standing there for 11 days, and the data protection officer would have to say. That &ldquo;late&rdquo; means after eleven has been there for 9 days.</p>
<p>One of the five turned out to be wrong. This is a good sign. If nothing is ever wrong, you are probably writing down only things you already knew.</p>
{ts('assumptions.ts', ASSUME_TS, {2: 'One row per assumption, with who can confirm it.', 11: 'Open and older than the limit means chase it now.', 16: 'Count each status so the week note can say how many are still open.', 18: 'Days are counted from the start of the trip to keep the example short.'})}
<h3>How to write a good assumption</h3>
<p>&ldquo;Data is OK&rdquo; helps nobody. "The column <code>out_time</code> contains the time at which the patient left the ward and not the time of entry. Ward manager can confirm. If wrong, all waiting times are too long by up to two hours." Here there is what you assume, whom you ask, and what depends on it. The last part is what gets the fastest answers, because the other person sees that it matters.</p>
''', kw=['ambiguity', 'ask', 'assume and label', 'escalate', 'assumptions log', 'high agency'])

K.lesson('agency', 'High agency and many accounts', f'''
<h3>The parcel in the wrong branch</h3>
<p>A parcel is supposed to have arrived, but it is not there. One person says &ldquo;The post has made a mistake&rdquo; and waits. Another phones, finds out that it is lying in a branch six kilometres away, asks how long they are open, and has it that evening.</p>
<p>Both are right that it was the post&rsquo;s mistake. Only one has the parcel.</p>
<p>This is what is meant by &ldquo;high agency&rdquo; in job posts. It is not about working late. It is about no longer distinguishing between whose fault something is and who will solve it.</p>
{table(['Habit', 'What it looks like'], [
    ['Own the blocker', 'Find the approver, write a short request, set a follow up date'],
    ['Batch accounts', 'Mornings for one customer, afternoons for the other, never every hour'],
    ['One note per account', 'Open questions, next step, who is waiting on whom'],
    ['Say what you will not do', 'A clear no beats a quiet maybe that slips'],
    ['End each day with a line', 'Three bullets: done, next, blocked']])}
<h3>A stuck application</h3>
<p>Let us take the most frequent case. You need an opening in the firewall, and the application has been &ldquo;in progress&rdquo; for eight days.</p>
<p>Waiting would be the first possibility, complaining the second. Better: find out who is processing it. Ask what is missing. Often the reason is trivial. The form asks for an address with a number, and you wrote down a name. Or two departments each think that the other one is dealing with it. If you write to both in the same message and suggest a time for a call of ten minutes, it is often solved the next day.</p>
{run('batch')}
<h3>Two customers on one day</h3>
<p>In the program there is a day with eight hours for two customers, muddled up as the calls came in. It changes six times from one to the other. Sorted into morning and afternoon it is once.</p>
<p>The number of hours is the same. But each change costs time, because you have to find your way in again: the other names, the other database, what was agreed on Tuesday. If it is 15 minutes each time, six changes are an hour and a half, and one is a quarter of an hour. So you have gained an hour and a quarter without working any longer.</p>
<p>Tell the customers too. &ldquo;I am there for you in the morning, and I read messages at two.&rdquo; Hardly anybody is annoyed by this. What annoys people is not knowing when an answer will come.</p>
{note('Several job posts ask for this directly. Sierra and Ramp list ambiguity and high agency, and Palantir asks deployment strategists for the ability to take on open ended problems in unstructured environments.', 'tip')}
''', kw=['high agency', 'ownership', 'context switching', 'batching', 'multiple accounts'])

K.lesson('travel', 'Travel rhythm and recovery', f'''
<h3>The lorry driver and the logbook</h3>
<p>For long distance drivers it is laid down by law when they have to rest. Not because they are weak. It is known what happens at the wheel after eleven hours, even to people who feel wide awake.</p>
<p>Nobody lays anything down for people who travel for their job. You have to do it yourself, and you should do it before you notice that it is necessary.</p>
{table(['Company post', 'Travel stated'], [
    ['Palantir Forward Deployed Software Engineer', '25 to 50 percent'],
    ['Palantir Deployment Strategist', '25 to 75 percent'],
    ['Anthropic Forward Deployed Engineer', '25 to 50 percent'],
    ['OpenAI Forward Deployed Engineer', 'Up to 50 percent'],
    ['Cohere Forward Deployed Engineer', '20 to 40 percent'],
    ['Databricks AI Forward Deployed Engineer', 'Once every 4 to 8 weeks']])}
{note('Job posts change and close. These figures were read in December 2026, so check the current post before you apply.', 'tip')}
{run('travel')}
<h3>What the percentages mean</h3>
<p>&ldquo;25 to 50 percent travel&rdquo; can be read over quickly. The program turns it into days, with 230 working days a year. At Palantir it is 58 to 115 days, at Cohere 46 to 92. At Databricks one trip every four to eight weeks, so 6 to 13 trips.</p>
<p>115 days away are about 23 weeks. Every second week you are not there on Tuesday evening, when the choir practises, the child has football, or friends eat together. Whether this is a lot is something only you can decide, together with those who are at home. But decide with the number of days in front of you, and not with a percentage.</p>
{cfg('trip-prep.sh', TRIP_SH, {3: 'Treat unset variables as errors, so a typo cannot hide a missing file.', 5: 'One small function prints ok or MISSING with the reason.', 9: 'A local model stand in lets you demo when the customer network blocks you.', 10: 'Customer keys stay on the customer laptop, never on yours.', 13: 'Exit with an error so you notice before the flight.'}, 'bash')}
<h3>The checklist before the flight</h3>
<p>The small script checks whether everything is on the computer before you leave: the documents, a small model for a demonstration without the internet, the keys in the right place. It stops with an error if something is missing.</p>
<p>Pilots have been working with lists like this for 90 years, and not because they are forgetful. When you are tired, you leave out exactly the step that you have done a hundred times. In addition the list has a pleasant side effect: you can stop thinking about it.</p>
{deep('Planning a sustainable rhythm', '<p>Agree a pattern with your manager, for example one week onsite then two weeks remote, and keep it unless something important changes. Book recovery time after long flights. Keep onsite weeks for the moments that need presence: discovery, the first demo, go live and handover. Pragmatic Engineer and KDnuggets both list travel and context switching as main reasons people leave the role.</p>')}
''', kw=['travel', 'cadence', 'burnout', 'recovery', 'trip preparation', 'go bag'])

K.lesson('rules', 'Data rules, safety, culture and language onsite', f'''
<h3>A guest in a strange house</h3>
<p>When you stay overnight with people you do not know well, you do not open any drawers. Nobody has to tell you. If a letter is lying open on the table, you look away. And if you see something you should not have seen, you do not talk about it on the train.</p>
<p>At a customer it is the same, only that the drawers are screens.</p>
{table(['Do', 'Do not'], [
    ['Use the customer laptop or approved jump host for their data', 'Copy their data to your laptop, a USB stick or a personal drive'],
    ['Lock your screen every time you stand up', 'Leave sessions open in shared rooms'],
    ['Ask before photographing a whiteboard', 'Post photos of their office or screens anywhere'],
    ['Log only what you need, with personal data masked', 'Print full records into debug logs'],
    ['Share your travel plan with your team', 'Keep the only copy of your plan in your head']])}
<h3>Little things that end projects</h3>
<p>On the train you open the laptop, and the person beside you reads along. In the lift you tell your colleague about the funny case from ward three, and the third person in the lift is the nephew. You photograph the whiteboard because the drawing is so good, and in the corner there is a password.</p>
<p>None of these people meant any harm. Get used to three things until they happen by themselves: lock the screen as soon as you stand up, no customer names outside the room, and ask before each photo.</p>
{field('the rules in practice', [
    ['A user shows you a spreadsheet with patient names', 'Look, take notes without names, and ask for a masked sample later'],
    ['You need a log line to debug a failing import', 'Log the record id and the error, mask names and numbers'],
    ['Someone holds the secure door open for you', 'Thank them and badge in yourself'],
    ['You are asked to stay late alone in an empty site', 'Tell your team where you are, or come back in the morning']])}
{table(['Working across language and culture', 'What it looks like'], [
    ['Learn the meeting norms', 'Who speaks first, how decisions are made, whether a quiet yes means yes. Ask your sponsor in week one'],
    ['Write for second language readers', 'Short sentences, one idea each, no idioms, dates written as 3 March 2026'],
    ['Translate the artefacts users touch', 'Screens, help text, training and runbooks in the users’ language, checked by a native speaker on their team'],
    ['Test the AI in every language users write in', 'Add cases in each language to the evals, because quality can differ by language'],
    ['Respect the calendar', 'Local weekends, holidays and prayer times shape when meetings and go lives can happen']])}
<h3>A yes that means no</h3>
<p>In some countries it is polite not to say no directly. &ldquo;That might be difficult&rdquo; is then a clear refusal, and &ldquo;We will look into it&rdquo; too. In others one says &ldquo;No, that is nonsense&rdquo; and goes to lunch together afterwards.</p>
<p>Neither is right or wrong. But if you do not know which it is, you will leave meetings with an agreement that never existed. So ask your host in the first week: &ldquo;If somebody here doesn&rsquo;t like an idea, how will I notice?&rdquo; They will laugh, and then they will tell you something that is in no travel guide.</p>
<p>After each meeting it helps to send three lines: &ldquo;This is how I understood it.&rdquo; In the other person&rsquo;s own time, in writing, it is easier to correct something.</p>
{note('Some posts ask for this directly. Cohere’s FDE post for Dubai asks for English and Arabic. Even when you share a language, a short written recap after each meeting catches misunderstandings early.', 'tip')}
{see('python', 'py-logging', 'Logging in Python', 'How to log useful facts with levels and formats, so you can debug without printing private data.')}
<h3>What a trip costs and what it must bring</h3>
<p>A week on site: flight 400 euros, five nights at 140, meals 60 a day. That is 400 plus 700 plus 300, so 1,400. Added to it is the travelling time, two half days, with an hourly rate of 120 euros another 960. Together about 2,360 euros.</p>
<p>What must come out of it. If by going there you find out that the export only runs at night, and thereby save two people a week of building in the wrong direction, that is 80 hours or 9,600 euros. One such discovery pays for four trips.</p>
<p>A trip on which you sit in an empty meeting room and answer emails brings nothing at all. So write down beforehand which question can only be answered there. If you cannot think of one, stay at home.</p>
<h3>A second example: the salt works of Trapani</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Farida Nazarova was an FDE at a company for industrial sensors, and her customer had salt pans near Trapani, on the west coast of Sicily. Sea water evaporates there in shallow basins, and at the end salt is raked together. Sensors were to report when a basin is ready for harvesting. On video everything had been clear. The production manager, Dottor Messina, had shown a plan with 27 basins and their numbers.</p>
<p>She landed on a Sunday. On Monday the badge was not ready, and Messina was in Palermo. The first day would have been lost if there had not been an old man, Totò, who was just mending a sluice. She asked whether she could come along. He shrugged his shoulders.</p>
<p>By evening she knew three things. There are 31 basins, since four were divided in 1998, and nobody corrected the plan. The numbers on the plan are not used by anyone. The basins have names, &ldquo;the crooked one&rdquo;, &ldquo;the widow&rdquo;, &ldquo;the one by the mill&rdquo;. And Totò recognises whether a basin is ready by its colour. It turns a certain pink, and then he waits for two more days without wind.</p>
<p>That evening she wrote her list. Assumption: the 31 are right, Messina can confirm. Question: does &ldquo;ready&rdquo; mean the pink, or the pink plus two days. Rule: may she photograph the basins, since there were people in the pictures.</p>
<p>On Tuesday there was still no access to the measured values. She built a map with invented values, with the names and not the numbers. On Wednesday she showed it to the workers in the shed on her laptop. Totò looked at it for a long time. Then he pointed to &ldquo;the widow&rdquo; and said that it was on the wrong side of the canal. From then on he called it his map.</p>
<p>The question about &ldquo;ready&rdquo; she put to Messina in writing. He answered &ldquo;pink&rdquo;. She asked whether he might want to discuss this with Totò. The next day he wrote: &ldquo;Pink plus two days without wind.&rdquo; It turned out that they had harvested too early for years when there was a lot to do, and that this salt was damp.</p>
<p>On Friday the access came. She did not use it any more on that day, but flew home and began on Monday. From home it went faster.</p>
<p>In her report there was not a word about the missing badge. There was a sentence about the four basins that had not been on any plan. Later she said that she had learnt more on the lost Monday than on the four other days together.</p>
<h3>A wrong belief: being there is enough</h3>
<p>Some people think that by travelling you automatically show commitment. They sit in the customer&rsquo;s office from eight to seven, with headphones on, and write code that they could have written at home as well.</p>
<p>The customers notice this. They see somebody using their coffee machine and talking to nobody. Presence is a possibility, and you have to use it: sit with somebody, walk along, eat with them, ask what the slip of paper means.</p>
<p>One could put it like this: if at the end of the day you have written more code than at home, you were in the wrong place.</p>
''', kw=['data rules', 'personal safety', 'badge', 'masking', 'culture', 'language', 'meeting norms', 'translation'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>You travel for the things nobody mentions. In the first week most of what matters can be done without any access. At each stage there is something useful to do, and the next request is already on its way. Small gaps you fill with a written assumption, meanings you ask about, and rules you take to those who are responsible for them. You behave like a guest. And you look after your own rest before somebody else has to.</p>
<p>Something for today: sit down beside somebody for a quarter of an hour while they do their normal work, at home or in the office. Say nothing. Write down three things they do that they would never have told you about.</p>
{recap([
    '<b>Go onsite</b> for discovery, the first week, demos, go live and handover. The real workflow only shows up in person.',
    '<b>First week</b>: file every access request on day one, shadow users, prototype on synthetic data, send a week note.',
    '<b>Partial access</b>: always know what your current level allows, cope with customer laptops, virtual desktops and jump hosts, and never work around a control.',
    '<b>Long embeds</b>: a 30, 60 and 90 day trust plan, repeated each quarter.',
    '<b>Culture and language</b>: learn meeting norms, write plainly, translate what users touch and test the AI in their languages.',
    '<b>Ambiguity</b>: assume and label two way doors, ask the owner about meaning, escalate one way doors and data rules.',
    '<b>Agency and travel</b>: own blockers, batch accounts, keep a rhythm and plan recovery.'],
    'Role and the field 1.4: stakeholders, champions and hard conversations.')}
{ladder(
    '<p>Visit the customer to see how work really happens, and follow their rules as a careful guest.</p>',
    '<p>Run a full first week with no data access and still show a prototype on Friday.</p>',
    '<p>Keep an assumptions log, match each move to the stakes, and batch work across two accounts.</p>',
    '<p>Plan a sustainable travel rhythm for a team and design the go bag every new FDE uses.</p>')}
{grow('List what you can do onsite with no access.', 'Keep an assumptions log for a real project for a week.', 'Plan a quarter of travel across three accounts with recovery time.')}
{lab('Run your own first week', 'Pick an organisation you know, such as a club, a school office or a shop. Spend one hour watching how a task is done. Write five assumptions with an owner each, then run them through the assumptions log program and decide which ones to ask, which to label and which to escalate.')}
{files('Two tasks: list stale open assumptions, and plan a day by access level.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why do FDEs go onsite?', ['To avoid email', 'Because real workflows and workarounds only show up in person', 'It is cheaper than calls', 'To sell more licences'], 1, 'See the real work.', 'People describe ideal work on calls and do real work at their desks.')
K.quiz('e', 'What should you do on day one onsite?', ['Wait for data', 'File every access request you will need', 'Deploy to production', 'Write the final report'], 1, 'Approvals are slow.', 'Requests filed on day one may be ready by week two.')
K.quiz('e', 'With no data access at all, which work is still possible?', ['Running real queries', 'Interviews, shadowing, system maps and a prototype on synthetic data', 'Deploying to production', 'Nothing'], 1, 'Plenty needs no access.', 'A full first week is possible on synthetic data.')
K.quiz('m', 'A date column has no time zone and you can change the choice later. Best move?', ['Escalate to the sponsor', 'Assume UTC, write it in the assumptions log with an owner, keep going', 'Stop all work', 'Ignore it'], 1, 'Two way door.', 'Label it so it gets confirmed.')
K.quiz('m', 'Two managers define a late discharge differently. Best move?', ['Pick one yourself', 'Ask the owner of the measure, or take both options to the sponsor', 'Average them', 'Leave it out'], 1, 'Meaning belongs to the business.', 'A wrong definition breaks every number after it.')
K.quiz('m', 'An admin offers to email you the full patient table to save time. What do you do?', ['Accept, it saves a week', 'Decline and take the request to the data owner in writing', 'Accept but delete it later', 'Copy it to a USB stick'], 1, 'A data rule.', 'Never work around a control. It can end the engagement and break the law.')
K.quiz('m', 'What does batching accounts do?', ['Adds more meetings', 'Cuts the number of switches between customers in a day', 'Doubles travel', 'Removes the need for notes'], 1, 'Fewer switches.', 'Give each account a whole block of time.')
K.quiz('h', 'Which travel figure did the Databricks AI FDE post state?', ['Every week', 'Once every 4 to 8 weeks', 'Never', '75 percent'], 1, 'A rhythm, not a percent.', 'Other posts give percentages, such as 20 to 40 at Cohere.')
K.quiz('h', 'Which is the best log line when an import fails on a patient record?', ['The full record with name and date of birth', 'The record id and the error, with personal data masked', 'Nothing at all', 'A screenshot of the record'], 1, 'Enough to debug, nothing more.', 'Log what you need and mask personal data.')
K.quiz('h', 'According to Qureshi, what took nearly all the time in early Palantir pilots?', ['Writing slides', 'Negotiating access to data', 'Training models', 'Travel bookings'], 1, 'Data access.', 'This is why access requests go in on day one.')
K.quiz('e', 'You work in a virtual desktop and copy and paste out of it is disabled. What do you do?', ['Photograph the screen', 'Treat it as a deliberate control, keep notes inside it and share only what is approved', 'Email the data to yourself', 'Install a tool to get round it'], 1, 'A control, not a bug.', 'Never work around a security control.')
K.quiz('m', 'What is the goal of days 31 to 60 in a long embed?', ['Only meetings', 'Ship the first real slice on their systems with a rollback plan', 'Write the final report', 'Hand over everything'], 1, 'First real slice.', 'Days 1 to 30 learn, 31 to 60 ship a slice, 61 to 90 widen and hand over parts.')
K.quiz('h', 'Users write in English and Arabic. What must the evals include?', ['English only', 'Test cases in each language users write in', 'No tests', 'Only translated English cases'], 1, 'Quality can differ by language.', 'Add cases in each language and have native speakers check them.')
K.quiz('x', 'Interview: you arrive onsite and the data you were promised is not ready. Walk us through your week.', ['Fly home and wait', 'File and chase every request with named approvers, shadow users, map systems, prototype on synthetic data, and show it on Friday with a written note of open assumptions', 'Ask a friend at the customer to export it', 'Build nothing until access arrives'], 1, 'Stay useful without shortcuts.', 'Interviewers look for ownership without working around controls.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A post asks for 25 percent travel. Over 240 working days, how many days is that?', '60', 'Percent of a number.', ['25 percent is 0.25.', '240 &times; 0.25.', eq('60 days away')], check=60)
K.calc('e', 'You logged 12 assumptions. 7 are confirmed and 2 were wrong. How many are still open?', '3', 'Subtract the closed ones.', ['Closed: 7 + 2 = 9.', '12 &minus; 9.', eq('3 open')], check=3)
K.calc('m', 'One trip every 4 weeks for a 52 week year. How many trips is that?', '13', 'Divide the year by the gap.', ['52 weeks in a year.', '52 / 4.', eq('13 trips')], check=13)
K.calc('m', 'An 8 hour day alternates two accounts every hour, which gives 7 switches. Batching gives 1 switch. How many switches are saved?', '6', 'Subtract.', ['Alternating: 7 switches between 8 hours.', 'Batched: one switch at lunch.', eq('7 &minus; 1 = 6 saved')], check=6)
K.calc('h', 'A 10 week pilot gets real data access at the end of week 4. What percent of the pilot is left for work on real data?', '60', 'Weeks left over total weeks.', ['Weeks left: 10 &minus; 4 = 6.', '6 / 10 = 0.6.', eq('60 percent')], check=60)
K.calc('h', 'A post states up to 50 percent travel. How many working weeks away is that in a 46 week working year, and how many nights if each week away has 4 hotel nights?', '92', 'Weeks first, then nights.', ['46 &times; 0.5 = 23 weeks away.', '23 &times; 4 nights.', eq('92 hotel nights')], check=92)

K.calc('m', 'A long embed has review points every 30 days. How many reviews happen in a 360 day embed?', '12', 'Divide the days by the gap.', ['Gap: 30 days.', '360 / 30.', eq('12 reviews')], check=12)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('stale', 'e', 'Chase the stale assumptions',
         '<p>Write <code>stale(log, today, days)</code>. Each item of <code>log</code> is <code>(text, status, day_written)</code>, where day_written is a whole number day. Return the texts of items whose status is <code>"open"</code> and whose age, <code>today - day_written</code>, is more than <code>days</code>. Oldest first, and keep the log order when two have the same age.</p>',
         '''
def stale(log, today, days):
    # your code here
    pass
''', [('stale([("UTC dates", "open", 1), ("late means 11am", "open", 8)], 10, 5)', ['UTC dates']),
      ('stale([("a", "confirmed", 1), ("b", "open", 3), ("c", "open", 1)], 12, 5)', ['c', 'b']),
      ('stale([("a", "open", 10)], 12, 5)', []),
      ('stale([("a", "wrong", 1), ("b", "open", 2), ("c", "open", 2)], 20, 5)', ['b', 'c'])],
         '''
def stale(log, today, days):
    rows = [(today - day, i, text) for i, (text, status, day) in enumerate(log) if status == "open" and today - day > days]
    rows.sort(key=lambda r: (-r[0], r[1]))
    return [text for _, _, text in rows]
''', 'Keep the age and the position, then sort by age from oldest, then by position.', '<p>A short list of the oldest open guesses is the best thing to bring to the Monday call.</p>')
K.assign('plan', 'm', 'Plan a day by access level',
         '<p>Write <code>plan_day(items, access)</code>. Each item is <code>(name, needs)</code>, where needs is <code>"none"</code>, <code>"read"</code> or <code>"full"</code>, in that order of power. access is one of the same three. Return a dict with two lists: <code>"do"</code>, the names your access allows, and <code>"blocked"</code>, the other names, each in the original order.</p>',
         '''
def plan_day(items, access):
    # your code here
    pass
''', [('plan_day([("shadow users", "none"), ("query tables", "read")], "none")', {'do': ['shadow users'], 'blocked': ['query tables']}),
      ('plan_day([("shadow users", "none"), ("query tables", "read"), ("deploy", "full")], "read")', {'do': ['shadow users', 'query tables'], 'blocked': ['deploy']}),
      ('plan_day([("deploy", "full"), ("demo", "read")], "full")', {'do': ['deploy', 'demo'], 'blocked': []}),
      ('plan_day([], "none")', {'do': [], 'blocked': []})],
         '''
def plan_day(items, access):
    rank = {"none": 0, "read": 1, "full": 2}
    out = {"do": [], "blocked": []}
    for name, needs in items:
        out["do" if rank[needs] <= rank[access] else "blocked"].append(name)
    return out
''', 'Turn the three levels into numbers and compare them.', '<p>Knowing exactly what your access allows keeps every onsite day useful.</p>')

K.must('Go onsite', 'Real workflows, workarounds and trust show up in person. Go for discovery, the first week, demos, go live and handover.')
K.must('Day one', 'File every access request on day one with a named approver, then build on synthetic data while you wait.')
K.must('Match the move', 'Assume and label two way doors, ask the owner about meaning, escalate one way doors and data rules in writing.')
K.must('Never work around a control', 'Customer data stays on customer machines. No copies to laptops, USB sticks or chat tools.')
K.must('Locked down machines', 'Customer laptops, virtual desktops and jump hosts allow only approved tools. Ask for the list on day one and bring an offline bundle.')
K.must('Culture and language', 'Learn the meeting norms, write plain short sentences, translate what users touch and test the AI in each language.')
K.must('Rhythm', 'Travel of 20 to 50 percent is common. Batch accounts, keep a fixed rhythm and plan recovery.')

T = K.topic(
    slug='fd-onsite', topic='fd-onsite', step=(1, 'The role', 'fd-r1', 'What an FDE is, how an engagement runs and what life onsite is like.', 'Beginner'),
    title='Onsite, travel and ambiguity', short='Onsite and ambiguity', badge='1.3', minutes=55,
    lead='Working inside a customer\u2019s building and calendar: why FDEs travel, a first week playbook that works even with no access, a 30, 60 and 90 day plan for long embeds, locked down customer machines, how to act when nobody has the answer, high agency across accounts, a travel rhythm that lasts and the safety, data, culture and language rules of a good guest.',
    desc='FDE onsite, first week playbook, travel percentage, ambiguity, assume and label, escalate, high agency, context switching, customer laptop, VDI, jump host, 30 60 90 day plan, culture, language, data rules onsite, burnout',
    summary='Why FDEs go onsite, how to run the first week, act under ambiguity, travel sustainably and follow the customer\u2019s rules.',
    keywords=['onsite', 'first week', 'ambiguity', 'travel', 'high agency'],
    recap='<p>Go where the work happens, stay useful at every access level, match each move to its stakes and keep a rhythm you can sustain.</p>',
    added='2026-12-19')
