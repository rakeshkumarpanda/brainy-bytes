# Purple 2.2: security metrics and reporting. Checked against NIST SP 800-55 Volumes 1 and 2 (Measurement Guide for
# Information Security, final December 2024), the NIST Cybersecurity Framework 2.0 (February 2024, Govern function and
# tiers), CIS Controls v8.1 (June 2024, implementation groups), the US SEC rule of July 2023 requiring annual disclosure
# of cybersecurity risk management, strategy and governance (Regulation S-K Item 106), and the IBM and Ponemon Cost of
# a Data Breach Report 2024 (global average 4.88 million dollars, 258 days on average to identify and contain a breach).
# Annualised loss expectancy (ALE = SLE x ARO) follows the classic quantitative risk method also used in FAIR style
# analysis.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-metrics')
K = Kit()

K.code('kpis', r'''
# A small security scorecard with targets and red, amber or green status (made up numbers)
kpis = [("Admins with phishing resistant MFA", 86, 100, "higher"), ("KEV findings fixed on time", 91, 95, "higher"),
        ("Laptops and servers with EDR", 97, 98, "higher"), ("Median hours to contain an incident", 6, 4, "lower"),
        ("Staff who reported the last phishing test", 41, 50, "higher")]
for name, value, target, better in kpis:
    gap = (target - value) if better == "higher" else (value - target)
    status = "GREEN" if gap <= 0 else "AMBER" if gap <= 0.1 * target else "RED"
    print(f"{name:42} {value:>4} (target {target:>3}) {status}")
''')

K.code('times', r'''
# Mean time to detect and to respond, from incident timestamps in hours (made up incidents)
incidents = [("phish-21", 0.0, 0.4, 2.0), ("malware-7", 0.0, 5.0, 9.0), ("cloud-3", 0.0, 30.0, 34.0), ("phish-22", 0.0, 0.2, 1.5)]
# (name, started, detected, contained)
detect = [d - s for _, s, d, _ in incidents]
respond = [c - d for _, _, d, c in incidents]
print(f"MTTD: {sum(detect) / len(detect):.1f} h   MTTR: {sum(respond) / len(respond):.1f} h")
slowest = max(incidents, key=lambda i: i[2] - i[1])
print("slowest to detect:", slowest[0], f"({slowest[2] - slowest[1]:.0f} h) -> look at logging for that area")
''')

K.code('forecast', r'''
# Will we hit the target in time? A simple straight line forecast (made up monthly MFA coverage, percent)
months = ["Jul", "Aug", "Sep", "Oct", "Nov"]
coverage = [62, 68, 75, 81, 86]
step = (coverage[-1] - coverage[0]) / (len(coverage) - 1)
print(f"average gain: {step:.1f} points a month")
value, n = coverage[-1], 0
while value < 100:
    value += step
    n += 1
print(f"at this pace, 100% in about {n} more month{'s' if n > 1 else ''}")
''')

K.code('ale', r'''
# Annualised loss expectancy: ALE = SLE x ARO. Is a control worth it? (made up numbers)
sle = 400_000          # single loss expectancy: cost of one ransomware incident at this company
aro_before = 0.20      # annual rate of occurrence: about once in 5 years
aro_after = 0.05       # with offline backups and EDR: about once in 20 years
control_cost = 30_000  # per year
ale_before, ale_after = sle * aro_before, sle * aro_after
print(f"ALE before: {ale_before:,.0f}   ALE after: {ale_after:,.0f}")
print(f"risk reduced by {ale_before - ale_after:,.0f} a year for a cost of {control_cost:,}")
print("worth it" if ale_before - ale_after > control_cost else "not worth it on these numbers")
''')

K.code('vanity', r'''
# Activity numbers versus outcome numbers (made up)
activity = {"firewall blocks": 1_284_551, "tickets closed": 412, "training videos watched": 2_310}
outcome = {"admins with strong MFA (%)": 86, "KEV fixed on time (%)": 91, "median hours to contain": 6}
print("Activity (busy, not necessarily safer):")
for k, v in activity.items(): print(f"  {k:28} {v:,}")
print("Outcomes (tell leaders about risk):")
for k, v in outcome.items(): print(f"  {k:28} {v}")
''')

