# Cloud IAM 2.1: Microsoft Entra ID and Azure RBAC. Checked against Microsoft Learn (Azure RBAC scopes: management group,
# subscription, resource group, resource, with inheritance, built in roles Owner, Contributor, Reader, User Access
# Administrator, Role Based Access Control Administrator, deny assignments, Entra roles versus Azure roles, Privileged
# Identity Management, Conditional Access, managed identities), the rename of Azure AD to Microsoft Entra ID (July 2023),
# Azure mandatory MFA (phase 1 from Oct 2024 for the portal and admin centers, phase 2 from 1 Oct 2025 for Azure CLI,
# PowerShell, mobile app, IaC tools and REST create, update and delete), and Dirk-jan Mollema's write up of CVE-2025-55241
# (Actor tokens with the legacy Azure AD Graph API, reported July 2025, disclosed Sep 2025). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, setup

chapter('zt-azure')
K = Kit()

K.code('ca', r'''
# A simplified Conditional Access decision: signals in, grant controls out
def conditional_access(s):
    if s["country"] in {"blocked-region"}:
        return "block"
    needs = []
    if s["role"] == "admin" or s["app"] == "azure-management":
        needs.append("phishing resistant MFA")
    elif s["risk"] in {"medium", "high"}:
        needs.append("MFA")
    if s["app"] == "payroll" and not s["compliant_device"]:
        return "block: compliant device required"
    return "grant with " + ", ".join(needs) if needs else "grant"

signals = [
    {"role": "user", "app": "mail", "risk": "low", "compliant_device": True, "country": "IN"},
    {"role": "admin", "app": "azure-management", "risk": "low", "compliant_device": True, "country": "IN"},
    {"role": "user", "app": "payroll", "risk": "low", "compliant_device": False, "country": "IN"},
    {"role": "user", "app": "mail", "risk": "high", "compliant_device": True, "country": "IN"},
]
for s in signals:
    print(f"{s['role']:5} {s['app']:16} risk={s['risk']:6} ->", conditional_access(s))
''')

K.lesson('entra', 'Microsoft Entra ID: the identity behind Azure and Microsoft 365', f'''
<h3>The office and the classrooms</h3>
<p>In every school there is an office. There they keep the list of all pupils and teachers. Whoever works there can enter new people, delete people and write out identity cards. And then there are the classrooms, the chemistry laboratory and the gym, each with its own keys.</p>
{scene('the school office and the classrooms', '<p>The school office keeps the list of every pupil and teacher. Whoever runs the office can add anyone, change anyone, and even give themselves classroom keys. Each classroom has its own keys for its own cupboards. Entra roles run the office. Azure roles open the classroom cupboards.</p>')}
<p>This picture explains the most frequent confusion in the world of Microsoft. There are two completely separate systems of rights, and their names sound similar.</p>
<p>Entra ID is the office. It was called Azure Active Directory until 2023, and you will still read the old name in many instructions. Here are the accounts of all people, the groups, the devices and the apps. If you log in to Outlook, Teams or the Azure portal, you log in at Entra ID. The whole school, meaning your organisation, is called a tenant here.</p>
<p>Azure is the rooms. Here are the virtual machines, the databases and the storage. Who may do what with them is decided by Azure RBAC, with its own roles.</p>
{versus('Entra roles', 'Azure RBAC roles', [
    ['Control', 'The directory: users, apps, policies', 'Azure resources: VMs, storage, networks'],
    ['Examples', 'Global Administrator, Privileged Role Administrator', 'Owner, Contributor, Reader'],
    ['Where assigned', 'Tenant or administrative unit', 'Management group, subscription, resource group, resource'],
    ['Protect with', 'PIM, phishing resistant MFA, few holders', 'PIM, least privilege scopes']])}
<h3>The bridge between the two</h3>
<p>One would think: whoever works in the office has no key to the chemistry laboratory. That is right at first. A Global Administrator, the most powerful role in Entra ID, cannot see a single virtual machine in the beginning.</p>
<p>But there is a switch. A Global Administrator can turn it on in the settings and thereby give themselves access to all Azure subscriptions. It is intended for emergencies, for example when the last person with rights has left the company. An attacker knows this switch too.</p>
<p>It follows that you must protect the office as strictly as the most valuable room. Microsoft recommends fewer than five Global Administrators. In many companies there are thirty, because at some point somebody needed something urgently and &ldquo;Global Administrator&rdquo; was the role that always works. For nearly every task there is a smaller one: User Administrator for accounts, Exchange Administrator for mail, Security Reader for looking.</p>
<h3>Which of the two do I need</h3>
<p>At the beginning people constantly look in the wrong one of the two places. A few examples help.</p>
<p>&ldquo;Meera should be able to reset passwords of colleagues.&rdquo; It is about people, so Entra role: Helpdesk Administrator. &ldquo;Meera should be able to restart the web server.&rdquo; It is about a machine, so Azure role on this machine. &ldquo;Meera should create a new app registration.&rdquo; People and apps, so Entra. &ldquo;Meera should see how much the database costs.&rdquo; Resources, so Azure: Cost Management Reader. &ldquo;Meera should set up a rule for conditional access.&rdquo; Entra again: Conditional Access Administrator.</p>
<p>If you do not find something in one of the two administration pages, it is nearly always in the other. And if somebody complains that they are Global Administrator and still cannot see any machine, then you now know why.</p>
''', kw=['Microsoft Entra ID', 'Azure AD', 'tenant', 'Entra roles', 'Global Administrator', 'Azure RBAC', 'app registration', 'service principal'])

