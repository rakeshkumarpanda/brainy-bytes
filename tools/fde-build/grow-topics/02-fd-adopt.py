# Hand over and grow 6.2: adoption and change management. Checked against Latent Space, "Forward deployed engineer
# best practices" (the Parquet viewer story), Fortune on WalkMe's State of Digital Adoption report as republished by
# Yahoo Finance (9 April 2026), TechTarget, "Businesses have AI tools. Why aren't employees using them" (16 July
# 2026), and Fortune on the MIT NANDA GenAI Divide report (18 August 2025). Change model names (ADKAR) are standard
# practice terms, not cited figures.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-adopt')
K = Kit()

K.code('telemetry', r'''
# Usage telemetry: turn raw events into the adoption numbers a sponsor can trust
from collections import defaultdict

ELIGIBLE = 12  # made up team of 12 claims handlers
events = [  # (week, user, event)
    (1, "u1", "open"), (1, "u1", "task_done"), (1, "u2", "open"), (1, "u3", "open"), (1, "u3", "task_done"),
    (1, "u4", "open"), (1, "u5", "open"), (1, "u6", "open"), (1, "u6", "task_done"),
    (2, "u1", "open"), (2, "u1", "task_done"), (2, "u3", "open"), (2, "u3", "task_done"), (2, "u7", "open"),
    (2, "u6", "open"), (2, "u6", "override"),
    (3, "u1", "open"), (3, "u1", "task_done"), (3, "u3", "open"), (3, "u3", "task_done"), (3, "u6", "task_done"),
    (3, "u7", "open"), (3, "u7", "task_done"), (3, "u8", "open"),
]

active = defaultdict(set)
done = defaultdict(set)
overrides = defaultdict(int)
for week, user, ev in events:
    active[week].add(user)
    if ev == "task_done":
        done[week].add(user)
    if ev == "override":
        overrides[week] += 1

ever = set()
for week in sorted(active):
    ever |= active[week]
    print(f"week {week}: activated {len(ever):2d}/{ELIGIBLE}  weekly active {len(active[week]):2d}"
          f"  finished a task {len(done[week]):2d} ({len(done[week]) / ELIGIBLE:.0%})  overrides {overrides[week]}")

cohort = active[1]
kept = cohort & active[3]
print(f"week 1 cohort still active in week 3: {len(kept)}/{len(cohort)} = {len(kept) / len(cohort):.0%}")
''')

K.code('friction', r'''
# The weekly friction log: price each item in hours lost, then fill this week's fix budget
log = [
    # issue, users hit, minutes lost each time, times a week, days to fix
    ("Retype the claim number", 80, 1, 10, 1),
    ("Slow first answer", 120, 1, 15, 4),
    ("Answer cites the wrong policy page", 30, 6, 3, 3),
    ("Sign in again every hour", 200, 1, 4, 1),
    ("No export to the claims form", 60, 4, 5, 2),
]
BUDGET_DAYS = 3

priced = []
for issue, users, minutes, times, days in log:
    hours = users * minutes * times / 60
    priced.append((hours / days, hours, days, issue))
priced.sort(reverse=True)

used, chosen = 0, []
for per_day, hours, days, issue in priced:
    mark = ""
    if used + days <= BUDGET_DAYS:
        used += days
        chosen.append(issue)
        mark = "FIX THIS WEEK"
    print(f"{issue:36s} {hours:6.1f} h/week  {per_day:5.1f} h per day of work  {mark}")
print(f"Chosen {len(chosen)} items, {used} of {BUDGET_DAYS} days")
''')

K.code('valuerep', r'''
# The value report: compare against the baseline taken before launch, and be honest about the range
BASELINE = {"minutes_per_claim": 22, "errors_per_100": 6.0}   # measured for 2 weeks before go live
NOW = {"minutes_per_claim": 16, "errors_per_100": 4.5}        # last 4 weeks, users of the tool only
claims_per_month = 9000
share_with_tool = 0.70          # 70 percent of claims went through the tool
cost_per_hour = 40              # made up loaded cost of a handler hour

saved_min = BASELINE["minutes_per_claim"] - NOW["minutes_per_claim"]
claims_with_tool = claims_per_month * share_with_tool
hours = claims_with_tool * saved_min / 60
low, high = hours * 0.8, hours * 1.2  # plus or minus 20 percent, we measured on a sample
errors_avoided = claims_with_tool * (BASELINE["errors_per_100"] - NOW["errors_per_100"]) / 100

print(f"Minutes saved per claim: {saved_min} ({BASELINE['minutes_per_claim']} to {NOW['minutes_per_claim']})")
print(f"Claims through the tool: {claims_with_tool:,.0f} a month ({share_with_tool:.0%})")
print(f"Hours given back: about {hours:,.0f} a month (range {low:,.0f} to {high:,.0f})")
print(f"Value at {cost_per_hour} an hour: about {hours * cost_per_hour:,.0f} a month")
print(f"Errors avoided: about {errors_avoided:,.0f} a month")
''')

VALUE_TS = '''// The value report sum: hours and money given back each month, with a range
type Baseline = { minutesPerTask: number; tasksPerMonth: number };

function valueReport(before: Baseline, minutesNow: number, share: number, costPerHour: number) {
  const saved = before.minutesPerTask - minutesNow;
  const tasks = before.tasksPerMonth * share;
  const hours = (tasks * saved) / 60;
  return {
    hours: Math.round(hours),
    low: Math.round(hours * 0.8),
    high: Math.round(hours * 1.2),
    money: Math.round(hours * costPerHour),
  };
}

const r = valueReport({ minutesPerTask: 22, tasksPerMonth: 9000 }, 16, 0.7, 40);
console.log(`Hours back a month: ${r.hours} (range ${r.low} to ${r.high})`);
console.log(`Value a month: ${r.money}`);'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why good tools go unused', f'''
<h3>The juicer</h3>
<p>It was a gift, and it is excellent. In the first week there was fresh juice every morning. Then somebody had to clean the sieve, eleven parts, with a little brush. Now it is on top of the cupboard. If you ask, everybody says: &ldquo;Oh yes, the juicer, it is brilliant.&rdquo;</p>
<p>Nobody is lying. It is brilliant. And nobody uses it.</p>
{wwh('Adoption is the share of the people who could use a tool who now use it for real work, often and by choice. Change management is the planned work that gets them there.',
     'A tool nobody uses earns no value, no renewal and no usage revenue. Most AI pilots that stall do so because the tool never became part of how work is done, not because the model was weak.',
     'Fit the tool into the existing workflow, recruit power users, plan the messages with the sponsor, face the fear of job loss honestly, measure real use, fix the top friction every week, and report value against a baseline.')}
