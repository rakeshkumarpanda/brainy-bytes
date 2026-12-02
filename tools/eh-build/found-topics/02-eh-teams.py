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
{talk('A security team works a bit like a football match where the same club plays both sides in training. One group practises attacking, one group practises defending, and coaches watch both and turn every practice into better play. In security these groups are called the Red team, the Blue team and the Purple team, and there is often a White team acting as referees. The point is not to win against your own colleagues. The point is to find out, safely and on purpose, how well the organisation would cope with a real attacker, and then improve. Real attackers are fast. Mandiant’s M-Trends report for 2026 says that in 2025 the median time an intruder stayed hidden before being found was 14 days, up from 11 days the year before, and that some criminal groups now hand over access to another group within a median of 22 seconds. Defenders need practice to keep up.')}
{wwh('Security teams are split by job: Red emulates attackers, Blue defends, Purple joins them up, and White sets the rules and keeps score.',
     'Defences that are never tested quietly fail. Exercises show the gaps while the stakes are low.',
     'Agree a plan in writing, run a realistic but controlled test, measure how fast it was noticed and stopped, and fix what was slow.')}
{table(['Team', 'Main job', 'Typical people'], [
    ['Red team', 'Acts like a real attacker, with permission, to test people, process and technology', 'Penetration testers, red team operators'],
    ['Blue team', 'Protects, watches and responds every day', 'SOC analysts, incident responders, detection engineers, security engineers'],
    ['Purple team', 'Makes Red and Blue work together so each test becomes a better defence', 'Purple team lead, detection engineers, red operators'],
    ['White team', 'Writes the rules, approves the plan, referees and keeps the score', 'Exercise managers, legal, senior managers']])}
{risk('Without practice, defenders may not notice an intruder for days or weeks. M-Trends 2025 found that exploits of software flaws (33%) and stolen passwords (16%) were the two most common ways intruders first got in during 2024.')}
''', kw=['red team', 'blue team', 'purple team', 'white team', 'M-Trends', 'dwell time', 'exercise', 'security operations'])

K.lesson('red', 'The Red team: thinking like an attacker, with permission', f'''
{talk('A Red team’s job is to answer one question for the organisation: if a real, determined attacker came after us, how far would they get and would anyone notice? Red teams copy the behaviour of known criminal or state groups, which is called adversary emulation, using public research such as MITRE ATT&CK to choose realistic behaviour. Everything they do is agreed in advance with the White team, and they keep detailed logs of every action with exact times, so the Blue team can later compare what happened with what they saw. A Red team engagement is different from a penetration test. A penetration test tries to find as many weaknesses as possible in a fixed scope in a short time, usually with the defenders aware. A Red team engagement is longer, has a goal such as reaching a specific test file, and often only a few senior people know it is happening, so the real response is tested.')}
{versus('Three kinds of tests', ['', 'Vulnerability assessment', 'Penetration test', 'Red team engagement'], [
    ['Question', 'What weaknesses exist?', 'Can these weaknesses be used, and how badly?', 'Would we notice and stop a real attacker?'],
    ['Scope', 'Broad, many systems', 'Fixed list of systems', 'Goal based, often the whole organisation'],
    ['Length', 'Hours to days', 'One to three weeks', 'Weeks to months'],
    ['Defenders told?', 'Yes', 'Usually yes', 'Usually only a few senior people'],
    ['Output', 'List of findings with scores', 'Findings with proof and fixes', 'Story of the attack path, detection gaps and response timings']],
    'Most organisations start with assessments, add penetration tests for important systems, and run Red team and Purple team exercises once their monitoring is mature.')}
{note('This subject does not teach Red team techniques. It teaches you to defend against them, read their reports, and work with them as a Purple team.', 'warn')}
''', kw=['red team', 'adversary emulation', 'penetration test', 'vulnerability assessment', 'red team engagement', 'rules of engagement', 'MITRE ATT&CK', 'activity log'])

K.lesson('blue', 'The Blue team and the SOC', f'''
{talk('The Blue team is everyone who defends. Many organisations have a security operations centre, or SOC, which is a team that watches alerts all day and night. A common way to organise a SOC is in tiers. Tier 1 analysts look at each new alert, decide quickly if it is real or a false alarm, and pass real ones on. Tier 2 analysts investigate deeper and lead the response to most incidents. Tier 3 people are the most experienced: they hunt for attackers that no alert has caught, and they write and tune detection rules. Around the SOC sit other Blue roles: security engineers who build and harden systems, threat intelligence analysts who study attacker groups, digital forensics and incident response specialists, and the security manager or CISO who sets priorities. MITRE’s guide to world class security operations centres stresses that a SOC is defined by its mission and its people more than by its tools.')}
{table(['Role', 'What they do in a day', 'Chapter in this subject'], [
    ['Tier 1 SOC analyst', 'Triage alerts, close false alarms, escalate real ones', '5.1 SIEM in practice'],
    ['Tier 2 analyst / incident responder', 'Investigate, contain, coordinate fixes', '5.4 Incident response'],
    ['Tier 3 analyst / threat hunter', 'Hunt for what alerts miss, find new attacker behaviour', '5.3 Threat hunting'],
    ['Detection engineer', 'Write, test and tune detection rules', '5.2 Detection engineering'],
    ['Security engineer', 'Harden systems, run firewalls, identity and endpoint tools', 'Sections 2, 3, 4 and 6'],
    ['Threat intelligence analyst', 'Track attacker groups and turn reports into defences', '1.3 Frameworks'],
    ['CISO or security manager', 'Set priorities, budget and risk decisions', '7.4 Metrics']])}
{viz('ehteams')}
{run('triage')}
''', kw=['blue team', 'SOC', 'security operations centre', 'tier 1', 'tier 2', 'tier 3', 'triage', 'detection engineer', 'threat hunter', 'CISO', 'alert'])

K.lesson('purple', 'The Purple team: turning tests into defences', f'''
{talk('In the past Red teams often handed over a report weeks after a test, and the Blue team read it and wondered which of the alerts on those days had been the test. Purple teaming fixes that. Red and Blue sit together, sometimes literally in the same room. The Red side runs one agreed behaviour, the Blue side checks in real time whether their tools saw it, and together they decide what to change: add a log source, write a rule, tune an alert so it fires but does not flood the team. Then they run the same behaviour again to prove the fix works. A purple exercise is usually a list of behaviours, each mapped to MITRE ATT&CK, with a simple result for each: blocked, detected, logged only, or missed. Over months the list of misses shrinks, and that is a measurable improvement you can show to management.')}
{steps('One purple loop', ['Pick a behaviour from a threat report, for example “sign in with a stolen password from a new country”.',
       'Agree how it will be simulated safely, on which test machine or test account.',
       'Red runs it and writes down the exact time.',
       'Blue checks: was it blocked, alerted, only logged, or missed?',
       'Together they fix the gap: a new log source, a new rule or a tuned rule.',
       'Red runs it again. The result should improve. Record it.'])}
{table(['Result', 'Meaning', 'Typical fix'], [
    ['Blocked', 'A control stopped it', 'Keep it, and make sure blocking is also alerted'],
    ['Detected', 'An alert fired and a person saw it', 'Measure the time and tune the alert text'],
    ['Logged only', 'The evidence exists but nothing alerted', 'Write a detection rule'],
    ['Missed', 'No log at all', 'Turn on the missing log source first']])}
{teams('Runs each agreed behaviour on cue and records the exact time and method.',
       'Watches the tools live, says what they saw, and owns the fixes.',
       'Chooses behaviours from threat intelligence, keeps the scoreboard and makes sure every gap gets an owner.')}