REPORT = '''Quarterly security report to the board (one page)
1. Headline: overall risk is DOWN this quarter. Two items need a decision.
2. Top risks:   ransomware (amber), cloud misconfiguration (green), supplier access (red)
3. Key measures (target / now / trend):
     Admin MFA, phishing resistant      100% / 86% / up
     KEV findings fixed on time          95% / 91% / up
     EDR coverage                        98% / 97% / flat
     Median hours to contain              4 / 6   / down (better)
4. Incidents: 4 handled, none reportable, lessons applied.
5. Decisions needed:
     a) Fund supplier access review tool (cost 25,000, reduces red risk)
     b) Accept 3 legacy OT systems unpatched until March, with extra monitoring'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why security needs good numbers', f'''
{talk('Leaders decide where money and time go, and they decide with the numbers you give them. If the numbers are vague or only show how busy the team is, real risks stay hidden. If they are clear, leaders can fund the right fixes. Regulators now expect this too: since 2023, US listed companies must describe each year how they manage cyber risk and how the board oversees it, and NIST published a full measurement guide, SP 800-55, in December 2024. The IBM Cost of a Data Breach Report 2024 put the average breach at 4.88 million dollars and found that breaches took 258 days on average to identify and contain. Good metrics help shorten that.')}
{risk('Bad metrics hide real risk behind impressive numbers, waste effort on what is easy to count, and leave leaders unable to make good decisions.')}
{wwh('Security metrics are measurements that show whether security goals are being met, reported to the people who must act on them.',
     'They turn security from opinion into evidence and help leaders fund what reduces risk most.',
     'Start from goals, choose few outcome metrics with targets and owners, avoid vanity numbers, show trends, and tailor reports to each audience.')}
{viz('ehmetrics')}
''', kw=['security metrics', 'reporting', 'board', 'SEC 2023', 'Item 106', 'NIST SP 800-55', 'IBM Cost of a Data Breach 2024', '4.88 million', '258 days'])

K.lesson('good', 'What makes a good metric', f'''
{talk('A good metric passes four tests. It is tied to a goal, such as reducing account takeover. It can be measured reliably from a system of record. It leads to action, because a bad value points at something someone can fix. And it is hard to game, so the only way to improve it is to really improve security. Vanity metrics, such as attacks blocked, fail these tests. Activity metrics, such as tickets closed, are fine for running the team but say little about risk. Outcome metrics, such as the share of admins with phishing resistant MFA, are what leaders need.')}
{run('vanity')}
{table(['Type', 'Example', 'Good for'], [
    ['Vanity', 'Attacks blocked, emails filtered', 'Very little, avoid in reports'],
    ['Activity', 'Tickets closed, scans run, videos watched', 'Running the team day to day'],
    ['Coverage', 'Devices with EDR, admins with strong MFA', 'Showing gaps in controls'],
    ['Speed', 'Time to detect, contain, patch KEV items', 'Showing how fast you respond'],
    ['Outcome', 'Incidents with impact, risk reduced in money', 'Board level decisions']])}
