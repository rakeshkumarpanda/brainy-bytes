# Purple 1.1: purple team exercises. Checked against MITRE ATT&CK (techniques T1136.001, T1053.005, T1486 and others),
# the MITRE Center for Threat-Informed Defense adversary emulation library and its emulation plan format, MITRE
# Caldera, the open source VECTR tool for tracking purple team results, DeTT&CT for mapping data sources and
# detection coverage, the SCYTHE purple team exercise framework (PTEF), the ECB TIBER-EU framework (2018, updated
# 2025), the Bank of England CBEST scheme (since 2014), and the EU Digital Operational Resilience Act (DORA, applied
# from 17 January 2025), which requires threat-led penetration testing for significant financial entities at least
# every three years. Windows event IDs: 4720 (user account created) and 4698 (scheduled task created).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-purple')
K = Kit()

K.code('coverage', r'''
# Results of one purple exercise: what did each harmless test reach? (made up results)
results = [("T1136.001 new local admin", True, True, False), ("T1053.005 scheduled task", False, False, False),
           ("T1059.001 PowerShell test string", True, True, True), ("T1486 mass rename of test files", True, True, True),
           ("T1021.001 remote desktop to server", True, False, False), ("T1567 upload to new cloud site", True, True, False)]
logged = sum(r[1] for r in results)
alerted = sum(r[2] for r in results)
handled = sum(r[3] for r in results)
n = len(results)
print(f"logged {logged}/{n}   alerted {alerted}/{n}   handled {handled}/{n}")
for name, lg, al, hd in results:
    if not al:
        print("gap:", name, "-> fix logging first" if not lg else "-> write or tune a rule")
''')

K.code('timing', r'''
# Time from each test to alert and to a person acting (made up, minutes, None = never)
tests = [("new local admin", None, None), ("PowerShell test", 1, 6), ("mass rename", 1, 40), ("cloud upload", 3, None)]
import statistics
alerts = [a for _, a, _ in tests if a is not None]
acts = [h for _, _, h in tests if h is not None]
print("median minutes to alert:", statistics.median(alerts))
print("median minutes to act:  ", statistics.median(acts))
for name, a, h in tests:
    if a is None: print(f"{name}: no alert")
    elif h is None: print(f"{name}: alerted in {a} min but nobody acted")
''')

K.code('priority', r'''
# Logging gaps first (no rule can fire without data), then by value per effort (made up weights, 1 to 5)
gaps = [("T1053.005 scheduled task", 5, "logging"), ("T1136.001 new local admin", 3, "rule"),
        ("T1021.001 remote desktop", 4, "rule"), ("T1567 cloud upload", 4, "response")]
EFFORT = {"logging": 3, "rule": 1, "response": 2}
for name, weight, kind in sorted(gaps, key=lambda g: (g[2] != "logging", -g[1] / EFFORT[g[2]])):
    print(f"{name:28} weight {weight}  fix: {kind:8} effort {EFFORT[kind]}  value per effort {weight / EFFORT[kind]:.1f}")
''')

K.code('rounds', r'''
# Compare two rounds of the same exercise (made up results: tests alerted out of 6)
round1 = {"logged": 5, "alerted": 4, "handled": 2}
round2 = {"logged": 6, "alerted": 6, "handled": 5}
for k in round1:
    print(f"{k:8} {round1[k]}/6 -> {round2[k]}/6   (+{round2[k] - round1[k]})")
print("Keep every passing test in a regression set and rerun it monthly, so fixes do not quietly break.")
''')

K.code('heat', r'''
# A tiny text heat map of detection by ATT&CK tactic (made up counts: detected / tested)
tactics = [("Initial Access", 2, 4), ("Execution", 5, 6), ("Persistence", 1, 5), ("Privilege Escalation", 2, 4),
           ("Credential Access", 3, 5), ("Lateral Movement", 1, 3), ("Exfiltration", 1, 2), ("Impact", 2, 2)]
for name, found, tested in tactics:
    share = found / tested
    bar = "#" * round(share * 10) + "." * (10 - round(share * 10))
    print(f"{name:21} {bar} {found}/{tested}")
''')

