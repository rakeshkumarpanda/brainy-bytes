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
<h3>What grandmother has allowed</h3>
<p>In a large family grandmother says: &ldquo;All my grandchildren may play in my garden.&rdquo; One of the mothers thinks that her son has been cheeky and should not be allowed to. But the garden belongs to grandmother, and she has allowed it. The mother can give him additional things. She cannot take away what comes from above.</p>
{scene('a family tree of permissions', '<p>A grandparent says “all the grandchildren may use the garden”. A parent cannot later say “except my child” with a normal rule, because the grandparent’s rule still applies. Only a special “never” rule can stop it. In Google Cloud, that special rule is a deny policy.</p>')}
<p>Google Cloud works exactly like this. Everything hangs on a tree. At the very top is the organization, which belongs to your domain, for example school.example. Below it are folders, for departments or for &ldquo;production&rdquo; and &ldquo;test&rdquo;. In the folders there are projects, and the project is the most important unit: each belongs to a bill, and everything that you create is in one. At the bottom are the resources, such as a bucket for files.</p>
{table(['Level', 'Example', 'Typical bindings'], [
    ['Organization', 'school.example', 'Org admins, security reviewers, org policies'],
    ['Folder', 'Production, Teaching', 'Team groups with predefined roles'],
    ['Project', 'grades-prod', 'Workload service accounts, project admins'],
    ['Resource', 'Bucket exam-papers', 'Narrow roles on one bucket']])}
