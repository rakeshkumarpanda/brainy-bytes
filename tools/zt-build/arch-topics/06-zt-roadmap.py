# Practice 3.2: the zero trust roadmap. Checked against the NSTAC Report to the President on Zero Trust and Trusted
# Identity Management (17 October 2022, five step process: protect surface, transaction flows, architecture, policy,
# monitor and maintain), CISA Zero Trust Maturity Model 2.0 (April 2023: Traditional, Initial, Advanced, Optimal),
# DoD Zero Trust Strategy (November 2022: 7 pillars, 45 capabilities, 152 activities, target level by FY2027), NIST SP
# 1800-35 (final, June 2025: 19 example builds with 24 industry collaborators, "every ZTA is a custom build"), and the
# Change Healthcare attack (February 2024: stolen credentials on a Citrix remote access portal without MFA, testimony
# by the UnitedHealth Group CEO to the US Senate on 1 May 2024). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, controls, detect

chapter('zt-roadmap')
K = Kit()

K.code('backlog', r'''
# Rank a zero trust backlog by risk removed per week of effort
backlog = [
    ("Phishing resistant MFA for admins", 30, 3),
    ("Remove remote access without MFA", 25, 2),
    ("Device compliance in sign in policy", 15, 6),
    ("Micro-segment the data centre", 15, 20),
    ("Label sensitive files", 10, 10),
]
ranked = sorted(backlog, key=lambda item: item[1] / item[2], reverse=True)
week = 0
for name, risk, weeks in ranked:
    week += weeks
    print(f"{risk / weeks:5.1f} per week  done by week {week:2}  {name}")
''')

K.lesson('why', 'Why a roadmap and not a product', f'''
<h3>Moving house</h3>
<p>You are moving into a new flat. Nobody carries everything over at once on a single evening. You make a list. First the documents and the jewellery go into a box that you carry yourself. Then the kitchen, because you want to eat tomorrow. The box with the old holiday photographs can wait. And at the end you go through the old flat once more and open every cupboard, because there is always something left lying in one.</p>
{scene('the house move', '<p>Moving house takes weeks. You pack the fragile and valuable things first, label every box and keep a list. Nobody moves the sofa before deciding where it goes. A zero trust roadmap is the same: a list, a sensible order, and the most valuable things protected first.</p>')}
<p>Zero trust is such a move. No manufacturer can sell it to you in a box, even if this is written on the box. It consists of many changes over several years, and the most important question is the one about the order.</p>
<h3>The forgotten cupboard</h3>
{case('Change Healthcare', 'February 2024, US Senate hearing 1 May 2024', 'Stolen credentials on a Citrix remote access portal without MFA, then movement inside, data theft and ransomware across the US healthcare payment system.', 'Inventory every entry point, put phishing resistant MFA on all remote access first, and check acquired companies before connecting them.')}
<p>Look at how unevenly things are distributed here. On one side is one of the largest companies in American healthcare, with a large security department and most certainly many good measures. On the other is one single page for remote access, without a second factor. The attackers did not have to be stronger than the security department. They had to find this one page.</p>
<p>The page came from a company that had been bought not long before. This is typical. The forgotten corners rarely lie in the middle of the house. They are the branch in another country, the company that was taken over, the test environment, the access for a service provider who has not been here for two years.</p>
{risk('Everything that sits behind the weakest entry point you have not yet covered.')}
<p>Two conclusions follow from this, and they pull in different directions. You must have an overview of everything, or else you will overlook the one page. And you cannot do everything at once, so you must choose. A roadmap is the tool for both. It is a list of all doors, sorted by what would happen if they were open.</p>
<p>It also has a human benefit. Whoever is responsible for security in a company without a roadmap is always behind. Every day something burns somewhere, and in the evening nobody knows whether things have got better. With a roadmap you can say: &ldquo;We are here. This is next. And this gap we know about, and it will be closed in May.&rdquo;</p>
''', kw=['zero trust roadmap', 'journey', 'Change Healthcare', 'Citrix', 'no MFA', 'entry points', 'prioritise'])