PLAN = '''Purple exercise plan (one page)
Goal:        Can we detect and handle persistence and data upload on Windows servers?
Scope:       Test servers TS-01 and TS-02 only. No production. No real customer data.
Approval:    Signed by the CISO and the server owner, dated, with emergency contacts.
Threat:      Based on public reports about a group seen in our sector (ATT&CK mapping attached).
Tests:       6 harmless, agreed tests, each mapped to one ATT&CK technique.
For each:    Expected log source, expected rule, expected response, time limit.
Schedule:    Tuesday 10:00 to 15:00, both teams in one room or call.
Record:      VECTR (or a shared sheet): time run, logged, alerted, handled, notes.
Stop rule:   Anyone can stop the exercise at any time if something unexpected happens.
After:       Fix list with owners within one week. Retest within 30 days.'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why purple exercises exist', f'''
{talk('A red team test that ends with a report and a blue team that reads it weeks later learn slowly. A purple exercise puts both teams in the same room. The red side runs agreed, harmless tests that copy the behaviour of real attacks, the blue side watches its tools in real time, and together they fix gaps the same day. Regulators now ask for this kind of threat led testing. The Bank of England has run its CBEST scheme since 2014, the European Central Bank created TIBER-EU in 2018, and the EU’s DORA rules, applied from 17 January 2025, require significant financial firms to run threat led penetration tests at least every three years, with a purple style learning phase at the end.')}
{risk('Without exercises, teams assume their tools detect things they have never been tested against. The first real test then comes from a real attacker.')}
{wwh('A purple exercise is a planned, approved session where attack and defence teams run harmless tests together and measure what was blocked, logged, alerted and handled.',
     'It turns detection from a belief into evidence, and it fixes gaps in hours instead of months.',
     'Pick realistic behaviours from ATT&CK, write a one page plan with approval and a stop rule, run harmless tests together, record results, fix, and retest.')}
{viz('ehpurple')}
''', kw=['purple team', 'purple exercise', 'threat led testing', 'CBEST', 'TIBER-EU', 'DORA', 'TLPT', 'evidence', 'collaboration'])

K.lesson('plan', 'Planning an exercise', f'''
{talk('Good exercises are planned on one page and approved in writing. Choose a goal tied to real risk, for example a group known to target your sector, and pick a handful of behaviours from its ATT&CK profile. For each test, write what you expect to see: which log, which rule, which person acts and how fast. Agree the scope, the machines, the time window and a stop rule that lets anyone halt the exercise. Keep tests harmless: they should create the same signals as the real behaviour, such as an account being added on a test server, without causing damage.')}
{show('A one page exercise plan', PLAN, {3: 'Written approval from the owners comes before anything else.', 4: 'Real threat intelligence makes the tests worth running.', 6: 'Writing the expected result first makes gaps obvious.', 9: 'Safety first: anyone can stop it.'}, 'text')}
{steps('Choosing tests', ['Start from threat intelligence about groups targeting your sector.',
       'List their ATT&CK techniques, then pick those you have never tested.',
       'For each, find or write a harmless test that creates the same signal.',
       'Write the expected log, rule and response next to each.',
       'Keep the first exercise small: five or six tests are plenty.'])}
''', kw=['exercise plan', 'scope', 'approval', 'stop rule', 'threat intelligence', 'ATT&CK techniques', 'expected results', 'harmless tests', 'emulation plan'])

K.lesson('run', 'Running it and recording results', f'''
{talk('On the day, the red side announces each test and its time, and the blue side checks four things in order. Was it blocked? Was it logged in the SIEM? Did a rule raise an alert? Did a person handle it within the agreed time? Recording all four matters, because the fix differs: a missing log needs collection work, a missing alert needs a rule, and a slow response needs process or staffing changes. Tools such as the open source VECTR keep these results over time, and DeTT&CT helps map which data sources cover which techniques.')}
{run('coverage')}
{run('timing')}
''', kw=['running an exercise', 'blocked', 'logged', 'alerted', 'handled', 'VECTR', 'DeTT&CT', 'time to detect', 'time to respond', 'median'])

K.lesson('improve', 'Turning gaps into fixes', f'''
{talk('The value of an exercise is the fix list. Give each gap an owner and a date. Fix logging gaps first, because no rule can fire on data you do not collect. Prioritise by how often attackers use a technique and how easy the fix is. Then run the same tests again. Every test that passes joins a regression set, run monthly or after major changes, so a tool update or a renamed log source cannot quietly break detection.')}
{run('priority')}
{run('rounds')}
{run('heat')}
''', kw=['fix list', 'owners', 'prioritisation', 'retest', 'regression testing', 'continuous validation', 'heat map', 'ATT&CK coverage'])

K.lesson('tools', 'Frameworks and tools for purple work', f'''
{talk('Several free resources make purple work easier. MITRE ATT&CK gives the shared language. The MITRE Center for Threat-Informed Defense publishes adversary emulation plans that describe, step by step, how a known group behaves, so tests are realistic. MITRE Caldera can automate agreed tests in a lab. VECTR tracks results across exercises, and DeTT&CT scores data source and detection coverage. SCYTHE’s Purple Team Exercise Framework describes roles and meeting formats. Use automation only inside approved scope and on test systems, and keep humans in the loop.')}
{table(['Resource', 'What it gives you', 'Cost'], [
    ['MITRE ATT&CK', 'Common names for attacker behaviour', 'Free'],
    ['CTID adversary emulation library', 'Realistic, documented plans for known groups', 'Free'],
    ['MITRE Caldera', 'Automation of agreed tests in a lab', 'Free, open source'],
    ['VECTR', 'Tracking results and progress over time', 'Free, open source'],
    ['DeTT&CT', 'Scoring data source and detection coverage', 'Free, open source'],
    ['PTEF (SCYTHE)', 'A written method for running purple exercises', 'Free']])}
