# Foundations 1.2: Red, Blue, Purple and White teams in real time. Checked against NIST SP 800-61 Rev. 3 (April
# 2025), NIST SP 800-84 (tests, training and exercises), the NICE Workforce Framework (NIST SP 800-181 Rev. 1),
# MITRE's "11 Strategies of a World-Class Cybersecurity Operations Center" (2022), the SANS definitions of purple
# teaming, Mandiant M-Trends 2025 (median dwell time 11 days in 2024, exploits 33% of first infection vectors,
# stolen credentials 16%) and M-Trends 2026 as reported by Help Net Security on 24 March 2026 (median dwell time
# 14 days in 2025, exploits 32%, hand off between groups fell to a median of 22 seconds).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ehkit import risk, teams, setup, detect, lab

chapter('eh-teams')
K = Kit()

K.code('mttd', r'''
# Mean time to detect (MTTD) and mean time to respond (MTTR) from a small incident list (made up)
from datetime import datetime as dt

incidents = [
    # (started, detected, contained)
    ("2026-03-02 09:10", "2026-03-02 09:40", "2026-03-02 11:10"),
    ("2026-03-09 22:05", "2026-03-10 08:15", "2026-03-10 09:00"),
    ("2026-03-17 14:00", "2026-03-17 14:12", "2026-03-17 14:50"),
    ("2026-03-25 03:30", "2026-03-25 03:45", "2026-03-25 05:15"),
]

def minutes(a, b):
    f = "%Y-%m-%d %H:%M"
    return (dt.strptime(b, f) - dt.strptime(a, f)).total_seconds() / 60

detect = [minutes(s, d) for s, d, c in incidents]
respond = [minutes(d, c) for s, d, c in incidents]
for i, (a, b) in enumerate(zip(detect, respond), 1):
    print(f"incident {i}: detected after {a:5.0f} min, contained {b:4.0f} min later")
print(f"MTTD = {sum(detect) / len(detect):.1f} min   MTTR = {sum(respond) / len(respond):.1f} min")
''')

K.code('triage', r'''
# A Tier 1 analyst's queue: sort alerts by severity times how important the machine is
alerts = [
    {"id": "A-101", "rule": "sign in from new country", "sev": 3, "asset": "laptop of a sales user"},
    {"id": "A-102", "rule": "antivirus blocked a file", "sev": 2, "asset": "kiosk PC"},
    {"id": "A-103", "rule": "many failed admin sign ins", "sev": 4, "asset": "domain controller"},
    {"id": "A-104", "rule": "new admin account created", "sev": 4, "asset": "payroll server"},
    {"id": "A-105", "rule": "large upload at night", "sev": 3, "asset": "file server"},
]
CRITICAL = {"domain controller": 5, "payroll server": 5, "file server": 4, "laptop of a sales user": 2, "kiosk PC": 1}

for a in alerts:
    a["score"] = a["sev"] * CRITICAL[a["asset"]]
for a in sorted(alerts, key=lambda a: -a["score"]):
    print(f'{a["score"]:3d}  {a["id"]}  {a["rule"]:28s} on {a["asset"]}')
''')