''', kw=['purple team', 'purple exercise', 'blocked', 'detected', 'logged only', 'missed', 'detection gap', 'tuning', 'MITRE ATT&CK mapping'])

K.lesson('white', 'The White team, exercises and safe play', f'''
{talk('Exercises need referees. The White team writes the exercise plan, gets legal and management approval, sets the rules, holds the emergency stop, and decides what counts as a success. They also protect the business: if a real incident happens during an exercise, the White team pauses the exercise so nobody confuses the two. Not every exercise involves computers. A tabletop exercise is a meeting where managers and technical staff talk through a made up incident, such as ransomware on a Friday night, step by step. NIST SP 800-84 describes how to plan tabletop and functional exercises. They are cheap, safe and very good at finding gaps in who decides what.')}
{table(['Exercise', 'What happens', 'Good for'], [
    ['Tabletop', 'People talk through a written scenario around a table', 'Roles, decisions, communication, legal and press steps'],
    ['Functional drill', 'One process is actually run, such as restoring backups', 'Proving a procedure works and how long it takes'],
    ['Purple exercise', 'Red and Blue test behaviours together', 'Detection coverage, rule quality'],
    ['Red team engagement', 'Realistic attack simulation with few people aware', 'True detection and response speed'],
    ['Full scale exercise', 'Many teams, sometimes many organisations, at once', 'National or sector readiness']])}
{steps('White team safety rules', ['Written approval from management and legal before anything starts.',
       'A code word that stops the exercise at once.',
       'A list of systems that must never be touched, such as safety or medical systems.',
       'A clear way to tell a real incident from the exercise.',
       'A plan to undo every change made during the exercise.'])}