''', kw=['MITRE ATT&CK', 'CTID', 'adversary emulation', 'Caldera', 'VECTR', 'DeTT&CT', 'PTEF', 'automation', 'tools'])

K.lesson('setup', 'Setting it up: a first purple exercise in your lab', f'''
{setup('A home purple lab', [
    ['Machines', 'One Windows evaluation VM and one Linux VM on a host only network, from the Home Lab chapter.'],
    ['Logging', 'Sysmon on Windows, auditd on Linux, both forwarding to a free Elastic or Wazuh install.'],
    ['Tests', 'Harmless actions you choose: add a local test user, create a scheduled task that opens Notepad, rename 300 test files.'],
    ['Rules', 'One Sigma rule for each test, converted for your SIEM, from the Sigma chapter.'],
    ['Tracking', 'Run VECTR in Docker, or keep a simple sheet with the four columns.'],
    ['Report', 'A one page result: tests, four results each, fixes, retest date.']])}
{lab('Run three harmless tests in your lab, record blocked, logged, alerted and handled for each, fix one gap, and run the test again to show the change.')}
''', kw=['setup', 'lab', 'Sysmon', 'auditd', 'Wazuh', 'Elastic', 'VECTR', 'Docker', 'harmless tests'])

K.lesson('teams', 'How the three colours work together', f'''
{teams('Brings realistic behaviour based on threat intelligence, runs only agreed, harmless tests within scope, and explains what each test copies.',
       'Watches tools live, records the four results, owns the fixes for logging, rules and response, and leads the retest.',
       'Facilitates the day, keeps the plan and the stop rule, records evidence, and makes sure every gap becomes a tracked fix.')}
{detect('Signs your purple programme is working', [
    ['Alert coverage rises between rounds', 'VECTR or results sheet', 'Keep the regression set running'],
    ['Time to act falls', 'Exercise timings', 'Celebrate, then raise the bar'],
    ['Logging gaps closed', 'DeTT&CT scores', 'Move on to rule quality'],
    ['Same gap appears twice', 'Fix tracker', 'Escalate the owner, check the root cause'],
    ['Teams ask for the next exercise', 'Feedback', 'Plan a quarterly rhythm']])}
