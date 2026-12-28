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
<h3>A mountain without a path</h3>
<p>You stand at the foot of a mountain, and somebody says: &ldquo;Go up there.&rdquo; You see rocks, forest and clouds. Where do you begin? After an hour you turn round, not because the mountain is too high, but because you do not know whether you have made any progress.</p>
<p>With a marked path it is different. There are signs: hut 1, forty minutes. Hut 2, two hours. You always know where you are, what comes next and how far you have come. The mountain has not become lower. But now you go.</p>
<p>&ldquo;Introduce zero trust&rdquo; is such a mountain. Every team that begins without a map does the same thing: it buys the tool that somebody recently saw at a trade fair. After a year there are three new tools, and nobody can tell the management whether the company has become safer.</p>
<p>This is why authorities and standards bodies have drawn maps. They divide the mountain into areas and each area into stages. The areas are called pillars, and the stages are called maturity levels.</p>
{wwh('A zero trust model splits the work into pillars and stages, so a team can measure where it is and what comes next.',
     'Without a map, teams buy tools at random and cannot show progress.',
     'Score each pillar, pick the weakest or riskiest one, plan the next stage, repeat every few months.')}
{scene('learning to swim', '<p>A swimming school has levels: first you float, then you kick, then you swim one length, then you dive. Each skill has its own level. You might be great at kicking but still scared of diving. A maturity model is the same: you may be advanced at identity but still traditional at data.</p>')}
<h3>What such a map can do and what it cannot</h3>
<p>A maturity model gives you a common language. When the network team says &ldquo;we are at Initial&rdquo;, then the security team knows what this means. It shows gaps that nobody likes to talk about. And it makes progress visible, which is important when money is needed again next year.</p>
<p>But it does not tell you what you should do first. A model treats all areas equally. Your company does not. A hospital with patient records has other worries than a maker of screws. The model shows where you are standing. Where you have to go first depends on what could hurt you the most.</p>
''', kw=['maturity model', 'pillars', 'stages', 'roadmap', 'measure progress'])

K.lesson('cisa', 'The CISA Zero Trust Maturity Model 2.0', f'''
<h3>Five pillars and a roof</h3>
<p>The map that is used the most comes from CISA, the American agency for cyber security. The second version was published in April 2023. It is free, has about thirty pages and is easy to read.</p>
<p>Imagine a small temple with five pillars. If one of them is shorter than the others, the roof is crooked, no matter how beautiful the other four are.</p>
<p>The first pillar is identity: who is asking, and how well has it been proved. The second is devices: from what are they asking, and is it healthy. The third is networks: how does the traffic get from one place to another. The fourth is applications and workloads: the programs themselves, with everything that runs behind them. The fifth is data: what is all this about, how sensitive is it, and is it protected.</p>
<p>Three abilities run across all five, like the beams in the roof. Visibility and analytics means that you see what is happening. Automation and orchestration means that reactions do not have to wait for a person. Governance means that there are rules, that somebody is responsible for them, and that they are kept.</p>
<h3>Four stages, told through one door</h3>
<p>The stages are called Traditional, Initial, Advanced and Optimal. Let us look at them by means of a single question: what happens when somebody leaves the company?</p>
<p>Traditional: the personnel department sends an e-mail to the IT department. If the colleague there is on holiday, the account stays open for two weeks. Of the eleven accounts three are forgotten.</p>
<p>Initial: there is a list in the system. When a person leaves, the main account is closed automatically in the night. For the others somebody has to tick off a list.</p>
<p>Advanced: all important apps are connected to one identity provider. If the main account is closed, all of them close within minutes. Each month a program looks for accounts without an owner.</p>
<p>Optimal: nobody has permanent rights to anything important. Rights are granted for an hour when they are needed. If the last working day ends at 5 p.m., then at 5 p.m. nothing works any more, and running sessions are ended at the same moment.</p>
<p>You see that it is not a matter of more and more expensive tools. What grows is something else: less has to be done by hand, less is permanent, and the areas talk to each other.</p>
{table(['Pillar', 'Traditional looks like', 'Optimal looks like'], [
    ['Identity', 'Passwords, some MFA, manual accounts', 'Phishing resistant MFA everywhere, continuous risk checks, automated lifecycle'],
    ['Devices', 'Little knowledge of what devices exist', 'Every device known, checked for health before and during access'],
    ['Networks', 'Large flat networks, trust by IP address', 'Micro perimeters around apps, all traffic encrypted'],
    ['Applications and Workloads', 'Apps reached over VPN, checked once', 'Every app behind continuous authorisation, secure software practices'],
    ['Data', 'Data not labelled or inventoried', 'Data labelled, encrypted and access decided per request']])}
{note('The four stages in order: Traditional, Initial, Advanced, Optimal. Initial was added in version 2.0 so teams could see a first small win.', 'exam')}
<h3>Give marks yourself</h3>
{viz('ztmm')}
<p>In the animation you give each pillar a stage. In the given example identity is at Advanced, devices and applications are at Initial, and networks and data are at Traditional. As numbers from 0 to 3 this is 2, 1, 0, 1 and 0. The sum is 4, divided by 5 that is an average of 0.8.</p>
<p>Now raise identity to Optimal. The average rises to 1.0, and that looks like progress. But the last sentence of the animation still says the same thing: the weakest are networks and data. An attacker does not take the average. They take the weakest path. So an average is something nice for a slide and no good for a decision.</p>
{run('weakest')}
<p>The program does the same with another company. The average is 1.2, and its advice is to start with data. It chooses the pillar with the lowest value. In real life you would ask one more question before that: what happens if this pillar fails? If data has the lowest value, but your data is a list of opening hours, then begin somewhere else.</p>
''', kw=['CISA', 'ZTMM', 'Zero Trust Maturity Model', 'five pillars', 'Traditional Initial Advanced Optimal', 'cross-cutting capabilities'])

K.lesson('nist', 'NIST: approaches and real builds', f'''
<h3>Three ways of building a safe house</h3>
<p>Three neighbours want to protect their houses. The first relies on people: everyone who comes in gets a personal badge, and the badge decides which doors open. The second relies on doors: every room gets its own door with its own lock. The third relies on hiding: from the street you do not see a house at all. Only somebody who has called beforehand and proved who they are is led to it along a covered path.</p>
<p>NIST describes three approaches in SP 800-207 which correspond to these neighbours.</p>
<p>Enhanced identity governance is the first. The identity and the rights attached to it are at the centre. This is the most common entry point, because most companies have an identity provider anyway. It fits well where nearly all apps are in the cloud.</p>
<p>Micro segmentation is the second. The network is cut into very small areas, sometimes down to a single server, and in front of each is a gate. This fits data centres where many servers talk to one another. An attacker who has taken over one of them does not get to the next.</p>
<p>The software defined perimeter is the third. An app does not answer at all when a stranger knocks. It does not even say &ldquo;no&rdquo;. Only after the person and the device have been checked is a private path built, to this one app and to no other. In products this is mostly called ZTNA, and it has a chapter of its own.</p>
{table(['Approach', 'Main idea', 'Typical tools'], [
    ['Enhanced identity governance', 'Decide access mainly from identity, roles and policy', 'IdP, conditional access, governance tools'],
    ['Micro segmentation', 'Small zones with a gate in front of each', 'Host firewalls, service mesh, cloud security groups'],
    ['Software defined perimeter', 'Apps stay hidden until user and device are verified', 'ZTNA brokers and connectors']])}