K.lesson('steps', 'The five step method', f'''
<h3>Begin with one drawer</h3>
<p>If you want to tidy up a completely untidy flat, do not begin &ldquo;with the flat&rdquo;. You begin with one drawer. After half an hour it is finished, and you know how it is done.</p>
<p>John Kindervag, who coined the term zero trust, suggests the same. He turns a well-known expression round. Usually one talks about the attack surface, everything that could be attacked. It is endless and grows every day. He talks about the protect surface: one small thing that is really valuable. The payroll with its data. It is so small that one can understand it completely.</p>
{flow('One protect surface at a time', [
    ('Team', 'Protect surface', '1. Choose one valuable thing, such as payroll'),
    ('Team', 'Flows', '2. Map who and what talks to it, and how'),
    ('Team', 'Architecture', '3. Put an enforcement point right in front of it'),
    ('Team', 'Policy', '4. Write who, what, when, where, why and how'),
    ('Team', 'Monitoring', '5. Watch, learn, tune, then pick the next surface')])}
<h3>The five steps with the payroll</h3>
<p>First: choose. We take the payroll.</p>
<p>Second: find out who talks to it. This is detective work. The personnel department opens it in the browser, eleven people. A nightly job sends the payments to the bank. The time recording delivers the hours. And then something turns up that nobody knew about: a report that somebody set up in 2020 fetches all salaries every Monday and puts them in a shared folder. Almost every such investigation finds something of this kind.</p>
<p>Third: put a guard in front of it, as close as possible. Not at the edge of the entire network but directly in front of the payroll.</p>
<p>Fourth: write the rules in words before anybody clicks on anything. Who: the eleven people in the personnel department. What: the payroll. When: on working days. From where: with a managed device. Why: to pay the salaries. How: with a passkey. Such a sentence can be read by the head of the personnel department, and they will say: &ldquo;Not in December, then we work at weekends too.&rdquo; You would not have learned this from a setting.</p>
<p>Fifth: watch. In the first weeks something will be blocked that should have worked. Improve it. And then take the next drawer.</p>
<h3>Which drawer first</h3>
{run('backlog')}
<p>The program has five plans. For each somebody has estimated how much risk it takes away and how many weeks it takes. It divides one by the other. Removing remote access without a second factor: 25 divided by 2, that is 12.5 per week. Second factor for administrators: 30 divided by 3, that is 10. Dividing up the data centre: 15 divided by 20, that is less than 1.</p>
<p>Interesting is what this does to the order. The measure with the greatest effect, 30, comes second and not first, because the other one is finished faster. After five weeks both are done, and 55 of the 95 points in this list have been achieved. For the remaining 40 one needs 36 more weeks. This is true almost everywhere: the beginning brings the most.</p>
{note('Ranking by risk per week is only a starting point. Some cheap items, such as an inventory, unlock everything after them, so they go first anyway.', 'tip')}
<p>The figures are estimates, of course. Do not argue about whether it is 25 or 28. Whether something is worth 25 or 5 is what matters, and about that a group is usually in agreement within ten minutes.</p>
<h3>What turns up in the detective work</h3>
<p>In the second step you write down who speaks to the payroll. Here is what such a list might look like after two weeks. Eleven people from the personnel department, expected. The bank, expected. The time recording, expected. A report in a shared folder, unknown, readable by 60 people. The account of a consultant whose contract ended in 2024. A test system that receives a copy of the real data every night. And a printer that prints payslips and keeps the last 200 in its memory.</p>
<p>Four of the seven were not known. None of them would have been stopped by a better firewall. The report is deleted, the consultant&rsquo;s account is closed, the test system gets invented data, and the memory of the printer is switched off. All this happens before the third step has even begun, and it has probably brought more than everything that comes after.</p>
<p>So do not hurry in this step. If somebody says, &ldquo;We know our systems&rdquo;, do it all the same.</p>
''', kw=['NSTAC', 'five step', 'protect surface', 'transaction flows', 'Kipling method', 'Kindervag', 'backlog ranking'])