''', kw=['good metrics', 'vanity metrics', 'activity metrics', 'outcome metrics', 'coverage metrics', 'speed metrics', 'actionable', 'gaming'])

K.lesson('core', 'A core set of metrics for most teams', f'''
{talk('You do not need many metrics. Most teams do well with five to ten, each with a target, an owner and a trend. Coverage of key controls, such as MFA and EDR, shows where defences are missing. Speed of fixing known exploited vulnerabilities shows exposure to the most likely attacks. Time to detect and contain shows how well the SOC works. Phishing report rates show whether people are part of the defence. CIS Controls implementation groups or CSF 2.0 tiers can show overall maturity once a year.')}
{run('kpis')}
{run('times')}
''', kw=['KPIs', 'targets', 'RAG status', 'MFA coverage', 'EDR coverage', 'KEV on time', 'MTTD', 'MTTR', 'report rate', 'CIS Controls v8.1', 'CSF 2.0 tiers'])

K.lesson('money', 'Talking about risk in money', f'''
{talk('Boards understand money. A classic method estimates the single loss expectancy, SLE, which is the cost of one incident, and the annual rate of occurrence, ARO, which is how often it is likely to happen in a year. Multiplying them gives the annualised loss expectancy, ALE. If a control lowers the ALE by more than it costs each year, it is worth funding. The numbers are estimates, so use ranges and explain your assumptions. Methods such as FAIR do this more carefully, with ranges and simulations.')}
{eq('ALE = SLE × ARO')}
{run('ale')}
{note('Estimates are not facts. Show ranges, say where the numbers came from, and revisit them each year with real incident data.', 'warn')}
''', kw=['ALE', 'SLE', 'ARO', 'quantitative risk', 'FAIR', 'cost benefit', 'control value', 'estimates', 'ranges'])

K.lesson('report', 'Reporting to different audiences', f'''
{talk('The same data needs different views. Engineers need detailed lists of what to fix. Security leads need trends, coverage and team workload. Executives and boards need a one page view: overall direction, top risks, a few key measures with targets, and the decisions you need from them. Lead with the headline, use plain words, show trends rather than single numbers, and always end with the asks. A report that ends without a decision request is usually a report nobody acts on.')}
{show('A one page board report', REPORT, {1: 'The headline first, in plain words.', 2: 'Top risks with a simple colour each.', 3: 'Few measures, each with a target, current value and trend.', 9: 'Every report should end with the decisions you need.'}, 'text')}
{run('forecast')}
''', kw=['audiences', 'board report', 'one page', 'headline', 'trends', 'decisions', 'executives', 'engineers', 'forecast'])

K.lesson('setup', 'Setting it up: your first scorecard', f'''
{setup('Build a scorecard in a week', [
    ['Goals', 'Write three security goals in plain words, such as stop account takeover.'],
    ['Metrics', 'Choose one or two outcome or coverage metrics per goal, using the four tests.'],
    ['Sources', 'Name the system of record for each: identity provider, EDR console, scanner, ticket system.'],
    ['Targets', 'Agree a target and an owner for each metric with the people who must act.'],
    ['Tool', 'Start with a spreadsheet or a simple dashboard in your SIEM. Fancy tools can come later.'],
    ['Rhythm', 'Update monthly, review trends, report quarterly to leaders.']])}
{lab('Build a five metric scorecard for a made up 200 person company, with targets, current values, colours and trends, and write a one page board report with one decision request.')}
''', kw=['setup', 'scorecard', 'goals', 'system of record', 'targets', 'owners', 'dashboard', 'monthly review', 'lab'])

K.lesson('teams', 'Red, Blue and Purple in measurement', f'''
{teams('Provides evidence from exercises, such as which attack paths worked, so metrics reflect real risk rather than assumptions.',
       'Owns most operational metrics: coverage, detection and response times, patch speed, and keeps the data honest.',
       'Measures detection coverage against ATT&CK and tracks how it improves after each exercise.')}
{detect('Signs your metrics need work', [
    ['A number looks great but incidents keep happening', 'Incident reviews', 'Check whether the metric measures outcomes'],
    ['A metric jumps after a process change', 'Trend review', 'Check for gaming or a data source change'],
    ['Nobody can say who owns a red metric', 'Scorecard', 'Assign an owner and a date'],
    ['Leaders ask what to do and nobody knows', 'Board feedback', 'End every report with decisions'],
    ['Too many metrics to read', 'Report length', 'Cut to the ten that matter most']])}
