# Cloud IAM 2.2: Google Cloud IAM. Checked against Google Cloud IAM documentation (resource hierarchy of organization,
# folders, projects and resources, allow policies inherited and combined, basic roles Owner, Editor, Viewer, predefined
# and custom roles, IAM Conditions, IAM deny policies checked before allow policies, principal access boundary policies,
# service accounts and impersonation, role recommendations), and the security baseline constraints enforced for
# organizations created on or after 3 May 2024 (service account key creation and upload disabled, no automatic Editor
# grant to default service accounts, domain restricted sharing, uniform bucket level access). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, setup

chapter('zt-gcp')
K = Kit()

K.code('effective', r'''
# Effective access in Google Cloud: allow policies along the path are combined, deny policies are checked first
path = ["organizations/100", "folders/school", "projects/grades"]
allow = {
    "organizations/100": {"group:it-admins": {"roles/viewer"}},
    "folders/school": {"user:ana": {"roles/storage.objectViewer"}},
    "projects/grades": {"user:ana": {"roles/storage.objectAdmin"}},
}
deny = {"projects/grades": {"user:ana": {"storage.objects.delete"}}}
role_perms = {"roles/storage.objectViewer": {"storage.objects.get", "storage.objects.list"},
              "roles/storage.objectAdmin": {"storage.objects.get", "storage.objects.list", "storage.objects.create", "storage.objects.delete"},
              "roles/viewer": {"storage.objects.list"}}

def can(principal, perm):
    for node in path:
        if perm in deny.get(node, {}).get(principal, set()):
            return f"denied by deny policy on {node}"
    for node in path:
        for role in allow.get(node, {}).get(principal, set()):
            if perm in role_perms[role]:
                return f"allowed by {role} on {node}"
    return "no allow: denied"

for perm in ["storage.objects.get", "storage.objects.create", "storage.objects.delete"]:
    print(f"ana {perm:24} -> {can('user:ana', perm)}")
''')

K.lesson('tree', 'The resource hierarchy and inherited policies', f'''
{talk('Google Cloud arranges everything in a tree. At the top is the organization, tied to your company domain. Below it are folders, often for departments or environments, then projects, and inside projects the actual resources such as storage buckets and virtual machines. Each level can have an allow policy, a list of bindings that say which principals get which roles. Policies are inherited and combined: what you are allowed at a folder, you are also allowed in every project under it. You cannot take away inside a project what a folder already gave. That is what deny policies are for.')}
{scene('a family tree of permissions', '<p>A grandparent says “all the grandchildren may use the garden”. A parent cannot later say “except my child” with a normal rule, because the grandparent’s rule still applies. Only a special “never” rule can stop it. In Google Cloud, that special rule is a deny policy.</p>')}
{table(['Level', 'Example', 'Typical bindings'], [
    ['Organization', 'school.example', 'Org admins, security reviewers, org policies'],
    ['Folder', 'Production, Teaching', 'Team groups with predefined roles'],
    ['Project', 'grades-prod', 'Workload service accounts, project admins'],
    ['Resource', 'Bucket exam-papers', 'Narrow roles on one bucket']])}
''', kw=['Google Cloud IAM', 'resource hierarchy', 'organization', 'folder', 'project', 'allow policy', 'binding', 'inheritance'])

K.lesson('roles', 'Roles, conditions and deny policies', f'''
{talk('Google Cloud has three kinds of roles. Basic roles, Owner, Editor and Viewer, are very broad and should be avoided in production. Predefined roles, such as roles/storage.objectViewer, are made by Google for one service. Custom roles let you pick exact permissions. IAM Conditions add rules such as only until a date or only for buckets whose name starts with exam. Deny policies are checked before allow policies and can block a permission whatever roles say. Principal access boundary policies limit which resources a principal can ever be allowed to reach. The animation evaluates one request through the tree.')}
{viz('ztgcp')}
{run('effective')}
{note('Basic roles grant thousands of permissions. Google’s role recommendations, from Policy Intelligence, show which permissions were really used, so you can swap Editor for something smaller.', 'tip')}
''', kw=['basic roles', 'Editor role', 'predefined roles', 'custom roles', 'IAM Conditions', 'deny policy', 'principal access boundary', 'role recommendations', 'Policy Intelligence'])