K.code('dwell', r'''
# Dwell time: days from the first sign of an intruder to when the defenders found out (made up cases)
from statistics import mean, median

days = [2, 3, 5, 9, 11, 14, 21, 30, 160]
print("mean  :", round(mean(days), 1), "days")
print("median:", median(days), "days")
print("The one very late case pulls the mean up a lot. That is why reports such as M-Trends use the median.")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why security is a team sport', f'''
<h3>A fire drill at school</h3>
<p>It is a Tuesday in May, and the bell rings in a way it otherwise never does. Fire drill. 600 children go down the stairs. At the back somebody is standing with a stopwatch. The caretaker has locked one door on purpose beforehand, to see whether the teachers know the second way. The headteacher has a list with ticks on it. After six minutes and forty seconds everybody is standing in the yard. Then they talk. Why did it get jammed on the second floor? Who had the class list of 4b?</p>
<p>Four parts were being played there. Somebody made the difficulty, with the locked door. Somebody had to cope with it. Somebody made something better out of it at the end. And somebody took care that it remained a drill and nobody was hurt.</p>
<p>In a security team they are called by colours. Red makes the difficulty. Blue copes with it. Purple brings the two together so that something is learned. White is the referee.</p>
{wwh('Security teams are split by job: Red emulates attackers, Blue defends, Purple joins them up, and White sets the rules and keeps score.',
     'Defences that are never tested quietly fail. Exercises show the gaps while the stakes are low.',
     'Agree a plan in writing, run a realistic but controlled test, measure how fast it was noticed and stopped, and fix what was slow.')}
{table(['Team', 'Main job', 'Typical people'], [
    ['Red team', 'Acts like a real attacker, with permission, to test people, process and technology', 'Penetration testers, red team operators'],
    ['Blue team', 'Protects, watches and responds every day', 'SOC analysts, incident responders, detection engineers, security engineers'],
    ['Purple team', 'Makes Red and Blue work together so each test becomes a better defence', 'Purple team lead, detection engineers, red operators'],
    ['White team', 'Writes the rules, approves the plan, referees and keeps the score', 'Exercise managers, legal, senior managers']])}
<h3>Why one practises at all</h3>
<p>The numbers in the box are the reason. In 2025 a report by Mandiant, which looks at hundreds of real cases per year, came to the result that an intruder had been in the house for a median of 14 days before anybody noticed. In the year before it had been 11. In 14 days somebody can look at a lot.</p>
{risk('Without practice, defenders may not notice an intruder for days or weeks. M-Trends 2025 found that exploits of software flaws (33%) and stolen passwords (16%) were the two most common ways intruders first got in during 2024.')}
<p>At the same time everything on the other side goes quickly. The same report describes groups that hand over access to the next one within seconds. One cannot get faster by reading about it. One gets faster by doing it, on a day on which nothing is at stake.</p>
''', kw=['red team', 'blue team', 'purple team', 'white team', 'M-Trends', 'dwell time', 'exercise', 'security operations'])

K.lesson('red', 'The Red team: thinking like an attacker, with permission', f'''
<h3>The practice opponent</h3>
<p>A boxer who only hits a sack does not learn how it is when somebody hits back. So they have a sparring partner. This one tries to imitate the next real opponent: he also always comes from the left. He does not want to hurt anyone. If he knocked out his friend three days before the fight, he would have done his work badly.</p>
<p>The Red team is this partner. It asks the question, &ldquo;If somebody serious wanted to get at us, how far would they get, and would anybody notice?&rdquo; It chooses its behaviour according to what real groups do, and for this there is public research. Everything has been agreed beforehand with the referees. And it writes down each step with the exact time, so that later one can lay it beside what Blue saw.</p>
{versus('Three kinds of tests', ['', 'Vulnerability assessment', 'Penetration test', 'Red team engagement'], [
    ['Question', 'What weaknesses exist?', 'Can these weaknesses be used, and how badly?', 'Would we notice and stop a real attacker?'],
    ['Scope', 'Broad, many systems', 'Fixed list of systems', 'Goal based, often the whole organisation'],
    ['Length', 'Hours to days', 'One to three weeks', 'Weeks to months'],
    ['Defenders told?', 'Yes', 'Usually yes', 'Usually only a few senior people'],
    ['Output', 'List of findings with scores', 'Findings with proof and fixes', 'Story of the attack path, detection gaps and response timings']],
    'Most organisations start with assessments, add penetration tests for important systems, and run Red team and Purple team exercises once their monitoring is mature.')}
<h3>Three sorts of tests that are often mixed up</h3>
<p>Imagine a house. Somebody goes round it with a list, &ldquo;The window in the cellar has an old lock, the back door too, the light in the yard is broken.&rdquo; This is a vulnerability assessment. It is quick, and it finds a lot.</p>
<p>The second takes three of these points and shows what follows from them. &ldquo;Through this window one really gets into the room with the safe.&rdquo; This is a penetration test. It shows what is only ugly and what is dangerous.</p>
<p>The third does not look at the windows but at the people in the house. &ldquo;If at night somebody came through the cellar, would the dog bark? Would anybody come?&rdquo; This is a Red team engagement.</p>
<p>If the window has no lock at all, then one does not need the third one. The answer is known beforehand. This is why the order in the table is also an order in time. First the list, then the proof, then the question about the dog. Companies that begin with the third pay a lot of money for a report in which it says, &ldquo;Please install updates.&rdquo;</p>
{note('This subject does not teach Red team techniques. It teaches you to defend against them, read their reports, and work with them as a Purple team.', 'warn')}
''', kw=['red team', 'adversary emulation', 'penetration test', 'vulnerability assessment', 'red team engagement', 'rules of engagement', 'MITRE ATT&CK', 'activity log'])

K.lesson('blue', 'The Blue team and the SOC', f'''
<h3>The emergency ward</h3>
<p>At the entrance of an emergency ward there is a nurse. In 60 seconds they decide: this can wait, this goes to the doctor, this goes into the operating theatre immediately. They do not heal anybody. But without them the person with a splinter in their finger would be treated before the person with a heart attack, because they were there first.</p>
<p>A security operations centre, SOC for short, works in the same way. Alerts are coming in day and night. Tier 1 looks at each one and decides quickly. Tier 2 takes on what is serious, examines it, and leads the response. Tier 3 are the experienced ones. They do not wait for an alert, they look for what no alert has found, and they improve the rules.</p>
{table(['Role', 'What they do in a day', 'Chapter in this subject'], [
    ['Tier 1 SOC analyst', 'Triage alerts, close false alarms, escalate real ones', '5.1 SIEM in practice'],
    ['Tier 2 analyst / incident responder', 'Investigate, contain, coordinate fixes', '5.4 Incident response'],
    ['Tier 3 analyst / threat hunter', 'Hunt for what alerts miss, find new attacker behaviour', '5.3 Threat hunting'],
    ['Detection engineer', 'Write, test and tune detection rules', '5.2 Detection engineering'],
    ['Security engineer', 'Harden systems, run firewalls, identity and endpoint tools', 'Sections 2, 3, 4 and 6'],
    ['Threat intelligence analyst', 'Track attacker groups and turn reports into defences', '1.3 Frameworks'],
    ['CISO or security manager', 'Set priorities, budget and risk decisions', '7.4 Metrics']])}
<h3>Watching an exercise</h3>
{viz('ehteams')}
<p>In the animation a stolen password is played out, with a test account and on the agreed day. After one minute Red logs in from another country. After two it is in the log. After four an analyst sees the alert. After 22 the account is locked. The aim was 15 minutes to notice it, so it was achieved.</p>
<p>Now set it to &ldquo;Alerts go to a shared inbox&rdquo;. The rule is just as good, and the alert comes. But it lies in a mailbox for which nobody is responsible. It is read the next day. An alarm that nobody hears is not an alarm. Then &ldquo;No rule for this yet&rdquo;. It is in the log, and nothing happens. This is where Purple comes in at the end, and makes a new rule out of the gap. It is the most valuable of the three results, although it looks like the worst one.</p>
<h3>What comes first</h3>
{run('triage')}
<p>Five alerts at the same time and one pair of hands. The program multiplies how bad the alert is by how important the machine is. Many failed attempts at the server that administers all the passwords: 4 times 5 is 20, right at the top. A blocked virus on the information terminal in the lobby: 2 times 1 is 2, right at the bottom. It was blocked, after all, and on this machine there is nothing.</p>
<p>At the top there are two with 20. Here the program does not help any further, and a person decides. A new administrator on the payroll server that nobody ordered, that would worry me more than failed attempts, since somebody has already got in there. A number brings order into it. It does not think.</p>
''', kw=['blue team', 'SOC', 'security operations centre', 'tier 1', 'tier 2', 'tier 3', 'triage', 'detection engineer', 'threat hunter', 'CISO', 'alert'])

K.lesson('purple', 'The Purple team: turning tests into defences', f'''
<h3>Cook and guest at one table</h3>
<p>In many restaurants a guest who did not like something writes it on the internet three weeks later. The cook reads it and wonders, &ldquo;Which soup? On which evening?&rdquo; Nobody learns anything from this. In a good test kitchen the guest sits beside the cook. &ldquo;Too much salt.&rdquo; The cook takes a different pan, both taste it. &ldquo;Now it is good.&rdquo; Four minutes.</p>
<p>In the past Red used to hand over a thick report, weeks after the test. Blue read it and tried to find out which of the 4,000 alerts in those days had been the test. Purple means that both sit in one room. Red does one thing, precisely one, and says, &ldquo;Now.&rdquo; Blue looks. &ldquo;I see it.&rdquo; Or, &ldquo;I see nothing.&rdquo;</p>
{steps('One purple loop', ['Pick a behaviour from a threat report, for example “sign in with a stolen password from a new country”.',
       'Agree how it will be simulated safely, on which test machine or test account.',
       'Red runs it and writes down the exact time.',
       'Blue checks: was it blocked, alerted, only logged, or missed?',
       'Together they fix the gap: a new log source, a new rule or a tuned rule.',
       'Red runs it again. The result should improve. Record it.'])}
<h3>The four answers</h3>
{table(['Result', 'Meaning', 'Typical fix'], [
    ['Blocked', 'A control stopped it', 'Keep it, and make sure blocking is also alerted'],
    ['Detected', 'An alert fired and a person saw it', 'Measure the time and tune the alert text'],
    ['Logged only', 'The evidence exists but nothing alerted', 'Write a detection rule'],
    ['Missed', 'No log at all', 'Turn on the missing log source first']])}
<p>These four words are the heart of the matter. Learn them well, they come up in every chapter from now on.</p>
<p>&ldquo;Missed&rdquo; is the worst for the moment, and the repair is always the same: first a log is needed. Without a log nobody can write a rule. &ldquo;Logged only&rdquo; is the most frequent one. The trace is there, but nobody has been told. Here one afternoon&rsquo;s work helps. &ldquo;Detected&rdquo; is good, and then one asks, how quickly? And &ldquo;Blocked&rdquo; is not the end either. If somebody tried the door 400 times and it held, then one would like to know about it nevertheless.</p>
<p>In a first round with ten kinds of behaviour a typical result is two blocked, two detected, four only logged, two missed. If after half a year it is three, five, one and one, then that is progress that one can show to somebody who knows nothing about technology.</p>
{teams('Runs each agreed behaviour on cue and records the exact time and method.',
       'Watches the tools live, says what they saw, and owns the fixes.',
       'Chooses behaviours from threat intelligence, keeps the scoreboard and makes sure every gap gets an owner.')}
''', kw=['purple team', 'purple exercise', 'blocked', 'detected', 'logged only', 'missed', 'detection gap', 'tuning', 'MITRE ATT&CK mapping'])

K.lesson('white', 'The White team, exercises and safe play', f'''
<h3>The referee</h3>
<p>Two teams are playing, it is getting heated, somebody is lying on the ground. A referee who only counts goals would be a bad one. They stop the game when somebody is hurt. They know the rules before the whistle is blown. And nobody has to like them.</p>
<p>The White team writes the plan, gets it signed, sets what may never be touched, and holds the emergency brake. If in the middle of the exercise something real happens, then it says the agreed word, and from this second on everything is serious. Without such a word there would be a moment in which a real burglar gets away because everybody thinks, &ldquo;This is only the exercise.&rdquo;</p>
{table(['Exercise', 'What happens', 'Good for'], [
    ['Tabletop', 'People talk through a written scenario around a table', 'Roles, decisions, communication, legal and press steps'],
    ['Functional drill', 'One process is actually run, such as restoring backups', 'Proving a procedure works and how long it takes'],
    ['Purple exercise', 'Red and Blue test behaviours together', 'Detection coverage, rule quality'],
    ['Red team engagement', 'Realistic attack simulation with few people aware', 'True detection and response speed'],
    ['Full scale exercise', 'Many teams, sometimes many organisations, at once', 'National or sector readiness']])}
<h3>The cheapest exercise in the world</h3>
<p>Look at the first line. For a tabletop one needs a room, a jug of coffee and two hours. Somebody reads out, &ldquo;It is Friday, 6 pm. On all the screens in the accounts department there is a message. The files can no longer be opened. What do you do?&rdquo; Then nobody touches a computer. People only say what they would do.</p>
<p>After ten minutes it always becomes interesting. &ldquo;I would ring up the head of IT.&rdquo; &ldquo;She is on holiday.&rdquo; &ldquo;Then her deputy.&rdquo; &ldquo;Who is that?&rdquo; Silence. &ldquo;Where is the list with the phone numbers?&rdquo; &ldquo;On the server.&rdquo; On precisely the server that no longer works. In two hours one finds five such things, and each can be repaired in one day, for the price of a printed sheet of paper.</p>
{steps('White team safety rules', ['Written approval from management and legal before anything starts.',
       'A code word that stops the exercise at once.',
       'A list of systems that must never be touched, such as safety or medical systems.',
       'A clear way to tell a real incident from the exercise.',
       'A plan to undo every change made during the exercise.'])}
''', kw=['white team', 'tabletop exercise', 'functional drill', 'NIST SP 800-84', 'full scale exercise', 'code word', 'emergency stop', 'exercise plan'])

K.lesson('metrics', 'Measuring speed: MTTD, MTTR and dwell time', f'''
<h3>How fast is the fire brigade</h3>
<p>A fire brigade knows three numbers. When did it start to burn? When did somebody ring? When was it out? From these come two spans of time. The first tells you whether the smoke detectors are good. The second tells you whether the brigade is good. If one only looks at the total time, then one does not know what to buy, detectors or a fire engine.</p>
{fxs(fx('Mean time to detect', 'MTTD = sum of (detected &minus; started) / number of incidents', 'Lower is better.', key=True),
     fx('Mean time to respond', 'MTTR = sum of (contained &minus; detected) / number of incidents', 'Some teams measure to full recovery instead.', key=True),
     fx('Median', 'the middle value of the sorted list', 'Not pulled up by one extreme case.'),
     fx('Triage score', 'score = alert severity &times; asset criticality', 'Look at the highest score first.'))}
{run('mttd')}
<p>Calculate it. 30 plus 610 plus 12 plus 15 make 667, divided by 4 is 166.8 minutes to notice. 90, 45, 38 and 90 are 263, so 65.8 to contain. So noticing takes more than twice as long. This team does not need more people for the response. It needs better alarms.</p>
<p>But look at the single values. Three times it was at most half an hour, and once 610 minutes, more than ten hours. This one case makes up nearly everything. Somebody should ask what happened there. Probably it was a Sunday.</p>
{run('dwell')}
<h3>Mean and median</h3>
<p>Seven people are sitting in a café, and somebody very rich comes in. On average everybody there is now a millionaire. The one in the middle, if one lines them all up by their money, still has the same as before. This is the median, and here it is the more honest number. 28.3 days on average, 11 in the middle. One single case that nobody noticed for a very long time has pulled it up.</p>
{table(['Report', 'Data year', 'Median dwell time', 'Top first way in'], [
    ['Mandiant M-Trends 2025', '2024', '11 days', 'Exploits (33%), then stolen credentials (16%)'],
    ['Mandiant M-Trends 2026 (as reported)', '2025', '14 days', 'Exploits (32%), then voice phishing (11%)']])}
<p>When you read a report, look first at which of the two it is, and then at the year. A report with &ldquo;2025&rdquo; on the cover mostly tells about 2024.</p>
''', kw=['MTTD', 'MTTR', 'dwell time', 'median', 'mean', 'triage score', 'runbook', 'M-Trends 2025', 'M-Trends 2026'])

K.lesson('incident', 'A real time incident, team by team', f'''
<h3>Two o&rsquo;clock in the morning</h3>
<p>Now everything together. An ordinary night, and there is one alert. An employee has logged in from a country in which they have never been.</p>
<p>The analyst in tier 1 does not panic and does not lock anything yet. They ask three questions. Is the person travelling? Is it perhaps the company&rsquo;s own VPN, whose exit is in this country? Did the second step when logging in succeed? Each of these questions takes less than a minute, and in nine out of ten nights one of them is the answer.</p>
<p>Tonight none fits. So it is passed on.</p>
{steps('The first hour of an account takeover alert', ['Minute 0: the alert fires: sign in from a new country.',
       'Minute 3: Tier 1 checks travel records, VPN lists and the multi factor result.',
       'Minute 8: escalated to Tier 2, who contacts the user by phone, not by email.',
       'Minute 15: account locked, all sessions ended, password reset with the help desk.',
       'Minute 30: review of everything the account did since the sign in.',
       'Next day: lessons learned, rule tuning and a new purple test case.'])}
<h3>Why the telephone and not an email</h3>
<p>At minute 8 somebody rings the person up. They do not write an email. If somebody else is sitting in this account, they would read the email as well and would know that they have been noticed. Perhaps they would even answer, &ldquo;Yes, that is me, I am in Lisbon.&rdquo; You will see this rule again and again: never ask through the way that is perhaps being listened to.</p>
<p>At minute 15 the account is locked, and the sessions are ended. The second is forgotten again and again. A new password helps little if the old session is still open. It would be as if one changed the lock while the burglar is still sitting in the living room.</p>
{detect('Signals of an account takeover', [
    ['Sign in from a new country or network', 'Identity provider logs', 'Confirm with the user by phone, lock if not them'],
    ['Multi factor prompts the user did not ask for', 'MFA logs, user report', 'Treat as a stolen password, reset it'],
    ['New mail forwarding rule', 'Email audit logs', 'Remove the rule, check what was forwarded'],
    ['Many file downloads soon after sign in', 'Cloud storage audit logs', 'Contain, then measure what left']])}
<h3>The next morning</h3>
<p>The most important part takes place when everybody has had a coffee. What was touched? How did the password get out? Why did it take three minutes and not one? And then the behaviour goes on the list for the next purple exercise. The circle closes. Something bad has become a drill, and next time it is a routine.</p>
''', kw=['account takeover', 'escalation', 'containment', 'impossible travel', 'MFA fatigue', 'mail forwarding rule', 'lessons learned', 'runbook'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Red plays the attacker with permission, Blue defends, Purple joins them up, White referees. Practice finds gaps safely.</p>',
    '<p>SOC tiers, triage by severity and asset value, MTTD, MTTR and median dwell time, the difference between assessments, penetration tests and Red team engagements.</p>',
    '<p>Run purple exercises mapped to MITRE ATT&amp;CK, write runbooks, plan tabletop exercises with NIST SP 800-84, and report detection coverage.</p>',
    '<p>Design security operations programmes, staffing and on call rotas, choose metrics that drive real improvement, and lead sector wide exercises.</p>')}
{grow('Name each team and its job, and explain why practice matters.',
      'Triage a queue of alerts and measure detection speed.',
      'Plan and run a purple exercise and report the results.')}
<h3>How many people does one need</h3>
<p>A manager asks, &ldquo;We want somebody to be watching day and night. That will be two people, won&rsquo;t it?&rdquo; Calculate it. A week has 168 hours. One person works 40, minus holidays, illness and training there are about 32 left. 168 divided by 32 are 5.25. So for one single chair that is always occupied one needs at least five to six people. For two chairs, eleven.</p>
<p>This surprises nearly everybody, and it explains why most small and medium sized companies buy the night from a service provider and do the day themselves. This is a good solution, as long as one thing is clear: who at the company picks up the phone at three o&rsquo;clock when the provider rings? If nobody does, then one has paid for a very expensive mailbox.</p>
<h3>A second example: the night watch at the market of Oaxaca</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The covered market in Oaxaca has 300 stalls. At night four people keep watch. Doña Eulalia Cruz has been in charge for nine years.</p>
<p>In her first year the stallholders did not believe that the watch was any good. So she asked her cousin Rogelio, whom nobody at the market knew, to walk in through the back entrance on Thursday night with an empty sack, go to the stall with the cheese, and take one single agreed cheese. The chairman of the market had signed it. In Rogelio&rsquo;s pocket there was a letter. On the slip there was also, &ldquo;Not into the hall with the butchers.&rdquo; There are dogs there.</p>
<p>He walked in at 2:10. He took the cheese at 2:16. He sat down on a crate and waited. At 2:51 somebody came and asked, &ldquo;Are you waiting for somebody?&rdquo; In the morning they sat together, Rogelio, the four watchmen and Eulalia. &ldquo;At 2:12 I passed you,&rdquo; said Rogelio to one of them. &ldquo;You looked at me and nodded.&rdquo; &ldquo;I thought you were from the bakery.&rdquo; That was the moment in which something changed. Nobody had been asleep. Everybody had seen him. Only nobody had said anything, since each believed that another one knew him.</p>
<p>So they agreed: whoever sees a person between midnight and four whom they do not know speaks to them. Politely, &ldquo;Good evening, can I help you?&rdquo; The following Thursday Rogelio came again, this time together with everybody knowing about it. He walked in. &ldquo;Good evening, can I help you?&rdquo; after 40 seconds. &ldquo;And now with a delivery van,&rdquo; said Eulalia. That took nine minutes, since nobody felt responsible for the ramp. They wrote it down.</p>
<p>One night in the middle of an exercise real smoke came from the hall with the cooked food. Someone called &ldquo;Candela!&rdquo;, this was the word, and Rogelio put down his sack and ran for water together with everybody else. If they had not had the word, she says, then half of them would have stood there and thought that the smoke was a very good idea of hers.</p>
<p>She keeps a notebook with two columns. How long until somebody notices, how long until somebody does something. In March the first was 35 minutes and the second 4. In December they are 2 and 3. &ldquo;We were never slow,&rdquo; she says. &ldquo;We just never asked.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Red is the exciting part, and Blue sits in front of screens.&rdquo; Red has to find one way in. Blue has to know every way there is, has to notice the one that matters among 4,000 signals, and has to stay calm at three in the morning. Ask somebody who has done both. Many say that attacking is a puzzle and defending is a craft. And in the job advertisements there are about ten Blue ones for each Red one.</p>
''', kw=['beginner', 'expert', 'SOC career'])

