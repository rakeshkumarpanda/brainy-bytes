# Cloud IAM 3.2: identity governance and administration. Checked against SCIM 2.0 (RFC 7643 core schema and RFC 7644
# protocol, Sep 2015), NIST SP 800-53 Rev. 5 controls AC-2 (account management), AC-5 (separation of duties) and AC-6
# (least privilege), the US Department of Justice releases on the former Cisco engineer (left April 2018, deleted 456
# virtual machines in September 2018, about 16,000 WebEx Teams accounts affected, sentenced to two years in December
# 2020) and Block's Form 8-K of April 2022 (a former employee downloaded Cash App reports on 10 December 2021,
# 8.2 million current and former customers). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-iga')
K = Kit()

K.code('review', r'''
# An access review: compare what each person holds with what their current job needs
needs = {"teacher": {"lms", "email", "grades"}, "admin-office": {"email", "payroll"}}
people = [
    {"name": "ana", "job": "teacher", "holds": {"lms", "email", "grades"}},
    {"name": "ben", "job": "teacher", "holds": {"lms", "email", "grades", "payroll"}},   # moved from the office last year
    {"name": "cara", "job": None, "holds": {"email", "lms"}},                            # left in June
]
for p in people:
    if p["job"] is None:
        print(f"{p['name']:5} LEFT: remove everything {sorted(p['holds'])}")
        continue
    extra = p["holds"] - needs[p["job"]]
    print(f"{p['name']:5} {'ok' if not extra else 'remove ' + str(sorted(extra))}")
''')

K.lesson('jml', 'Joiners, movers and leavers', f'''
{talk('Identity governance is the boring but vital work of making sure the right people have the right access, all the time. It follows a person’s life at the company. A joiner gets the access for their job on day one. A mover changes jobs and should gain the new access and lose the old. A leaver must lose everything on their last day, quickly. The mover step is the one most often forgotten, so people collect access over the years, which is called privilege creep. The animation follows one person through all three.')}
{viz('ztjml')}
{scene('the library card', '<p>When you join a school you get a library card for the junior section. When you move up a year, you should get the senior section, and the junior card should be swapped, not kept as well. When you leave school, the card should stop working that day. Identity governance is doing this for every card, automatically.</p>')}
''', kw=['identity governance', 'IGA', 'joiner mover leaver', 'JML', 'onboarding', 'offboarding', 'privilege creep', 'birthright access'])

K.lesson('leavers', 'When leavers keep access', f'''
{talk('Two real cases show why leaver steps matter. A Cisco engineer left the company in April 2018. In September 2018 he used access that had not been removed to reach Cisco’s AWS account and deleted 456 virtual machines behind the WebEx Teams service, affecting about 16,000 accounts for two weeks. He was sentenced to two years in prison in December 2020. At Block, the owner of Cash App, a former employee downloaded reports with data on 8.2 million current and former customers on 10 December 2021, which the company disclosed in April 2022. In both cases the identity outlived the job.')}
{case('Cisco WebEx Teams', 'September 2018, sentenced December 2020', 'A former engineer used leftover cloud access to delete 456 virtual machines.', 'Remove cloud access, keys and roles on the last day, from a single source of truth, and review cloud accounts for people who have left.')}
{case('Block and Cash App', 'Accessed 10 December 2021, disclosed April 2022', 'A former employee downloaded reports about 8.2 million customers that should have been out of reach after leaving.', 'Remove data access at departure and watch for downloads by accounts that are about to leave or have left.')}
''', kw=['leaver', 'offboarding', 'orphaned accounts', 'insider risk', 'Cisco WebEx', 'Cash App', 'Block 2022'])

