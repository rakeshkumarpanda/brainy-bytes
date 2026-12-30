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
<h3>Three days in the life of an employee</h3>
<p>Ben begins on 1 March in the office. On this morning he needs an e-mail address, the payroll and the list of suppliers. If he does not have them, he sits around for three days and drinks coffee. So everybody is interested in this going well.</p>
<p>Two years later Ben becomes a teacher. Now he needs the learning platform and the grades. He gets both on the same day, because otherwise he cannot teach. Does somebody take the payroll away from him? He does not complain that he still has it. The office does not notice. So nobody does anything.</p>
<p>Three years later Ben leaves. There is a cake, and everybody says goodbye. His accounts stay.</p>
{viz('ztjml')}
<p>The animation shows precisely this. Without automation Ben has five kinds of access at the end, and nobody works with them any more. Switch on both steps, and look at how at each point he has only what he needs.</p>
<p>These three moments have names: joiner, mover, leaver. Together they are called identity governance. It is the least exciting part of this whole subject. There are no clever attacks and no cryptography. And yet in many companies it is the place where most can be improved with the least effort.</p>
{scene('the library card', '<p>When you join a school you get a library card for the junior section. When you move up a year, you should get the senior section, and the junior card should be swapped, not kept as well. When you leave school, the card should stop working that day. Identity governance is doing this for every card, automatically.</p>')}
<h3>Why the middle one is the most dangerous</h3>
<p>With the joiner there is somebody who complains when something is missing. With the leaver there is at least a date. With the mover there is neither. After ten years and four changes within the company an employee has the access of five jobs. This is called privilege creep. These people are often the most loyal and most helpful ones, those who have been everywhere already. For an attacker their account is the best that there is in the company.</p>
<p>There is a simple test. Look for the person who has been in the company longest, not in the IT department, and list what they can reach. The result nearly always leads to a conversation with the management.</p>
''', kw=['identity governance', 'IGA', 'joiner mover leaver', 'JML', 'onboarding', 'offboarding', 'privilege creep', 'birthright access'])

K.lesson('leavers', 'When leavers keep access', f'''
<h3>The key in the drawer at home</h3>
<p>If you move out of a flat, you hand over the keys. The landlord counts them. If one is missing, the lock is changed. Nobody finds this impolite.</p>
<p>With digital keys the counting is often forgotten. Here are two cases, and in both the person was no longer an employee.</p>
{case('Cisco WebEx Teams', 'September 2018, sentenced December 2020', 'A former engineer used leftover cloud access to delete 456 virtual machines.', 'Remove cloud access, keys and roles on the last day, from a single source of truth, and review cloud accounts for people who have left.')}
<p>Five months lay between the last day at work and the deed. Five months in which access that nobody needed any more lay ready. Think of the size of the damage: 456 machines, 16,000 customer accounts, two weeks of repair work. The entire attack consisted of somebody logging in.</p>
{case('Block and Cash App', 'Accessed 10 December 2021, disclosed April 2022', 'A former employee downloaded reports about 8.2 million customers that should have been out of reach after leaving.', 'Remove data access at departure and watch for downloads by accounts that are about to leave or have left.')}
<p>The second case was quieter. Nobody destroyed anything. A person downloaded reports, as they had perhaps done every week in their job. The program could not know that this person was no longer supposed to do so. It had not been told.</p>
<h3>What belongs to the last day</h3>
<p>You may think: &ldquo;We block the account, and that is it.&rdquo; Let us go through what can be left over all the same.</p>
<p>Open sessions. Somebody who is logged in on their phone stays logged in, even if the password no longer works. Sessions and refresh tokens have to be ended explicitly.</p>
<p>Keys that belong to the person: access keys in the cloud, tokens at GitHub, SSH keys on servers. They do not depend on the account at the identity provider.</p>
<p>Shared passwords. If the team has a common password for some service, the person knows it. It has to be changed. It would be better if it did not exist.</p>
<p>Apps and automatic processes that this person set up. They run under their name. If you delete the account, on the first of the month the invoice run comes to a standstill. So first hand over, then delete.</p>
<p>And accounts at external services that somebody opened with a credit card, about which the IT department knows nothing. These you find only if you ask.</p>
<p>The point in time is also important. When an employee is dismissed and learns of it at 10:00, access must end at 10:00 and not in the evening. That sounds harsh. But it also protects the person themselves, since nobody can accuse them of anything afterwards.</p>
<h3>A list for the last day</h3>
<p>Write this list before somebody leaves, since on the last day there is no time. It has three parts.</p>
<p>Before: which automatic processes run under this person&rsquo;s name, and who takes them over? Which documents are only in their mailbox? Which passwords do they know that others know too? Which external services did they open?</p>
<p>At the agreed hour: block the login. End all sessions and refresh tokens. Remove keys in the cloud and in the code management. Take them out of groups and shared mailboxes. Change shared passwords. Collect the laptop, the security key and the badge.</p>
<p>Afterwards: after one day check whether there was any further login. After 30 days hand over or archive the mailbox. After 90 days delete the account.</p>
<p>Try the list out with the next person who leaves on good terms. You will find two points that are missing. Then you will have them when it is about somebody who does not leave on good terms.</p>
''', kw=['leaver', 'offboarding', 'orphaned accounts', 'insider risk', 'Cisco WebEx', 'Cash App', 'Block 2022'])

K.lesson('scim', 'Automating it: HR as the source and SCIM', f'''
<h3>Who knows it first</h3>
<p>When somebody joins, changes or leaves, who in the company is the first to know? The personnel department. They have the contract. The IT department learns of it from an e-mail, if somebody remembers to write one.</p>
<p>So the simplest idea is also the best: the personnel system is the source. What is in there is true. If it says &ldquo;Cara, last day 30 June&rdquo;, then everything else must follow from it by itself, without anybody writing an e-mail.</p>
{flow('A leaver, automated', [
    ('HR system', 'Identity platform', 'Cara’s last day is 30 June'),
    ('Identity platform', 'Identity platform', 'Disable sign in, revoke sessions and refresh tokens'),
    ('Identity platform', 'Each app (SCIM)', 'PATCH /Users/cara active=false, then remove from groups'),
    ('Identity platform', 'Cloud and secrets', 'Remove role assignments, keys and personal tokens'),
    ('Identity platform', 'Manager', 'Transfer files and mailbox, confirm in 30 days')])}