K.lesson('scope', 'Azure RBAC scopes and inheritance', f'''
<h3>Water flows downhill</h3>
<p>Azure arranges everything in a tree. At the top are management groups, for example &ldquo;Production&rdquo;. Below them are subscriptions, to which the bills belong. In them are resource groups, folders for things that belong together. And in those are the individual resources: a machine, a database.</p>
<p>A permission in Azure always consists of three parts: who, what, where. Ben, Contributor, on the resource group school-rg. The third part, the where, is called the scope. And from there it flows downhill. What applies to the resource group applies to everything in it, and to everything that somebody puts into it tomorrow.</p>
{viz('ztazscope')}
<p>In the animation Ben first gets the role on school-rg. He reaches the machine and the storage, but not the payroll, which is in a different group. Now choose the subscription. The same role, the same Ben, and suddenly the payroll is within reach, although nobody has mentioned the word. With the third suggestion only the machine is left.</p>
<p>It is worth thinking about which question you ask. Most people ask: &ldquo;Which role does he need?&rdquo; The second question is at least as important: &ldquo;How far up?&rdquo; A small role far up can be more dangerous than a large role right at the bottom.</p>
{poly('inherit', 'Does a role assignment reach this resource?', py=r"""
def reaches(assignment_scope, resource_id):
    a = assignment_scope.rstrip("/").lower().split("/")
    r = resource_id.rstrip("/").lower().split("/")
    return r[:len(a)] == a           # same path from the top: the role flows down

sub = "/subscriptions/1111"
rg = sub + "/resourceGroups/school-rg"
vm = rg + "/providers/Microsoft.Compute/virtualMachines/web1"
other = sub + "/resourceGroups/hr-rg"
for scope, target in [(sub, vm), (rg, vm), (rg, other), (vm, rg)]:
    print(f"assigned at ...{scope[-14:]:14}  target ...{target[-14:]:14} -> {reaches(scope, target)}")
""", js=r"""
function reaches(assignmentScope, resourceId) {
  const a = assignmentScope.replace(/\/$/, "").toLowerCase().split("/");
  const r = resourceId.replace(/\/$/, "").toLowerCase().split("/");
  return a.every((part, i) => r[i] === part); // same path from the top: the role flows down
}

const sub = "/subscriptions/1111";
const rg = sub + "/resourceGroups/school-rg";
const vm = rg + "/providers/Microsoft.Compute/virtualMachines/web1";
const other = sub + "/resourceGroups/hr-rg";
for (const [scope, target] of [[sub, vm], [rg, vm], [rg, other], [vm, rg]]) {
  const cap = reaches(scope, target) ? "True" : "False";
  console.log(`assigned at ...${scope.slice(-14).padEnd(14)}  target ...${target.slice(-14).padEnd(14)} -> ${cap}`);
}
""", ts=r"""
function reaches(assignmentScope: string, resourceId: string): boolean {
  const a = assignmentScope.replace(/\/$/, "").toLowerCase().split("/");
  const r = resourceId.replace(/\/$/, "").toLowerCase().split("/");
  return a.every((part, i) => r[i] === part); // same path from the top: the role flows down
}

const sub = "/subscriptions/1111";
const rg = sub + "/resourceGroups/school-rg";
const vm = rg + "/providers/Microsoft.Compute/virtualMachines/web1";
const other = sub + "/resourceGroups/hr-rg";
const pairs: [string, string][] = [[sub, vm], [rg, vm], [rg, other], [vm, rg]];
for (const [scope, target] of pairs) {
  const cap = reaches(scope, target) ? "True" : "False";
  console.log(`assigned at ...${scope.slice(-14).padEnd(14)}  target ...${target.slice(-14).padEnd(14)} -> ${cap}`);
}
""")}
<p>The program shows how simple the rule is. The address of each thing in Azure is a path, like that of a file on your computer. A permission reaches a thing if its path is the beginning of the path of the thing. From the subscription to the machine: yes. From one resource group to the other: no. And from the machine up to its group: no, since water does not flow uphill.</p>
<p>Notice a detail in the program. It compares the parts between the slashes and not simply the beginning of the text. Otherwise a permission for <code>school-rg</code> would also apply to <code>school-rg-secret</code>. With such comparisons one careless line is enough for a gap.</p>
{table(['Built in role', 'Can do'], [
    ['Owner', 'Everything, including giving access to others'],
    ['Contributor', 'Create and change resources, but not give access'],
    ['Reader', 'View only'],
    ['User Access Administrator', 'Manage who has access'],
    ['Role Based Access Control Administrator', 'Manage access, can be limited with conditions to certain roles']])}
<h3>The difference between Contributor and Owner</h3>
<p>Both can create, change and delete everything. But only the Owner can give access to others. This is a great difference. Somebody who takes over a Contributor account can do damage. Somebody who takes over an Owner account can create a back door for themselves that still exists when the original account has long been secured again. So give Owner rarely, and Contributor on a resource group in place of a subscription.</p>
<p>And assign roles to groups and not to people. When Ben changes team, you take him out of the group, and everything is done. With thirty individual assignments you will forget two.</p>
<h3>Reading an assignment aloud</h3>
<p>If you see a list of assignments, then read each line aloud as a complete sentence: &ldquo;The group web-team may, as Contributor, change everything that is in the resource group shop-prod.&rdquo; If the sentence sounds sensible, it is probably all right.</p>
<p>&ldquo;The user ben@example.com may, as Owner, do everything and give access to others in the entire subscription.&rdquo; This sentence should make you stop. Why a single person? Why Owner? Why the entire subscription? Three questions about one line.</p>
<p>And &ldquo;Identity not found may, as Contributor, change ...&rdquo; means that somebody was deleted and the line remained.</p>
<p>This works in every cloud. A list with 200 lines looks like a wall. Read aloud, it turns into 200 sentences, and in most environments every tenth one makes you laugh or gives you a fright.</p>
''', kw=['Azure RBAC', 'scope', 'management group', 'subscription', 'resource group', 'inheritance', 'Owner', 'Contributor', 'Reader', 'deny assignment'])