K.lesson('sa', 'Service accounts: identities for workloads', f'''
{talk('A service account is an identity for code, such as a Cloud Run service or a VM. Attach it to the workload and the code gets short lived tokens automatically. The risky habit is downloading a JSON key for a service account, because a key never expires by itself and often ends up in a repository or a laptop. For organizations created on or after 3 May 2024, Google enforces a security baseline by default: service account key creation and upload are disabled, default service accounts no longer get the Editor role automatically, sharing is restricted to your own domain, and buckets use uniform access. People who need to act as a service account should impersonate it with the Service Account Token Creator role, which is logged, instead of holding its key.')}
{poly('keys', 'Find risky service account settings', py=r"""
accounts = [
    {"email": "web@grades.iam.gserviceaccount.com", "user_keys": 0, "roles": ["roles/storage.objectViewer"]},
    {"email": "123-compute@developer.gserviceaccount.com", "user_keys": 0, "roles": ["roles/editor"]},
    {"email": "etl@grades.iam.gserviceaccount.com", "user_keys": 2, "roles": ["roles/bigquery.dataEditor"]},
]
BASIC = {"roles/owner", "roles/editor", "roles/viewer"}

for a in accounts:
    issues = []
    if a["user_keys"]:
        issues.append(f"{a['user_keys']} user managed keys")
    if BASIC & set(a["roles"]):
        issues.append("basic role")
    if a["email"].endswith("-compute@developer.gserviceaccount.com"):
        issues.append("default compute account in use")
    print(a["email"].split("@")[0], "->", "; ".join(issues) if issues else "ok")
""", js=r"""
const accounts = [
  { email: "web@grades.iam.gserviceaccount.com", user_keys: 0, roles: ["roles/storage.objectViewer"] },
  { email: "123-compute@developer.gserviceaccount.com", user_keys: 0, roles: ["roles/editor"] },
  { email: "etl@grades.iam.gserviceaccount.com", user_keys: 2, roles: ["roles/bigquery.dataEditor"] },
];
const BASIC = new Set(["roles/owner", "roles/editor", "roles/viewer"]);

for (const a of accounts) {
  const issues = [];
  if (a.user_keys) issues.push(`${a.user_keys} user managed keys`);
  if (a.roles.some(r => BASIC.has(r))) issues.push("basic role");
  if (a.email.endsWith("-compute@developer.gserviceaccount.com")) issues.push("default compute account in use");
  console.log(a.email.split("@")[0], "->", issues.length ? issues.join("; ") : "ok");
}
""", ts=r"""
interface SA { email: string; user_keys: number; roles: string[] }
const accounts: SA[] = [
  { email: "web@grades.iam.gserviceaccount.com", user_keys: 0, roles: ["roles/storage.objectViewer"] },
  { email: "123-compute@developer.gserviceaccount.com", user_keys: 0, roles: ["roles/editor"] },
  { email: "etl@grades.iam.gserviceaccount.com", user_keys: 2, roles: ["roles/bigquery.dataEditor"] },
];
const BASIC = new Set<string>(["roles/owner", "roles/editor", "roles/viewer"]);

for (const a of accounts) {
  const issues: string[] = [];
  if (a.user_keys) issues.push(`${a.user_keys} user managed keys`);
  if (a.roles.some(r => BASIC.has(r))) issues.push("basic role");
  if (a.email.endsWith("-compute@developer.gserviceaccount.com")) issues.push("default compute account in use");
  console.log(a.email.split("@")[0], "->", issues.length ? issues.join("; ") : "ok");
}
""")}
''', kw=['service account', 'service account key', 'user managed keys', 'impersonation', 'Service Account Token Creator', 'default compute service account', 'secure by default organization', 'iam.managed.disableServiceAccountKeyCreation'])

