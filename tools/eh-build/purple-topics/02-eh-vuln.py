# Purple 1.2: vulnerability management. Checked against FIRST's CVSS v4.0 specification (released 1 November 2023,
# Base, Threat, Environmental and Supplemental metric groups, the CVSS-B, CVSS-BT, CVSS-BE and CVSS-BTE names, and the
# qualitative ratings low 0.1 to 3.9, medium 4.0 to 6.9, high 7.0 to 8.9 and critical 9.0 to 10.0), FIRST's EPSS
# (probability of exploitation activity in the next 30 days, version 4 from March 2025), CISA Binding Operational
# Directive 22-01 and the Known Exploited Vulnerabilities catalogue (November 2021), CISA's Stakeholder-Specific
# Vulnerability Categorization (SSVC: Track, Track*, Attend, Act), NIST's 2024 slowdown in NVD enrichment, the April 2025
# near lapse and extension of the CVE programme contract, the US GAO and FTC findings on Equifax (Apache Struts
# CVE-2017-5638 left unpatched for months in 2017, about 147 million people affected), and the 2023 MOVEit Transfer
# mass exploitation (CVE-2023-34362).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-vuln')
K = Kit()

K.code('rating', r'''
# Turn a CVSS score into its qualitative rating (CVSS v3.1 and v4.0 use the same bands)
def rating(score):
    if score == 0: return "none"
    if score < 4.0: return "low"
    if score < 7.0: return "medium"
    if score < 9.0: return "high"
    return "critical"
for s in [0.0, 3.1, 4.0, 6.5, 7.5, 8.8, 9.8]:
    print(f"{s:4}  {rating(s)}")
''')

K.code('prioritise', r'''
# Risk based priority: known exploited first, then likely to be exploited, weighted by exposure (made up findings)
findings = [("CVE-A", 9.8, 0.02, False, False), ("CVE-B", 9.1, 0.004, False, True), ("CVE-C", 8.8, 0.94, True, True),
            ("CVE-D", 7.5, 0.001, False, False), ("CVE-F", 6.5, 0.71, True, True), ("CVE-H", 4.3, 0.15, False, True)]
for cve, cvss, epss, kev, exposed in findings:
    if kev and exposed:            p = "P1 fix within days"
    elif kev or (epss >= 0.1 and exposed): p = "P2 fix within 2 weeks"
    elif cvss >= 7.0:              p = "P3 fix within 30 days"
    else:                          p = "P4 next normal cycle"
    print(f"{cve}  CVSS {cvss:4}  EPSS {epss:5.1%}  KEV {'yes' if kev else 'no ':3}  exposed {'yes' if exposed else 'no ':3} -> {p}")
''')

K.code('ssvc', r'''
# A simplified SSVC style decision (CISA uses a fuller tree with Track, Track*, Attend and Act)
def decide(exploitation, automatable, impact):
    if exploitation == "active":
        return "Act" if impact == "high" or automatable else "Attend"
    if exploitation == "poc":
        return "Attend" if automatable and impact == "high" else "Track*"
    return "Track"
cases = [("active", True, "high"), ("active", False, "low"), ("poc", True, "high"), ("poc", False, "high"), ("none", True, "high")]
for e, a, i in cases:
    print(f"exploitation={e:6} automatable={str(a):5} impact={i:4} -> {decide(e, a, i)}")
''')

K.code('sla', r'''
# Remediation deadlines and what is overdue (made up open findings, days since found)
SLA = {"P1": 7, "P2": 14, "P3": 30, "P4": 90}
open_items = [("CVE-C web server", "P1", 3), ("CVE-F file transfer", "P1", 9), ("CVE-H wiki", "P2", 10),
              ("CVE-A internal app", "P3", 45), ("CVE-G printer", "P4", 20)]
for name, p, age in open_items:
    left = SLA[p] - age
    print(f"{name:20} {p}  age {age:2} d  ", f"OVERDUE by {-left} d" if left < 0 else f"{left} d left")
''')