K.lesson('ca', 'Conditional Access and PIM', f'''
<h3>The guard who thinks</h3>
<p>A simple guard at the gate looks at the identity card and says yes or no. A good guard looks further. &ldquo;You are Ana, right. But you are coming from a direction from which nobody ever comes, and you want to go into the vault. Would you please show me your second card as well.&rdquo;</p>
<p>Conditional Access is this guard. With each login it gathers signals. Who is it? Where do they want to go? What device is it, and is it managed by us? Where in the world is it? Does Microsoft consider the login risky, for instance because the same account was in another country an hour ago? From this it makes one of three decisions: come in, do not come in, or come in if you prove something more.</p>
{run('ca')}
<p>In the output you see four people. A normal user with a normal device wants to read mail: come in. An administrator wants to go to the management: only with a second factor that is resistant to phishing. Somebody wants to go to the payroll from a device that the company does not know: no. And somebody whose login looks risky has to show a second factor, although they only want to read mail.</p>
<p>You recognise the policy decision point from the chapter on the principles. For companies that use Microsoft 365 this is usually the place where zero trust stops being a word and becomes a setting.</p>
<h3>Three rules for a start</h3>
<p>If you set it up for the first time, three rules bring you most of the benefit. Everybody needs a second factor. Administrators need one that is resistant to phishing. And old protocols that only know a password are blocked.</p>
<p>Do not switch on any of them right away. There is a mode in which the rule only records what it would have done. Let it run like that for a week. You will find the scanner in the corridor that sends its documents by e-mail with an old login, and you will find it before it stops working.</p>
<p>And take your two emergency accounts out of all the rules. It has happened more than once that somebody wrote a rule that locked everybody out, including themselves.</p>
<h3>A right for two hours</h3>
{flow('Activating an admin role with PIM', [
    ('Admin', 'PIM', 'Activate Contributor on school-rg for 2 hours, reason: patch web1'),
    ('PIM', 'Admin', 'Sign in again with a passkey (phishing resistant MFA)'),
    ('PIM', 'Approver', 'Optional: approve this activation'),
    ('PIM', 'Azure RBAC', 'Add the active assignment, remove it after 2 hours'),
    ('PIM', 'Audit log', 'Record who, what, why and when')])}
<p>With Privileged Identity Management, PIM, administrators are not permanently administrators. They are eligible. If they need the role, they activate it, for two hours, with a reason and a fresh proof. For especially powerful roles a second person must agree. After two hours it is over.</p>
<p>You know the calculation from the chapter on authorisation. What is new here is the experience after a month: you look at the list of activations and see that some people have never activated their role. They do not need it. That is a conversation that has become easy, because the list says it and not you.</p>
<p>Since October 2024 Microsoft itself has been demanding a second factor for logging in to the Azure portal, and since October 2025 also for the command line and for tools that change resources. If you have a script that logs in with the name and password of a person, then it has stopped working since then. This was intended. Such scripts need an identity of their own, and that is what the next lesson is about.</p>
''', kw=['Conditional Access', 'signals', 'grant controls', 'authentication strength', 'PIM', 'Privileged Identity Management', 'eligible assignment', 'mandatory MFA Azure'])

