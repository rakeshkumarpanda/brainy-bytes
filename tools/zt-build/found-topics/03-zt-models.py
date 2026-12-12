# Foundations 2.1: zero trust models in practice. Checked against the CISA Zero Trust Maturity Model version 2.0
# (April 2023: five pillars Identity, Devices, Networks, Applications and Workloads, Data, three cross-cutting
# capabilities Visibility and Analytics, Automation and Orchestration, Governance, four stages Traditional, Initial,
# Advanced, Optimal), NIST SP 800-207 deployment approaches (enhanced identity governance, micro-segmentation,
# software defined perimeter), NIST SP 1800-35 (final June 2025, 19 example implementations, 24 vendors) and the US
# DoD Zero Trust Strategy (November 2022, seven pillars, 45 capabilities, 152 activities split into target and advanced
# level, target level by fiscal year 2027, advanced level by 2032 per Microsoft's DoD guidance).
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, std

chapter('zt-models')
K = Kit()

K.code('weakest', r'''
# A maturity snapshot: the overall picture is held back by the weakest pillar
STAGES = ["Traditional", "Initial", "Advanced", "Optimal"]
pillars = {"Identity": 2, "Devices": 1, "Networks": 1, "Applications and Workloads": 2, "Data": 0}

for name, level in pillars.items():
    bar = "#" * (level + 1) + "." * (3 - level)
    print(f"{name:27} {bar}  {STAGES[level]}")
weakest = min(pillars, key=pillars.get)
print("average stage:", round(sum(pillars.values()) / len(pillars), 1))
print("start next with:", weakest)
''')

K.lesson('why', 'Why we need a map', f'''
{talk('Zero trust is a big idea, and big ideas are hard to start. So governments and standards groups made maps. A map splits the work into areas, called pillars, and describes what good looks like at each stage. Then a team can say where it is today, pick the next step, and show progress to its managers. The three maps you will meet most are the CISA Zero Trust Maturity Model, the NIST zero trust documents, and the US Department of Defense strategy. Many private companies use the CISA model because it is free, short and clear.')}
{wwh('A zero trust model splits the work into pillars and stages, so a team can measure where it is and what comes next.',
     'Without a map, teams buy tools at random and cannot show progress.',
     'Score each pillar, pick the weakest or riskiest one, plan the next stage, repeat every few months.')}
{scene('learning to swim', '<p>A swimming school has levels: first you float, then you kick, then you swim one length, then you dive. Each skill has its own level. You might be great at kicking but still scared of diving. A maturity model is the same: you may be advanced at identity but still traditional at data.</p>')}
''', kw=['maturity model', 'pillars', 'stages', 'roadmap', 'measure progress'])

K.lesson('cisa', 'The CISA Zero Trust Maturity Model 2.0', f'''
{talk('CISA, the US Cybersecurity and Infrastructure Security Agency, published version 2.0 of its maturity model in April 2023. It has five pillars: Identity, Devices, Networks, Applications and Workloads, and Data. Three abilities run across all pillars: Visibility and Analytics, Automation and Orchestration, and Governance. Each pillar moves through four stages. Traditional means manual and static, with trust based on the network. Initial means the first automation and some checks. Advanced means central controls and checks shared across pillars. Optimal means fully automated, just in time access with continuous checks.')}
{viz('ztmm')}
{table(['Pillar', 'Traditional looks like', 'Optimal looks like'], [
    ['Identity', 'Passwords, some MFA, manual accounts', 'Phishing resistant MFA everywhere, continuous risk checks, automated lifecycle'],
    ['Devices', 'Little knowledge of what devices exist', 'Every device known, checked for health before and during access'],
    ['Networks', 'Large flat networks, trust by IP address', 'Micro perimeters around apps, all traffic encrypted'],
    ['Applications and Workloads', 'Apps reached over VPN, checked once', 'Every app behind continuous authorisation, secure software practices'],
    ['Data', 'Data not labelled or inventoried', 'Data labelled, encrypted and access decided per request']])}
{note('The four stages in order: Traditional, Initial, Advanced, Optimal. Initial was added in version 2.0 so teams could see a first small win.', 'exam')}
{run('weakest')}
''', kw=['CISA', 'ZTMM', 'Zero Trust Maturity Model', 'five pillars', 'Traditional Initial Advanced Optimal', 'cross-cutting capabilities'])