K.code('trend', r'''
# A weekly trend: new findings in, fixed findings out (made up numbers)
weeks = [(40, 25), (35, 38), (30, 41), (28, 36), (33, 30)]
open_count = 120
for i, (new, fixed) in enumerate(weeks, 1):
    open_count += new - fixed
    print(f"week {i}: +{new:2} new  -{fixed:2} fixed  open {open_count}")
print("Falling open counts are good, but check the oldest P1 and P2 items every week too.")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why vulnerability management is about priority, not volume', f'''
{talk('Every organisation has more known vulnerabilities than it can fix at once. Tens of thousands of new CVEs are published every year, and a busy scanner can list thousands of findings in one network. The job is not to fix everything immediately but to fix the right things first, and to keep fixing steadily. Equifax is the classic warning: a fix for a serious Apache Struts flaw was published in March 2017, but one system stayed unpatched, and data of about 147 million people was taken that summer. In 2023, criminals used a flaw in the MOVEit file transfer product against thousands of organisations within days. The lesson is that bugs attackers are actively using must jump the queue.')}
{risk('Without a clear priority, teams spend effort on high scores that nobody attacks while a medium score that attackers use every day waits in the queue.')}
{wwh('Vulnerability management is the ongoing cycle of finding weaknesses, deciding which matter most, fixing or reducing them, and checking the fix worked.',
     'Unpatched known vulnerabilities are one of the most common ways in, and attackers often move within days of a public fix.',
     'Keep an asset inventory, scan regularly, prioritise with KEV, EPSS, exposure and asset value as well as CVSS, set deadlines, fix, verify and report trends.')}
{viz('ehvuln')}
''', kw=['vulnerability management', 'CVE', 'patching', 'Equifax', 'Apache Struts', 'MOVEit', 'priority', 'risk based'])

K.lesson('cycle', 'The vulnerability management cycle', f'''
{talk('The cycle has five steps that repeat forever. Know what you have, because you cannot patch a server you did not know existed. Find weaknesses with scanners, software composition analysis for code dependencies, cloud posture tools and vendor advisories. Prioritise using the signals in the next lesson. Fix by patching, upgrading or changing settings, and if a fix is not possible yet, reduce the risk with a workaround such as turning a feature off or blocking access. Verify with a rescan, then report the trend so leaders see progress and blockers.')}
{steps('The cycle', ['Inventory: every device, cloud resource, application and library, with an owner.',
       'Discover: authenticated scans, dependency scans, cloud posture scans, vendor advisories.',
       'Prioritise: KEV, EPSS, exposure, asset value and CVSS together.',
       'Remediate: patch, upgrade or reconfigure, or apply a documented workaround with an end date.',
       'Verify and report: rescan, close the ticket, track age and trends.'])}
{run('trend')}
''', kw=['asset inventory', 'scanning', 'authenticated scans', 'SCA', 'remediation', 'mitigation', 'workaround', 'verification', 'reporting', 'trends'])

K.lesson('signals', 'CVSS, EPSS, KEV and SSVC', f'''
{talk('CVSS describes how severe a vulnerability is, from 0 to 10. Version 4.0, released by FIRST in November 2023, splits the score into groups: Base for the flaw itself, Threat for whether exploit code exists, and Environmental for your own setting, so a full score is written CVSS-BTE. A score alone says nothing about whether anyone is attacking it. EPSS, also from FIRST, estimates the chance that a vulnerability will be exploited in the next 30 days. CISA’s Known Exploited Vulnerabilities catalogue, started in November 2021, lists flaws with evidence of real attacks, and US federal agencies must fix them by set deadlines. CISA’s SSVC decision tree combines these ideas into four actions: Track, Track*, Attend and Act.')}
{run('rating')}
{table(['Signal', 'Question it answers', 'Who publishes it'], [
    ['CVSS v4.0', 'How bad could this be?', 'FIRST, with scores from vendors and the NVD'],
    ['EPSS', 'How likely is it to be used in the next 30 days?', 'FIRST, updated daily'],
    ['KEV catalogue', 'Is it being used in real attacks now?', 'CISA'],
    ['SSVC', 'What should we do about it?', 'CISA decision tree, adapted by each team'],
    ['Asset value and exposure', 'How much does this system matter, and can attackers reach it?', 'Your own inventory']])}
{run('ssvc')}
''', kw=['CVSS v4.0', 'CVSS-BTE', 'Base', 'Threat', 'Environmental', 'qualitative rating', 'EPSS', 'KEV', 'BOD 22-01', 'SSVC', 'Track', 'Attend', 'Act', 'FIRST', 'CISA'])

K.lesson('prioritise', 'Putting it together: a priority policy', f'''
{talk('A simple policy works well for most teams. Known exploited vulnerabilities on internet facing systems are fixed within days. Known exploited ones elsewhere, and likely ones on exposed systems, are fixed within two weeks. Other high and critical findings are fixed within a month, and the rest in the normal cycle. Each priority has a deadline, and overdue items go to the owner’s manager automatically. Exceptions are allowed, but they are written down with a reason, a workaround and an end date.')}
{run('prioritise')}
{run('sla')}
{note('Public data sources can lag. In 2024 NIST slowed its enrichment of new NVD entries, and in April 2025 the CVE programme’s contract nearly lapsed before being extended. Use more than one source, including vendor advisories and the KEV catalogue.', 'warn')}
''', kw=['priority policy', 'SLA', 'deadlines', 'overdue', 'exceptions', 'risk acceptance', 'NVD backlog', 'CVE programme', 'vendor advisories'])

K.lesson('patching', 'Patching well: speed with safety', f'''
{talk('Fast patching only works if it is also safe. Test updates on a small group first, then roll them out in rings, for example IT staff first, then a pilot group, then everyone. Keep rollback plans for servers. Automate where possible: operating system updates, browser updates and container image rebuilds can run on a schedule. For systems that cannot be patched quickly, such as old OT devices or third party appliances, reduce exposure: block access, turn off the vulnerable feature, add monitoring and plan the replacement.')}
{versus('Two ways to reduce a vulnerability', ['', 'Remediation', 'Mitigation'], [
    ['What it is', 'Removing the flaw: patch, upgrade, fix the code', 'Lowering the risk while the flaw remains'],
    ['Examples', 'Install the vendor update', 'Block the port, disable the feature, add a WAF rule'],
    ['How long', 'Permanent', 'Temporary, with an end date'],
    ['When', 'Always the goal', 'When a fix is not yet possible']], 'Mitigate today, remediate as soon as you can.')}
''', kw=['patching', 'rings', 'pilot group', 'rollback', 'automation', 'mitigation', 'remediation', 'compensating controls', 'legacy systems'])

K.lesson('setup', 'Setting it up: a small vulnerability programme', f'''
{setup('Tools you can try in a lab', [
    ['Inventory', 'Start with a sheet or the free asset view of your scanner, with an owner per system.'],
    ['Network scanning', 'Run Greenbone OpenVAS Community Edition in a lab VM against your own lab machines only.'],
    ['Dependencies', 'Run <code>pip-audit</code>, <code>npm audit</code> or OSV-Scanner on your own projects.'],
    ['Containers', 'Scan your images with Trivy or Grype.'],
    ['Signals', 'Download the KEV catalogue as CSV from CISA and EPSS scores from FIRST, both free.'],
    ['Tracking', 'Put findings in tickets with priority, owner and due date.']])}
{lab('Scan two of your own lab machines or projects, add EPSS and KEV data to each finding, apply the priority policy from this chapter, and write a one page report with the top five fixes.')}
''', kw=['setup', 'OpenVAS', 'Greenbone', 'pip-audit', 'npm audit', 'OSV-Scanner', 'Trivy', 'Grype', 'KEV CSV', 'EPSS data', 'lab'])

K.lesson('teams', 'Red, Blue and Purple in vulnerability management', f'''
{teams('With permission, confirms whether high priority findings are really reachable in your environment, giving evidence that sharpens priority.',
       'Runs scanning, owns the priority policy, tracks deadlines, verifies fixes and watches for exploitation of open items.',
       'Checks that detection exists for vulnerabilities that cannot be patched yet, so mitigations are backed by alerts.')}
{detect('Signs the programme needs attention', [
    ['KEV item open past its deadline', 'Ticket ageing report', 'Escalate to the owner’s manager'],
    ['Assets found that are not in inventory', 'Scanner discovery', 'Add owners, include in scans'],
    ['Same CVE reopens after patching', 'Rescans', 'Check image builds and golden images'],
    ['Exploit attempts against an open finding', 'WAF, IDS or EDR alerts', 'Move to P1, mitigate at once'],
    ['Exceptions without end dates', 'Exception register', 'Add dates and review monthly']])}
''', kw=['red team', 'blue team', 'purple team', 'escalation', 'exception register'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner installs updates promptly on their own devices. A student explains CVSS, EPSS and KEV and scans a lab. A professional runs a prioritised programme with deadlines and reports. An expert designs risk based programmes across large estates, including cloud, code and OT.')}
{ladder(
    '<p>Turn on automatic updates, restart when asked, update apps.</p>',
    '<p>The cycle, CVSS ratings, EPSS, KEV, lab scanning, dependency audits.</p>',
    '<p>Priority policy, SLAs, exceptions, patch rings, verification, trend reports.</p>',
    '<p>Risk based programmes at scale, SSVC, asset value models, OT and cloud, board metrics.</p>')}
{grow('Explain why KEV items jump the queue.', 'Run a prioritised scan and fix cycle.', 'Lead a vulnerability programme.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: too many findings to fix at once, so priority matters. Equifax 2017, MOVEit 2023.',
    '<b>Cycle</b>: inventory, discover, prioritise, remediate or mitigate, verify and report.',
    '<b>Signals</b>: CVSS v4.0 for severity, EPSS for likelihood, KEV for active use, SSVC for decisions, plus exposure and asset value.',
    '<b>Policy</b>: KEV on exposed systems within days, deadlines per priority, written exceptions with end dates.',
    '<b>Patching</b>: rings, rollback, automation, mitigation when a fix is not yet possible.'],
    'Purple 2.1: disclosure and bug bounty programmes.')}
{files('Two tasks: a CVSS rating function and a priority sorter.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a CVE?', ['A virus', 'A public identifier for a known vulnerability', 'A firewall', 'A password'], 1, 'Identifier.', 'For example CVE-2017-5638.')
K.quiz('e', 'What rating is a CVSS score of 9.8?', ['Low', 'Medium', 'High', 'Critical'], 3, 'Critical.', '9.0 to 10.0.')
K.quiz('e', 'Why keep an asset inventory?', ['For fun', 'You cannot fix what you do not know you have', 'It is required by browsers', 'To save power'], 1, 'Know first.', 'Every system needs an owner.')
K.quiz('e', 'What lesson does Equifax 2017 teach?', ['Never use Java', 'Apply available fixes for serious, exploited flaws quickly', 'Avoid the cloud', 'Use longer passwords'], 1, 'Patch fast.', 'The fix existed for months.')
K.quiz('m', 'What does EPSS estimate?', ['Cost of a fix', 'The chance a vulnerability is exploited in the next 30 days', 'Number of users', 'CVSS score'], 1, 'Likelihood.', 'Published by FIRST.')
K.quiz('m', 'What is the CISA KEV catalogue?', ['A malware list', 'Vulnerabilities with evidence of real exploitation', 'A list of vendors', 'A scanner'], 1, 'Known exploited.', 'Since November 2021.')
K.quiz('m', 'A CVSS 6.5 flaw is on the KEV list and internet facing. A CVSS 9.8 flaw is internal with EPSS 2%. Which first?', ['The 9.8', 'The 6.5 KEV item', 'Neither', 'Both equally'], 1, 'Active use wins.', 'Severity is not likelihood.')
K.quiz('m', 'What is a mitigation?', ['A permanent fix', 'A temporary step that lowers risk while the flaw remains', 'A new CVE', 'A rating'], 1, 'Reduce risk.', 'Give it an end date.')
K.quiz('m', 'What are patch rings?', ['Jewellery', 'Rolling updates out in stages, small groups first', 'Network loops', 'Encryption'], 1, 'Staged rollout.', 'Catches bad updates early.')
K.quiz('h', 'What does CVSS-BTE mean in version 4.0?', ['A vendor name', 'A score using Base, Threat and Environmental metrics', 'A bug type', 'A test'], 1, 'Metric groups.', 'Adds your own context to the base score.')
K.quiz('h', 'What are the four SSVC actions?', ['Low, medium, high, critical', 'Track, Track*, Attend, Act', 'Red, amber, green, blue', 'Scan, fix, test, close'], 1, 'Decisions.', 'From CISA.')
K.quiz('h', 'Why use more than one data source for vulnerabilities?', ['To spend more', 'Sources can lag, as the NVD did in 2024', 'Law requires five', 'For colour'], 1, 'Resilience.', 'Add vendor advisories and KEV.')
K.quiz('x', 'When was CVSS v4.0 released?', ['2015', 'November 2023', 'January 2025', '2010'], 1, 'November 2023.', 'By FIRST.')
K.quiz('x', 'What should every exception to a patch deadline include?', ['Nothing', 'A reason, a mitigation and an end date', 'Only a signature', 'A new CVE number'], 1, 'Documented risk.', 'Reviewed regularly.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An open count starts at 120. Next week 40 are found and 25 fixed. What is the new count?', '135', '120 + 40 &minus; 25.', ['Add new.', 'Subtract fixed.', eq('135')], check=135)
K.calc('e', 'Of 8 findings, 2 are on the KEV list. What percent is that?', '25', '2 / 8 &times; 100.', ['2 / 8 = 0.25.', '&times; 100.', eq('25%')], check=25)
K.calc('e', 'A P1 has a 7 day deadline and is 9 days old. How many days overdue?', '2', '9 &minus; 7.', ['Age 9.', 'Deadline 7.', eq('2 days')], check=2)
K.calc('m', 'EPSS 0.71 means what percent chance of exploitation in 30 days?', '71', '0.71 &times; 100.', ['Probability to percent.', 'Multiply.', eq('71%')], check=71)
K.calc('m', 'The CVSS rule picks 5 items and the risk rule picks 3. How many fewer first fixes?', '2', '5 &minus; 3.', ['CVSS rule 5.', 'Risk rule 3.', eq('2 fewer')], check=2)
K.calc('m', 'A fix took 12, 20, 5 and 3 days on four findings. What is the mean time to remediate?', '10', '(12 + 20 + 5 + 3) / 4.', ['Sum 40.', '/ 4.', eq('10 days')], check=10)
K.calc('h', 'Equifax: the fix came out in early March 2017 and the breach started in mid May. About how many weeks is that, rounded?', '10', 'About 70 days / 7.', ['Early March to mid May &asymp; 70 days.', '/ 7.', eq('about 10 weeks')], check=10)
K.calc('h', 'With EPSS, if 1,000 vulnerabilities each have a 2% chance, how many would you expect to be exploited in 30 days?', '20', '1,000 &times; 0.02.', ['Expected value.', 'Multiply.', eq('about 20')], check=20)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('cvssrating', 'e', 'A CVSS rating function',
         '<p>Write <code>rating(score)</code> that returns <code>"none"</code> for 0, <code>"low"</code> below 4.0, <code>"medium"</code> below 7.0, <code>"high"</code> below 9.0, otherwise <code>"critical"</code>.</p>',
         '''
def rating(score):
    # your code here
    pass
''', [('rating(0)', 'none'), ('rating(3.9)', 'low'), ('rating(4.0)', 'medium'), ('rating(8.9)', 'high'), ('rating(9.0)', 'critical')],
         '''
def rating(score):
    if score == 0: return "none"
    if score < 4.0: return "low"
    if score < 7.0: return "medium"
    if score < 9.0: return "high"
    return "critical"
''', 'Check from the lowest band up, returning as soon as one fits.', '<p>The band boundaries are a favourite exam question.</p>')
K.assign('prisort', 'm', 'A priority sorter',
         '<p>Write <code>priority(kev, epss, exposed, cvss)</code> returning <code>"P1"</code> if kev and exposed, <code>"P2"</code> if kev, or epss at least 0.1 and exposed, <code>"P3"</code> if cvss at least 7.0, otherwise <code>"P4"</code>.</p>',
         '''
def priority(kev, epss, exposed, cvss):
    # your code here
    pass
''', [('priority(True, 0.9, True, 8.8)', 'P1'), ('priority(True, 0.9, False, 8.8)', 'P2'), ('priority(False, 0.15, True, 4.3)', 'P2'), ('priority(False, 0.02, False, 9.8)', 'P3'), ('priority(False, 0.002, False, 5.3)', 'P4')],
         '''
def priority(kev, epss, exposed, cvss):
    if kev and exposed: return "P1"
    if kev or (epss >= 0.1 and exposed): return "P2"
    if cvss >= 7.0: return "P3"
    return "P4"
''', 'Order the checks from most urgent to least.', '<p>This small function captures a whole risk based policy.</p>')

K.must('Why', 'Too many findings to fix at once, so priority matters. Equifax 2017 Struts, MOVEit 2023.')
K.must('Cycle', 'Inventory, discover, prioritise, remediate or mitigate, verify and report.')
K.must('Signals', 'CVSS v4.0 bands (low under 4, medium under 7, high under 9, critical), EPSS 30 day likelihood, KEV active use, SSVC actions.')
K.must('Policy', 'KEV and exposed first, deadlines per priority, written exceptions with mitigations and end dates.')
K.must('Patching', 'Rings, rollback, automation, mitigation when no fix yet, rescans to verify, more than one data source.')

T = K.topic(
    slug='eh-vuln', topic='eh-vuln', step=(1, 'Testing and fixing', 'eh-p1', 'Running purple team exercises and managing vulnerabilities from finding to fix.', 'Purple teaming and programmes'),
    title='Vulnerability management: CVSS 4.0, EPSS, KEV and fixing what matters first', short='Vulnerability management', badge='1.2', minutes=80,
    lead='How defenders decide what to fix first: the vulnerability cycle, CVSS v4.0, EPSS, the KEV catalogue and SSVC, a priority policy with deadlines, and safe, fast patching.',
    desc='vulnerability management, CVE, CVSS v4.0, EPSS, KEV, BOD 22-01, SSVC, risk based prioritisation, SLA, patching, patch rings, mitigation, OpenVAS, OSV-Scanner, Equifax, MOVEit, NVD',
    summary='Why priority matters, the cycle, CVSS, EPSS, KEV and SSVC, a priority policy, patching well, a lab programme and team roles.',
    keywords=['vulnerability management', 'CVSS', 'EPSS', 'KEV', 'SSVC', 'patching'],
    recap='<p>Know your assets, scan often, put known exploited and likely bugs on exposed systems first, set deadlines, mitigate when you cannot patch, and verify every fix.</p>',
    added='2026-12-02')