K.lesson('mi', 'Managed identities and a cross tenant lesson', f'''
<h3>The machine that needs no password</h3>
<p>A program on a virtual machine wants to read from a database. In the past it had a password in a file. You know from the previous chapters where such passwords end up.</p>
<p>A managed identity does away with the password. Azure created this machine and knows which one it is. So Azure can vouch for it. The program asks at a local address that can only be reached from the machine: &ldquo;Please give me a token for the database.&rdquo; It receives one that is valid for about a day at most and that it never has to store. There is nothing that you could write into a file, and so nothing that could get lost.</p>
<p>There are two kinds. The system assigned one belongs to one machine and disappears with it. The user assigned one exists by itself, and several machines can use it. Take the first if there is one machine with one task. Take the second if you have ten identical ones that come and go.</p>
<p>With this you have shifted the question and not finished with it. The machine now has an identity, and it needs rights. If you give it Contributor on the entire subscription, then a gap in your web page is a gap in everything. You remember the firewall at Capital One.</p>
<h3>When the office itself has a gap</h3>
<p>All of this is based on the office working correctly. In the summer of 2025 a researcher found that it had not done so in one corner.</p>
{case('CVE-2025-55241 Actor tokens', 'Reported July 2025, disclosed September 2025', 'Legacy Actor tokens and the Azure AD Graph API lacked a proper tenant check, allowing cross tenant impersonation.', 'Retire legacy APIs, watch for admin changes made without matching sign in events, and treat the identity provider as tier zero.')}
<p>Put simply: there was an old internal kind of token with which services at Microsoft spoke to each other, and an old interface that accepted such tokens but did not look carefully at which school the token came from. With this one could have appeared in a foreign organisation as anybody, even as its Global Administrator. The researcher reported it, and Microsoft closed the gap within days. According to Microsoft there was no sign that anyone had exploited it.</p>
<p>What can you learn from something that you could not have prevented yourself? Two things. Old interfaces are switched off for a reason. If a message comes saying that something will be discontinued, then take it seriously. And keep an eye on your own logs: a new administrator who appears without anybody having logged in beforehand is a sign that you can see even if the gap is not with you.</p>
{setup('Look at your own Azure access, read only', [
    ('Install', 'Install Azure CLI from Microsoft Learn, then <code>az version</code>.'),
    ('Sign in', '<code>az login</code>. You will be asked for MFA, required since October 2025 for the CLI.'),
    ('Your assignments', '<code>az role assignment list --assignee &lt;your-upn&gt; --all -o table</code>'),
    ('One scope', '<code>az role assignment list --scope /subscriptions/&lt;id&gt;/resourceGroups/&lt;rg&gt; -o table</code>'),
    ('Managed identity', '<code>az vm identity show -g &lt;rg&gt; -n &lt;vm&gt;</code>')])}
<p>The commands in the box only read. Begin with your own assignments: <code>az role assignment list --assignee</code> with your name. Many people are surprised at how much they are allowed to do. If you find Owner on a subscription in which you have not worked for a year, then do the right thing and give it back.</p>
{ladder(
    '<p>The office (Entra) and the classroom keys (Azure RBAC).</p>',
    '<p>Scopes and inheritance, built in roles.</p>',
    '<p>Conditional Access, PIM, managed identities, mandatory MFA.</p>',
    '<p>Tier zero protection, legacy API retirement, cross tenant risks.</p>')}
<p>A wrong belief: &ldquo;We have deleted the user, so everything is done.&rdquo; In Azure the assignments of a deleted user remain as entries with &ldquo;identity not found&rdquo;. They do no harm by themselves but show that nobody tidies up. And apps that this user created live on, with their passwords. When somebody leaves, look also at what they have left behind.</p>
{grow('Explain office and classroom keys.', 'Check how far an assignment reaches.', 'Design Azure admin access with PIM and CA.')}
''', kw=['managed identity', 'system assigned', 'user assigned', 'CVE-2025-55241', 'Actor tokens', 'Azure AD Graph', 'az role assignment list', 'Azure CLI'])