K.lesson('nist', 'NIST: approaches and real builds', f'''
{talk('NIST SP 800-207 describes three ways to build zero trust. Enhanced identity governance puts identity and its policies at the centre, so access depends mostly on who you are and what you are allowed. Micro segmentation splits the network into tiny zones with a gateway in front of each app or group of apps. A software defined perimeter hides apps completely until the user and device are checked, then builds a private path to the one app. Most companies mix all three. In June 2025 NIST finished SP 1800-35, a practice guide where its National Cybersecurity Center of Excellence built 19 example zero trust setups with 24 vendors, and it maps the results to the NIST Cybersecurity Framework and SP 800-53 controls.')}
{table(['Approach', 'Main idea', 'Typical tools'], [
    ['Enhanced identity governance', 'Decide access mainly from identity, roles and policy', 'IdP, conditional access, governance tools'],
    ['Micro segmentation', 'Small zones with a gate in front of each', 'Host firewalls, service mesh, cloud security groups'],
    ['Software defined perimeter', 'Apps stay hidden until user and device are verified', 'ZTNA brokers and connectors']])}
{std([
    ['NIST SP 800-207', 'Aug 2020', 'Definitions, tenets, logical parts, three approaches'],
    ['NIST SP 800-207A', 'Sep 2023', 'Zero trust for cloud native apps across many locations'],
    ['NIST SP 1800-35', 'Jun 2025', '19 example builds with 24 vendors, mapped to CSF and SP 800-53'],
    ['CISA ZTMM 2.0', 'Apr 2023', 'Five pillars, three cross-cutting abilities, four stages'],
    ['DoD Zero Trust Strategy', 'Nov 2022', 'Seven pillars, 45 capabilities, 152 activities, target level by fiscal year 2027']])}
''', kw=['NIST SP 800-207', 'enhanced identity governance', 'micro segmentation', 'software defined perimeter', 'SP 1800-35', 'SP 800-207A', 'NCCoE'])