<p>In practice the three are combined. Whoever begins with identity usually adds a path of the third kind for remote access, and the second for the data centre.</p>
<h3>Nineteen houses to look at</h3>
<p>A definition is good. A finished example is better. The competence centre of NIST therefore invited manufacturers and really built zero trust. The result is SP 1800-35 of June 2025: 19 complete setups with products from 24 companies, with descriptions of how the parts were connected and what each can do.</p>
<p>If you are to plan something like this one day, do not begin with a blank sheet of paper. Look for the setup among the 19 that resembles your company the most, and read what was difficult about it. The document also shows which requirements of other well-known rule books are met by it. This saves a great deal of work if an auditor comes.</p>
{std([
    ['NIST SP 800-207', 'Aug 2020', 'Definitions, tenets, logical parts, three approaches'],
    ['NIST SP 800-207A', 'Sep 2023', 'Zero trust for cloud native apps across many locations'],
    ['NIST SP 1800-35', 'Jun 2025', '19 example builds with 24 vendors, mapped to CSF and SP 800-53'],
    ['CISA ZTMM 2.0', 'Apr 2023', 'Five pillars, three cross-cutting abilities, four stages'],
    ['DoD Zero Trust Strategy', 'Nov 2022', 'Seven pillars, 45 capabilities, 152 activities, target level by fiscal year 2027']])}