<h3>Two different jobs</h3>
<p>Up to here this course has been about building a juicer that works. That is one half. The other half is that there is juice on the table on a rainy Wednesday in November. For this you need other questions. Not &ldquo;Is it good?&rdquo; but &ldquo;Who cleans the sieve?&rdquo;</p>
{table(['Why people do not use it', 'What it looks like', 'What the FDE does'], [
    ['It adds a step to their day', 'Users copy and paste between the tool and their main screen', 'Put the tool inside the screen they already use'],
    ['They do not trust it', 'Users check every answer by hand, or stop after one wrong answer', 'Show sources, show the eval numbers, fix the failing cases first'],
    ['Nothing else changed', 'Targets, forms and reviews still assume the old way', 'Ask the sponsor to change the process and the targets with the tool'],
    ['They fear for their job', 'Quiet workarounds, low use in one team, worried questions', 'Name the chores it removes, be honest about what changes, involve them early'],
    ['The use case is unclear', '"What am I meant to use this for"', 'Teach two or three named tasks, not "ask it anything"'],
    ['The rules push them away', 'Staff use personal AI tools instead', 'Make the approved tool the easiest one, and say clearly which tools are allowed']])}
<h3>Read the table like a doctor</h3>
<p>On the right is the medicine, and it is a different one each time. If somebody does not trust it, another training course will not help. If it means one step more for them, a nice speech by the boss will not help. If their target is still &ldquo;30 cases a day&rdquo; and in the first two weeks they only manage 20 with the new tool, then their boss is punishing them for doing what the boss had asked for.</p>
<p>So first find out which one it is. You usually hear it when you ask: &ldquo;Show me how you did it yesterday.&rdquo;</p>
{story('Workers bypass the tools their company bought', 'April 2026', '<p>A survey by the software company WalkMe of 3,750 executives and employees in 14 countries, reported by Fortune, found that 54 percent of workers had bypassed their company\u2019s AI tools in the past 30 days and done the work by hand. Only 9 percent of workers said they trust AI for complex, business critical decisions, against 61 percent of executives. 88 percent of executives said staff have the tools they need, and 21 percent of workers agreed. It is a vendor\u2019s survey, so read it as a signal, but the gap between what leaders see and what staff do is the gap an FDE works in.</p>', 'https://finance.yahoo.com/sectors/technology/articles/white-collar-workers-quietly-rebelling-100000372.html')}
<h3>88 and 21</h3>
<p>Look at these two numbers. 88 percent of the bosses say that everybody has what they need. 21 percent of the staff say so. They are sitting in the same building. The bosses are not stupid, they were at the demonstration. It was a very good demonstration.</p>
<p>If you want to know how things are going, then do not ask the person who bought it.</p>
{note('TechTarget, in July 2026, lists the same causes from analysts at Omdia and Gartner: poor workflow fit, no clear business problem, low trust in probabilistic tools, and governance so strict it pushes staff to unapproved tools.', 'tip')}
{see('fde', 'fd-usecase', 'Choosing the use case and the business case', 'Adoption starts with picking a task people want help with. The baseline you take there feeds the value report in this chapter.')}
''', kw=['adoption', 'change management', 'non adoption', 'trust', 'shadow AI', 'workflow'])

K.lesson('fit', 'Fit the tool into the work people already do', f'''
<h3>The hook next to the door</h3>
<p>For years the keys lay somewhere. There was a beautiful box for them, in the living room, on the shelf. Nobody ever put them in. Then somebody screwed a hook next to the front door, for 1.50. Since that day they have been hanging there.</p>
<p>The box was more beautiful. The hook was where the hand was anyway.</p>
{story('The Parquet viewer', 'Latent Space, 2025', '<p>A data team planned to move from CSV files to the faster Parquet format. One data quality engineer blocked it, because she checked the CSV files by eye and Parquet files cannot be opened in a text editor. An FDE sat and watched how she worked. The team built a simple Parquet viewer overnight, she was able to keep checking the data her way, and the migration went ahead. The job runtime dropped from about 17 hours to about 2. The fix was not more training. It was a tool that fitted her real work.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
<h3>What she really needed</h3>
<p>She was considered the one who is blocking everything. In meetings people talked about her in the third person. Then somebody sat down next to her for an hour and saw: she opens the file and looks. That is all. She needs to be able to look.</p>
<p>One evening of work, and the obstacle had disappeared. How many weeks had been spent before this trying to convince her?</p>
<p>If somebody is refusing, then assume to begin with that there is a good reason which you do not know. In most cases this is right, and it is always quicker.</p>
{steps('A workflow fit check, before rollout', [
    '<b>Watch</b> three users do the task for real, and count every screen, click and copy.',
    '<b>Place</b> the tool where the task already happens: a panel in the main screen, a button in the email client, a bot in the team chat.',
    '<b>Prefill</b> what the system already knows: the customer, the claim, the user\u2019s role.',
    '<b>Default</b> to the new way, with the old way one click away, so people are never stuck.',
    '<b>Remove</b> one old step for every step the tool adds. If the form still needs the same typing, fix the form.',
    '<b>Align</b> the manager\u2019s targets and reviews with the new way, so using the tool is not extra work on top.'])}
<h3>Count the clicks</h3>
<p>Watch and make a small line on a piece of paper for each step. Open the window, sign in, look for the case, copy the number, change the window, paste, wait, read, copy, change back, paste. Eleven lines for one answer. The old way had six.</p>
<p>Nobody will tell you this in a survey. They say &ldquo;It is a bit awkward&rdquo;. They do not know that it is eleven either. Then show them the piece of paper.</p>
{versus('A tool next to the work or in it', ['', 'Next to the work', 'In the work'], [
    ['Where it lives', 'A new website with its own sign in', 'A panel in the screen they already use, with single sign on'],
    ['Input', 'Users paste the case text', 'The case is already loaded'],
    ['Output', 'Users copy the answer back', 'The answer fills the draft or the form field'],
    ['Feedback', 'An email address for complaints', 'A thumbs down with a reason, one click, tied to the trace'],
    ['Typical result', 'Strong use in week 1, then a slide', 'Use that grows as people find it saves time']],
    'Spend a day of build on fit before you spend a week on features. Fit is the cheaper win.')}
<h3>A day for this before a week for that</h3>
<p>If you have a week left, what do you do: a new function or one click less? The function is more fun, and it looks better in the report. But a new function helps those who already use it. One click less brings the others.</p>
{field('workflow fit', [
    ['Users say the tool is good but do not open it', 'Sit with them for an hour and count the steps between their main screen and the answer'],
    ['One team uses it a lot and another not at all', 'Compare how the two teams work. The second team often has a different screen or a different target'],
    ['Users copy answers into the old form by hand', 'Ask the form owner for an integration or a field the tool can fill'],
    ['The tool needs a new sign in', 'Move it behind the customer\u2019s single sign on before wider rollout']])}
''', kw=['workflow fit', 'embed in workflow', 'shadowing users', 'friction', 'Parquet viewer', 'single sign on'])

K.lesson('people', 'Sponsors, champions and power users', f'''
<h3>A new card game</h3>
<p>At a family party somebody brings along a new card game. If they stand up and explain the rules for 20 minutes, half of them go out to smoke. If three people start playing in the corner and laugh out loud, after ten minutes there are six standing around them, and somebody asks: &ldquo;How does this work?&rdquo;</p>
{table(['Role', 'Who they are', 'What they do for adoption', 'What the FDE gives them'], [
    ['Sponsor', 'The leader who owns the business result', 'Sets the expectation, changes targets and process, speaks first in the launch', 'A weekly one line number and the value report'],
    ['Champion', 'A respected team lead or senior user in each team', 'Backs the tool in team meetings, collects worries', 'Early access, a say in priorities, credit in the value report'],
    ['Power users', 'A small group of daily users, often 5 to 10 percent of a team (a common rule of thumb)', 'Find friction, write tips, help neighbours', 'A weekly session with the FDE, fixes shipped fast'],
    ['Sceptics', 'Experienced staff who doubt the tool', 'Find the real failure cases', 'Take their cases into the eval set and show them the fix'],
    ['Line managers', 'People who set the daily work', 'Make time for training, stop double work', 'A short guide on what changes in their team']])}
<h3>Who the others look at</h3>
<p>In every team there is a person whom the others look at before they say anything. It is seldom the boss. It is the one who has been there for 14 years and who is asked when something is strange. If they say &ldquo;It is quite useful&rdquo;, it is decided. If they raise an eyebrow, that is decided too.</p>
<p>Find out who this is. A simple question is enough: &ldquo;If the system does something weird, who do you go to first?&rdquo; You will hear the same name four times.</p>
{steps('Rollout in waves', [
    '<b>Pilot group</b>: the power users only. Fix the worst friction before anyone else sees it.',
    '<b>Wave 1</b>: one whole team with its champion. Measure the funnel each week.',
    '<b>Wave 2 and on</b>: one team at a time, each with its champion trained by wave 1.',
    '<b>Go or hold</b>: a wave goes ahead only when the last wave hit its weekly use target.'])}
{script('Asking a sceptic to join the power users', [
    ['FDE', 'You have handled claims for twenty years. I would like you in the small group that tests the assistant first.'],
    ['Handler', 'I do not think it will be right on the hard claims.'],
    ['FDE', 'That is why I am asking. Show me the hard ones. Each one you find goes into the test set, and you will see whether we fix it.'],
    ['Handler', 'And if it cannot do them?'],
    ['FDE', 'Then we say so in writing, and those claims stay with people. You will see the numbers before anyone else.']])}
<h3>The best one is the one who does not believe in it</h3>
<p>Listen to how this conversation goes. No attempt to convince him. He says it will not manage the difficult ones, and the answer is: &ldquo;That is why I am asking you.&rdquo; And then the most important thing: &ldquo;Then we will say so in writing.&rdquo;</p>
<p>He gets something that nobody has given him so far. A real task, and the certainty that somebody will listen. After two months he will be the one who explains to others what it can do and what it cannot. And they will believe him, precisely because he was against it.</p>
{note('Power users and champions need time, not just a title. Ask their manager to free an hour a week for them during rollout, and say so in the comms plan.', 'tip')}
<h3>One table after the other</h3>
<p>Do not start with everybody at the same time. In the first wave you find 15 things that you had not thought of. With eight people that is a good week. With 400 it is a disaster, and what people remember is not that it was repaired but that it did not work.</p>
{see('fde', 'fd-stakehold', 'Stakeholders, champions and hard conversations', 'Mapping sponsors and champions, and what to do when a champion leaves.')}
''', kw=['sponsor', 'champion', 'power users', 'sceptics', 'rollout waves', 'pilot group'])

K.lesson('fear', 'Change management and the fear of job loss', f'''
<h3>The dough machine</h3>
<p>In a bakery a machine arrives one day which kneads and portions the dough. The journeyman has been doing this for 22 years. The boss says: &ldquo;Nothing will change for you!&rdquo; The journeyman nods. That evening he looks at job advertisements.</p>
<p>He is not stupid. He saw the machine.</p>
{table(['Say this', 'Not this', 'Why'], [
    ['"It drafts the claim summary, you check and send it"', '"It does your job for you"', 'Name the chore it removes and the decision that stays with people'],
    ['"In the pilot it saved about 6 minutes per claim"', '"It will save thousands of hours"', 'Use measured numbers with a range, never a guess'],
    ['"Your team lead and HR can answer questions about roles"', '"Nothing will change, do not worry"', 'Role questions belong to the employer. Point to the right person honestly'],
    ['"Tell us when it is wrong, here is the button"', '"It is very accurate"', 'Invite the failures, then show them fixed'],
    ['"You can always switch back to the old screen this quarter"', '"The old way is gone from Monday"', 'A safe way back lowers fear and raises trying']])}
<h3>Honest and still kind</h3>
<p>Compare the left column with the middle one. The middle one is what one would like to say. It is meant to calm people down, and it does the opposite, because everybody notices that it cannot be true. On the left there is nothing nasty. It says what it does, what it does not do, and who can answer the rest.</p>
<p>&ldquo;I do not know&rdquo; is a good answer here, if it goes on with &ldquo;but this person knows, and they are coming on Tuesday&rdquo;.</p>
{deep('A change model in one line each', '<p>Many change teams use the ADKAR model, which names five things each person needs in order. Awareness of why the change is happening. Desire to take part. Knowledge of how. Ability to do it in real work. Reinforcement so it sticks. It is useful for an FDE as a checklist: a low funnel often means one letter is missing. People who never signed in lack awareness or desire. People who signed in once and stopped often lack ability in their real workflow, which is a fit problem. Usage that fades after a month lacks reinforcement, such as targets that still reward the old way.</p>')}
<h3>Not your promise</h3>
<p>People will ask you. You are nice, you are there every day, and you know the machine. &ldquo;Tell me honestly, do I still have a job next year?&rdquo; You do not know. You must not say yes, and you must not say no.</p>
<p>What you can do: make sure that somebody who does know comes. This is why it is in the plan below, as the third line, a week before the start. If you leave it out, people will still talk about it, only without you and in the smoking corner.</p>
{tmpl('Comms plan (owned by the sponsor, drafted with the FDE)', """
Change: claims assistant for claims handlers, wave 1 (made up insurer)
Owner of the messages: Head of Claims. Drafted by: FDE and the change lead.

When            Who hears it         From whom            Channel              Message
Week -2         Team leads           Head of Claims       Meeting              Why, what changes, what stays, their role
Week -1         All handlers         Head of Claims       Email and huddle     What it does, chores it removes, how to get help
Week -1         Works council / HR   Head of Claims, HR   Meeting              Roles, data collected, how use is measured
Launch day      Wave 1 team          Champion             Team huddle          Two tasks to try first, the feedback button
Every Friday    Wave 1 team          Champion             Team chat            You said, we did: fixes shipped this week
Week 4          All handlers         Head of Claims       Email                Measured results with ranges, next wave

Questions about roles go to: team lead or HR, never answered by the vendor.
Usage data: aggregated by team. No individual performance scoring from tool data.
""")}
<h3>Nobody wants to be counted</h3>
<p>If it becomes known that the tool records who works how fast, it is over. People will click around in it so that it looks good. Count by team, never by person, agree on it beforehand with those who have to agree, and then say it out loud at the first meeting. In some countries this is not a courtesy but the law.</p>
{note('Usage data about staff is personal data and can be sensitive. Agree with the customer\u2019s HR and legal team what is measured, at what level (team, not person) and who can see it, before you switch telemetry on. In some countries a works council must be consulted first.', 'warn')}
{see('fde', 'fd-comply', 'Privacy and compliance for vendor engineers', 'Personal data, purpose limits and the customer\u2019s privacy rules.')}
''', kw=['change management', 'fear of job loss', 'comms plan', 'ADKAR', 'honest messaging', 'works council'])

K.lesson('measure', 'Usage telemetry that tells the truth', f'''
<h3>The fitness studio in January</h3>
<p>In January 400 people sign up. The owner could be pleased. But she knows that the number at the turnstile is the one that counts, and above all the one in March. She also knows somebody who comes in, drinks a coffee, talks to people for an hour, and leaves again. At the turnstile this is one.</p>
{table(['Metric', 'Definition', 'What a low number usually means'], [
    ['Activation', 'People who used it at least once, divided by people who could', 'Access, awareness or the launch message'],
    ['Weekly active use', 'People who used it this week, divided by people who could', 'Workflow fit, habit, trust'],
    ['Weekly task completion', 'People who finished a real task with it this week, divided by people who could', 'The headline adoption number'],
    ['Cohort retention', 'Users from week 1 still active in week 4', 'The tool does not stick once the launch push ends'],
    ['Override or edit rate', 'Share of AI drafts that users change heavily or throw away', 'Quality on real cases, feeds the eval set'],
    ['Bypass rate', 'Tasks done the old way while the tool was available', 'People who tried and went back'],
    ['Time on task', 'Minutes per task, against the baseline', 'Whether it really saves time']])}
{viz('fdadoptfunnel')}
<h3>75 or 23</h3>
<p>In the animation 400 people could use it. 300 have signed in at some point: 75 percent! This is the number that is on the slide. 120 were there this week. 90 of them finished something. That is 23 percent.</p>
<p>Both numbers are right. One is about curiosity, the other about work.</p>
<p>And the third thing that the animation shows is where most of them get lost: between &ldquo;tried it once&rdquo; and &ldquo;comes back&rdquo;. So they know it. They got in. They tried it, and then they left. For these people an advertising email is no help. Look at the example of the clinic afterwards: there half never got in in the first place. The same low number at the end, and a completely different cure.</p>
{run('telemetry')}
<h3>Twelve people, three weeks</h3>
<p>In the output you can see it with a small team. &ldquo;activated&rdquo; rises each week: 6, 7, 8. It can only ever rise, for whoever was there once is counted for ever. If somebody only shows you this number, be polite and ask for the next one.</p>
<p>&ldquo;finished a task&rdquo; goes 25, 17, 33. And of the six from the first week, three are still there in the third. Half. In a team of twelve these are three people. You can go and visit them, and that is better than any graph.</p>
{cfg('events.json: the few events worth sending', """
[
  {"event": "open",      "user": "hash-3f2a", "team": "claims-north", "ts": "2026-03-02T09:14:00Z"},
  {"event": "task_done", "user": "hash-3f2a", "team": "claims-north", "ts": "2026-03-02T09:21:00Z", "task": "summary", "trace": "t-1182"},
  {"event": "override",  "user": "hash-9c41", "team": "claims-south", "ts": "2026-03-02T10:02:00Z", "task": "summary", "trace": "t-1190"},
  {"event": "feedback",  "user": "hash-9c41", "team": "claims-south", "ts": "2026-03-02T10:03:00Z", "rating": "down", "reason": "wrong policy page", "trace": "t-1190"}
]
""", {2: 'The user is a hash, so reports count people without naming them.', 3: 'A finished task links to its trace, so a quality problem can be found later.', 4: 'An override is the strongest quality signal you will get for free.', 5: 'Feedback carries a reason and the trace id, which makes it a friction log entry.'}, lang='json')}
{note('Report adoption per team, with the number of people who could use the tool in every row. A rise from 20 to 40 percent in a team of 10 is two people.', 'tip')}
{see('agents', 'ag-observe', 'Agent observability', 'Traces, spans and dashboards for the events above.')}
''', kw=['usage telemetry', 'activation', 'weekly active users', 'task completion', 'cohort retention', 'override rate', 'bypass rate'])

K.lesson('friction', 'Fix the top friction every week', f'''
<h3>The pebble in your shoe</h3>
<p>On a hike of 20 kilometres it is not the mountain that makes people give up. It is the pebble in the shoe. For the first hour one thinks: &ldquo;It does not matter.&rdquo; In the third one can think of nothing else. Taking the shoe off takes 30 seconds.</p>
{steps('The weekly friction loop', [
    '<b>Collect</b>: thumbs down with reasons, help desk tickets, power user notes, drop off points in the telemetry.',
    '<b>Group</b>: merge reports of the same problem and count how many users hit it.',
    '<b>Price</b>: users &times; minutes lost each time &times; times a week, in hours a week.',
    '<b>Rank</b>: by hours saved per day of work, so a one day fix that saves a lot beats a big project.',
    '<b>Fix</b>: the top items that fit this week\u2019s days, through the normal release process.',
    '<b>Tell</b>: a short "you said, we did" note from the champion every Friday.'])}
{viz('fdadoptfriction')}
<h3>What does a minute cost</h3>
<p>In the animation five complaints lie on the table and you have three days. The loudest: the first answer is slow. It costs 30 hours a week, more than all the others! But it takes four days, and you have three.</p>
<p>Retyping the number: only 13 hours, but one day. Signing in again every hour: likewise. The two together give 26 hours back, this week. And the slow answer? It is not forgotten. It goes into the plan for next week.</p>
<p>Change the days to 4 and see what happens. Then ask whether you would explain the result to the person who is shouting the loudest.</p>
{run('friction')}
<h3>The one that is not measured in minutes</h3>
<p>There is something in this list that one must not simply calculate. &ldquo;Answer cites the wrong policy page&rdquo;: 9 hours, last place. In terms of time it is right. But this one costs trust, and that does not come in minutes. Whoever was given a wrong page twice checks everything from then on, or stops.</p>
<p>So use the calculation as advice and not as a judge. If you put something at the top that is not at the top in the calculation, say why.</p>
{field('the friction log', [
    ['The loudest user wants a big new feature', 'Price it like everything else. If it wins, plan it. If not, log it as a field note for the product team'],
    ['A friction item is a quality problem, such as a wrong citation', 'Add the failing cases to the eval set, fix, and show the eval result'],
    ['The fix belongs to another team, such as the sign in timeout', 'Bring the numbers to that team\u2019s owner. Hours lost a week is a strong ask'],
    ['Nobody reports anything', 'Silence is not success. Check the bypass rate and sit with users for an hour']])}
<h3>Friday, three lines</h3>
<p>&ldquo;You said, we did.&rdquo; Every Friday, short, from somebody in their own team and not from you. &ldquo;Signing in every hour: gone. The number is now filled in. The slow answer: we are working on it, end of next week.&rdquo;</p>
<p>It is the cheapest thing in this whole chapter. It shows that it is worth saying something. People who have never experienced that a complaint had an effect no longer complain. They only stop.</p>
{see('fde', 'fd-feedback', 'The field to product feedback loop', 'Friction that comes back at several customers becomes a field note and a feature request with evidence.')}
''', kw=['friction log', 'weekly fixes', 'you said we did', 'prioritisation', 'hours lost'])

K.lesson('value', 'The value report at renewal', f'''
<h3>The new windows</h3>
<p>Somebody has new windows put in. In spring they are asked: &ldquo;And, was it worth it?&rdquo; &ldquo;It feels warmer.&rdquo; If they had written down in the previous winter what the meter said, they would now have a number. The day after the fitters were there is too late for this.</p>
{steps('Prove value honestly', [
    '<b>Baseline before launch</b>: measure the old process for at least two normal weeks, with the customer agreeing how.',
    '<b>Same measure after</b>: same task, same definition, only work done with the tool.',
    '<b>Adoption first</b>: value = saving per task &times; tasks done with the tool. Low adoption caps the value.',
    '<b>Ranges, not points</b>: say "about 1,260 hours, range 1,010 to 1,510" when you measured on a sample.',
    '<b>Their words</b>: one or two quotes from users and the sponsor, with permission.',
    '<b>Next</b>: what the next wave or use case could add, with its own baseline plan.'])}
<h3>The most important week is the one before the start</h3>
<p>Everybody wants to get going. And now you come and want to spend two weeks measuring how long it takes at present. It is not popular. Insist on it. After the start there is no &ldquo;before&rdquo; any more. You cannot make up for it, not with any amount of money.</p>
<p>And let the customer do the counting, or at least agree on how it is counted. A number that comes from you is an advertisement. A number that comes from them is a fact.</p>
{run('valuerep')}
<h3>630 hours</h3>
<p>In the output everything is there step by step. 6 minutes saved per case. 6,300 cases with the tool, and not all 9,000. 630 hours. With a range: 504 to 756. At 40 an hour, around 25,000 a month.</p>
<p>Notice what it does not do. It does not count the cases that somebody did without the tool. And it does not claim that somebody can be dismissed because of these 630 hours. If you write that, the finance director asks who, and then your best supporter is in trouble.</p>
{tmpl('Monthly value report (one page)', """
Claims assistant, value report for March 2026 (made up insurer)
Sent to: Head of Claims (sponsor). Copy: account lead, champion.

Headline     About 1,260 handler hours given back this month (range 1,010 to 1,510).
Adoption     292 of 400 handlers finished a real task with the tool this week (73 percent).
Time         22 to 16 minutes per claim, measured on claims done with the tool.
Quality      Errors found in review fell from 6.0 to 4.5 per 100 claims.
What we fixed 4 friction items, top one: claim number now prefilled.
Risks        Model version retires 1 July. Re-eval on a candidate is planned for May.
Next         Wave 3 (motor claims), baseline starts 7 April.
""")}
{story('No measurable impact', 'August 2025', '<p>Fortune\u2019s report on the MIT NANDA study says most company AI pilots delivered little or no measurable impact on profit and loss. The study puts the cause in a learning gap and poor fit with how companies work. Without a baseline and a value report, a working tool can look the same as a failed one at budget time.</p>', 'https://fortune.com/2025/08/18/mit-report-95-percent-generative-ai-pilots-at-companies-failing-cfo/')}
{ts('value_report.ts', VALUE_TS, {2: 'The baseline is measured before launch.', 5: 'Minutes saved per task against the baseline.', 6: 'Only the tasks done with the tool count.', 10: 'A range of plus or minus 20 percent, because the time was measured on a sample.', 16: 'The same made up numbers as the Python program.'})}
<h3>The line about what does not work</h3>
<p>In the template there is &ldquo;Risks&rdquo;, and it is not empty. The model will be switched off in July. It seems odd to put this in a report that is supposed to show how good everything is. But whoever reads only good news for a year starts to look for the bad news themselves.</p>
{note('Never count hours saved for people who did not use the tool, and never claim a headcount saving the customer did not make. A report the sponsor cannot defend to their finance team hurts the renewal.', 'warn')}
''', kw=['value report', 'baseline', 'renewal', 'ROI', 'hours saved', 'honest measurement'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What nobody using it costs</h3>
<p>An example calculation. A tool costs 180,000 a year. 400 people could use it, each would save three hours a month. At 40 euros an hour this makes 48,000 a month if everybody uses it, 576,000 a year. With 23 percent it is 132,000, less than it costs. With 60 percent 345,000.</p>
<p>The tool is the same in both cases. The difference between the two lines is 213,000 euros, and it consists of a click less, a hook next to the door, and three lines on Fridays.</p>
<h3>A second example: the cork cutters of Tempio Pausania</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Tempio Pausania in the north of Sardinia a company processes cork. 60 people sort the plates by quality, by eye and by thumb. In autumn it had a camera with a program installed that suggests a grade. It was right in 94 percent of cases. In February it was suggesting them for nobody. Francesca Loi was sent to find out why.</p>
<p>The production manager, Signor Addis, showed her the numbers: 58 out of 60 registered. She asked if she could sit down in the hall for a morning.</p>
<p>She sat next to Peppino, who had been there since 1989. He took a plate, bent it, held it up to the light, ran his thumb over it, and put it on a pile. Four seconds. The camera was two metres further along. For the suggestion he would have had to carry the plate there, press a button, wait, and carry it back. Eleven seconds. And they were paid by the piece.</p>
<p>&ldquo;Did you say this to anybody?&rdquo; He had, in October. Somebody had written it down.</p>
<p>She had the camera hung over his table. For three days there were only the two of them and a fitter. Now the grade appeared on the edge of the table while he was reaching for the next plate. On the second day he said out loud: &ldquo;No.&rdquo; The camera had said two, he said three. He showed her a dark line, thin as a hair. &ldquo;In two years there will be a hole there.&rdquo; She asked whether he could show her more of these.</p>
<p>He showed her 140 in one week. After that the program knew the line. Peppino told the others about it at lunch. Actually he told them that he had taught the machine something, and that before that it had been quite stupid.</p>
<p>In March there were six tables, in April twenty. A woman, Graziella, asked at the meeting what would happen to those who sorted more slowly. Francesca said that she could not answer this and looked at Signor Addis. He had known that it would come, because she had told him so on the Friday before. He said that nobody would leave because of the camera, that three would retire this year anyway, and that they were going to change the piece rate. He put it in writing.</p>
<p>In June 51 of the 60 used it every day. The other nine did not. One was Peppino&rsquo;s brother. He said that he could see it faster himself. They measured it. It was right.</p>
<h3>A wrong belief: they only need more training</h3>
<p>If something is not used, somebody orders a training course. It is the most convenient explanation: the thing is good, the people do not know it yet. Three hours, a screen, a certificate.</p>
<p>Sometimes it is true. If somebody never signed in, or is sitting in front of it and does not know what to do. But if they already used it three times and then stopped, then they know it. They have come to a judgement. A training course now tells them that their judgement does not count.</p>
<p>First sit down next to them for an hour. If afterwards you still think that they need a course, then you will at least know in what.</p>
<h3>What you should take with you</h3>
<p>Who cleans the sieve? Hang the hook where the hand is, and count the clicks. Start with three people laughing in the corner, and get the doubter to join them. Do not promise what is not yours to promise. Count work that was done and not doors that were opened. A pebble a week and three lines on Friday. And read the meter before the windows are put in.</p>
<p>Something for today: open your kitchen cupboard and look for the juicer. Every home has one. Write down in one sentence why it is there. It is almost never &ldquo;because it is bad&rdquo;.</p>
{recap([
    '<b>Adoption</b>: people who could use the tool using it for real work, every week, by choice. Plan it as its own job.',
    '<b>Why tools go unused</b>: an extra step, low trust, unchanged targets, fear, an unclear use, rules that push people away.',
    '<b>Workflow fit</b>: put the tool in the screen they already use, prefill, remove a step for each one added, align the targets.',
    '<b>People</b>: a sponsor, a champion per team, a power user group, sceptics as testers, rollout in waves.',
    '<b>Fear</b>: honest messages owned by the sponsor, chores named, roles questions to HR, usage measured by team not person.',
    '<b>Measure</b>: weekly task completion over everyone who could use it, cohort retention, overrides and bypass.',
    '<b>Friction and value</b>: fix the top friction every week, then report value against a baseline, with ranges, at every renewal.'],
    'Hand over and grow 6.3: the field to product feedback loop.')}
{ladder(
    '<p>A tool only helps if people use it, so make it easy, ask them what is hard, and fix it.</p>',
    '<p>Run a pilot group, measure the adoption funnel each week and fix the top friction items.</p>',
    '<p>Plan the comms with the sponsor, handle fear honestly, roll out in waves and send a monthly value report.</p>',
    '<p>Design adoption into the scope, link it to renewal and expansion, and teach the customer to run the loop after you leave.</p>')}
{grow('Explain adoption with the unused dishwasher.', 'Run a funnel and a friction log for one team.', 'Lead a whole company rollout with the sponsor.')}
{lab('Watch one person work', 'Pick a task a friend or family member does on a computer every week. Watch them do it once without helping, and count every screen, click and copy. Write the three biggest friction points and price each in minutes a week. Suggest one fix and ask whether they would use it.')}
{files('Two tasks: compute an adoption rate, and pick this week\u2019s friction fixes within a budget.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does adoption mean for an AI tool at a customer?', ['People attended the training', 'People who could use it use it for real work, often and by choice', 'The licence was paid', 'The demo went well'], 1, 'Real use.', 'Attendance and sign ins are not adoption.')
K.quiz('e', 'Which is the best place for a claims assistant?', ['A new website with its own sign in', 'A panel inside the claims screen handlers already use', 'An email address', 'A PDF guide'], 1, 'The worn path.', 'Every extra step is a reason to go back to the old way.')
K.quiz('e', 'What is a power user?', ['An admin with all rights', 'One of the first few daily users who finds friction and helps neighbours', 'The sponsor', 'A vendor engineer'], 1, 'Early and daily.', 'Power users spread the tool and find problems first.')
K.quiz('m', 'In the Parquet viewer story, what unblocked the migration?', ['More training', 'An FDE watched the engineer work and the team built a viewer that fitted her checks', 'A manager\u2019s order', 'Dropping the migration'], 1, 'Watch real work.', 'The fix fitted her workflow, and runtime fell from about 17 to about 2 hours.')
K.quiz('m', 'The sponsor asks for adoption. Which number should you report?', ['Sign ins since launch', 'People who finished a real task this week, divided by people who could use it', 'Licences bought', 'Training attendance'], 1, 'Real tasks over everyone.', 'Sign ins show the window, not the use.')
K.quiz('m', 'Staff ask whether the tool will replace them. What should the FDE do?', ['Promise no job will change', 'Name the chores it removes, use measured numbers, and point role questions to their manager or HR', 'Ignore the question', 'Say it will replace most of them'], 1, 'Honest and in role.', 'Role decisions belong to the employer, and false comfort destroys trust.')
K.quiz('m', 'How do you rank friction items each week?', ['By who complained loudest', 'By hours saved per day of work to fix', 'Alphabetically', 'By the newest first'], 1, 'Value per effort.', 'Users times minutes times frequency, divided by fix days.')
K.quiz('h', 'Why take a baseline before launch?', ['It is required by law', 'Without the old numbers measured the same way, you cannot show the change at renewal', 'To slow the project', 'It is not needed'], 1, 'Weigh yourself before the diet.', 'The value report compares like with like.')
K.quiz('h', 'Usage telemetry about staff should be', ['Reported per person to managers for reviews', 'Agreed with HR and legal, aggregated by team, with who can see it written down', 'Kept secret from the customer', 'Collected without limits'], 1, 'Personal data.', 'Individual scoring from tool data can be unlawful and kills trust.')
K.quiz('h', 'Week 1 users stopped using the tool by week 4. Which ADKAR letter is most likely missing?', ['Awareness', 'Reinforcement, such as targets that still reward the old way', 'Knowledge of the vendor', 'None'], 1, 'It does not stick.', 'They knew how and tried it, but nothing kept the new habit.')
K.quiz('h', 'A value report says 2,000 hours saved, but only half the claims went through the tool. What is wrong?', ['Nothing', 'Savings must count only work done with the tool, so it may be overstated', 'The hours should be doubled', 'Reports should not use hours'], 1, 'Adoption caps value.', 'Value = saving per task times tasks done with the tool.')
K.quiz('x', 'Interview: the evals passed but usage is low three weeks after launch. What do you do?', ['Add more features', 'Read the funnel to find the drop, sit with users, fix workflow fit and the top friction each week, recruit power users, and agree target changes with the sponsor', 'Blame the users', 'Send another training email'], 1, 'Diagnose, then fix.', 'A strong answer measures the funnel, watches real work and acts weekly.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Of 400 handlers who could use the tool, 300 signed in at least once. What is the activation rate in percent?', '75', 'Part over whole.', ['300 / 400 = 0.75.', '0.75 &times; 100.', eq('75 percent')], check=75)
K.calc('e', '90 of 400 handlers finished a real task with the tool this week. What is weekly task completion in percent?', '22.5', 'Part over whole.', ['90 / 400 = 0.225.', '0.225 &times; 100.', eq('22.5 percent')], check=22.5)
K.calc('m', '80 users lose 1 minute retyping a claim number 10 times a week. How many hours a week is lost?', '13.3', 'Users times minutes times times, over 60.', ['80 &times; 1 &times; 10 = 800 minutes.', '800 / 60.', eq('about 13.3 hours a week')], check=13.3, tol=0.05)
K.calc('m', 'A fix saves 50 hours a week and takes 4 days. Another saves 13 hours a week and takes 1 day. How many hours per day of work does the first one give?', '12.5', 'Hours over days.', ['First: 50 / 4.', '= 12.5 hours per day of work.', eq('12.5, less than 13 for the second fix')], check=12.5)
K.calc('h', 'Minutes per claim fell from 22 to 16. 6,300 claims a month went through the tool. How many hours a month were given back?', '630', 'Saving times claims, over 60.', ['Saving: 22 &minus; 16 = 6 minutes.', '6,300 &times; 6 = 37,800 minutes.', eq('37,800 / 60 = 630 hours')], check=630)
K.calc('h', 'Week 1 had 50 active users. 35 of them were still active in week 4. What is the cohort retention in percent?', '70', 'Kept over start.', ['35 / 50 = 0.7.', '0.7 &times; 100.', eq('70 percent')], check=70)
K.calc('m', 'A value of 1,000 hours a month was measured on a sample, so the report gives plus or minus 20 percent. What is the low end of the range?', '800', 'Take off 20 percent.', ['20 percent of 1,000 is 200.', '1,000 &minus; 200.', eq('800 hours')], check=800)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('adoptrate', 'e', 'Adoption rate',
         '<p>Write <code>adoption(done, eligible)</code> that returns the percent of eligible people who finished a task, rounded to 1 decimal place. Return 0.0 when eligible is 0.</p>',
         '''
def adoption(done, eligible):
    # your code here
    pass
''', [('adoption(90, 400)', 22.5), ('adoption(1, 3)', 33.3), ('adoption(0, 0)', 0.0), ('adoption(50, 50)', 100.0)],
         '''
def adoption(done, eligible):
    if eligible == 0:
        return 0.0
    return round(done / eligible * 100, 1)
''', 'Divide, multiply by 100, then round to 1 place.', '<p>The same number, every week, is what makes a trend the sponsor trusts.</p>')
K.assign('fixplan', 'm', 'This week\u2019s fixes',
         '<p>Write <code>fixes(items, days)</code>. Each item is a tuple <code>(name, users, minutes, times, fix_days)</code>. Hours lost = users &times; minutes &times; times / 60. Sort items by hours lost divided by fix_days, highest first (keep the input order for ties). Go down the list and choose each item whose fix_days still fit in the remaining days. Return the list of chosen names in the order chosen.</p>',
         '''
def fixes(items, days):
    # your code here
    pass
''', [('fixes([("a", 80, 1, 10, 1), ("b", 120, 1, 15, 4), ("c", 200, 1, 4, 1)], 3)', ['a', 'c']),
      ('fixes([("a", 80, 1, 10, 1), ("b", 120, 1, 15, 4), ("c", 200, 1, 4, 1)], 6)', ['a', 'c', 'b']),
      ('fixes([("big", 10, 10, 10, 5)], 2)', []),
      ('fixes([("x", 60, 1, 1, 1), ("y", 60, 2, 1, 2)], 3)', ['x', 'y'])],
         '''
def fixes(items, days):
    ranked = sorted(items, key=lambda it: it[1] * it[2] * it[3] / 60 / it[4], reverse=True)
    chosen, used = [], 0
    for name, users, minutes, times, fix_days in ranked:
        if used + fix_days <= days:
            chosen.append(name)
            used += fix_days
    return chosen
''', 'Python\u2019s sorted keeps the input order for equal keys, even with reverse=True.', '<p>A short, priced list each week keeps the loop honest and fast.</p>')

K.must('Adoption', 'People who could use the tool finishing real tasks with it every week. Sign ins and training attendance are not adoption.')
K.must('Workflow fit', 'Put the tool where the work already happens, prefill what is known, remove a step for each one added, and align the targets.')
K.must('People', 'A sponsor who changes targets, a champion per team, a power user group, sceptics as testers, rollout in waves.')
K.must('Fear', 'Honest messages owned by the sponsor: name the chores removed, use measured numbers, send role questions to HR, measure by team not person.')
K.must('Friction and value', 'Fix the top friction every week and tell users. Report value against a baseline taken before launch, with ranges.')

T = K.topic(
    slug='fd-adopt', topic='fd-adopt', step=(1, 'Hand over and feed back', 'fd-g1', 'Leave the customer in good hands and turn field lessons into product.', 'Advanced'),
    title='Adoption and change management', short='Adoption', badge='6.2', minutes=55,
    lead='Get real people to use what you built for their real work: why tools go unused, workflow fit, sponsors, champions and power users, the fear of job loss, usage telemetry, weekly friction fixes and the value report at renewal.',
    desc='adoption, change management, workflow fit, power users, champions, comms plan, fear of job loss, ADKAR, usage telemetry, adoption funnel, friction log, value report, baseline, renewal',
    summary='Fit the tool into the work, recruit power users, plan honest comms, measure the funnel, fix the top friction weekly and prove value against a baseline.',
    keywords=['adoption', 'change management', 'power users', 'friction', 'value report'],
    recap='<p>Fit the work, win the people, measure real use, fix friction weekly, prove the value.</p>',
    added='2026-12-19')