K.lesson('scim', 'Automating it: HR as the source and SCIM', f'''
{talk('The reliable way is to let the HR system be the source of truth. When HR records a hire, a job change or a departure, the identity platform creates, changes or disables the account, and then pushes those changes into every app with SCIM, the System for Cross domain Identity Management, defined in RFC 7643 and RFC 7644 in 2015. SCIM is a simple REST API with Users and Groups, so an app learns within minutes that a person has left. The program shows a reconciliation that finds accounts with no matching person in HR.')}
{flow('A leaver, automated', [
    ('HR system', 'Identity platform', 'Cara’s last day is 30 June'),
    ('Identity platform', 'Identity platform', 'Disable sign in, revoke sessions and refresh tokens'),
    ('Identity platform', 'Each app (SCIM)', 'PATCH /Users/cara active=false, then remove from groups'),
    ('Identity platform', 'Cloud and secrets', 'Remove role assignments, keys and personal tokens'),
    ('Identity platform', 'Manager', 'Transfer files and mailbox, confirm in 30 days')])}
{poly('recon', 'Find orphaned accounts by reconciling with HR', py=r"""
hr = {"ana", "ben", "dev"}                         # people employed today
apps = {
    "payroll": {"ana", "cara"},
    "lms": {"ana", "ben", "dev", "eve"},
    "cloud": {"ben", "svc-backup"},
}
service_accounts = {"svc-backup"}                 # owned machine identities, reviewed separately

for app, accounts in sorted(apps.items()):
    orphans = sorted(accounts - hr - service_accounts)
    print(f"{app:8} orphans: {orphans if orphans else 'none'}")
""", js=r"""
const hr = new Set(["ana", "ben", "dev"]); // people employed today
const apps = {
  payroll: new Set(["ana", "cara"]),
  lms: new Set(["ana", "ben", "dev", "eve"]),
  cloud: new Set(["ben", "svc-backup"]),
};
const serviceAccounts = new Set(["svc-backup"]); // owned machine identities, reviewed separately

for (const app of Object.keys(apps).sort()) {
  const orphans = [...apps[app]].filter(a => !hr.has(a) && !serviceAccounts.has(a)).sort();
  const shown = orphans.length ? "[" + orphans.map(o => `'${o}'`).join(", ") + "]" : "none";
  console.log(`${app.padEnd(8)} orphans: ${shown}`);
}
""", ts=r"""
const hr = new Set<string>(["ana", "ben", "dev"]); // people employed today
const apps: Record<string, Set<string>> = {
  payroll: new Set(["ana", "cara"]),
  lms: new Set(["ana", "ben", "dev", "eve"]),
  cloud: new Set(["ben", "svc-backup"]),
};
const serviceAccounts = new Set<string>(["svc-backup"]); // owned machine identities, reviewed separately

for (const app of Object.keys(apps).sort()) {
  const orphans = [...apps[app]].filter(a => !hr.has(a) && !serviceAccounts.has(a)).sort();
  const shown = orphans.length ? "[" + orphans.map(o => `'${o}'`).join(", ") + "]" : "none";
  console.log(`${app.padEnd(8)} orphans: ${shown}`);
}
""")}
''', kw=['SCIM', 'RFC 7643', 'RFC 7644', 'HR source of truth', 'provisioning', 'deprovisioning', 'reconciliation', 'orphaned accounts'])