K.lesson('recap', 'Chapter summary', f'''
<p>Find a drill in your surroundings, at school, in a sports club, on an aeroplane. Who is Red, who is Blue, who is White? Is there a Purple, does somebody really sit down together afterwards and change something?</p>
<p>And measure something for a week. How long does it take you to notice a message that is important, and how long do you then need to answer it? Write down seven pairs of numbers. Work out mean and median for each. If they are far apart, look for the one case that is to blame.</p>
{recap([
    '<b>Teams</b>: Red emulates attackers with permission, Blue defends, Purple joins them, White referees.',
    '<b>Tests</b>: vulnerability assessment (what exists), penetration test (can it be used), Red team engagement (would we notice).',
    '<b>SOC</b>: Tier 1 triage, Tier 2 investigation and response, Tier 3 hunting and engineering. Triage score = severity &times; asset criticality.',
    '<b>Purple loop</b>: run, check (blocked, detected, logged only, missed), fix, run again, record.',
    '<b>Exercises</b>: tabletop, drills, purple, Red team, full scale. NIST SP 800-84. Code word, no touch list.',
    '<b>Metrics</b>: MTTD, MTTR, median dwell time (11 days in 2024, 14 days in 2025 per M-Trends).'],
    'Foundations 1.3: the frameworks defenders use, MITRE ATT&CK, D3FEND, NIST CSF 2.0 and more.')}
{files('Two tasks: mean time to detect from a list of incidents, and a triage queue sorted by score.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which team watches alerts and responds to attacks every day?', ['Red team', 'Blue team', 'White team', 'Grey team'], 1, 'Defenders.', 'The Blue team, often through a SOC.')
K.quiz('e', 'What does a Purple team do?', ['Attacks without permission', 'Makes Red and Blue work together so tests become better defences', 'Writes laws', 'Sells security tools'], 1, 'Red plus blue.', 'Purple joins the two sides in real time.')
K.quiz('e', 'Who referees an exercise and holds the emergency stop?', ['Red team', 'Blue team', 'White team', 'The attacker'], 2, 'Referees.', 'The White team writes rules and approves the plan.')
K.quiz('e', 'What is a tabletop exercise?', ['A hardware test', 'Talking through a made up incident step by step in a meeting', 'Cleaning desks', 'A coding contest'], 1, 'Around a table.', 'It tests decisions and roles without touching systems.')
K.quiz('m', 'What does MTTD measure?', ['Time to fix a bug', 'Average time from an attack starting to someone noticing it', 'Time to install a tool', 'Disk speed'], 1, 'Detect.', 'Mean time to detect.')
K.quiz('m', 'Why do reports use the median dwell time rather than the mean?', ['It is bigger', 'One very slow case does not pull it up', 'It is easier to say', 'Laws require it'], 1, 'Outliers.', 'The median is the middle value and resists extreme cases.')
K.quiz('m', 'In a purple exercise, an event was written to the logs but nothing alerted. What is the result called?', ['Blocked', 'Detected', 'Logged only', 'Missed'], 2, 'Evidence but no alarm.', 'The fix is usually a detection rule.')
K.quiz('m', 'Which test answers “would we notice and stop a real attacker?”', ['Vulnerability assessment', 'Penetration test', 'Red team engagement', 'Code review'], 2, 'Detection and response.', 'Red team engagements test the defenders, often with few people aware.')
K.quiz('m', 'A Tier 1 analyst has two alerts: severity 4 on a domain controller (value 5) and severity 3 on a kiosk (value 1). Which first?', ['The kiosk', 'The domain controller, score 20 against 3', 'Either', 'Neither'], 1, 'Severity times value.', '4 &times; 5 = 20 against 3 &times; 1 = 3.')
K.quiz('h', 'According to M-Trends 2025, what were the two most common first ways in during 2024?', ['Phishing and USB drives', 'Exploits (33%) and stolen credentials (16%)', 'Insiders and DDoS', 'Ransomware and spam'], 1, 'Exploits first.', 'Stolen credentials reached second place for the first time.')
K.quiz('h', 'Why should a Red team log the exact time of every action?', ['For billing', 'So Blue can match each action to what their tools saw or missed', 'To slow down', 'It is not needed'], 1, 'Compare later.', 'Timed logs turn a test into a measured detection report.')
K.quiz('h', 'What should happen if a real incident starts during an exercise?', ['Keep going', 'The White team pauses the exercise so the two are not confused', 'Blame the Red team', 'Turn off all logs'], 1, 'Safety first.', 'A clear way to tell real from exercise is part of the plan.')
K.quiz('x', 'In the style of a security operations exam: which NIST publication guides planning tabletop and functional exercises?', ['SP 800-53', 'SP 800-84', 'SP 800-63', 'SP 800-207'], 1, 'Tests, training and exercises.', 'SP 800-84 is the guide to test, training and exercise programmes.')
K.quiz('x', 'M-Trends 2026 reported a median of 22 seconds for what?', ['Time to patch', 'Hand off of access from one criminal group to another after first access', 'Time to detect', 'Time to restore backups'], 1, 'Division of labour.', 'In 2022 it was over eight hours, which shows why fast detection matters.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Three incidents were detected after 30, 600 and 12 minutes. What is the MTTD in minutes?', '214', 'Add and divide by 3.', ['30 + 600 + 12 = 642.', '642 / 3.', eq('214 minutes')], check=(30 + 600 + 12) / 3)
K.calc('e', 'An alert has severity 4 on an asset of criticality 5. What is its triage score?', '20', 'Multiply.', ['Score = severity &times; criticality.', '4 &times; 5.', eq('20')], check=4 * 5)
K.calc('e', 'Dwell times of 2, 3, 5, 9 and 11 days. What is the median?', '5', 'Middle of 5 sorted values.', ['Sorted: 2, 3, 5, 9, 11.', 'The 3rd value is in the middle.', eq('5 days')], check=5)
K.calc('m', 'Dwell times 2, 3, 5, 9, 11, 14, 21, 30, 160 days. What is the mean? Round to 1 decimal.', '28.3', 'Sum / 9.', ['Sum = 255.', '255 / 9 = 28.33.', eq('&asymp; 28.3 days, while the median is 11')], check=round(255 / 9, 1))
K.calc('m', 'Median dwell time rose from 11 days to 14 days. What is the percentage increase? Round to 1 decimal.', '27.3', '(14 &minus; 11) / 11.', ['Increase = 3 days.', '3 / 11 = 0.2727.', eq('&asymp; 27.3%')], check=round(3 / 11 * 100, 1))
K.calc('m', 'Hand off time fell from 8 hours to 22 seconds. How many times faster is that? Round to the nearest whole number.', '1309', '8 &times; 3600 / 22.', ['8 hours = 28,800 seconds.', '28,800 / 22 = 1,309.1.', eq('&asymp; 1,309 times faster')], check=round(8 * 3600 / 22))
K.calc('h', 'A purple exercise tested 40 behaviours: 10 blocked, 14 detected, 9 logged only, 7 missed. What percent were blocked or detected?', '60', '(10 + 14) / 40.', ['Blocked or detected = 24.', '24 / 40 = 0.6.', eq('60%')], check=(10 + 14) / 40 * 100)
K.calc('h', 'After fixes, the 9 logged only behaviours now alert, and 3 of the 7 missed are now detected. New coverage of blocked or detected, in percent?', '90', '(24 + 9 + 3) / 40.', ['24 + 9 + 3 = 36.', '36 / 40 = 0.9.', eq('90%')], check=(24 + 9 + 3) / 40 * 100)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('mttd_fn', 'e', 'Mean time to detect',
         '<p>Write <code>mttd(pairs)</code>. pairs is a list of <code>(started, detected)</code> times in minutes. Return the average of detected minus started, or 0 for an empty list.</p>',
         '''
def mttd(pairs):
    # your code here
    pass
''', [('mttd([(0, 30), (10, 70)])', 45.0), ('mttd([])', 0), ('mttd([(5, 5)])', 0.0)],
         '''
def mttd(pairs):
    if not pairs:
        return 0
    return sum(d - s for s, d in pairs) / len(pairs)
''', 'Subtract inside a sum, then divide by the length.', '<p>Real SOC dashboards compute this every week and break it down by alert type, so slow areas stand out.</p>')
K.assign('queue', 'm', 'A triage queue',
         '<p>Write <code>order(alerts, value)</code>. alerts is a list of <code>(id, severity, asset)</code> and value maps an asset to its criticality (default 1 if missing). Return the ids sorted by severity &times; criticality, highest first, keeping the original order for ties.</p>',
         '''
def order(alerts, value):
    # your code here
    pass
''', [('order([("a", 2, "pc"), ("b", 4, "dc")], {"dc": 5, "pc": 1})', ['b', 'a']),
      ('order([("a", 3, "x"), ("b", 3, "y")], {})', ['a', 'b']),
      ('order([], {})', [])],
         '''
def order(alerts, value):
    scored = sorted(alerts, key=lambda a: -a[1] * value.get(a[2], 1))
    return [a[0] for a in scored]
''', 'Python’s sorted is stable, so ties keep their order. Sort by the negative score.', '<p>Scoring by asset value stops a flood of low value alerts from hiding the one that matters.</p>')

K.must('Teams', 'Red emulates attackers with permission, Blue defends, Purple joins them in real time, White writes rules and referees.')
K.must('Kinds of test', 'Vulnerability assessment (what exists), penetration test (can it be used, fixed scope), Red team engagement (would we notice, goal based, few people aware).')
K.must('SOC', 'Tier 1 triage, Tier 2 investigate and respond, Tier 3 hunt and engineer. Triage score = severity &times; asset criticality.')
K.must('Purple loop', 'Run one agreed behaviour, record time, check blocked, detected, logged only or missed, fix, run again. Map to MITRE ATT&amp;CK.')
K.must('Metrics', 'MTTD and MTTR, median dwell time: 11 days (2024), 14 days (2025). Exploits are the top first way in. Tabletop exercises per NIST SP 800-84.')

T = K.topic(
    slug='eh-teams', topic='eh-teams', step=(1, 'The rules and the teams', 'eh-f1', 'Why permission matters, what the law says, and who does what in a security team.', 'Foundations of defence'),
    title='Red, Blue, Purple and White teams in real time', short='Red, Blue and Purple teams', badge='1.2', minutes=60,
    lead='Who does what in a security team: the Red team that plays the attacker with permission, the Blue team and its SOC tiers, the Purple team that turns tests into defences, the White team that referees, and how speed is measured.',
    desc='red team, blue team, purple team, white team, SOC, tier 1, tier 2, tier 3, triage, detection engineer, threat hunter, penetration test, vulnerability assessment, red team engagement, adversary emulation, tabletop exercise, NIST SP 800-84, MTTD, MTTR, dwell time, M-Trends',
    summary='The four teams, kinds of security tests, SOC tiers and triage, the purple loop, exercises, and MTTD, MTTR and dwell time.',
    keywords=['red team', 'blue team', 'purple team', 'white team', 'SOC', 'MTTD', 'MTTR', 'dwell time', 'tabletop'],
    recap='<p>Red tests with permission, Blue defends, Purple turns every test into a better defence, White keeps it safe, and speed is measured with MTTD, MTTR and the median dwell time.</p>',
    added='2026-12-02')