''', kw=['red team', 'blue team', 'purple team', 'facilitator', 'programme health'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner understands why attack and defence teams should learn together. A student runs harmless tests in a lab and records the four results. A professional plans and leads purple exercises with real teams. An expert runs threat led testing programmes that meet frameworks such as TIBER-EU and DORA.')}
{ladder(
    '<p>Why purple, the four questions: blocked, logged, alerted, handled.</p>',
    '<p>One page plans, ATT&CK mapping, harmless lab tests, simple tracking.</p>',
    '<p>Leading exercises, VECTR and DeTT&CT, prioritised fixes, regression sets.</p>',
    '<p>Threat led programmes, emulation plans, TIBER-EU, CBEST and DORA TLPT, board reporting.</p>')}
{grow('Explain the four questions.', 'Run a lab exercise.', 'Lead a threat led testing programme.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: turn detection from belief into evidence, and fix gaps fast. CBEST 2014, TIBER-EU 2018, DORA 2025.',
    '<b>Plan</b>: one page, written approval, threat based ATT&CK tests, expected results, stop rule, harmless tests only.',
    '<b>Run</b>: blocked, logged, alerted, handled, with timings. Record in VECTR or a sheet.',
    '<b>Improve</b>: logging first, prioritise by value and effort, retest, keep a regression set.',
    '<b>Tools</b>: ATT&CK, CTID emulation plans, Caldera, VECTR, DeTT&CT, PTEF.'],
    'Purple 1.2: vulnerability management.')}
{files('Two tasks: a coverage scorer and a gap prioritiser.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a purple exercise?', ['A paint test', 'Attack and defence teams running harmless tests together and fixing gaps', 'A phishing email', 'A firewall rule'], 1, 'Together.', 'Learning happens the same day.')
K.quiz('e', 'What must exist before any test runs?', ['A party', 'Written approval and an agreed scope', 'A new laptop', 'A press release'], 1, 'Approval.', 'Plus a stop rule.')
K.quiz('e', 'What are the four questions for each test?', ['Who, what, when, why', 'Blocked, logged, alerted, handled', 'Fast, slow, red, blue', 'Cost, time, risk, fun'], 1, 'Four stages.', 'Each gap needs a different fix.')
K.quiz('e', 'Why should tests be harmless?', ['They are cheaper', 'They create the same signals without causing damage', 'Harmful tests are faster', 'It does not matter'], 1, 'Safety.', 'For example a test user, not real malware.')
K.quiz('m', 'If a test was not logged, what should be fixed first?', ['The alert rule', 'Log collection', 'The report font', 'Nothing'], 1, 'Data first.', 'No rule can fire without the log.')
K.quiz('m', 'What is VECTR used for?', ['Email', 'Tracking purple team results over time', 'Encrypting disks', 'Building apps'], 1, 'Tracking.', 'Free and open source.')
K.quiz('m', 'What is a regression set?', ['Old laptops', 'Passing tests rerun regularly so fixes do not quietly break', 'A statistics method only', 'A backup'], 1, 'Keep testing.', 'Run monthly or after big changes.')
K.quiz('m', 'Why base tests on threat intelligence?', ['It looks good', 'So tests copy behaviour of groups that really target you', 'It is required for every test', 'To save time only'], 1, 'Realism.', 'Use ATT&CK group profiles.')
K.quiz('m', 'What is a stop rule?', ['A rule to block IPs', 'Anyone may halt the exercise if something unexpected happens', 'A SIEM rule', 'A lunch break'], 1, 'Safety.', 'Written in the plan.')
K.quiz('h', 'What does DORA require of significant EU financial entities?', ['Nothing', 'Threat led penetration testing at least every three years', 'Daily phishing tests', 'No cloud use'], 1, 'TLPT.', 'Applied from 17 January 2025.')
K.quiz('h', 'An alert fired in 1 minute, but a person acted after 40. What kind of fix is needed?', ['A new log source', 'A process or staffing change, such as paging for high severity', 'A new firewall', 'Nothing'], 1, 'People and process.', 'Purple fixes process too.')
K.quiz('h', 'What does the CTID adversary emulation library provide?', ['Malware', 'Documented plans describing how known groups behave', 'Free laptops', 'Passwords'], 1, 'Emulation plans.', 'Makes tests realistic.')
K.quiz('x', 'Which scheme did the Bank of England start in 2014?', ['TIBER-EU', 'CBEST', 'DORA', 'PCI DSS'], 1, 'CBEST.', 'Threat intelligence led testing for UK finance.')
K.quiz('x', 'How should gaps be prioritised?', ['Alphabetically', 'By how often attackers use the technique compared with the effort to fix', 'Randomly', 'Newest first'], 1, 'Value per effort.', 'Logging gaps usually come first.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '6 tests ran and 4 were alerted on. How many were missed?', '2', '6 &minus; 4.', ['Ran 6.', 'Alerted 4.', eq('2 missed')], check=2)
K.calc('e', '3 of 6 tests alerted. What percent is that?', '50', '3 / 6 &times; 100.', ['3 / 6 = 0.5.', '&times; 100.', eq('50%')], check=50)
K.calc('e', 'DORA testing at least every 3 years. How many tests in 12 years at minimum?', '4', '12 / 3.', ['Divide.', '= 4.', eq('4')], check=4)
K.calc('m', 'Alert times were 1, 1 and 3 minutes. What is the median?', '1', 'Middle value.', ['Sorted: 1, 1, 3.', 'Middle is 1.', eq('1 minute')], check=1)
K.calc('m', 'Weight 5, effort 3. Value per effort, to one decimal?', '1.7', '5 / 3.', ['5 / 3 &asymp; 1.67.', 'Round.', eq('1.7')], check=1.7)
K.calc('m', 'Alerted went from 4 of 6 to 6 of 6. By how many percentage points did coverage rise, to one decimal?', '33.3', '100 &minus; 66.7.', ['Before 4 / 6 &asymp; 66.7%.', 'After 100%.', eq('33.3 points')], check=33.3)
K.calc('h', 'Persistence: 1 of 5 detected. Execution: 5 of 6. What is the difference in percentage points, to one decimal?', '63.3', '83.3 &minus; 20.', ['5 / 6 &asymp; 83.3%.', '1 / 5 = 20%.', eq('63.3 points')], check=63.3)
K.calc('h', 'Response time fell from 40 minutes to 0.5 minutes. How many times faster is that?', '80', '40 / 0.5.', ['Divide.', '= 80.', eq('80 times faster')], check=80)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('coverscore', 'e', 'A coverage scorer',
         '<p>Write <code>score(results)</code>. Each result is (name, logged, alerted, handled) with booleans. Return a dictionary with the counts of logged, alerted and handled, using the keys <code>"logged"</code>, <code>"alerted"</code> and <code>"handled"</code>.</p>',
         '''