K.lesson('dod', 'The Department of Defense strategy and others', f'''
{talk('The US Department of Defense published its Zero Trust Strategy in November 2022. It uses seven pillars: User, Device, Application and Workload, Data, Network and Environment, Automation and Orchestration, and Visibility and Analytics. It lists 45 capabilities and 152 activities, split into target level and advanced level. Every part of the department must finish the target level activities by the end of fiscal year 2027, and the advanced level is planned for 2032. Other countries have guidance too. The UK National Cyber Security Centre publishes zero trust architecture design principles, and many private frameworks, such as Forrester’s and Microsoft’s, follow the same ideas with different names.')}
{table(['Model', 'Pillars', 'Best for'], [
    ['CISA ZTMM 2.0', 'Identity, Devices, Networks, Applications and Workloads, Data (+3 cross-cutting)', 'Any organisation, simple self assessment'],
    ['DoD Zero Trust Strategy', 'User, Device, App and Workload, Data, Network, Automation, Visibility', 'Large, high security organisations'],
    ['NIST SP 800-207 and 1800-35', 'Logical parts and approaches rather than pillars', 'Architects designing the build'],
    ['UK NCSC principles', 'Ten design principles', 'Teams that want plain design rules']])}
{poly('score', 'Score a maturity self assessment', py=r"""
stages = ["Traditional", "Initial", "Advanced", "Optimal"]
answers = {"Identity": "Advanced", "Devices": "Initial", "Networks": "Traditional", "Applications and Workloads": "Initial", "Data": "Traditional"}
scores = {p: stages.index(s) for p, s in answers.items()}
total = sum(scores.values())
print("total points:", total, "of", 3 * len(scores))
print("percent:", round(100 * total / (3 * len(scores))))
low = [p for p, v in scores.items() if v == min(scores.values())]
print("lowest:", ", ".join(low))
""", js=r"""
const stages = ["Traditional", "Initial", "Advanced", "Optimal"];
const answers = { "Identity": "Advanced", "Devices": "Initial", "Networks": "Traditional", "Applications and Workloads": "Initial", "Data": "Traditional" };
const scores = Object.fromEntries(Object.entries(answers).map(([p, s]) => [p, stages.indexOf(s)]));
const values = Object.values(scores);
const total = values.reduce((a, b) => a + b, 0);
console.log("total points:", total, "of", 3 * values.length);
console.log("percent:", Math.round(100 * total / (3 * values.length)));
const min = Math.min(...values);
console.log("lowest:", Object.keys(scores).filter(p => scores[p] === min).join(", "));
""", ts=r"""
const stages = ["Traditional", "Initial", "Advanced", "Optimal"] as const;
type Stage = typeof stages[number];
const answers: Record<string, Stage> = { "Identity": "Advanced", "Devices": "Initial", "Networks": "Traditional", "Applications and Workloads": "Initial", "Data": "Traditional" };
const scores: Record<string, number> = {};
for (const [p, s] of Object.entries(answers)) scores[p] = stages.indexOf(s);
const values = Object.values(scores);
const total = values.reduce((a, b) => a + b, 0);
console.log("total points:", total, "of", 3 * values.length);
console.log("percent:", Math.round(100 * total / (3 * values.length)));
const min = Math.min(...values);
console.log("lowest:", Object.keys(scores).filter(p => scores[p] === min).join(", "));
""")}
''', kw=['DoD Zero Trust Strategy', 'seven pillars', '152 activities', 'target level', 'fiscal year 2027', 'UK NCSC', 'self assessment'])

