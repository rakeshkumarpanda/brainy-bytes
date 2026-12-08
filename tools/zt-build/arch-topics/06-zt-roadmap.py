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
{talk('Nobody can buy zero trust in one box. It is a set of changes to identity, devices, networks, apps and data, done in a sensible order over years. The order matters because attackers look for the one corner you have not reached yet. In February 2024 criminals logged in to a Change Healthcare remote access portal with stolen credentials. That portal did not ask for MFA. They spread inside, stole data and launched ransomware that disrupted payments and prescriptions across American healthcare. On 1 May 2024 the parent company’s CEO told the US Senate that the portal lacked MFA. One forgotten door undid the rest. A roadmap is how you find every door and close the worst ones first.')}
{case('Change Healthcare', 'February 2024, US Senate hearing 1 May 2024', 'Stolen credentials on a Citrix remote access portal without MFA, then movement inside, data theft and ransomware across the US healthcare payment system.', 'Inventory every entry point, put phishing resistant MFA on all remote access first, and check acquired companies before connecting them.')}
{risk('Everything that sits behind the weakest entry point you have not yet covered.')}
{scene('the house move', '<p>Moving house takes weeks. You pack the fragile and valuable things first, label every box and keep a list. Nobody moves the sofa before deciding where it goes. A zero trust roadmap is the same: a list, a sensible order, and the most valuable things protected first.</p>')}
''', kw=['zero trust roadmap', 'journey', 'Change Healthcare', 'Citrix', 'no MFA', 'entry points', 'prioritise'])

K.lesson('steps', 'The five step method', f'''
{talk('A report to the US President by the NSTAC, the national security telecommunications advisory committee, in October 2022 describes a simple five step method, first set out by John Kindervag. Step 1, define a protect surface: one small, valuable thing, such as the payroll app and its data. Step 2, map the transaction flows: who and what talks to it, and how. Step 3, build the architecture around it, with an enforcement point as close as possible. Step 4, write the policy in plain words: who, what, when, where, why and how. Step 5, monitor and maintain, and learn. Then pick the next protect surface. The program ranks a backlog by risk removed for each week of effort, a common way to choose what comes first.')}
{flow('One protect surface at a time', [
    ('Team', 'Protect surface', '1. Choose one valuable thing, such as payroll'),
    ('Team', 'Flows', '2. Map who and what talks to it, and how'),
    ('Team', 'Architecture', '3. Put an enforcement point right in front of it'),
    ('Team', 'Policy', '4. Write who, what, when, where, why and how'),
    ('Team', 'Monitoring', '5. Watch, learn, tune, then pick the next surface')])}
{run('backlog')}
{note('Ranking by risk per week is only a starting point. Some cheap items, such as an inventory, unlock everything after them, so they go first anyway.', 'tip')}
''', kw=['NSTAC', 'five step', 'protect surface', 'transaction flows', 'Kipling method', 'Kindervag', 'backlog ranking'])

K.lesson('phases', 'A phased plan with quick wins', f'''
{talk('Most programmes run in three waves. In the first 90 days, build the inventory, turn on phishing resistant MFA for administrators and every remote access path, switch off old sign in methods that skip MFA, and remove standing admin rights where you can. In the next 3 to 12 months, bring device health into sign in decisions, move the most used apps behind single sign on and ZTNA, and give workloads their own identities. Over 1 to 3 years, segment the network, label data, add continuous evaluation and automate responses. The animation shows why the order matters even when the end point is the same.')}
{viz('ztroad')}
{table(['Wave', 'Typical goals', 'Proof it worked'], [
    ['0 to 90 days', 'Inventory, phishing resistant MFA for admins and remote access, block legacy sign in', 'Percent of admins and remote paths covered'],
    ['3 to 12 months', 'Device compliance in policy, SSO and ZTNA for top apps, just in time admin, workload identity', 'Percent of apps behind SSO, VPN users moved'],
    ['1 to 3 years', 'Segmentation, data labels, continuous evaluation, automated response', 'Maturity stage per pillar, mean time to contain']])}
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
''', kw=['phased plan', 'quick wins', '90 days', 'legacy authentication', 'SSO coverage', 'metrics', 'board reporting'])

K.lesson('people', 'People, budgets and the usual traps', f'''
{talk('Zero trust changes how people work, so it needs a sponsor at the top, a clear story for staff, and small pilot groups before everyone. Every exception, such as an old app that cannot use SSO, gets an owner and an end date. Report a few honest numbers each quarter. NIST’s practice guide SP 1800-35, published in June 2025 with 24 industry partners, built 19 different example architectures and found that every zero trust architecture is a custom build. So borrow ideas freely, but plan for your own systems. Big programmes use the frameworks too: the US Department of Defense strategy from November 2022 lists 7 pillars, 45 capabilities and 152 activities, with a target level by financial year 2027.')}
{controls([
    ['Executive sponsor', 'Clears blockers and funds the waves', 'Board or leadership team'],
    ['Pilot groups', 'Try each change on a willing team first', 'IT and one business unit'],
    ['Exceptions with an end date', 'Every gap has an owner and a deadline', 'Risk register'],
    ['Quarterly scorecard', 'Coverage numbers and maturity per pillar', 'Security and leadership reports'],
    ['Help desk ready', 'Scripts and safe recovery before rollout', 'Service desk']])}
{table(['Trap', 'What it looks like', 'Better move'], [
    ['Tool first', 'Buying a product before knowing the protect surfaces', 'Inventory and the five steps first'],
    ['Big bang', 'Switching everything on for everyone in one weekend', 'Pilot, then waves'],
    ['Forgotten corners', 'An old portal, a test tenant, an acquired company', 'Entry point inventory, attack surface scans'],
    ['Exceptions forever', 'Temporary gaps that never close', 'End dates and quarterly review'],
    ['No numbers', 'Progress nobody can see', 'Three coverage numbers and a stage per pillar']])}
{see('zero-trust', 'zt-models', 'Zero trust models', 'CISA, NIST and DoD in detail.')}
''', kw=['executive sponsor', 'pilot', 'change management', 'exceptions', 'scorecard', 'NIST SP 1800-35', 'DoD zero trust strategy', 'FY2027'])

K.lesson('recap', 'Chapter summary', f'''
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