def score(results):
    # your code here
    pass
''', [('score([("a", True, True, False), ("b", False, False, False)])', {'logged': 1, 'alerted': 1, 'handled': 0}), ('score([])', {'logged': 0, 'alerted': 0, 'handled': 0})],
         '''
def score(results):
    return {"logged": sum(r[1] for r in results), "alerted": sum(r[2] for r in results), "handled": sum(r[3] for r in results)}
''', 'True counts as 1 when you add booleans.', '<p>These three numbers are the headline of every exercise report.</p>')
K.assign('gapsort', 'm', 'A gap prioritiser',
         '<p>Write <code>order(gaps)</code>. Each gap is (name, weight, effort). Return the names sorted by weight divided by effort, highest first. When two are equal, keep alphabetical order of names.</p>',
         '''
def order(gaps):
    # your code here
    pass
''', [('order([("a", 3, 1), ("b", 5, 3), ("c", 4, 2)])', ['a', 'c', 'b']), ('order([("y", 2, 1), ("x", 4, 2)])', ['x', 'y']), ('order([])', [])],
         '''
def order(gaps):
    return [g[0] for g in sorted(gaps, key=lambda g: (-g[1] / g[2], g[0]))]
''', 'Sort by a tuple: the negative ratio first, then the name.', '<p>Doing the most valuable fixes first keeps momentum.</p>')

K.must('Why', 'Purple turns detection from belief into evidence and fixes gaps fast. CBEST 2014, TIBER-EU 2018, DORA TLPT from 2025.')
K.must('Plan', 'One page, written approval, scope, threat based ATT&CK tests, expected results, stop rule, harmless tests.')
K.must('Run', 'Blocked, logged, alerted, handled, with timings, recorded in VECTR or a sheet.')
K.must('Improve', 'Logging first, prioritise by value per effort, retest, regression set run monthly.')
K.must('Tools', 'ATT&CK, CTID emulation library, Caldera, VECTR, DeTT&CT, PTEF.')

T = K.topic(
    slug='eh-purple', topic='eh-purple', step=(1, 'Testing and fixing', 'eh-p1', 'Running purple team exercises and managing vulnerabilities from finding to fix.', 'Purple teaming and programmes'),
    title='Purple team exercises: plan, run harmless tests, measure and improve', short='Purple exercises', badge='1.1', minutes=80,
    lead='How attack and defence teams learn together: planning a threat based exercise with approval and a stop rule, running harmless tests, recording blocked, logged, alerted and handled, and turning gaps into tested fixes.',
    desc='purple team, purple exercise, threat led testing, TIBER-EU, CBEST, DORA, TLPT, ATT&CK, adversary emulation, CTID, Caldera, VECTR, DeTT&CT, PTEF, coverage, regression set, time to detect',
    summary='Why purple exercises, planning, running and recording, turning gaps into fixes, frameworks and tools, a lab exercise and team roles.',
    keywords=['purple team', 'exercise', 'ATT&CK', 'VECTR', 'DORA', 'coverage'],
    recap='<p>Plan on one page with approval, run harmless threat based tests together, record blocked, logged, alerted and handled, fix logging first, and retest.</p>',
    added='2026-12-02')
