# Purple 2.3: careers, certifications and revision. Checked against the NICE Workforce Framework for Cybersecurity
# (NIST SP 800-181 Revision 1 and its work roles), the ISC2 2024 Cybersecurity Workforce Study (an estimated global gap
# of about 4.8 million people), CompTIA Security+ (exam SY0-701 from November 2023) and CySA+ (CS0-003), ISC2 Certified
# in Cybersecurity (CC, entry level) and CISSP (five years of paid experience in two or more domains, or Associate of
# ISC2 until then), GIAC GCIH, Security Blue Team's BTL1 practical exam, and Microsoft SC-200 (Security Operations
# Analyst). Practice platforms named are legal, defence focused labs: TryHackMe SOC paths, LetsDefend, Blue Team Labs
# Online, CyberDefenders and Splunk's Boss of the SOC datasets. Spaced repetition intervals follow common practice.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-careers')
K = Kit()

K.code('subject', r'''
# The whole Ethical Hacking (Defence) subject at a glance: chapters per section
sections = [("1 Foundations", 4), ("2 Web defence", 10), ("3 Network defence", 4), ("4 Identity and endpoint", 6),
            ("5 Security operations", 7), ("6 Cloud, devices and crypto", 5), ("7 Purple teaming and programmes", 5)]
total = 0
for name, n in sections:
    total += n
    print(f"{name:34} {'#' * n} {n}")
print("total chapters:", total)
''')

K.code('roles', r'''
# Match your strongest skills to defensive roles (made up skill scores from 0 to 5)
me = {"networking": 4, "logs": 3, "coding": 2, "cloud": 1, "writing": 4, "forensics": 1}
ROLES = {"SOC analyst": ["logs", "networking", "writing"], "Cloud security engineer": ["cloud", "coding", "networking"],
         "Application security": ["coding", "writing"], "Incident responder": ["forensics", "logs", "writing"]}
for role, needs in ROLES.items():
    score = sum(me[s] for s in needs) / len(needs)
    weakest = min(needs, key=lambda s: me[s])
    print(f"{role:24} fit {score:.1f}/5   grow next: {weakest}")
''')

K.code('plan', r'''
# Split study hours across a 12 week plan (made up weights)
HOURS_PER_WEEK = 8
topics = [("networking and Linux", 3), ("Windows and Active Directory", 2), ("logs, SIEM and detection", 3),
          ("incident response", 2), ("cloud basics", 1), ("certificate practice exams", 1)]
total_weight = sum(w for _, w in topics)
weeks = 12
for name, w in topics:
    hours = HOURS_PER_WEEK * weeks * w / total_weight
    print(f"{name:32} {hours:5.1f} hours")
print("total:", HOURS_PER_WEEK * weeks, "hours")
''')

K.code('spaced', r'''
# Spaced repetition: review each chapter after 1, 3, 7, 14 and 30 days (dates from a start day)
from datetime import date, timedelta
start = date(2026, 12, 2)
for gap in [1, 3, 7, 14, 30]:
    print(f"review after {gap:2} day{'s' if gap > 1 else ' '} -> {start + timedelta(days=gap)}")
print("Short, spaced reviews beat one long cram before an exam.")
''')