K.lesson('phases', 'A phased plan with quick wins', f'''
<h3>Three waves</h3>
<p>After the choice of the first drawers a picture of the whole is still needed. In practice three waves have proved themselves.</p>
{table(['Wave', 'Typical goals', 'Proof it worked'], [
    ['0 to 90 days', 'Inventory, phishing resistant MFA for admins and remote access, block legacy sign in', 'Percent of admins and remote paths covered'],
    ['3 to 12 months', 'Device compliance in policy, SSO and ZTNA for top apps, just in time admin, workload identity', 'Percent of apps behind SSO, VPN users moved'],
    ['1 to 3 years', 'Segmentation, data labels, continuous evaluation, automated response', 'Maturity stage per pillar, mean time to contain']])}
<p>The first wave takes 90 days and consists of things that one can do with what is already there. Find all the entrances. Second factor for administrators and for everything that can be reached from outside. Switch off the old ways of logging in that know only a password. It is not elegant, and it is not new. But if you go back to the cases in this course, most of them would have ended here.</p>
<p>The second wave takes up to a year and changes how people work: one login for all important programs, healthy devices as a condition, administrators only for a limited time. Here you need the cooperation of the departments.</p>
<p>The third wave goes on for years: dividing up networks, labelling data, continuous checks. This is where most brochures begin. Do not be led astray. Whoever starts by dividing up the data centre while there is still a login without a second factor is building a wall beside an open door.</p>
<h3>Why the order matters even if the end is the same</h3>
{viz('ztroad')}
<p>The animation makes a surprising calculation. Each quarter one area is improved by one step. If you begin with the network, the risk goes from 83 to 80, then 67, 60 and at last 55.</p>
<p>Now begin with identity. At the end of the year it says 55 again. So it does not matter? Look at the second number, the risk that you have carried over the year. If you begin with the network, it is 80 + 67 + 60 + 55 = 262. With identity first it is smaller, because the large step comes at the beginning and not only in the second quarter. For three months longer you live more safely.</p>
<p>It is as if you had to repair the roof and paint the fence. In the end both are done in either case. But if it rains in between, it matters what you did first.</p>
<h3>Three numbers for the management</h3>
{poly('cover', 'Three numbers a board understands', py=r"""
admins, admins_fido = 120, 102
apps, apps_sso = 340, 221
devices, managed = 4800, 4416

def pct(part, whole):
    return round(100 * part / whole)

print("admins with phishing resistant MFA:", pct(admins_fido, admins), "percent")
print("apps behind single sign on       :", pct(apps_sso, apps), "percent")
print("devices managed and healthy      :", pct(managed, devices), "percent")
""", js=r"""
const [admins, adminsFido] = [120, 102];
const [apps, appsSso] = [340, 221];
const [devices, managed] = [4800, 4416];

function pct(part, whole) {
  return Math.round(100 * part / whole);
}

console.log("admins with phishing resistant MFA:", pct(adminsFido, admins), "percent");
console.log("apps behind single sign on       :", pct(appsSso, apps), "percent");
console.log("devices managed and healthy      :", pct(managed, devices), "percent");
""", ts=r"""
const [admins, adminsFido]: [number, number] = [120, 102];
const [apps, appsSso]: [number, number] = [340, 221];
const [devices, managed]: [number, number] = [4800, 4416];

function pct(part: number, whole: number): number {
  return Math.round(100 * part / whole);
}

console.log("admins with phishing resistant MFA:", pct(adminsFido, admins), "percent");
console.log("apps behind single sign on       :", pct(appsSso, apps), "percent");
console.log("devices managed and healthy      :", pct(managed, devices), "percent");
""")}
<p>The program calculates 85, 65 and 92 percent. A management does not want to hear any abbreviations. It wants to know: are we getting better? Three such numbers, every quarter, in the same order, answer this. Two of them are almost at the goal, and one, the programs behind the common login, shows where the work of the next months lies.</p>
<p>Be honest with the denominator. 102 of 120 administrators is only right if you really know that there are 120. When you find forgotten ones, the percentage goes down although you have done something good. Explain this in advance. A number that also goes down sometimes is believed.</p>
''', kw=['phased plan', 'quick wins', '90 days', 'legacy authentication', 'SSO coverage', 'metrics', 'board reporting'])