K.lesson('use', 'Using a model without getting lost', f'''
{talk('A model is a tool, not a test you must pass. Start by scoring each pillar honestly with the people who run it. Then pick a first goal that lowers real risk and that people will notice, such as phishing resistant MFA for all administrators. Plan the next stage for one or two pillars, not all five at once. Measure again every few months. Keep a short list of what you will not do yet, so leaders know the plan has an order.')}
{table(['Step', 'What to do', 'Output'], [
    ['1. Inventory', 'List identities, devices, apps and important data', 'A list you trust'],
    ['2. Score', 'Rate each pillar with its owners', 'A heat map of stages'],
    ['3. Choose', 'Pick the riskiest gap with a visible win', 'One or two goals per quarter'],
    ['4. Build', 'Change policy and tools for those goals', 'New controls in place'],
    ['5. Measure', 'Score again and report', 'Progress leaders can see']])}
{ladder(
    '<p>Pillars are areas, stages are how good you are in each area.</p>',
    '<p>The five CISA pillars, three cross-cutting abilities and four stages.</p>',
    '<p>Scoring a real company, picking goals, mapping to NIST approaches and SP 1800-35 builds.</p>',
    '<p>Running a multi year programme, matching DoD activities, reporting maturity to boards and regulators.</p>')}
{grow('Name the five pillars.', 'Score one company.', 'Run a zero trust programme.')}
{see('zero-trust', 'zt-roadmap', 'The zero trust roadmap', 'The chapter that turns scores into a phased plan with metrics.')}
''', kw=['inventory', 'heat map', 'quick win', 'quarterly goals', 'measure again'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>CISA ZTMM 2.0 (Apr 2023)</b>: Identity, Devices, Networks, Applications and Workloads, Data, plus Visibility and Analytics, Automation and Orchestration, Governance.',
    '<b>Stages</b>: Traditional, Initial, Advanced, Optimal.',
    '<b>NIST approaches</b>: enhanced identity governance, micro segmentation, software defined perimeter. SP 1800-35 (Jun 2025): 19 builds, 24 vendors.',
    '<b>DoD (Nov 2022)</b>: seven pillars, 45 capabilities, 152 activities, target level by fiscal year 2027, advanced by 2032.',
    '<b>Use it</b>: inventory, score, choose, build, measure.'],
    'Foundations 2.2: the cryptography identity needs.')}
{files('Two tasks: name a stage and find the weakest pillar.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'How many pillars does the CISA model have?', ['3', '5', '7', '10'], 1, 'Identity, Devices, Networks, Apps, Data.', 'Plus three cross-cutting abilities.')
K.quiz('e', 'Which stage comes after Initial in CISA ZTMM 2.0?', ['Traditional', 'Advanced', 'Optimal', 'Basic'], 1, 'Traditional, Initial, Advanced, Optimal.', 'Initial was added in version 2.0.')
K.quiz('e', 'Which is a cross-cutting ability in the CISA model?', ['Passwords', 'Visibility and Analytics', 'Printers', 'Email'], 1, 'It runs across all pillars.', 'The others are Automation and Orchestration, and Governance.')
K.quiz('m', 'A software defined perimeter', ['Shows all apps to everyone', 'Hides apps until user and device are verified', 'Is a firewall brand', 'Removes identity'], 1, 'Hidden until checked.', 'ZTNA products often work this way.')
K.quiz('m', 'NIST SP 1800-35 contains', ['A password list', '19 example zero trust builds with 24 vendors', 'Only theory', 'One vendor'], 1, 'Practice guide.', 'Final in June 2025.')
K.quiz('m', 'The DoD strategy asks for target level by', ['2024', 'Fiscal year 2027', '2040', 'Never'], 1, 'Target level.', 'Advanced level follows by 2032.')
K.quiz('m', 'Why start with the weakest or riskiest pillar?', ['It is cheapest always', 'The weakest area often limits the whole programme and lowers the most risk', 'Rules say so', 'It is random'], 1, 'Weak links.', 'Attackers use the weakest path.')
K.quiz('h', 'Enhanced identity governance means', ['Only network rules', 'Access decided mainly by identity, roles and policy', 'No identity', 'Physical guards'], 1, 'Identity first.', 'It pairs with the other two approaches.')
K.quiz('h', 'A team scores Advanced in Identity and Traditional in Data. What is a good next goal?', ['Do nothing', 'Label and inventory sensitive data so access can depend on it', 'Buy more MFA', 'Remove Identity work'], 1, 'Lowest pillar.', 'Data labels feed policy decisions.')
K.quiz('h', 'Which NIST document covers zero trust for cloud native apps across many places?', ['SP 800-207A', 'SP 800-63B', 'SP 800-61', 'SP 800-30'], 0, 'September 2023.', 'It covers service mesh and multi cloud.')
K.quiz('x', 'Interview: a bank asks you to measure its zero trust maturity in two weeks. Plan it.', ['Buy a tool', 'Use CISA ZTMM 2.0: interview owners of each pillar, gather evidence such as MFA coverage and device inventory, score each pillar and cross-cutting ability, show a heat map, pick two goals that cut the most risk, and agree a re-score date', 'Run a penetration test only', 'Ask the CEO'], 1, 'Evidence plus scores.', 'Evidence beats opinions in assessments.')

K.calc('e', 'CISA has 5 pillars and 3 cross-cutting abilities. How many areas in total?', '8', 'Add.', ['5 pillars.', '+ 3 abilities.', eq('8 areas')], check=8)
K.calc('e', 'There are 4 stages, numbered 0 to 3. What number is Advanced?', '2', 'Traditional is 0.', ['Traditional 0, Initial 1.', 'Advanced 2, Optimal 3.', eq('2')], check=2)
K.calc('m', 'Scores are 2, 1, 0, 1, 0. What is the average stage?', '0.8', 'Sum over count.', ['Sum = 4.', '4 / 5.', eq('0.8')], check=0.8)
K.calc('m', 'A department has finished 76 of the 152 DoD activities. What percent is that?', '50', 'Divide.', ['76 / 152.', '= 0.5.', eq('50 percent')], check=50)
K.calc('h', 'Five pillars each can score up to 3. A team has 6 points. What percent of the maximum?', '40', 'Points over max.', ['Max = 5 &times; 3 = 15.', '6 / 15 = 0.4.', eq('40 percent')], check=40)
K.calc('h', 'A team raises one pillar by one stage each quarter. Starting at 4 points of 15, how many quarters to reach 15?', '11', 'Points needed.', ['15 - 4 = 11 points.', 'One point per quarter.', eq('11 quarters')], check=11)

K.assign('stage', 'e', 'Name the stage',
         '<p>Write <code>stage(n)</code> that returns the CISA stage name for 0, 1, 2 or 3, and "unknown" for anything else.</p>',
         '''
def stage(n):
    # your code here
    pass
''', [('stage(0)', 'Traditional'), ('stage(1)', 'Initial'), ('stage(2)', 'Advanced'), ('stage(3)', 'Optimal'), ('stage(9)', 'unknown')],
         '''
def stage(n):
    names = ["Traditional", "Initial", "Advanced", "Optimal"]
    return names[n] if 0 <= n < len(names) else "unknown"
''', 'A list indexed by n, with a range check.', '<p>Turning scores into names makes reports readable.</p>')
K.assign('weak', 'm', 'Find the weakest pillars',
         '<p>Write <code>weakest(scores)</code>. scores maps pillar names to numbers. Return a sorted list of every pillar with the lowest score. Return an empty list for an empty dict.</p>',
         '''
def weakest(scores):
    # your code here
    pass
''', [('weakest({"Identity": 2, "Data": 0, "Devices": 0})', ['Data', 'Devices']), ('weakest({"Identity": 1})', ['Identity']), ('weakest({})', [])],
         '''
def weakest(scores):
    if not scores:
        return []
    low = min(scores.values())
    return sorted(p for p, v in scores.items() if v == low)
''', 'Find the minimum, then collect ties.', '<p>Ties matter: two weak pillars may need work in the same quarter.</p>')

K.must('CISA ZTMM 2.0', 'April 2023. Pillars: Identity, Devices, Networks, Applications and Workloads, Data. Cross-cutting: Visibility and Analytics, Automation and Orchestration, Governance.')
K.must('Four stages', 'Traditional, Initial (new in 2.0), Advanced, Optimal.')
K.must('NIST approaches', 'Enhanced identity governance, micro segmentation, software defined perimeter. SP 800-207A (Sep 2023) for cloud native. SP 1800-35 (Jun 2025): 19 builds, 24 vendors.')
K.must('DoD strategy', 'November 2022. Seven pillars, 45 capabilities, 152 activities. Target level by fiscal year 2027, advanced level by 2032.')
K.must('Using a model', 'Inventory, score with evidence, choose the riskiest gap with a visible win, build, measure again.')

T = K.topic(
    slug='zt-models', topic='zt-models', step=(2, 'Maps and building blocks', 'zt-f2', 'The zero trust maps teams use, and the cryptography that makes identity safe.', 'Foundations'),
    title='Zero trust models: the CISA maturity model, NIST builds and the DoD strategy', short='Zero trust models', badge='2.1', minutes=45,
    lead='The five pillars and four stages of the CISA Zero Trust Maturity Model 2.0, the NIST approaches and the 19 builds of SP 1800-35, the DoD strategy, and how to score a real company.',
    desc='CISA Zero Trust Maturity Model, ZTMM 2.0, five pillars, Traditional Initial Advanced Optimal, NIST SP 1800-35, SP 800-207A, enhanced identity governance, micro segmentation, software defined perimeter, DoD Zero Trust Strategy',
    summary='CISA pillars and stages, NIST approaches and builds, the DoD strategy and scoring.',
    keywords=['CISA ZTMM', 'pillars', 'maturity', 'SP 1800-35', 'DoD'],
    recap='<p>Score each pillar honestly, fix the riskiest gap first, and measure again. The map keeps a big journey in order.</p>',
    added='2026-12-07')