K.code('selfcheck', r'''
# Rate yourself 1 to 5 per section and find where to revise first (made up ratings)
ratings = {"Foundations": 4, "Web defence": 3, "Network defence": 4, "Identity and endpoint": 2,
           "Security operations": 3, "Cloud, devices and crypto": 2, "Purple and programmes": 4}
order = sorted(ratings.items(), key=lambda kv: kv[1])
print("revise first:", ", ".join(k for k, v in order if v <= 2))
print(f"average confidence: {sum(ratings.values()) / len(ratings):.1f} / 5")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why defence is a great career to start in', f'''
{talk('Defensive security needs many more people than it has. The ISC2 2024 Cybersecurity Workforce Study estimated a global gap of about 4.8 million people. Defence also has many entry points: people arrive from IT support, networking, development, data analysis, the military, law and even teaching. The work is varied. One day you are reading alerts, the next you are helping developers fix a bug, writing a playbook or explaining risk to leaders. This final chapter maps the roles, the certificates and the practice that help you in, and gives you a plan to revise everything in this subject.')}
{risk('Collecting certificates without hands on practice, or practising on systems you do not own, can stall a career or end it before it starts. Always practise legally.')}
{wwh('A defensive security career means protecting organisations as an analyst, engineer, responder or leader, using skills you build step by step.',
     'There is strong demand, many ways in, and steady growth from analyst to expert roles.',
     'Learn the foundations, practise in legal labs, take a first certificate, keep public notes of your work, and grow towards the role that fits your strengths.')}
{viz('ehcareer')}
''', kw=['careers', 'workforce gap', 'ISC2 2024', '4.8 million', 'entry points', 'defensive security jobs'])

K.lesson('roles', 'The main defensive roles', f'''
{talk('The NICE Workforce Framework, NIST SP 800-181, lists dozens of cybersecurity work roles. Most defensive careers pass through a handful of them. A SOC analyst watches alerts and investigates. A detection engineer writes and tunes rules. An incident responder leads the response to real incidents. A security engineer builds and runs controls such as EDR, identity and network defences, and a cloud security engineer does the same in cloud platforms. An application security engineer works with developers. A GRC analyst handles governance, risk and compliance. Leaders such as security managers and CISOs set direction and report to boards.')}
{table(['Role', 'Typical day', 'Chapters in this subject that help most'], [
    ['SOC analyst', 'Triage alerts, investigate, escalate, write tickets', 'Section 5: SIEM, Sigma, hunting, IR, phishing'],
    ['Detection engineer', 'Write and test rules, map ATT&CK coverage', 'Sigma, hunting, purple exercises'],
    ['Incident responder', 'Lead incidents, collect evidence, coordinate', 'Incident response, ransomware readiness'],
    ['Security engineer', 'Run EDR, identity, network and email controls', 'Sections 3 and 4'],
    ['Cloud security engineer', 'IAM, posture, Kubernetes, cloud logging', 'Section 6: cloud and containers'],
    ['Application security', 'Threat models, code review, CI scanning', 'Section 2: web defence'],
    ['GRC analyst', 'Policies, risk registers, audits, metrics', 'Foundations, metrics, vulnerability management']])}
{run('roles')}
''', kw=['NICE Framework', 'NIST SP 800-181', 'work roles', 'SOC analyst', 'detection engineer', 'incident responder', 'security engineer', 'cloud security engineer', 'application security', 'GRC', 'CISO'])

K.lesson('certs', 'Certificates: which ones and when', f'''
{talk('Certificates help you get past hiring filters and give structure to your learning, but they are not a substitute for practice. For beginners, ISC2 Certified in Cybersecurity (CC) and CompTIA Security+ cover the basics. For SOC work, CompTIA CySA+, Microsoft SC-200 and the practical BTL1 exam from Security Blue Team show hands on skill. For incident handling, GIAC GCIH is widely respected. CISSP is a senior, management focused certificate that needs five years of paid experience, though you can pass the exam earlier and become an Associate of ISC2. Check current exam versions and prices on each official site, because they change.')}
{table(['Stage', 'Examples', 'What it shows'], [
    ['Starting out', 'ISC2 CC, CompTIA Security+', 'You know the core ideas and words'],
    ['SOC and detection', 'CompTIA CySA+, Microsoft SC-200, BTL1', 'You can analyse alerts and logs'],
    ['Incident handling', 'GIAC GCIH', 'You can handle incidents end to end'],
    ['Cloud', 'Provider security certificates such as AWS Security Specialty or Azure AZ-500', 'You can secure one cloud well'],
    ['Senior', 'CISSP, CISM', 'You can run security programmes']])}
{note('Order matters less than practice. One certificate plus a home lab and clear write ups usually beats three certificates with no hands on work.', 'tip')}
''', kw=['certifications', 'ISC2 CC', 'Security+', 'SY0-701', 'CySA+', 'SC-200', 'BTL1', 'GCIH', 'CISSP', 'CISM', 'AZ-500', 'AWS Security Specialty'])

K.lesson('practice', 'Practising legally and showing your work', f'''
{talk('The best way to learn defence is to defend something. Build the home lab from the Foundations section, then use legal practice platforms made for defenders: TryHackMe’s SOC paths, LetsDefend, Blue Team Labs Online and CyberDefenders give you alerts, logs and cases to investigate, and Splunk’s Boss of the SOC datasets give you realistic data to hunt in. Never test systems you do not own or have written permission for. Write short notes of what you did, what you found and what you would improve, and publish the safe ones on a blog or GitHub. Employers love seeing how you think.')}
{steps('A portfolio in three months', ['Month 1: build the home lab and forward logs to a SIEM.',
       'Month 1: write two Sigma rules and test them with harmless events.',
       'Month 2: complete one blue team lab path and write up three cases.',
       'Month 2: run a small purple exercise in your lab and record the four results.',
       'Month 3: publish a one page incident report and a playbook from your lab.'])}
''', kw=['practice', 'home lab', 'TryHackMe', 'LetsDefend', 'Blue Team Labs Online', 'CyberDefenders', 'Boss of the SOC', 'portfolio', 'write ups', 'GitHub', 'legal practice'])

K.lesson('plan', 'A study plan and revision method', f'''
{talk('Steady beats intense. Eight hours a week for twelve weeks is about 96 hours, enough to work through this whole subject with labs. Spread time by weight, putting more into logs and detection if you want a SOC role. Use spaced repetition: review each chapter a day later, then after three days, a week, two weeks and a month. Each review should be short: redo the quiz, retry one problem, and explain one idea out loud in simple words. If you cannot explain it simply, revisit that lesson.')}
{run('plan')}
{run('spaced')}
{run('selfcheck')}
''', kw=['study plan', 'hours', 'spaced repetition', 'revision', 'self assessment', 'explain simply', 'quizzes'])

K.lesson('revise', 'Revision map of the whole subject', f'''
{talk('Here is the whole subject in one view, with the one idea from each section you should be able to explain to a friend. Use it as a checklist before interviews or exams.')}
{run('subject')}
{table(['Section', 'The one idea to remember'], [
    ['1 Foundations', 'Only test with written permission, inside an agreed scope. Red attacks, blue defends, purple joins them.'],
    ['2 Web defence', 'The OWASP Top 10:2025: check access on the server, parameterise queries, encode output, protect sessions.'],
    ['3 Network defence', 'Segment, watch traffic with IDS, use WPA3 and 802.1X, protect DNS and email.'],
    ['4 Identity and endpoint', 'MFA and least privilege everywhere, tiered admin, hardened systems, EDR on every device.'],
    ['5 Security operations', 'Collect the right logs, detect with rules and hunting, respond with practised playbooks.'],
    ['6 Cloud, devices and crypto', 'Shared responsibility, least privilege IAM, restricted pods, no secrets in apps, Argon2id and TLS 1.3.'],
    ['7 Purple and programmes', 'Test detections together, fix what attackers use first, welcome reports, measure outcomes.']])}
''', kw=['revision map', 'checklist', 'subject summary', 'interview preparation'])

K.lesson('setup', 'Setting it up: your learning toolkit', f'''
{setup('Tools for the journey', [
    ['Notes', 'A notes app or Markdown files in a private Git repository, one page per chapter.'],
    ['Lab', 'VirtualBox or Hyper-V with the lab VMs from the Home Lab chapter.'],
    ['Practice', 'An account on one defensive practice platform, used a little every week.'],
    ['Calendar', 'Review reminders at 1, 3, 7, 14 and 30 days after each chapter.'],
    ['Community', 'A local security meetup, BSides event or online forum where you can ask questions.'],
    ['Portfolio', 'A simple public page or GitHub profile with your best safe write ups.']])}
{lab('Write your own 12 week plan: target role, hours per week, the chapters you will study each week, one lab per fortnight, one certificate target, and the date of your first public write up.')}
''', kw=['setup', 'notes', 'Git', 'lab', 'practice platform', 'calendar', 'BSides', 'meetups', 'portfolio', 'lab'])

K.lesson('teams', 'Where you fit in Red, Blue and Purple', f'''
{teams('Testers who work with written permission, such as penetration testers and red team operators, often start in defence or IT and move across later.',
       'Most security jobs are blue: analysts, engineers, responders, cloud and application security, and GRC.',
       'Purple roles, such as detection engineers and threat emulation leads, need both views and are a natural next step for experienced defenders.')}
{detect('Signs you are growing well', [
    ['You can explain a topic simply', 'Teaching a friend', 'Move on to the next chapter'],
    ['Your lab produces alerts you understand', 'Your SIEM', 'Write it up'],
    ['You fixed something real at work or in a project', 'Your notes', 'Add it to your portfolio'],
    ['You get stuck on the same idea', 'Quiz results', 'Revise and ask in a community'],
    ['You feel overwhelmed', 'Your plan', 'Cut the plan to one topic a week and keep going']])}
''', kw=['red team', 'blue team', 'purple team', 'career growth'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner finishes this subject and can explain each section simply. A student builds a lab, passes a first certificate and publishes write ups. A professional works in a defensive role and keeps learning on the job. An expert leads teams, designs programmes and mentors the next beginners.')}
{ladder(
    '<p>Finish the subject, explain each section, build the home lab.</p>',
    '<p>First certificate, defensive practice platforms, public write ups.</p>',
    '<p>A defensive role, specialist certificates, real incidents and exercises.</p>',
    '<p>Leading teams and programmes, mentoring, speaking and writing for the community.</p>')}
{grow('Explain every section simply.', 'Get a first defensive role.', 'Lead and mentor.')}
''', kw=['beginner', 'expert', 'mentoring'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: big demand (ISC2 2024: about 4.8 million gap) and many ways in.',
    '<b>Roles</b>: SOC analyst, detection engineer, incident responder, security and cloud engineers, AppSec, GRC, leaders. NICE Framework.',
    '<b>Certificates</b>: CC or Security+ to start, CySA+, SC-200 or BTL1 for SOC, GCIH for IR, CISSP later. Practice matters more.',
    '<b>Practice</b>: home lab, legal defensive platforms, public write ups, never test without permission.',
    '<b>Plan</b>: steady hours, spaced repetition at 1, 3, 7, 14 and 30 days, explain ideas simply.'],
    'You have finished the Ethical Hacking (Defence) subject. Well done.')}
{files('Two tasks: a role fit scorer and a review date planner.')}
''', kw=['summary', 'recap', 'finish'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which role watches alerts and investigates them?', ['GRC analyst', 'SOC analyst', 'Developer', 'Sales'], 1, 'SOC.', 'A common first security job.')
K.quiz('e', 'Where is it legal to practise defensive skills?', ['Any website', 'Your own lab and platforms made for practice', 'Your school’s network without asking', 'A neighbour’s WiFi'], 1, 'Own or permitted.', 'Never without written permission.')
K.quiz('e', 'Which is an entry level certificate?', ['CISSP', 'ISC2 CC or CompTIA Security+', 'GCIH', 'CISM'], 1, 'Start here.', 'Then specialise.')
K.quiz('e', 'What counts as much as certificates?', ['Social media followers', 'Hands on practice and clear write ups', 'A fancy laptop', 'Nothing'], 1, 'Practice.', 'Show how you think.')
K.quiz('m', 'What is the NICE Framework?', ['A game', 'A NIST list of cybersecurity work roles and skills', 'A firewall', 'An exam'], 1, 'NIST SP 800-181.', 'Helps map careers.')
K.quiz('m', 'Which certificate is known for a practical blue team exam?', ['BTL1', 'CISSP', 'CISM', 'PMP'], 0, 'BTL1.', 'From Security Blue Team.')
K.quiz('m', 'What does a detection engineer do?', ['Sells products', 'Writes, tests and tunes detection rules', 'Fixes printers', 'Writes contracts'], 1, 'Rules.', 'Often uses Sigma and ATT&CK.')
K.quiz('m', 'What is spaced repetition?', ['Reading once', 'Reviewing after growing gaps, such as 1, 3, 7, 14 and 30 days', 'Studying all night', 'Skipping quizzes'], 1, 'Growing gaps.', 'Short reviews work best.')
K.quiz('m', 'How much study is 8 hours a week for 12 weeks?', ['24 hours', '96 hours', '120 hours', '12 hours'], 1, '8 &times; 12.', 'Enough for this subject with labs.')
K.quiz('h', 'What experience does full CISSP need?', ['None', 'Five years of paid work in two or more domains', 'One month', 'A degree only'], 1, 'Five years.', 'Associate of ISC2 until then.')
K.quiz('h', 'Which certificate focuses on incident handling?', ['GIAC GCIH', 'CompTIA A+', 'ITIL', 'PMP'], 0, 'GCIH.', 'Widely respected for IR.')
K.quiz('h', 'What did the ISC2 2024 study estimate as the global workforce gap?', ['48,000', 'About 4.8 million', '480 million', 'No gap'], 1, '4.8 million.', 'Demand is strong.')
K.quiz('x', 'Which practice dataset from Splunk is used for blue team hunting?', ['Boss of the SOC', 'ImageNet', 'MNIST', 'Titanic'], 0, 'BOTS.', 'Realistic logs to hunt in.')
K.quiz('x', 'What is the best sign you understand a topic?', ['You read it once', 'You can explain it simply to someone else', 'You copied the notes', 'You bought a book'], 1, 'Teach it.', 'If not, revisit the lesson.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '8 hours a week for 12 weeks. How many hours in total?', '96', '8 &times; 12.', ['Multiply.', '= 96.', eq('96 hours')], check=96)
K.calc('e', 'This subject has sections of 4, 10, 4, 6, 7, 5 and 5 chapters. How many chapters in total?', '41', 'Add them.', ['4 + 10 + 4 + 6 = 24.', '24 + 7 + 5 + 5 = 41.', eq('41 chapters')], check=41)
K.calc('e', 'Review gaps of 1, 3, 7, 14 and 30 days. How many reviews per chapter?', '5', 'Count them.', ['1, 3, 7, 14, 30.', 'Five gaps.', eq('5 reviews')], check=5)
K.calc('m', 'Skill scores 4, 3 and 4 for a role. What is the average fit, to one decimal?', '3.7', '11 / 3.', ['Sum 11.', '/ 3 &asymp; 3.67.', eq('3.7')], check=3.7)
K.calc('m', 'A topic has weight 3 out of a total of 12. With 96 hours, how many hours does it get?', '24', '96 &times; 3 / 12.', ['Share 3 / 12 = 0.25.', '&times; 96.', eq('24 hours')], check=24)
K.calc('m', '41 chapters, each reviewed 5 times for 15 minutes. How many hours of review in total, to two decimals?', '51.25', '41 &times; 5 &times; 0.25.', ['205 reviews.', '&times; 0.25 h.', eq('51.25 hours')], check=51.25)
K.calc('h', 'Review dates start on 2 December. What day of December is the 14 day review?', '16', '2 + 14.', ['Start 2 Dec.', '+ 14.', eq('16 December')], check=16)
K.calc('h', 'CISSP needs 5 years. You have 2 years and 6 months. How many months more?', '30', '60 &minus; 30.', ['5 years = 60 months.', 'You have 30.', eq('30 months more')], check=30)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('rolefit', 'e', 'A role fit scorer',
         '<p>Write <code>fit(skills, needs)</code>. skills maps skill names to scores from 0 to 5, and needs is a list of skill names. Return the average score of the needed skills, rounded to one decimal place. A missing skill counts as 0.</p>',
         '''