<p>At every level one can write down who has which role. This note is called an allow policy. Whoever has a role in a folder has it in all projects in it as well. And if there is another note in the project, both apply. They are added together.</p>
<h3>The trap in it</h3>
<p>Suppose that Ana has the role Editor on the folder &ldquo;Teaching&rdquo;, since three years ago, because it was practical. Now a new project is created in it with confidential reports. The person in charge gives access carefully to two people, looks at the list in the project and is satisfied. Ana is not on this list. But she can read everything all the same, because her role comes from further up.</p>
<p>So whoever wants to know who has access to something must not look only at the thing itself. They have to go up the whole path. The Google Cloud console shows inherited roles too, but you have to switch this on in some places. And there is a tool, the Policy Analyzer, which you can ask directly: &ldquo;Who can read this bucket?&rdquo;</p>
<p>From this follows a rule for giving out: as far down as possible. Further up only what really applies to everybody, for example that the security department may look everywhere.</p>
<h3>How a tree grows from nothing</h3>
<p>A small school begins with one project. Everything is in it: the website, the grades, the experiments of the computer club. After a year somebody from the club deletes a database by mistake, and it was the real one.</p>
<p>So they divide it up. Under the organization there are now two folders, &ldquo;Production&rdquo; and &ldquo;Experiments&rdquo;. In the first are the projects <code>website-prod</code> and <code>grades-prod</code>, in the second everybody can do as they please. The teachers of the club receive Editor on the folder &ldquo;Experiments&rdquo;, and that is all right there. On &ldquo;Production&rdquo; two people have the right to change something, and only for a limited time.</p>
<p>Then they add two rules right at the top: no public storage, and no keys for service accounts. These apply to everything, including the experiments, because a public storage area in an experiment is just as public as anywhere else.</p>
<p>This took one afternoon. The best moment for it is before the second project. The second best is today, since projects can be moved into folders later without anything standing still. Only check beforehand which rights they will inherit in the new place.</p>
''', kw=['Google Cloud IAM', 'resource hierarchy', 'organization', 'folder', 'project', 'allow policy', 'binding', 'inheritance'])

K.lesson('roles', 'Roles, conditions and deny policies', f'''
<h3>Three sizes of key</h3>
<p>Google has three kinds of roles.</p>
<p>The basic ones are called Owner, Editor and Viewer. They come from the early days and are huge. Editor contains several thousand individual permissions, for all services, even for those that you do not know. If somebody gets Editor so that they can upload a file, it is as if you gave somebody a master key so that they can fetch the post.</p>
<p>The predefined ones are made for a task. <code>roles/storage.objectViewer</code> can read objects in the storage and nothing else. There are many hundreds of them. The right one is almost always there, and you only have to look for it.</p>
<p>The custom ones you put together yourself from individual permissions. This is precise but makes work, because you have to maintain them when Google introduces something new. Take them only if no predefined one fits.</p>
{note('Basic roles grant thousands of permissions. Google’s role recommendations, from Policy Intelligence, show which permissions were really used, so you can swap Editor for something smaller.', 'tip')}
<h3>Conditions and prohibitions</h3>
<p>You can attach a condition to a role: &ldquo;only until 31 December&rdquo;, or &ldquo;only for buckets whose name begins with exam&rdquo;. For people from outside who help with a project the date is especially useful. You do not have to remember anything. On the first of January it is over.</p>
<p>And what if you really have to take something away? We are back with grandmother and the garden. For this there is the deny policy. It is a &ldquo;never&rdquo;, and it is checked before all permissions. If it says &ldquo;nobody may delete objects in this project except the group storage-admins&rdquo;, then it does not matter what roles somebody has from above.</p>
{viz('ztgcp')}
<p>In the animation Ana first has the role on the folder School. She wants to delete an object in the bucket exams. Google goes along the path: no prohibition, and a permission from the folder. Allowed.</p>
<p>With the second suggestion there is a prohibition on the project. Now the permission from the folder no longer helps. With the third she only wants to read. The prohibition speaks only of deleting, so reading still works. Try out what happens if you put the permission directly on the bucket. A prohibition further up still wins.</p>
{run('effective')}
<p>The program calculates the same thing for three permissions. Look at the reasons in the output. Reading is allowed by a role on the folder. Creating is allowed by a different role on the project. Deleting is contained in this second role, but the prohibition on the project comes first. If you ever wonder in real life why something works or does not work, you do exactly what this program does: go along the path, first the prohibitions, then the permissions.</p>
<p>Compare this with AWS. There too an explicit prohibition wins, and there too everything is forbidden in the beginning. But in AWS the SCPs from above only limit and never give. In Google Cloud a role from above gives something. If you work in both worlds, this is the difference that causes the most mistakes.</p>
''', kw=['basic roles', 'Editor role', 'predefined roles', 'custom roles', 'IAM Conditions', 'deny policy', 'principal access boundary', 'role recommendations', 'Policy Intelligence'])

K.lesson('sa', 'Service accounts: identities for workloads', f'''
<h3>Employees without a face</h3>
<p>A service account is an account for a program. It has an e-mail address such as web@grades.iam.gserviceaccount.com, but there is no person behind it. You attach it to a machine or a service, and the program running there automatically receives tokens that are valid for an hour.</p>
<p>That would be the whole story, if there were not a button with the words &ldquo;Create key&rdquo;. It produces a file with a private key. Whoever has this file is the service account, from any place in the world, for years. It is so practical: you download it, copy it onto your laptop, and your script runs. And then it is on the laptop, in the backup, in the chat to a colleague and sooner or later in a public repository.</p>
<p>Google has seen so many of these files in the wrong hands that since 3 May 2024 the button has been switched off in new organizations from the outset. Older organizations have to do this themselves. If yours is older, look it up today: the setting is called <code>iam.disableServiceAccountKeyCreation</code>.</p>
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
<p>The program looks at three service accounts. The first is all right: no key, and one narrow role. The second is the default account that Google used to create by itself, and it has Editor. In many older projects every virtual machine runs with it, and each of them can change nearly everything in the project. The third has two keys that somebody has downloaded.</p>
<h3>What to do in place of a key</h3>
<p>There are three situations in which people reach for a key, and for each there is something better.</p>
<p>The program runs in Google Cloud. Then attach the service account to it. No key is needed.</p>
<p>The program runs elsewhere, for example in GitHub or with another provider. Then use federation, which the next chapter explains.</p>
<p>A person wants to try something out with the rights of the service account. Then they borrow its identity for an hour. This is called impersonation. The person needs the right to do so, and in the log there are both names: Ana did it, in the role of the service account. With a key file it would only have said that the service account did it, and nobody would know who was sitting in front of it.</p>
<p>Be careful with this right, though. Whoever may borrow the identity of a powerful service account is just as powerful. It is easily overlooked, since in the list of roles there is only &ldquo;Token Creator&rdquo;, which sounds harmless.</p>
<h3>Who is borrowing whom</h3>
<p>Impersonation sounds complicated, so here it is as a story. The service account <code>etl</code> loads the grades into the data warehouse every night. Tonight something went wrong, and Ana has to repeat it by hand.</p>
<p>In the past she would have had the key file of <code>etl</code> on her laptop. Now she writes <code>--impersonate-service-account=etl@grades...</code> behind her command. Google asks: &ldquo;May Ana borrow the identity of etl?&rdquo; Her role says yes, but only for this one account. She receives a token that is valid for one hour. She repeats the loading. In the log it says: <code>etl</code> wrote, on behalf of Ana.</p>
<p>The next morning there is nothing left on her laptop. If it is stolen in the train, the thief finds no key. And if somebody asks in three weeks who changed the data outside the usual time, the answer takes ten seconds.</p>
<p>Limit this right to the individual service account and do not give it for the entire project. Otherwise Ana can borrow every identity that exists there, including the most powerful one.</p>
''', kw=['service account', 'service account key', 'user managed keys', 'impersonation', 'Service Account Token Creator', 'default compute service account', 'secure by default organization', 'iam.managed.disableServiceAccountKeyCreation'])

K.lesson('practice', 'Putting Google Cloud IAM into practice', f'''
<h3>An afternoon with your own project</h3>
<p>Theory helps only if you have looked at your own environment once. Take one afternoon and one project.</p>
{setup('Look at IAM in a project, read only', [
    ('Install', 'Install the Google Cloud CLI from the official docs, then <code>gcloud version</code>.'),
    ('Sign in', '<code>gcloud auth login</code>, then <code>gcloud config set project &lt;project-id&gt;</code>.'),
    ('Allow policy', '<code>gcloud projects get-iam-policy &lt;project-id&gt; --format=json</code>'),
    ('Service account keys', '<code>gcloud iam service-accounts keys list --iam-account=&lt;sa-email&gt; --managed-by=user</code>'),
    ('Recommendations', '<code>gcloud recommender recommendations list --recommender=google.iam.policy.Recommender --project=&lt;id&gt; --location=global</code>')])}