''', kw=['white team', 'tabletop exercise', 'functional drill', 'NIST SP 800-84', 'full scale exercise', 'code word', 'emergency stop', 'exercise plan'])

K.lesson('metrics', 'Measuring speed: MTTD, MTTR and dwell time', f'''
{talk('Defenders measure how fast they are. Mean time to detect, MTTD, is the average time from when an attack starts to when someone notices. Mean time to respond or recover, MTTR, is the average time from noticing to stopping the harm. Dwell time is how long an intruder was inside before being found. Averages can mislead, because one very slow case pulls the mean far up, so reports such as Mandiant’s M-Trends use the median, the middle value. A team improves these numbers through better logs, better rules, practice and clear runbooks, which are step by step instructions for common alerts.')}
{fxs(fx('Mean time to detect', 'MTTD = sum of (detected &minus; started) / number of incidents', 'Lower is better.', key=True),
     fx('Mean time to respond', 'MTTR = sum of (contained &minus; detected) / number of incidents', 'Some teams measure to full recovery instead.', key=True),
     fx('Median', 'the middle value of the sorted list', 'Not pulled up by one extreme case.'),
     fx('Triage score', 'score = alert severity &times; asset criticality', 'Look at the highest score first.'))}
{run('mttd')}
{run('dwell')}
{table(['Report', 'Data year', 'Median dwell time', 'Top first way in'], [
    ['Mandiant M-Trends 2025', '2024', '11 days', 'Exploits (33%), then stolen credentials (16%)'],
    ['Mandiant M-Trends 2026 (as reported)', '2025', '14 days', 'Exploits (32%), then voice phishing (11%)']])}
''', kw=['MTTD', 'MTTR', 'dwell time', 'median', 'mean', 'triage score', 'runbook', 'M-Trends 2025', 'M-Trends 2026'])

K.lesson('incident', 'A real time incident, team by team', f'''
{talk('Here is how the teams work together when a real alert arrives at two in the morning. The SOC’s Tier 1 analyst sees an alert that a staff member signed in from a country they have never visited. They check: is the user travelling, is this a known VPN, did multi factor authentication pass? It looks wrong, so they escalate to Tier 2, who calls the user and confirms it was not them. Tier 2 locks the account, ends its sessions and checks what it touched. Threat intelligence checks whether the source address is known for attacks. In the morning the team writes up what happened, and the Purple team adds the attacker’s behaviour to the next exercise, so the next time it is caught even faster. This loop of detect, respond, learn and test is how real security teams get better.')}
{steps('The first hour of an account takeover alert', ['Minute 0: the alert fires: sign in from a new country.',
       'Minute 3: Tier 1 checks travel records, VPN lists and the multi factor result.',
       'Minute 8: escalated to Tier 2, who contacts the user by phone, not by email.',
       'Minute 15: account locked, all sessions ended, password reset with the help desk.',
       'Minute 30: review of everything the account did since the sign in.',
       'Next day: lessons learned, rule tuning and a new purple test case.'])}
{detect('Signals of an account takeover', [
    ['Sign in from a new country or network', 'Identity provider logs', 'Confirm with the user by phone, lock if not them'],
    ['Multi factor prompts the user did not ask for', 'MFA logs, user report', 'Treat as a stolen password, reset it'],
    ['New mail forwarding rule', 'Email audit logs', 'Remove the rule, check what was forwarded'],
    ['Many file downloads soon after sign in', 'Cloud storage audit logs', 'Contain, then measure what left']])}
''', kw=['account takeover', 'escalation', 'containment', 'impossible travel', 'MFA fatigue', 'mail forwarding rule', 'lessons learned', 'runbook'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can name the teams and what each does. A student can triage alerts and calculate MTTD and MTTR. A professional runs a SOC shift, leads an incident or runs purple exercises. An expert designs the whole security operations programme, chooses what to measure and builds teams.')}
{ladder(
    '<p>Red plays the attacker with permission, Blue defends, Purple joins them up, White referees. Practice finds gaps safely.</p>',
    '<p>SOC tiers, triage by severity and asset value, MTTD, MTTR and median dwell time, the difference between assessments, penetration tests and Red team engagements.</p>',
    '<p>Run purple exercises mapped to MITRE ATT&amp;CK, write runbooks, plan tabletop exercises with NIST SP 800-84, and report detection coverage.</p>',
    '<p>Design security operations programmes, staffing and on call rotas, choose metrics that drive real improvement, and lead sector wide exercises.</p>')}
{grow('Name each team and its job, and explain why practice matters.',
      'Triage a queue of alerts and measure detection speed.',
      'Plan and run a purple exercise and report the results.')}
''', kw=['beginner', 'expert', 'SOC career'])

K.lesson('recap', 'Chapter summary', f'''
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