''', kw=['red team', 'blue team', 'purple team', 'data quality', 'ownership'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner understands that security can be measured. A student builds a scorecard and spots vanity metrics. A professional runs monthly reporting with targets and owners. An expert designs measurement programmes, quantifies risk in money and reports to boards and regulators.')}
{ladder(
    '<p>Why numbers matter, simple counts with targets.</p>',
    '<p>Four tests, vanity versus outcome, MTTD and MTTR, a five metric scorecard.</p>',
    '<p>Monthly reporting, owners, trends, ALE estimates, audience specific views.</p>',
    '<p>Measurement programmes (NIST SP 800-55), FAIR style quantification, board and regulator reporting.</p>')}
{grow('Explain a vanity metric.', 'Build a scorecard.', 'Report risk to a board.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: leaders decide with your numbers. SEC 2023 disclosure, NIST SP 800-55 (2024), IBM 2024: 4.88 million dollars and 258 days.',
    '<b>Good metrics</b>: tied to a goal, measurable, actionable, hard to game. Avoid vanity metrics.',
    '<b>Core set</b>: MFA and EDR coverage, KEV on time, MTTD and MTTR, phishing report rate, each with target, owner and trend.',
    '<b>Money</b>: ALE = SLE × ARO, compare risk reduced with control cost, show ranges.',
    '<b>Reporting</b>: one page for boards, headline first, trends, top risks, decisions needed.'],
    'Purple 2.3: careers, certifications and revision.')}
{files('Two tasks: a RAG status function and an ALE calculator.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a vanity metric?', ['A metric about mirrors', 'A big impressive number that does not lead to action', 'A cost metric', 'A board metric'], 1, 'Looks good, changes nothing.', 'Attacks blocked is the classic one.')
K.quiz('e', 'What should every metric have?', ['A logo', 'A target, an owner and a trend', 'A long name', 'Ten decimal places'], 1, 'Target and owner.', 'Trends show direction.')
K.quiz('e', 'What does MTTD stand for?', ['Mean time to detect', 'Most typical threat data', 'Monthly total of detections', 'Maximum time to deploy'], 0, 'Detect.', 'MTTR is time to respond or recover.')
K.quiz('e', 'How should a board report end?', ['With a joke', 'With the decisions you need from them', 'With raw logs', 'With every metric'], 1, 'Asks.', 'Make action easy.')
K.quiz('m', 'Which is an outcome or coverage metric?', ['Tickets closed', 'Share of admins with phishing resistant MFA', 'Emails sent', 'Firewall blocks'], 1, 'Coverage.', 'Points to exact gaps.')
K.quiz('m', 'What is ALE?', ['A drink', 'SLE × ARO, the expected loss per year', 'A firewall', 'A log format'], 1, 'Annualised loss.', 'Compare with control cost.')
K.quiz('m', 'What is ARO?', ['A protocol', 'How often an incident is expected per year', 'A cost', 'An alert'], 1, 'Rate.', '0.2 means once in five years.')
K.quiz('m', 'Why pair KEV on time with scan coverage?', ['For colour', 'So nobody can improve the metric by scanning less', 'Law requires it', 'To double the work'], 1, 'Anti gaming.', 'Hidden assets cannot hide gaps.')
K.quiz('m', 'How many metrics should most teams report?', ['One', 'About five to ten', 'Hundreds', 'None'], 1, 'Few.', 'Each one matters.')
K.quiz('h', 'What did the US SEC require from 2023?', ['Daily scans', 'Annual disclosure of cyber risk management and board oversight', 'No cloud', 'Bug bounties'], 1, 'Item 106.', 'Plus incident disclosure within four business days of materiality.')
K.quiz('h', 'What average breach cost did IBM report for 2024?', ['48,800 dollars', '4.88 million dollars', '488 million dollars', '48.8 billion dollars'], 1, '4.88 million.', '258 days to identify and contain on average.')
K.quiz('h', 'Which NIST publication is the measurement guide finalised in December 2024?', ['SP 800-61', 'SP 800-55', 'SP 800-82', 'SP 800-63'], 1, '800-55.', 'Two volumes.')
K.quiz('x', 'A metric suddenly improves after a process change. What should you check first?', ['Nothing', 'Whether it was gamed or its data source changed', 'The font', 'The colour'], 1, 'Data honesty.', 'Then celebrate.')
K.quiz('x', 'Why show ranges for ALE?', ['They look nicer', 'The inputs are estimates, so ranges show uncertainty honestly', 'Boards require them by law', 'To confuse readers'], 1, 'Honesty.', 'FAIR uses ranges and simulations.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '120 of 140 admins use phishing resistant MFA. What percent, rounded to a whole number?', '86', '120 / 140 &times; 100.', ['120 / 140 &asymp; 0.857.', 'Round.', eq('86%')], check=86)
K.calc('e', 'SLE 400,000 and ARO 0.2. What is the ALE?', '80000', '400,000 &times; 0.2.', ['Multiply.', '= 80,000.', eq('80,000 a year')], check=80000)
K.calc('e', 'Target 95% and current 91%. How many points short?', '4', '95 &minus; 91.', ['Subtract.', '= 4.', eq('4 points')], check=4)
K.calc('m', 'Detection times of 0.4, 5, 30 and 0.2 hours. What is the MTTD, to one decimal?', '8.9', '35.6 / 4.', ['Sum 35.6.', '/ 4.', eq('8.9 hours')], check=8.9)
K.calc('m', 'ALE falls from 80,000 to 20,000 and the control costs 30,000 a year. What is the net benefit?', '30000', '(80,000 &minus; 20,000) &minus; 30,000.', ['Reduction 60,000.', 'Minus cost.', eq('30,000 a year')], check=30000)
K.calc('m', 'Coverage rose from 62 to 86 over 4 months. Average gain per month?', '6', '24 / 4.', ['Gain 24.', '/ 4.', eq('6 points a month')], check=6)
K.calc('h', 'At 6 points a month from 86%, how many months to reach 100%, rounded up?', '3', '14 / 6.', ['Need 14 points.', '14 / 6 &asymp; 2.3, round up.', eq('3 months')], check=3)
K.calc('h', 'IBM 2024: 258 days to identify and contain. About how many weeks, rounded?', '37', '258 / 7.', ['258 / 7 &asymp; 36.9.', 'Round.', eq('about 37 weeks')], check=37)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('ragstatus', 'e', 'A RAG status function',
         '<p>Write <code>rag(value, target, higher_is_better)</code>. Compute the gap (target minus value when higher is better, otherwise value minus target). Return <code>"GREEN"</code> if the gap is 0 or less, <code>"AMBER"</code> if it is at most 10% of the target, otherwise <code>"RED"</code>.</p>',
         '''