<p>All the commands only read. The third shows the note of the project: who has which role. Search in it for three words: <code>roles/owner</code>, <code>roles/editor</code> and <code>user:</code>. The first two show roles that are too large. The third shows people who have received something directly and not through a group.</p>
<p>The fourth command lists keys of a service account. If something comes back, look at the date. A key from 2021 that nobody can explain is your first find.</p>
<p>The fifth asks Google for its suggestions. Google observes which permissions were really used in the last 90 days and says, for example: &ldquo;This account has Editor and used eleven permissions out of several thousand. This smaller role would be enough.&rdquo; You do not have to accept it blindly. Something that only happens once a year, such as the annual accounts, does not appear in 90 days. But it is a far better starting point than guessing.</p>
<h3>Three habits</h3>
<p>Give roles to groups. If somebody joins the team, they join the group. If they leave, they leave the group. The rights in twenty projects adjust by themselves.</p>
<p>Separate production and test with folders. Then you can say further up: &ldquo;In production nobody has write access permanently&rdquo;, and it applies to every project that will ever be created in it.</p>
<p>And look in the log. In Google Cloud the log of administrative changes is always switched on and cannot be switched off. Every new role and every new key is in it. Set up a notification for two things: somebody has received Owner, and somebody has created a key. Both should happen so rarely that every message is worth reading.</p>
{ladder(
    '<p>A family tree where permissions flow down.</p>',
    '<p>Roles, conditions, deny policies.</p>',
    '<p>Service accounts without keys, impersonation, secure by default constraints.</p>',
    '<p>Principal access boundaries, organisation wide guard rails, recommender driven clean up.</p>')}
<p>A wrong belief: &ldquo;The bucket is not public, so only we can read it.&rdquo; Between &ldquo;public&rdquo; and &ldquo;only we&rdquo; there is a great deal. There is, for example, the group <code>allAuthenticatedUsers</code>. It sounds as if it meant your employees. It means everyone in the world with a Google account. More than one company has overlooked this.</p>
{grow('Explain the family tree.', 'Work out effective access.', 'Design IAM for a Google Cloud organisation.')}
''', kw=['groups', 'least privilege', 'gcloud projects get-iam-policy', 'admin activity audit logs', 'recommender', 'organization policy'])

K.lesson('recap', 'Chapter summary', f'''
<p>In Google Cloud everything hangs on a tree of organization, folders, projects and resources. Roles are inherited downwards and added together, so you have to check the entire path. Basic roles are far too large, and predefined ones are the rule. Only a deny policy can take away something that comes from above, and it is checked first. Service accounts are attached to programs, without a downloaded key, and people borrow their identity for a short time. Give roles to groups, as far down as possible, and let the recommendations show what is really needed.</p>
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