K.lesson('recap', 'Chapter summary', f'''
<p>Entra ID administers people, groups and apps, and Azure RBAC administers the machines and data. A Global Administrator can give themselves access to both, so there should be very few of them. An assignment consists of who, what and where, and it flows down from its scope to everything beneath it. Conditional Access decides with each login by means of signals, and PIM gives powerful roles only for hours. Managed identities replace passwords in programs. Old interfaces should be given up in good time.</p>
{recap([
    '<b>Entra ID</b> (Azure AD until July 2023): tenant identity. Entra roles run the directory, Azure roles run resources.',
    '<b>Scopes</b>: management group, subscription, resource group, resource. Roles flow down.',
    '<b>Conditional Access</b> decides per sign in. <b>PIM</b> makes admin roles just in time.',
    '<b>Mandatory MFA</b>: portal from Oct 2024, CLI, PowerShell, IaC and REST changes from 1 Oct 2025.',
    '<b>Managed identities</b> remove secrets. CVE-2025-55241 shows why legacy APIs must go.'],
    'Cloud IAM 2.2: Google Cloud IAM.')}
{files('Two tasks: scope inheritance and a Conditional Access rule.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Microsoft Entra ID was previously called', ['Office ID', 'Azure Active Directory', 'Windows Hello', 'Intune'], 1, 'Renamed July 2023.', 'Same service, new name.')
K.quiz('e', 'Which role controls the directory itself?', ['Reader', 'Global Administrator', 'Contributor', 'Storage Blob Reader'], 1, 'Entra role.', 'Keep very few holders.')
K.quiz('e', 'A role given on a subscription applies to', ['Only the subscription object', 'Everything inside it', 'Nothing', 'Other tenants'], 1, 'Inheritance.', 'Roles flow down.')
K.quiz('m', 'Contributor can', ['Grant access to others', 'Create and change resources but not grant access', 'Only read', 'Delete the tenant'], 1, 'No access management.', 'Owner can grant access.')
K.quiz('m', 'Conditional Access decides using', ['Only passwords', 'Signals such as user, app, device, location and risk', 'Only IP', 'Only time'], 1, 'Signals.', 'Then grant, block or require controls.')
K.quiz('m', 'PIM makes admin roles', ['Permanent', 'Eligible, activated for a short time with MFA and a reason', 'Public', 'Shared'], 1, 'Just in time.', 'Activation is logged.')
K.quiz('m', 'A managed identity removes the need for', ['Logs', 'Stored secrets in code', 'Networks', 'Roles'], 1, 'No secret.', 'Azure manages the credential.')
K.quiz('h', 'From 1 October 2025, Azure requires MFA for', ['Only email', 'Azure CLI, PowerShell, IaC tools and REST create, update and delete', 'Printers', 'Nothing new'], 1, 'Phase 2.', 'Phase 1 covered portals from Oct 2024.')
K.quiz('h', 'CVE-2025-55241 involved', ['SMS', 'Actor tokens and the legacy Azure AD Graph API', 'SAML', 'Kerberos'], 1, 'Legacy API.', 'Cross tenant impersonation risk.')
K.quiz('h', 'Who mostly creates deny assignments in Azure?', ['Every user', 'Azure itself, for example to protect managed resources', 'Attackers', 'Nobody'], 1, 'Platform.', 'They block even when roles allow.')
K.quiz('x', 'Interview: how would you set up admin access to Azure for a team of 12?', ['Give all of them Owner', 'Groups with eligible PIM roles at the smallest scope, phishing resistant MFA through Conditional Access, approval for Owner, two break glass accounts, regular access reviews', 'Share one account', 'Use Global Administrator'], 1, 'JIT plus scope.', 'Standing Owner is the exception.')

K.calc('e', 'Four scope levels: management group, subscription, resource group, resource. A role at the second level covers how many levels including its own?', '3', 'Count down.', ['Subscription.', 'Resource group and resource.', eq('3 levels')], check=3)
K.calc('e', 'PIM activation lasts 4 hours, 5 times a month. Admin hours a month?', '20', 'Multiply.', ['4 &times; 5.', 'Hours.', eq('20')], check=20)
K.calc('m', 'A subscription has 12 resource groups with 30 resources each. Contributor at the subscription reaches how many resources?', '360', 'Multiply.', ['12 &times; 30.', 'Resources.', eq('360')], check=360)
K.calc('m', 'A month has 720 hours. 20 hours of PIM instead of standing admin is what percent of the time, rounded to one decimal?', '2.8', '20 / 720.', ['20 / 720 = 0.0278.', '&times; 100.', eq('about 2.8 percent')], check=2.8)
K.calc('h', 'A tenant has 9 Global Administrators. Microsoft advises fewer than 5. How many must lose the role at least to reach 4?', '5', 'Subtract.', ['9 - 4.', 'Removals.', eq('5')], check=5)
K.calc('h', 'Phase 1 of Azure mandatory MFA began October 2024 and phase 2 on 1 October 2025. How many months apart?', '12', 'Count.', ['October to October.', 'One year.', eq('12 months')], check=12)

K.assign('reach', 'e', 'Scope inheritance',
         '<p>Write <code>reaches(scope, resource)</code>. Compare both paths case insensitively, split on "/". Return True if the scope path is a prefix of the resource path, part by part.</p>',
         '''
def reaches(scope, resource):
    # your code here
    pass
''', [('reaches("/subscriptions/1", "/subscriptions/1/resourceGroups/a")', True), ('reaches("/subscriptions/1/resourceGroups/a", "/subscriptions/1/resourceGroups/ab")', False), ('reaches("/Subscriptions/1", "/subscriptions/1")', True), ('reaches("/subscriptions/1/resourceGroups/a", "/subscriptions/1")', False)],
         '''
def reaches(scope, resource):
    a = scope.rstrip("/").lower().split("/")
    r = resource.rstrip("/").lower().split("/")
    return r[:len(a)] == a
''', 'Compare lists, not strings.', '<p>A plain string prefix would wrongly say group a covers group ab.</p>')
K.assign('carule', 'm', 'A Conditional Access rule',
         '<p>Write <code>ca(role, risk, compliant)</code>. Return "block" if risk is "high" and compliant is False. Return "phishing resistant MFA" if role is "admin". Return "MFA" if risk is "medium" or "high". Otherwise "grant".</p>',
         '''
def ca(role, risk, compliant):
    # your code here
    pass
''', [('ca("user", "low", True)', 'grant'), ('ca("admin", "low", True)', 'phishing resistant MFA'), ('ca("user", "high", False)', 'block'), ('ca("user", "medium", False)', 'MFA')],
         '''
def ca(role, risk, compliant):
    if risk == "high" and not compliant:
        return "block"
    if role == "admin":
        return "phishing resistant MFA"
    if risk in ("medium", "high"):
        return "MFA"
    return "grant"
''', 'Strongest rule first.', '<p>Real Conditional Access applies every matching policy and needs all their controls.</p>')

K.must('Entra ID', 'Renamed from Azure AD in July 2023. Entra roles (Global Administrator) run the directory, Azure RBAC roles run resources.')
K.must('Scopes', 'Management group, subscription, resource group, resource. Assignments flow down. Owner, Contributor, Reader, User Access Administrator. Deny assignments block.')
K.must('Conditional Access and PIM', 'CA decides per sign in from signals. PIM gives eligible roles activated just in time with MFA, reason and approval.')
K.must('Mandatory MFA', 'Portals from Oct 2024. Azure CLI, PowerShell, IaC tools and REST create, update, delete from 1 Oct 2025.')
K.must('Workloads and lessons', 'Managed identities remove secrets. CVE-2025-55241 (Actor tokens, legacy Azure AD Graph, Sep 2025) shows the risk of legacy APIs.')

T = K.topic(
    slug='zt-azure', topic='zt-azure', step=(2, 'Azure and Google Cloud', 'zt-i2', 'How Microsoft Entra ID and Google Cloud decide who may do what.', 'Cloud IAM'),
    title='Microsoft Entra ID and Azure RBAC: roles, scopes, Conditional Access and PIM', short='Entra and Azure', badge='2.1', minutes=50,
    lead='Entra roles and Azure roles, how scopes and inheritance work, Conditional Access and PIM for just in time admin, mandatory MFA for Azure, managed identities, and a cross tenant lesson from 2025.',
    desc='Microsoft Entra ID, Azure AD, tenant, Global Administrator, Azure RBAC, management group, subscription, resource group, Owner, Contributor, Reader, deny assignment, Conditional Access, PIM, managed identity, mandatory MFA, CVE-2025-55241',
    summary='Entra roles, Azure RBAC scopes, Conditional Access, PIM and managed identities.',
    keywords=['Entra ID', 'Azure RBAC', 'Conditional Access', 'PIM', 'managed identity'],
    recap='<p>Keep the office keys rare, give classroom keys at the smallest scope, and only for as long as needed.</p>',
    added='2026-12-07')