<p>On the evening of 30 June the identity platform blocks the login, ends all sessions, and then tells each application: &ldquo;Cara is no longer active.&rdquo; For this last part a common language is needed, otherwise you would have to build something different for each of the sixty applications. This language is called SCIM. It is a simple interface with two kinds of things, users and groups, and with commands such as create, change and deactivate. If you buy a new application, ask whether it can do this. If the answer is no, a person will have to do by hand what a machine could do, and they will be on holiday at some point.</p>
<p>Note that the flow says &ldquo;deactivate&rdquo; and not &ldquo;delete&rdquo;. The account remains for some time, without access. Perhaps a contract has to be found in the mailbox. Perhaps the person comes back. After 30 or 90 days it is deleted.</p>
<h3>Trust, but count</h3>
<p>Even with automation something goes wrong. An application was unreachable for an hour. Somebody created an account by hand. So you should compare regularly: who is in the personnel system, and who has an account?</p>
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
<p>The program does this for three applications. In the payroll there is cara, but she no longer works here. On the learning platform there is eve, whom nobody knows. In the cloud there is <code>svc-backup</code>, which does not belong to a person. It is on a separate list of machine accounts and so is not reported. Accounts without a person are called orphans.</p>
<p>Eve is the interesting case. She may be an external helper who was entered by hand. She may be a spelling mistake. She may be an account that an attacker has created. You cannot see it from the list. Somebody has to ask, and that is precisely what the list is for. Run such a comparison once a week. The first run brings a hundred results, and after that it will be two or three.</p>
<h3>What travels over the line</h3>
<p>SCIM sounds like a large system, but the messages are short. When Cara leaves, the identity platform sends the application something like: &ldquo;PATCH, user Cara, set active to false.&rdquo; The application answers with 200, and that is it. When Dev begins, it sends &ldquo;POST, new user, name Dev, e-mail, department&rdquo;. The application gives back a number under which it keeps him.</p>
<p>In practice three things cause trouble. Names: one system calls the field &ldquo;department&rdquo;, the other &ldquo;orgUnit&rdquo;, and somebody has to define the translation. Groups: the application has roles that nobody in the personnel system knows, so somebody has to decide which department corresponds to which role. And errors: the application was not reachable, the message was lost, and nobody noticed. So look in the list of failed messages every week, and do not rely on silence meaning success.</p>
''', kw=['SCIM', 'RFC 7643', 'RFC 7644', 'HR source of truth', 'provisioning', 'deprovisioning', 'reconciliation', 'orphaned accounts'])

K.lesson('reviews', 'Access reviews and separation of duties', f'''
<h3>The annual clear-out</h3>
<p>Every spring you go through your wardrobe. With each piece you ask: did I wear this last year? Without this question the wardrobe only ever becomes fuller.</p>
<p>An access review is this spring. The person responsible for an application gets a list: these people have access. For each they say &ldquo;keep&rdquo; or &ldquo;remove&rdquo;.</p>
{run('review')}
<p>The program compares what somebody has with what their job needs. With ana both agree. ben still has the payroll from his time in the office. cara left in June and still has two kinds of access. A computer can work this out by itself, as long as somebody has written down what a job needs.</p>
<h3>How a review becomes worthless</h3>
<p>In practice it often goes like this. Twice a year a manager receives an e-mail: &ldquo;Please confirm 340 entries by Friday.&rdquo; There are cryptic names such as &ldquo;GRP_FIN_RW_03&rdquo;. They have twenty minutes. They select everything and press &ldquo;Confirm&rdquo;. On paper everything has now been checked.</p>
<p>A good review is built differently. It shows only what has changed or is unusual. It writes in plain words what an access can do: &ldquo;can approve invoices&rdquo;. It says when it was last used: &ldquo;never in the last six months&rdquo;. And it sets the default so that something happens if nobody answers: whatever is not confirmed expires after two weeks. With this one change the number of superfluous rights drops noticeably, since suddenly not answering has a consequence.</p>
<h3>Two powers that do not belong together</h3>
{table(['Control', 'What it checks'], [
    ['Joiner automation', 'Day one access from the job role, nothing extra'],
    ['Mover automation', 'Old access removed when the job changes'],
    ['Leaver automation', 'Everything disabled on the last day, sessions revoked'],
    ['Access reviews', 'Owners confirm with usage data, unused access removed'],
    ['Separation of duties', 'Toxic combinations blocked or flagged'],
    ['Machine identities', 'Every service account has an owner and a review date']])}