K.lesson('practice', 'Putting Google Cloud IAM into practice', f'''
{talk('Grant roles to groups, not single people, so joining and leaving a team updates access by itself. Grant at the lowest level that works, usually the project or the resource. Replace basic roles with predefined or custom ones, using role recommendations. Keep the secure by default organization policies on, and use workload identity federation, covered next, for code running outside Google Cloud. Watch the admin activity audit logs, which are always on, for new policy bindings and key creation.')}
{setup('Look at IAM in a project, read only', [
    ('Install', 'Install the Google Cloud CLI from the official docs, then <code>gcloud version</code>.'),
    ('Sign in', '<code>gcloud auth login</code>, then <code>gcloud config set project &lt;project-id&gt;</code>.'),
    ('Allow policy', '<code>gcloud projects get-iam-policy &lt;project-id&gt; --format=json</code>'),
    ('Service account keys', '<code>gcloud iam service-accounts keys list --iam-account=&lt;sa-email&gt; --managed-by=user</code>'),
    ('Recommendations', '<code>gcloud recommender recommendations list --recommender=google.iam.policy.Recommender --project=&lt;id&gt; --location=global</code>')])}
{ladder(
    '<p>A family tree where permissions flow down.</p>',
    '<p>Roles, conditions, deny policies.</p>',
    '<p>Service accounts without keys, impersonation, secure by default constraints.</p>',
    '<p>Principal access boundaries, organisation wide guard rails, recommender driven clean up.</p>')}
{grow('Explain the family tree.', 'Work out effective access.', 'Design IAM for a Google Cloud organisation.')}
''', kw=['groups', 'least privilege', 'gcloud projects get-iam-policy', 'admin activity audit logs', 'recommender', 'organization policy'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Hierarchy</b>: organization, folders, projects, resources. Allow policies flow down and combine.',
    '<b>Roles</b>: avoid basic roles, use predefined or custom, add IAM Conditions.',
    '<b>Deny policies</b> are checked first. Principal access boundaries cap reach.',
    '<b>Service accounts</b>: attach, do not download keys. Secure by default orgs (from 3 May 2024) block key creation.',
    '<b>Practice</b>: groups, lowest scope, role recommendations, audit logs.'],
    'Cloud IAM 3.1: workload identity without secrets.')}
{files('Two tasks: effective access with deny, and finding risky bindings.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What sits at the top of the Google Cloud hierarchy?', ['Project', 'Organization', 'Bucket', 'Folder'], 1, 'Top.', 'Tied to your domain.')
K.quiz('e', 'A role granted on a folder applies to', ['Only the folder', 'Every project and resource under it', 'Other organisations', 'Nothing'], 1, 'Inheritance.', 'Allow policies combine down the tree.')
K.quiz('e', 'Which roles should be avoided in production?', ['Predefined', 'Basic roles such as Editor', 'Custom', 'Conditions'], 1, 'Too broad.', 'Thousands of permissions.')
K.quiz('m', 'A deny policy is checked', ['After allow', 'Before allow, and it wins', 'Never', 'Only on weekends'], 1, 'First.', 'It blocks whatever roles say.')
K.quiz('m', 'IAM Conditions let you', ['Remove logs', 'Add rules such as time limits or resource name prefixes to a binding', 'Encrypt data', 'Rename projects'], 1, 'Conditional binding.', 'Good for temporary access.')
K.quiz('m', 'Why avoid service account keys?', ['They are slow', 'They do not expire by themselves and leak easily', 'They are free', 'They need MFA'], 1, 'Long lived secret.', 'Attach accounts or use federation.')
K.quiz('m', 'Instead of holding a service account key, a person should', ['Email it', 'Impersonate the account with Token Creator, which is logged', 'Use Editor', 'Share a password'], 1, 'Impersonation.', 'Short lived tokens.')
K.quiz('h', 'Organizations created on or after 3 May 2024 have by default', ['No IAM', 'Service account key creation and upload disabled, among other baseline constraints', 'Public buckets', 'Basic roles everywhere'], 1, 'Secure by default.', 'Seven baseline constraints.')
K.quiz('h', 'Principal access boundary policies', ['Grant roles', 'Limit which resources a principal can ever be allowed to access', 'Encrypt keys', 'Create folders'], 1, 'Boundary.', 'A cap on reach.')
K.quiz('h', 'Role recommendations come from', ['Guesswork', 'Policy Intelligence analysing which permissions were actually used', 'Billing', 'DNS'], 1, 'Usage data.', 'Helps replace Editor.')
K.quiz('x', 'Interview: a data team uses Editor on the whole production folder. Fix it.', ['Add Owner', 'Use recommendations to find used permissions, grant predefined or custom roles to a group at project or dataset level, add conditions for temporary needs, deny policies for destructive actions, and review', 'Remove all access', 'Ignore it'], 1, 'Narrow and group.', 'Least privilege with data.')

K.calc('e', 'An organisation has 3 folders with 4 projects each. A role on the organisation reaches how many projects?', '12', 'Multiply.', ['3 &times; 4.', 'Projects.', eq('12')], check=12)
K.calc('e', 'A role on one folder reaches how many of those projects?', '4', 'One folder.', ['Each folder has 4.', 'Only one folder.', eq('4')], check=4)
K.calc('m', 'Editor grants about 10000 permissions in this example. A custom role keeps 25. What percent is kept, as a decimal?', '0.25', '25 / 10000.', ['25 / 10000 = 0.0025.', '&times; 100.', eq('0.25 percent')], check=0.25)
K.calc('m', 'A key leaks and nobody notices for 200 days. With attached service accounts, tokens last 1 hour. How many hours of exposure did the key give?', '4800', 'Days to hours.', ['200 &times; 24.', 'Hours.', eq('4800 hours')], check=4800)
K.calc('h', '60 service accounts, 25 percent have user managed keys. How many keys to remove if each has 2?', '30', 'Accounts then keys.', ['60 &times; 0.25 = 15 accounts.', '15 &times; 2.', eq('30 keys')], check=30)
K.calc('h', 'The baseline lists 7 constraints. An old organisation has 3 turned on. How many to add?', '4', 'Subtract.', ['7 - 3.', 'Constraints.', eq('4')], check=4)

K.assign('eff', 'e', 'Effective access with deny',
         '<p>Write <code>can(perm, allowed, denied)</code>. allowed and denied are sets of permissions gathered from the whole path. Return "deny" if perm is in denied, "allow" if in allowed, else "deny".</p>',
         '''
def can(perm, allowed, denied):
    # your code here
    pass
''', [('can("a", {"a"}, set())', 'allow'), ('can("a", {"a"}, {"a"})', 'deny'), ('can("b", {"a"}, set())', 'deny')],
         '''
def can(perm, allowed, denied):
    if perm in denied:
        return "deny"
    return "allow" if perm in allowed else "deny"
''', 'Deny first.', '<p>Google Cloud evaluates deny policies before allow policies.</p>')
K.assign('risky', 'm', 'Find risky bindings',
         '<p>Write <code>risky(bindings)</code>. bindings is a list of (member, role) pairs. Return a sorted list of members who hold "roles/owner" or "roles/editor". Return each member once.</p>',
         '''
def risky(bindings):
    # your code here
    pass
''', [('risky([("group:dev", "roles/editor"), ("user:ana", "roles/viewer")])', ['group:dev']), ('risky([("user:ben", "roles/owner"), ("user:ben", "roles/editor")])', ['user:ben']), ('risky([])', [])],
         '''
def risky(bindings):
    out = set()
    for member, role in bindings:
        if role in ("roles/owner", "roles/editor"):
            out.add(member)
    return sorted(out)
''', 'A set keeps each member once.', '<p>Basic roles are the first thing an IAM review removes.</p>')

K.must('Hierarchy', 'Organization, folders, projects, resources. Allow policies are inherited and combined down the tree.')
K.must('Roles', 'Basic (Owner, Editor, Viewer: avoid), predefined, custom. IAM Conditions add time or resource rules.')
K.must('Deny and boundaries', 'Deny policies are checked before allow and win. Principal access boundary policies cap which resources a principal can reach.')
K.must('Service accounts', 'Attach to workloads, impersonate with Token Creator, avoid keys. Orgs created on or after 3 May 2024 disable key creation and upload by default.')
K.must('Practice', 'Grant to groups at the lowest scope, use role recommendations, watch admin activity audit logs.')

T = K.topic(
    slug='zt-gcp', topic='zt-gcp', step=(2, 'Azure and Google Cloud', 'zt-i2', 'How Microsoft Entra ID and Google Cloud decide who may do what.', 'Cloud IAM'),
    title='Google Cloud IAM: hierarchy, roles, deny policies and service accounts', short='Google Cloud IAM', badge='2.2', minutes=45,
    lead='How the organization, folder and project tree passes permissions down, basic versus predefined and custom roles, deny policies and access boundaries, safe service accounts, and the secure by default baseline from May 2024.',
    desc='Google Cloud IAM, resource hierarchy, organization, folder, project, allow policy, basic roles, predefined roles, custom roles, IAM Conditions, deny policy, principal access boundary, service account, keys, impersonation, secure by default organization',
    summary='GCP hierarchy, roles, deny policies and service accounts.',
    keywords=['Google Cloud IAM', 'deny policy', 'service account', 'basic roles', 'hierarchy'],
    recap='<p>Permissions flow down the tree, deny stops them, and code gets identities without keys.</p>',
    added='2026-12-07')