''', kw=['NIST SP 800-207', 'enhanced identity governance', 'micro segmentation', 'software defined perimeter', 'SP 1800-35', 'SP 800-207A', 'NCCoE'])

K.lesson('dod', 'The Department of Defense strategy and others', f'''
<h3>The strictest customer in the world</h3>
<p>If you want to know how far the idea can be taken, look at the American Department of Defense. In November 2022 it published a strategy for several million people and devices. It has seven pillars. Compared with CISA, automation and visibility are pillars of their own there and not beams that run across the others.</p>
<p>What is special about it is the precision. The strategy names 45 capabilities and breaks them down into 152 individual activities. Some of these belong to the target level, the rest to the advanced level. The target level is to be reached by the end of the fiscal year 2027, the advanced level by 2032.</p>
<p>Such a list has an advantage. &ldquo;Improve identity&rdquo; can be postponed for ever. &ldquo;Every administrator uses a login resistant to phishing&rdquo; has either been done or it has not. You can use this trick in a small company as well. Turn every wish into a sentence to which one can answer yes or no.</p>
<h3>Which map for whom</h3>
{table(['Model', 'Pillars', 'Best for'], [
    ['CISA ZTMM 2.0', 'Identity, Devices, Networks, Applications and Workloads, Data (+3 cross-cutting)', 'Any organisation, simple self assessment'],
    ['DoD Zero Trust Strategy', 'User, Device, App and Workload, Data, Network, Automation, Visibility', 'Large, high security organisations'],
    ['NIST SP 800-207 and 1800-35', 'Logical parts and approaches rather than pillars', 'Architects designing the build'],
    ['UK NCSC principles', 'Ten design principles', 'Teams that want plain design rules']])}
<p>The British NCSC takes yet another way and formulates ten principles in place of stages, such as &ldquo;know your architecture&rdquo; and &ldquo;do not trust any network, including your own&rdquo;. These are good to hang on the wall when a team is designing something new.</p>
<p>Do not spend weeks choosing the right model. All of them describe the same mountain from different sides. If you have no particular obligation, take CISA. If your customer is an authority, take the one that it uses. Changing later is easy, because most answers can be carried over.</p>
<h3>Turning answers into points</h3>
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
<p>The program translates the stages into points from 0 to 3 and adds them up. Identity is Advanced and gets 2, devices and applications are Initial and get 1 each, networks and data are Traditional and get 0. This is 4 of 15 points, and 4 ÷ 15 = 0.27, so 27 percent. At the end it names all the pillars with the lowest value and not only one, since here there are two.</p>
<p>27 percent sounds bad. Do not be discouraged by this. When companies assess themselves honestly for the first time, most of them end up somewhere between Traditional and Initial. If somebody gets 80 percent on their first attempt, then the questions were probably answered by a person who wanted to make a good impression.</p>
''', kw=['DoD Zero Trust Strategy', 'seven pillars', '152 activities', 'target level', 'fiscal year 2027', 'UK NCSC', 'self assessment'])

K.lesson('use', 'Using a model without getting lost', f'''
<h3>Honest answers need the right people</h3>
<p>The most common mistake is that one person fills in the whole assessment at their desk. They know what is written in the guidelines. They do not know what really happens. &ldquo;Do all employees have a second factor?&rdquo; On paper yes. Then you ask the person who looks after the shop floor, and they say: &ldquo;Except for the forty computers in the warehouse, because people wear gloves there.&rdquo;</p>
<p>So invite the people who do the work. Ask for evidence and not for opinions: not &ldquo;do we encrypt our laptops?&rdquo; but &ldquo;show me the list of the laptops with and without encryption&rdquo;. If there is no list, this is an answer too. The first gap is then that you do not know.</p>
{table(['Step', 'What to do', 'Output'], [
    ['1. Inventory', 'List identities, devices, apps and important data', 'A list you trust'],
    ['2. Score', 'Rate each pillar with its owners', 'A heat map of stages'],
    ['3. Choose', 'Pick the riskiest gap with a visible win', 'One or two goals per quarter'],
    ['4. Build', 'Change policy and tools for those goals', 'New controls in place'],
    ['5. Measure', 'Score again and report', 'Progress leaders can see']])}