def fit(skills, needs):
    # your code here
    pass
''', [('fit({"logs": 3, "networking": 4, "writing": 4}, ["logs", "networking", "writing"])', 3.7), ('fit({"coding": 2}, ["coding", "cloud"])', 1.0), ('fit({}, ["x"])', 0.0)],
         '''
def fit(skills, needs):
    return round(sum(skills.get(s, 0) for s in needs) / len(needs), 1)
''', 'Use dict.get with a default of 0, then average and round.', '<p>Knowing your fit helps you choose what to learn next.</p>')
K.assign('reviews', 'm', 'A review date planner',
         '<p>Write <code>review_dates(start)</code> where start is a <code>datetime.date</code>. Return a list of the five review dates as ISO strings, at 1, 3, 7, 14 and 30 days after start.</p>',
         '''
from datetime import date, timedelta

def review_dates(start):
    # your code here
    pass
''', [('review_dates(date(2026, 12, 2))', ['2026-12-03', '2026-12-05', '2026-12-09', '2026-12-16', '2027-01-01']), ('review_dates(date(2027, 2, 27))', ['2027-02-28', '2027-03-02', '2027-03-06', '2027-03-13', '2027-03-29'])],
         '''
from datetime import date, timedelta

def review_dates(start):
    return [(start + timedelta(days=g)).isoformat() for g in [1, 3, 7, 14, 30]]