def rag(value, target, higher_is_better):
    # your code here
    pass
''', [('rag(100, 95, True)', 'GREEN'), ('rag(91, 95, True)', 'AMBER'), ('rag(80, 95, True)', 'RED'), ('rag(6, 4, False)', 'RED'), ('rag(4, 4, False)', 'GREEN')],
         '''
def rag(value, target, higher_is_better):
    gap = (target - value) if higher_is_better else (value - target)
    if gap <= 0: return "GREEN"
    if gap <= 0.1 * target: return "AMBER"
    return "RED"
''', 'Work out the gap first, then compare.', '<p>Simple, consistent colours make scorecards readable at a glance.</p>')
K.assign('alecalc', 'm', 'An ALE calculator',
         '<p>Write <code>worth_it(sle, aro_before, aro_after, cost)</code> that returns the yearly net benefit, which is the ALE reduction minus the control cost, rounded to a whole number.</p>',
         '''
def worth_it(sle, aro_before, aro_after, cost):
    # your code here
    pass
''', [('worth_it(400000, 0.2, 0.05, 30000)', 30000), ('worth_it(100000, 0.1, 0.1, 5000)', -5000), ('worth_it(50000, 1, 0.5, 10000)', 15000)],
         '''
def worth_it(sle, aro_before, aro_after, cost):
    return round(sle * aro_before - sle * aro_after - cost)
''', 'ALE before minus ALE after, then minus cost.', '<p>A positive number means the control pays for itself on these estimates.</p>')

K.must('Why', 'Leaders decide with your numbers. SEC 2023 disclosure, NIST SP 800-55 (December 2024), IBM 2024: 4.88 million dollars, 258 days.')
K.must('Good metrics', 'Tied to a goal, measurable, actionable, hard to game. Vanity, activity, coverage, speed, outcome.')
K.must('Core set', 'MFA and EDR coverage, KEV on time, MTTD and MTTR, report rate. Each with target, owner, trend.')
K.must('Money', 'ALE = SLE × ARO. Fund controls whose ALE reduction beats their cost. Use ranges.')
K.must('Reporting', 'One page for boards: headline, top risks, few measures with targets and trends, decisions needed.')

T = K.topic(
    slug='eh-metrics', topic='eh-metrics', step=(2, 'Programmes and people', 'eh-p2', 'Running disclosure and bug bounty programmes, measuring security, and building a career in defence.', 'Purple teaming and programmes'),
    title='Security metrics and reporting: good measures, risk in money and board reports', short='Metrics and reporting', badge='2.2', minutes=70,
    lead='How defenders measure and report security: what makes a good metric, a core set with targets and owners, MTTD and MTTR, risk in money with ALE, and one page reports that end with decisions.',
    desc='security metrics, KPIs, vanity metrics, outcome metrics, coverage, MTTD, MTTR, RAG status, ALE, SLE, ARO, FAIR, board report, NIST SP 800-55, SEC Item 106, CIS Controls, CSF 2.0, IBM Cost of a Data Breach',
    summary='Why metrics matter, the four tests, a core set, risk in money, reporting to audiences, a first scorecard and team roles.',
    keywords=['metrics', 'KPIs', 'MTTD', 'ALE', 'board report', 'vanity metrics'],
    recap='<p>Pick few outcome metrics with targets and owners, avoid vanity numbers, show trends, estimate risk in money with ranges, and end every report with decisions.</p>',
    added='2026-12-02')