K.lesson('people', 'People, budgets and the usual traps', f'''
<h3>The new lock and the old habit</h3>
<p>You put an excellent new lock on the front door. It takes three seconds longer to open. After a week there is a stone in the door so that it does not shut. The lock is not the problem. Nobody asked the people who go in and out forty times a day.</p>
<p>Most programmes do not fail because of the technology. They fail because of stones in the door.</p>
{controls([
    ['Executive sponsor', 'Clears blockers and funds the waves', 'Board or leadership team'],
    ['Pilot groups', 'Try each change on a willing team first', 'IT and one business unit'],
    ['Exceptions with an end date', 'Every gap has an owner and a deadline', 'Risk register'],
    ['Quarterly scorecard', 'Coverage numbers and maturity per pillar', 'Security and leadership reports'],
    ['Help desk ready', 'Scripts and safe recovery before rollout', 'Service desk']])}
<p>The first line is not a formality. At some point the head of the sales department will say: &ldquo;My people cannot work like this, please switch it off.&rdquo; If then somebody at the very top says, &ldquo;We decided this together, how can we make it easier for you?&rdquo;, it continues. If nobody does, it is switched off, and next week the next one comes.</p>
<p>With the pilot group choose people who are friendly but honest. And choose one team that works quite differently from the IT department, such as the warehouse. If it works there, with gloves and a shared computer, then it will work anywhere.</p>
<h3>An exception is a loan</h3>
<p>There will be exceptions. The machine from 2006 cannot do a second factor, and it costs two million. This is all right, as long as you treat the exception like a loan. Somebody has signed for it. There is a date on which it is due. And until then there is something that reduces the risk, for example that the machine can be reached only from a single computer.</p>
<p>An exception without a date is not a loan. It is a gift to the attacker.</p>
{table(['Trap', 'What it looks like', 'Better move'], [
    ['Tool first', 'Buying a product before knowing the protect surfaces', 'Inventory and the five steps first'],
    ['Big bang', 'Switching everything on for everyone in one weekend', 'Pilot, then waves'],
    ['Forgotten corners', 'An old portal, a test tenant, an acquired company', 'Entry point inventory, attack surface scans'],
    ['Exceptions forever', 'Temporary gaps that never close', 'End dates and quarterly review'],
    ['No numbers', 'Progress nobody can see', 'Three coverage numbers and a stage per pillar']])}
<h3>Copying is allowed, but not blindly</h3>
<p>NIST built 19 example solutions together with 24 companies and published all of it in June 2025, with instructions. It is free, and it is one of the best sources for the question &ldquo;What does this look like in reality?&rdquo;. The most important sentence in it is that each one turned out differently. So do not look for the one that you can copy. Look for the parts that resemble your situation.</p>
<p>And be patient. The US Department of Defense set itself a goal in 2022 for 2027, with 152 individual activities. That is an organisation with an enormous budget. If your company with 300 people is not finished after a year, you have not failed. Decisive is that in this year the worst doors have been closed.</p>
{see('zero-trust', 'zt-models', 'Zero trust models', 'CISA, NIST and DoD in detail.')}
<h3>The letter to the staff</h3>
<p>Most people hear about such a programme for the first time through an e-mail with the subject &ldquo;New security policy&rdquo;. It is written in such a way that nobody wants to read it. Here is a better one, in five sentences.</p>
<p>&ldquo;From 3 March you will log in with your fingerprint or a PIN and no longer with a password. This is quicker, and it protects you against false login pages, for which 14 of us fell last year. Setting it up takes three minutes, and here is a film of two minutes. If something does not work, Meera and Dev are sitting in the canteen all week from 9 to 11. If you do not have a smartphone or do not want to use yours, tell us, and you will get a small key for your key ring.&rdquo;</p>
<p>What is in it? A date, a benefit for the reader, a true reason, help from people with names, and a way out. What is not in it? The word zero trust.</p>
''', kw=['executive sponsor', 'pilot', 'change management', 'exceptions', 'scorecard', 'NIST SP 1800-35', 'DoD zero trust strategy', 'FY2027'])