''', 'Add each gap with timedelta and format with isoformat.', '<p>Put these dates in your calendar and the revision takes care of itself.</p>')

K.must('Why', 'Big demand (ISC2 2024: about 4.8 million gap), many entry points, varied work.')
K.must('Roles', 'SOC analyst, detection engineer, incident responder, security and cloud engineers, AppSec, GRC, leaders. NICE Framework.')
K.must('Certificates', 'CC or Security+ first, CySA+, SC-200 or BTL1 for SOC, GCIH for IR, CISSP after five years. Practice matters more.')
K.must('Practice', 'Home lab, legal defensive platforms, public write ups, never test without written permission.')
K.must('Revision', 'Steady weekly hours, spaced reviews at 1, 3, 7, 14 and 30 days, explain each idea simply.')

T = K.topic(
    slug='eh-careers', topic='eh-careers', step=(2, 'Programmes and people', 'eh-p2', 'Running disclosure and bug bounty programmes, measuring security, and building a career in defence.', 'Purple teaming and programmes'),
    title='Careers, certifications and revision: your path in defensive security', short='Careers and revision', badge='2.3', minutes=60,
    lead='How to build a career in defence: the main roles, certificates and when they help, practising legally and showing your work, a study plan with spaced repetition, and a revision map of the whole subject.',
    desc='cybersecurity careers, SOC analyst, detection engineer, incident responder, cloud security, application security, GRC, NICE Framework, Security+, ISC2 CC, CySA+, SC-200, BTL1, GCIH, CISSP, home lab, TryHackMe, LetsDefend, CyberDefenders, spaced repetition, revision',
    summary='Why defence is a good career, the main roles, certificates, legal practice and portfolios, a study plan, a revision map, a toolkit and team roles.',
    keywords=['careers', 'certifications', 'SOC analyst', 'study plan', 'revision', 'portfolio'],
    recap='<p>Pick a target role, learn the foundations, practise in legal labs, take one certificate, publish safe write ups, and revise with spaced reviews.</p>',
    added='2026-12-02')