K.lesson('reviews', 'Access reviews and separation of duties', f'''
{talk('Even with automation, access drifts. Access reviews, also called certifications, ask the owner of each app or the person’s manager to confirm, every quarter or half year, that each person still needs each permission. Good reviews show how recently the access was used, so reviewers are not just clicking approve. Separation of duties rules stop one person from holding two powers that together allow fraud, such as creating a supplier and approving payments to it. Standards such as NIST SP 800-53 list these as account management, separation of duties and least privilege controls.')}
{run('review')}
{table(['Control', 'What it checks'], [
    ['Joiner automation', 'Day one access from the job role, nothing extra'],
    ['Mover automation', 'Old access removed when the job changes'],
    ['Leaver automation', 'Everything disabled on the last day, sessions revoked'],
    ['Access reviews', 'Owners confirm with usage data, unused access removed'],
    ['Separation of duties', 'Toxic combinations blocked or flagged'],
    ['Machine identities', 'Every service account has an owner and a review date']])}
{ladder(
    '<p>Join, move, leave, and the library card.</p>',
    '<p>Privilege creep, leavers who keep access, HR as the source.</p>',
    '<p>SCIM, reconciliation, access reviews with usage data.</p>',
    '<p>Separation of duties rules, governance for machine identities and AI agents.</p>')}
{grow('Explain the library card.', 'Find orphaned accounts.', 'Run an identity governance programme.')}
''', kw=['access review', 'certification', 'separation of duties', 'toxic combination', 'NIST SP 800-53', 'AC-2', 'AC-5', 'AC-6'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>JML</b>: joiners get job access, movers lose old access, leavers lose everything on the last day.',
    '<b>Incidents</b>: Cisco 2018 (456 VMs deleted by a former engineer), Block 2021 to 2022 (8.2 million customers).',
    '<b>Automation</b>: HR as source of truth, SCIM (RFC 7643 and 7644) into every app, reconciliation for orphans.',
    '<b>Governance</b>: access reviews with usage data, separation of duties, owners for machine identities.'],
    'Next section: zero trust in practice.')}
{files('Two tasks: privilege creep and separation of duties.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A mover should', ['Keep all old access', 'Gain new job access and lose the old', 'Lose all access', 'Share access'], 1, 'Swap the card.', 'Otherwise privilege creep.')
K.quiz('e', 'When should a leaver lose access?', ['After a year', 'On their last day', 'Never', 'When they ask'], 1, 'Same day.', 'Automate from HR.')
K.quiz('e', 'Privilege creep is', ['A bug', 'Collecting access over years of job changes', 'A virus', 'A password rule'], 1, 'Accumulation.', 'Mover steps prevent it.')
K.quiz('m', 'SCIM is', ['A signing format', 'A REST API standard to create, update and remove users in apps', 'A firewall', 'A database'], 1, 'Provisioning.', 'RFC 7643 and RFC 7644.')
K.quiz('m', 'The best source of truth for who works here is usually', ['Email', 'The HR system', 'The wiki', 'Badge photos'], 1, 'HR.', 'Identity changes follow HR events.')
K.quiz('m', 'An orphaned account is', ['A new account', 'An account with no current person or owner behind it', 'An admin', 'A guest'], 1, 'No owner.', 'Find by reconciliation.')
K.quiz('m', 'Good access reviews show reviewers', ['Nothing', 'When each access was last used', 'Salaries', 'Photos'], 1, 'Usage data.', 'Stops rubber stamping.')
K.quiz('h', 'The former Cisco engineer deleted', ['Emails', '456 virtual machines behind WebEx Teams', 'One file', 'Nothing'], 1, 'Cloud access.', 'Left in April, acted in September 2018.')
K.quiz('h', 'Separation of duties would block', ['Reading email', 'One person creating a supplier and approving payments to it', 'Printing', 'Logging in'], 1, 'Toxic pair.', 'Two people for risky combinations.')
K.quiz('h', 'The Cash App incident involved', ['A phishing kit', 'A former employee downloading reports with data on 8.2 million customers', 'Ransomware', 'SIM swap'], 1, 'Former employee.', 'Disclosed April 2022.')
K.quiz('x', 'Interview: how do you prove leavers lose access everywhere within a day?', ['Trust HR', 'HR driven automation with SCIM to apps, session and token revocation, cloud key removal, daily reconciliation reports of active accounts without HR records, and audit evidence', 'Email IT', 'Annual review only'], 1, 'Automate and measure.', 'Evidence for auditors too.')

K.calc('e', 'A company has 1200 staff and 3 percent leave each month. Leavers a month?', '36', 'Percent.', ['1200 &times; 0.03.', 'People.', eq('36')], check=36)
K.calc('e', 'Each person has access to 9 apps. How many app accounts must close for 36 leavers?', '324', 'Multiply.', ['36 &times; 9.', 'Accounts.', eq('324')], check=324)
K.calc('m', 'Manual offboarding takes 15 minutes per app. Hours for 324 accounts?', '81', 'Multiply then divide.', ['324 &times; 15 = 4860 minutes.', '/ 60.', eq('81 hours a month')], check=81)
K.calc('m', 'The Cisco engineer left in April and acted in September. How many months later?', '5', 'Count.', ['April to September.', '9 - 4.', eq('5 months')], check=5)
K.calc('h', 'A review covers 5000 grants. 22 percent were unused for 90 days and removed. How many remain?', '3900', '78 percent.', ['5000 &times; 0.78.', 'Grants.', eq('3900')], check=3900)
K.calc('h', 'Reviews every quarter, 40 managers, 25 people each. How many person reviews a year?', '4000', 'Multiply.', ['40 &times; 25 = 1000 a quarter.', '&times; 4.', eq('4000')], check=4000)

K.assign('creep', 'e', 'Find privilege creep',
         '<p>Write <code>extra(holds, needs)</code> for two sets. Return a sorted list of what is held but not needed.</p>',
         '''
def extra(holds, needs):
    # your code here
    pass
''', [('extra({"a", "b", "c"}, {"a", "b"})', ['c']), ('extra({"a"}, {"a", "b"})', []), ('extra(set(), set())', [])],
         '''
def extra(holds, needs):
    return sorted(holds - needs)
''', 'Set difference.', '<p>This one line is the heart of every access review.</p>')
K.assign('sod', 'm', 'Separation of duties',
         '<p>Write <code>conflicts(perms, rules)</code>. perms is a set of a person’s permissions, rules a list of (a, b) pairs that must not be held together. Return the list of pairs (as given) where both are in perms.</p>',
         '''
def conflicts(perms, rules):
    # your code here
    pass
''', [('conflicts({"create_supplier", "approve_payment"}, [("create_supplier", "approve_payment")])', [('create_supplier', 'approve_payment')]), ('conflicts({"create_supplier"}, [("create_supplier", "approve_payment")])', []), ('conflicts({"a", "b", "c"}, [("a", "b"), ("b", "c"), ("a", "d")])', [('a', 'b'), ('b', 'c')])],
         '''
def conflicts(perms, rules):
    return [(a, b) for a, b in rules if a in perms and b in perms]
''', 'Check both sides of each pair.', '<p>Run this when roles are assigned, not only at review time.</p>')

K.must('JML', 'Joiner gets job access, mover gains new and loses old, leaver loses everything on the last day. Movers cause privilege creep.')
K.must('Incidents', 'Cisco: former engineer deleted 456 VMs (Sep 2018, about 16,000 WebEx Teams accounts, 2 years prison Dec 2020). Block: former employee, 8.2 million Cash App customers (disclosed Apr 2022).')
K.must('Automation', 'HR as source of truth, SCIM 2.0 (RFC 7643, RFC 7644) to apps, revoke sessions and tokens, reconcile for orphaned accounts.')
K.must('Reviews', 'Periodic access reviews with last used data. Remove what is unused.')
K.must('Separation of duties', 'Block or flag toxic combinations such as create supplier plus approve payment. NIST SP 800-53 AC-2, AC-5, AC-6.')

T = K.topic(
    slug='zt-iga', topic='zt-iga', step=(3, 'Machines and lifecycle', 'zt-i3', 'Identities for code, and keeping access right as people join, move and leave.', 'Cloud IAM'),
    title='Identity governance: joiners, movers, leavers, SCIM and access reviews', short='Identity governance', badge='3.2', minutes=40,
    lead='Following each person from joining to leaving, why movers and leavers cause real breaches (Cisco 2018, Cash App 2022), automating with HR and SCIM, and access reviews and separation of duties.',
    desc='identity governance, IGA, joiner mover leaver, privilege creep, offboarding, orphaned accounts, SCIM, RFC 7643, RFC 7644, reconciliation, access review, certification, separation of duties, Cisco WebEx, Cash App',
    summary='JML lifecycle, SCIM automation, reviews and separation of duties.',
    keywords=['identity governance', 'JML', 'SCIM', 'access review', 'offboarding'],
    recap='<p>Give the right card on day one, swap it when the job changes, and cancel it on the last day.</p>',
    added='2026-12-07')