K.lesson('recap', 'Chapter summary', f'''
<p>Zero trust is a move and not a product, and Change Healthcare shows what a single forgotten door costs. Choose a small valuable thing, find out who speaks to it, put a guard directly in front, write the rules in words, and watch. Sort by risk removed per week. In the first 90 days come the overview and the second factor, then devices, programs and administrators, and only then networks and data. The order decides how long you live with the greatest risk. Support from the top, honest pilot groups, exceptions with a date and three numbers every quarter carry the programme.</p>
{recap([
    '<b>Why</b>: zero trust is a journey. Change Healthcare (Feb 2024): one portal without MFA.',
    '<b>Five steps</b>: protect surface, flows, architecture, policy, monitor. One surface at a time.',
    '<b>Waves</b>: 90 day quick wins, then 3 to 12 months, then 1 to 3 years. Biggest risk first.',
    '<b>People</b>: sponsor, pilots, exceptions with end dates, a quarterly scorecard.'],
    'Detection and careers 1.1: identity threat detection and response.')}
{ladder(
    '<p>Pack the valuable boxes first.</p>',
    '<p>Five steps and three waves.</p>',
    '<p>Ranking a backlog, coverage metrics, maturity scores.</p>',
    '<p>Running a multi year programme with leadership and auditors.</p>')}
<p>A wrong belief: &ldquo;When we have carried out everything, we will be finished.&rdquo; The company buys another one, a new kind of program comes along, somebody opens a branch. The last step of the five is called &ldquo;watch and maintain&rdquo;, and after it comes the first one again.</p>
{grow('Explain the house move.', 'Rank a backlog.', 'Write a three year zero trust plan.')}
{files('Two tasks: rank a backlog and score coverage.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Can you buy zero trust as one product?', ['Yes', 'No, it is a set of changes done in order over time', 'Only in the cloud', 'Only for banks'], 1, 'A journey.', 'Products help with parts.')
K.quiz('e', 'How did attackers get into Change Healthcare in 2024?', ['A zero day', 'Stolen credentials on a remote access portal without MFA', 'A USB stick', 'A satellite'], 1, 'No MFA.', 'Testimony on 1 May 2024.')
K.quiz('e', 'Step 1 of the five step method is', ['Buy a firewall', 'Define a protect surface', 'Write policy', 'Monitor'], 1, 'Protect surface.', 'One valuable thing.')
K.quiz('m', 'Step 2 is', ['Map the transaction flows', 'Hire staff', 'Delete data', 'Train AI'], 0, 'Flows.', 'Who and what talks to it.')
K.quiz('m', 'A good 90 day goal is', ['Segment everything', 'Phishing resistant MFA for admins and all remote access', 'Label every file', 'Replace all servers'], 1, 'Quick win.', 'High risk, quick to do.')
K.quiz('m', 'An exception should always have', ['No owner', 'An owner and an end date', 'A secret', 'A bigger budget'], 1, 'End dates.', 'Review each quarter.')
K.quiz('m', 'NIST SP 1800-35 (June 2025) built how many example architectures?', ['3', '19', '45', '152'], 1, '19.', 'With 24 collaborators.')
K.quiz('h', 'Why do two plans with the same end point differ?', ['They do not', 'One carries high risk for longer on the way', 'Cost is identical', 'Order never matters'], 1, 'Risk carried.', 'Biggest risk first.')
K.quiz('h', 'The DoD Zero Trust Strategy (Nov 2022) has', ['5 pillars, 10 activities', '7 pillars, 45 capabilities, 152 activities', '3 pillars', 'No pillars'], 1, 'DoD.', 'Target level by FY2027.')
K.quiz('h', 'Which trap is “switch everything on for everyone in one weekend”?', ['Tool first', 'Big bang', 'No numbers', 'Forgotten corners'], 1, 'Big bang.', 'Pilot, then waves.')
K.quiz('x', 'Interview: you join as the first zero trust lead. What do you do in the first 90 days?', ['Buy a ZTNA product', 'Build the inventory of identities, devices, apps and entry points, cover admins and remote access with phishing resistant MFA, block legacy sign in, set a scorecard and a three wave plan with leadership', 'Rewrite every app', 'Wait for an audit'], 1, 'Inventory and quick wins.', 'Then waves.')

K.calc('e', '102 of 120 admins use phishing resistant MFA. What percent?', '85', 'Divide.', ['102 / 120 = 0.85.', 'Percent.', eq('85 percent')], check=85)
K.calc('e', 'A plan has 3 waves of 4 quarters each. How many quarters?', '12', 'Multiply.', ['3 &times; 4.', 'Quarters.', eq('12')], check=12)
K.calc('m', '221 of 340 apps are behind SSO. What percent?', '65', 'Divide.', ['221 / 340 = 0.65.', 'Percent.', eq('65 percent')], check=65)
K.calc('m', 'An item removes 30 risk points in 3 weeks. Risk per week?', '10', 'Divide.', ['30 / 3.', 'Per week.', eq('10')], check=10)
K.calc('h', 'Risk per quarter is 70, 63, 58, 55. Total risk carried?', '246', 'Add.', ['70 + 63 + 58 + 55.', 'Sum.', eq('246')], check=246)
K.calc('h', 'The DoD strategy has 152 activities over 45 capabilities. Activities per capability, to one decimal?', '3.4', 'Divide.', ['152 / 45 = 3.38.', 'Round.', eq('3.4')], check=3.4)

K.assign('rank', 'e', 'Rank a backlog',
         '<p>Write <code>rank(items)</code>. items is a list of tuples (name, risk, weeks). Return the names sorted by risk divided by weeks, highest first.</p>',
         '''
def rank(items):
    # your code here
    pass
''', [('rank([("a", 10, 5), ("b", 30, 3), ("c", 8, 1)])', ['b', 'c', 'a']), ('rank([("x", 4, 2)])', ['x'])],
         '''
def rank(items):
    return [name for name, risk, weeks in sorted(items, key=lambda i: i[1] / i[2], reverse=True)]
''', 'Sort with a key.', '<p>Then adjust by hand for items that unlock others.</p>')
K.assign('carried', 'm', 'Risk carried over a year',
         '<p>Write <code>carried(start, drops)</code>. start is the risk today. drops is a list of risk removed in each quarter, in order. Return the sum of the risk left at the end of each quarter.</p>',
         '''
def carried(start, drops):
    # your code here
    pass
''', [('carried(83, [13, 7, 5, 3])', 246), ('carried(83, [3, 13, 7, 5])', 262), ('carried(10, [])', 0)],
         '''
def carried(start, drops):
    total, risk = 0, start
    for d in drops:
        risk -= d
        total += risk
    return total
''', 'A running total.', '<p>The same drops in a different order give a different total. Biggest first wins.</p>')

K.must('Journey', 'Zero trust is ordered change, not a product. Change Healthcare (Feb 2024): stolen credentials, Citrix portal without MFA.')
K.must('Five steps', 'NSTAC report (Oct 2022): protect surface, transaction flows, architecture, policy, monitor and maintain.')
K.must('Waves', '0 to 90 days quick wins, 3 to 12 months core, 1 to 3 years advanced. Biggest risk first lowers risk carried.')
K.must('Numbers', 'Coverage of phishing resistant MFA, apps behind SSO, managed devices, plus a CISA stage per pillar.')
K.must('Frameworks', 'CISA ZTMM 2.0 (Apr 2023), DoD strategy (Nov 2022: 7 pillars, 45 capabilities, 152 activities, FY2027), NIST SP 1800-35 (Jun 2025: 19 builds).')

T = K.topic(
    slug='zt-roadmap', topic='zt-roadmap', step=(3, 'Agents and the roadmap', 'zt-z3', 'Identity for AI agents and a plan to reach zero trust.', 'Zero trust in practice'),
    title='The zero trust roadmap: protect surfaces, waves, metrics and people', short='Roadmap', badge='3.2', minutes=40,
    lead='Why zero trust is a journey (Change Healthcare, 2024), the five step method, a phased plan with quick wins, numbers a board understands, and the traps that slow programmes down.',
    desc='zero trust roadmap, NSTAC five step, protect surface, transaction flows, phased plan, quick wins, metrics, scorecard, change management, exceptions, Change Healthcare, NIST SP 1800-35, DoD zero trust strategy',
    summary='Five steps, three waves, metrics and people.',
    keywords=['roadmap', 'protect surface', 'quick wins', 'metrics', 'maturity'],
    recap='<p>Make the list, protect the most valuable things first, and show your numbers every quarter.</p>',
    added='2026-12-07')
