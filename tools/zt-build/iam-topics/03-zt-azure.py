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
{talk('Microsoft Entra ID, called Azure Active Directory until July 2023, is the cloud identity provider for Microsoft 365, Azure and thousands of other apps. Each organisation has a tenant with users, groups, devices and app registrations. Two kinds of roles exist and people often mix them up. Entra roles, such as Global Administrator, control the directory itself. Azure roles, such as Owner or Reader, control Azure resources like virtual machines and storage. A Global Administrator can even give themselves access to all Azure subscriptions, which is why that role must be rare and protected.')}
{versus('Entra roles', 'Azure RBAC roles', [
    ['Control', 'The directory: users, apps, policies', 'Azure resources: VMs, storage, networks'],
    ['Examples', 'Global Administrator, Privileged Role Administrator', 'Owner, Contributor, Reader'],
    ['Where assigned', 'Tenant or administrative unit', 'Management group, subscription, resource group, resource'],
    ['Protect with', 'PIM, phishing resistant MFA, few holders', 'PIM, least privilege scopes']])}
{scene('the school office and the classrooms', '<p>The school office keeps the list of every pupil and teacher. Whoever runs the office can add anyone, change anyone, and even give themselves classroom keys. Each classroom has its own keys for its own cupboards. Entra roles run the office. Azure roles open the classroom cupboards.</p>')}
''', kw=['Microsoft Entra ID', 'Azure AD', 'tenant', 'Entra roles', 'Global Administrator', 'Azure RBAC', 'app registration', 'service principal'])

K.lesson('scope', 'Azure RBAC scopes and inheritance', f'''
{talk('An Azure role assignment has three parts: who, which role, and at what scope. Scopes form a tree: management groups at the top, then subscriptions, resource groups and single resources. A role given at one level flows down to everything below it. Give Contributor on a subscription and the person can change every resource group inside it. Give Reader on a single storage account and that is all they see. Deny assignments, mostly created by Azure itself, block actions even when a role allows them. The animation shows how far an assignment reaches.')}
{viz('ztazscope')}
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
{table(['Built in role', 'Can do'], [
    ['Owner', 'Everything, including giving access to others'],
    ['Contributor', 'Create and change resources, but not give access'],
    ['Reader', 'View only'],
    ['User Access Administrator', 'Manage who has access'],
    ['Role Based Access Control Administrator', 'Manage access, can be limited with conditions to certain roles']])}
''', kw=['Azure RBAC', 'scope', 'management group', 'subscription', 'resource group', 'inheritance', 'Owner', 'Contributor', 'Reader', 'deny assignment'])

K.lesson('ca', 'Conditional Access and PIM', f'''
{talk('Conditional Access is the zero trust policy engine of Entra ID. For each sign in it looks at signals, such as who the user is, which app, the device’s compliance, the location and the sign in risk, and then grants, blocks, or grants with conditions such as phishing resistant MFA. Privileged Identity Management, or PIM, makes admin roles eligible instead of permanent: an admin activates the role for a few hours, with a reason, MFA and sometimes approval. Since October 2024 Microsoft requires MFA to sign in to the Azure portal, and from 1 October 2025 also for Azure CLI, PowerShell, infrastructure as code tools and REST calls that change resources.')}
{run('ca')}
{flow('Activating an admin role with PIM', [
    ('Admin', 'PIM', 'Activate Contributor on school-rg for 2 hours, reason: patch web1'),
    ('PIM', 'Admin', 'Sign in again with a passkey (phishing resistant MFA)'),
    ('PIM', 'Approver', 'Optional: approve this activation'),
    ('PIM', 'Azure RBAC', 'Add the active assignment, remove it after 2 hours'),
    ('PIM', 'Audit log', 'Record who, what, why and when')])}
''', kw=['Conditional Access', 'signals', 'grant controls', 'authentication strength', 'PIM', 'Privileged Identity Management', 'eligible assignment', 'mandatory MFA Azure'])

K.lesson('mi', 'Managed identities and a cross tenant lesson', f'''
{talk('Azure workloads should not store secrets. A managed identity is an identity for a resource, such as a virtual machine or function, that Azure manages. The code asks the local endpoint for a token and never sees a password. System assigned identities live and die with the resource. User assigned identities can be shared and managed separately. Even the identity platform itself can have bugs. In July 2025, researcher Dirk-jan Mollema reported CVE-2025-55241: internal Actor tokens together with the old Azure AD Graph API did not check the tenant properly, which could have let someone act as any user, including Global Administrators, in other tenants. Microsoft fixed it quickly and it was disclosed in September 2025. It is a reminder to move off legacy APIs and to keep logs that would show strange admin activity.')}
{case('CVE-2025-55241 Actor tokens', 'Reported July 2025, disclosed September 2025', 'Legacy Actor tokens and the Azure AD Graph API lacked a proper tenant check, allowing cross tenant impersonation.', 'Retire legacy APIs, watch for admin changes made without matching sign in events, and treat the identity provider as tier zero.')}
{setup('Look at your own Azure access, read only', [
    ('Install', 'Install Azure CLI from Microsoft Learn, then <code>az version</code>.'),
    ('Sign in', '<code>az login</code>. You will be asked for MFA, required since October 2025 for the CLI.'),
    ('Your assignments', '<code>az role assignment list --assignee &lt;your-upn&gt; --all -o table</code>'),
    ('One scope', '<code>az role assignment list --scope /subscriptions/&lt;id&gt;/resourceGroups/&lt;rg&gt; -o table</code>'),
    ('Managed identity', '<code>az vm identity show -g &lt;rg&gt; -n &lt;vm&gt;</code>')])}
{ladder(
    '<p>The office (Entra) and the classroom keys (Azure RBAC).</p>',
    '<p>Scopes and inheritance, built in roles.</p>',
    '<p>Conditional Access, PIM, managed identities, mandatory MFA.</p>',
    '<p>Tier zero protection, legacy API retirement, cross tenant risks.</p>')}
{grow('Explain office and classroom keys.', 'Check how far an assignment reaches.', 'Design Azure admin access with PIM and CA.')}
''', kw=['managed identity', 'system assigned', 'user assigned', 'CVE-2025-55241', 'Actor tokens', 'Azure AD Graph', 'az role assignment list', 'Azure CLI'])

K.lesson('recap', 'Chapter summary', f'''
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