<p>Separation of duties deserves an example. An employee can create new suppliers. That is harmless. An employee can release payments. That is all right too. If the same person can do both, they can invent a supplier and pay it. Neither of the two rights is dangerous on its own, and together they are an invitation. This is called a toxic combination.</p>
<p>You remember Ben, who moved from one department to another. This is exactly how such combinations come about, without anybody having wanted them. So have a list of the pairs that must never come together, and have it checked automatically with every change. It is short. In a school it might be: entering marks and approving marks. In a shop: changing prices and granting refunds.</p>
<p>And do not forget the accounts without a face. A service account does not change jobs and has no last day. If nobody is entered as its owner, it will live for ever. Each needs a person and a date for looking at it again. When this person leaves, the question &ldquo;Who takes over their service accounts?&rdquo; belongs on the list for the last day. The same applies to AI assistants that work with their own access. They too join, change and leave.</p>
{ladder(
    '<p>Join, move, leave, and the library card.</p>',
    '<p>Privilege creep, leavers who keep access, HR as the source.</p>',
    '<p>SCIM, reconciliation, access reviews with usage data.</p>',
    '<p>Separation of duties rules, governance for machine identities and AI agents.</p>')}
<p>A wrong belief: &ldquo;We are only thirty people, we know who has what.&rdquo; Ask three colleagues independently of each other who has access to your bank account, your domain and your cloud. If you get three different answers, then you need this chapter. A table, one hour per quarter and a list for the last day are enough at the beginning.</p>
{grow('Explain the library card.', 'Find orphaned accounts.', 'Run an identity governance programme.')}
''', kw=['access review', 'certification', 'separation of duties', 'toxic combination', 'NIST SP 800-53', 'AC-2', 'AC-5', 'AC-6'])

K.lesson('recap', 'Chapter summary', f'''
<p>Access follows a person&rsquo;s life in the company: joiners get what the job needs, movers have to give something back, and leavers lose everything on the last day. The change within the company is forgotten most often and leads to privilege creep. Cisco and Block show what happens when access outlives the job. The personnel system is the source, SCIM carries the changes into all applications, and a weekly comparison finds orphans. Reviews need plain words, data on use and an expiry. Certain pairs of rights must never be in one hand.</p>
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