<h3>One round through the circle</h3>
<p>Let us follow a company with 400 employees. In January it makes the inventory and finds 1,130 accounts, although it has only 400 people. 200 belong to programs, and for 90 nobody knows whose they are. The list alone was worth the work.</p>
<p>In February it gives marks. Identity Initial, devices Traditional, networks Initial, applications Initial, data Traditional.</p>
<p>In March it chooses. Data and devices are the lowest. But when the group asks which failure would hurt the most, everyone says the same: if somebody takes over the account of an administrator. There are 14 of these, and 9 use only a password. So the first goal is: by the end of June all 14 log in with a passkey, and none of them uses this account for reading e-mails.</p>
<p>This goal is small, everyone can understand it, and it can be checked. In July there are 14 of 14. In the presentation to the management there is one sentence and one number, and the money for the next step, the devices, is approved within ten minutes.</p>
<p>After that the circle begins again.</p>
<h3>Say what you are not doing</h3>
<p>A list of what you are deliberately not doing yet is just as useful as a plan. &ldquo;We are not touching the old machines in the factory this year. They remain in a network of their own, and the person responsible is Ms Rao. We will look at it again in January.&rdquo; With this everyone knows that it was not forgotten. And if somebody asks in the summer why the machines have no second factor, there is an answer.</p>
<p>A wrong belief: the goal is Optimal in all five pillars. For most organisations it is not. The last step is expensive, and what it protects may not be worth it. A school does not have to be protected like a ministry of defence. Decide for each pillar which stage is enough for you, and be satisfied when you reach it.</p>
{ladder(
    '<p>Pillars are areas, stages are how good you are in each area.</p>',
    '<p>The five CISA pillars, three cross-cutting abilities and four stages.</p>',
    '<p>Scoring a real company, picking goals, mapping to NIST approaches and SP 1800-35 builds.</p>',
    '<p>Running a multi year programme, matching DoD activities, reporting maturity to boards and regulators.</p>')}
{grow('Name the five pillars.', 'Score one company.', 'Run a zero trust programme.')}
{see('zero-trust', 'zt-roadmap', 'The zero trust roadmap', 'The chapter that turns scores into a phased plan with metrics.')}
''', kw=['inventory', 'heat map', 'quick win', 'quarterly goals', 'measure again'])

K.lesson('recap', 'Chapter summary', f'''
<p>A maturity model divides the way to zero trust into pillars and stages, so that you know where you are. CISA has five pillars with three abilities running across them and four stages from Traditional to Optimal. NIST describes three ways of building it and has tried out 19 of them. The Department of Defense has 152 activities that can be ticked off. Give marks together with the people who do the work, choose one goal by what would hurt the most, and measure again. An average hides the weakest pillar, and Optimal everywhere is not necessary.</p>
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
