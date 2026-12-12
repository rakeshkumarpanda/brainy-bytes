# Cloud IAM 1.1: access control models. Checked against NIST SP 800-162 (ABAC, 2014), NIST RBAC (INCITS 359), the
# Google Zanzibar paper (USENIX ATC 2019), the Cedar policy language (AWS, open sourced May 2023) and Amazon Verified
# Permissions, Open Policy Agent (CNCF graduated project) and OpenFGA (CNCF), and NIST SP 800-207 (least privilege,
# per request decisions). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-access')
K = Kit()

K.code('rebac', r'''
# Relationship based access: who may view a document follows the links between people, folders and files
edges = {
    ("ana", "editor", "folder:maths"),
    ("folder:maths", "parent", "doc:exam"),
    ("ben", "viewer", "doc:notes"),
}

def can_view(user, doc):
    if (user, "viewer", doc) in edges or (user, "editor", doc) in edges:
        return True
    for (a, rel, b) in edges:                    # editors of a parent folder may view what is inside
        if rel == "parent" and b == doc and ((user, "editor", a) in edges):
            return True
    return False

for user, doc in [("ana", "doc:exam"), ("ben", "doc:exam"), ("ben", "doc:notes")]:
    print(f"{user} view {doc}: {can_view(user, doc)}")
''')

K.lesson('what', 'Authorisation: deciding who may do what', f'''
{talk('Authentication answers who are you. Authorisation answers what may you do. In a school, the headteacher can open every classroom, a teacher can open their own classroom, and a pupil can open the library during break. A computer system needs the same kind of rules, written down so a machine can check them on every request. Zero trust adds two ideas: give the least access needed, and decide again on every request instead of trusting a door that was opened once.')}
{wwh('Rules that decide what each person or machine may do with each resource.',
     'Too much access turns one stolen account into a disaster. Too little stops work.',
     'Write rules with roles, attributes or relationships, check them on every request, and review them often.')}
{scene('keys on a caretaker’s ring', '<p>A school caretaker carries a ring of keys. A new teacher should get one key, for their classroom, not the whole ring. When they change classrooms, the old key should come back. Least privilege is giving the right key, for the right time, and taking it back.</p>')}
''', kw=['authorization', 'authorisation', 'access control', 'least privilege', 'need to know', 'per request decision'])

K.lesson('models', 'RBAC, ABAC and ReBAC', f'''
{talk('Role based access control, or RBAC, groups permissions into roles such as teacher or accountant, and gives people roles. It is simple and easy to review, but roles multiply over time. Attribute based access control, or ABAC, described by NIST in SP 800-162, decides using attributes of the person, the resource, the action and the context, such as department, data label, time and device health. Relationship based access control, or ReBAC, follows links, such as Ana is an editor of the folder that contains this file. Google described its global ReBAC system, Zanzibar, in a 2019 paper, and open projects such as OpenFGA follow it. The animation lets you send the same request through each model.')}
{viz('ztabac')}
{table(['Model', 'Decides with', 'Good for', 'Watch out for'], [
    ['RBAC', 'Roles', 'Staff job functions', 'Role explosion, stale roles'],
    ['ABAC', 'Attributes and context', 'Fine rules, device and time checks', 'Rules are hard to review'],
    ['ReBAC', 'Relationships in a graph', 'Sharing in apps like documents', 'Needs a graph service'],
    ['Policy based (PBAC)', 'Policies in a language such as Cedar or Rego', 'Central, testable rules', 'Policy sprawl without tests']])}
{run('rebac')}
''', kw=['RBAC', 'ABAC', 'ReBAC', 'NIST SP 800-162', 'Zanzibar', 'OpenFGA', 'roles', 'attributes', 'relationships', 'role explosion'])

K.lesson('policy', 'Policies as code', f'''
{talk('Modern systems write authorisation rules in a policy language, keep them in version control and test them like code. Open Policy Agent uses a language called Rego and is a graduated CNCF project. Cedar, open sourced by AWS in May 2023, powers Amazon Verified Permissions. Both separate the decision, made by a policy engine, from the enforcement, done by the app or gateway. That matches the zero trust model of a policy decision point and a policy enforcement point. The program evaluates a small ABAC policy with a default deny in three languages.')}
{poly('abac', 'A tiny ABAC policy with default deny', py=r"""
def decide(user, action, resource, ctx):
    if not ctx["device_managed"]:
        return "deny: unmanaged device"
    if action == "read" and user["dept"] == resource["dept"]:
        return "permit: same department"
    if action == "read" and resource["label"] == "public":
        return "permit: public"
    if action == "approve" and "manager" in user["roles"] and resource["amount"] <= 5000:
        return "permit: manager under limit"
    return "deny: no rule matched"

ana = {"dept": "finance", "roles": ["manager"]}
cases = [
    ("read", {"dept": "finance", "label": "internal", "amount": 0}, {"device_managed": True}),
    ("read", {"dept": "hr", "label": "internal", "amount": 0}, {"device_managed": True}),
    ("approve", {"dept": "finance", "label": "internal", "amount": 9000}, {"device_managed": True}),
    ("read", {"dept": "finance", "label": "internal", "amount": 0}, {"device_managed": False}),
]
for action, res, ctx in cases:
    print(action, res["dept"], "->", decide(ana, action, res, ctx))
""", js=r"""
function decide(user, action, resource, ctx) {
  if (!ctx.device_managed) return "deny: unmanaged device";
  if (action === "read" && user.dept === resource.dept) return "permit: same department";
  if (action === "read" && resource.label === "public") return "permit: public";
  if (action === "approve" && user.roles.includes("manager") && resource.amount <= 5000) return "permit: manager under limit";
  return "deny: no rule matched";
}

const ana = { dept: "finance", roles: ["manager"] };
const cases = [
  ["read", { dept: "finance", label: "internal", amount: 0 }, { device_managed: true }],
  ["read", { dept: "hr", label: "internal", amount: 0 }, { device_managed: true }],
  ["approve", { dept: "finance", label: "internal", amount: 9000 }, { device_managed: true }],
  ["read", { dept: "finance", label: "internal", amount: 0 }, { device_managed: false }],
];
for (const [action, res, ctx] of cases) {
  console.log(action, res.dept, "->", decide(ana, action, res, ctx));
}
""", ts=r"""
interface User { dept: string; roles: string[] }
interface Res { dept: string; label: string; amount: number }
interface Ctx { device_managed: boolean }

function decide(user: User, action: string, resource: Res, ctx: Ctx): string {
  if (!ctx.device_managed) return "deny: unmanaged device";
  if (action === "read" && user.dept === resource.dept) return "permit: same department";
  if (action === "read" && resource.label === "public") return "permit: public";
  if (action === "approve" && user.roles.includes("manager") && resource.amount <= 5000) return "permit: manager under limit";
  return "deny: no rule matched";
}

const ana: User = { dept: "finance", roles: ["manager"] };
const cases: [string, Res, Ctx][] = [
  ["read", { dept: "finance", label: "internal", amount: 0 }, { device_managed: true }],
  ["read", { dept: "hr", label: "internal", amount: 0 }, { device_managed: true }],
  ["approve", { dept: "finance", label: "internal", amount: 9000 }, { device_managed: true }],
  ["read", { dept: "finance", label: "internal", amount: 0 }, { device_managed: false }],
];
for (const [action, res, ctx] of cases) {
  console.log(action, res.dept, "->", decide(ana, action, res, ctx));
}
""")}
''', kw=['policy as code', 'Open Policy Agent', 'OPA', 'Rego', 'Cedar', 'Amazon Verified Permissions', 'PDP', 'PEP', 'default deny'])

K.lesson('jit', 'Least privilege in time: just in time access', f'''
{talk('Least privilege is not only about which permissions, but also about when. A database administrator does not need admin rights at 3 in the morning on a Sunday. Just in time access gives a role for a short window, after a request, sometimes with approval and a reason, and then takes it away automatically. Every cloud offers a form of it, such as Privileged Identity Management in Microsoft Entra, temporary elevated access in AWS IAM Identity Center, and Privileged Access Manager in Google Cloud. Standing admin rights become the exception.')}
{table(['Practice', 'What it means'], [
    ['Default deny', 'If no rule allows it, the answer is no'],
    ['Just in time', 'Admin rights only for a short window after a request'],
    ['Just enough', 'The smallest role that does the job'],
    ['Break glass accounts', 'Two emergency accounts, strongly protected, watched closely'],
    ['Access reviews', 'Owners confirm who still needs access, regularly'],
    ['Separation of duties', 'The person who requests a payment is not the one who approves it']])}
{ladder(
    '<p>Authorisation decides who may do what.</p>',
    '<p>RBAC, ABAC and ReBAC with examples.</p>',
    '<p>Policies as code, default deny, just in time access.</p>',
    '<p>Central PDP and PEP design, Cedar and Rego testing, separation of duties at scale.</p>')}
{grow('Explain the caretaker’s keys.', 'Write an ABAC rule with default deny.', 'Design authorisation for a large platform.')}
''', kw=['just in time access', 'JIT', 'PIM', 'standing privileges', 'break glass', 'access review', 'separation of duties'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Authorisation</b>: what you may do, decided on every request, least privilege.',
    '<b>Models</b>: RBAC (roles), ABAC (attributes, NIST SP 800-162), ReBAC (relationships, Zanzibar 2019).',
    '<b>Policies as code</b>: OPA with Rego, Cedar (open sourced May 2023). Separate PDP and PEP. Default deny.',
    '<b>Time</b>: just in time admin, break glass accounts, access reviews, separation of duties.'],
    'Cloud IAM 1.2: AWS IAM.')}
{files('Two tasks: an RBAC check and an ABAC rule.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Authorisation answers', ['Who are you?', 'What may you do?', 'Where are you?', 'When were you born?'], 1, 'Permissions.', 'Authentication answers who.')
K.quiz('e', 'Least privilege means', ['Everyone is admin', 'Only the access needed, for as long as needed', 'No access ever', 'Shared accounts'], 1, 'Smallest key.', 'And take it back after.')
K.quiz('e', 'Default deny means', ['Allow unless blocked', 'Refuse unless a rule allows', 'Ask the user', 'Log only'], 1, 'No rule, no access.', 'Safer by default.')
K.quiz('m', 'RBAC gives permissions through', ['Attributes', 'Roles', 'Relationships', 'Passwords'], 1, 'Job functions.', 'Simple but roles multiply.')
K.quiz('m', 'ABAC can use', ['Only roles', 'Attributes of user, resource, action and context such as device health', 'Only time', 'Only IP'], 1, 'Many inputs.', 'NIST SP 800-162.')
K.quiz('m', 'ReBAC decides by', ['Roles', 'Relationships, such as editor of the parent folder', 'Passwords', 'Time'], 1, 'Graph.', 'Google Zanzibar.')
K.quiz('m', 'Cedar is', ['A database', 'A policy language open sourced by AWS', 'A SAML tool', 'A firewall'], 1, 'Policy language.', 'Used by Amazon Verified Permissions.')
K.quiz('h', 'In zero trust terms, the policy engine is the', ['PEP', 'PDP', 'IdP', 'SP'], 1, 'Decision point.', 'The PEP enforces it.')
K.quiz('h', 'Just in time access reduces', ['Login speed', 'Standing privileges that an attacker could abuse at any time', 'Password length', 'Logs'], 1, 'Time window.', 'Rights vanish after use.')
K.quiz('h', 'Separation of duties means', ['Two passwords', 'One person cannot both request and approve the same risky action', 'Two offices', 'Separate networks'], 1, 'Two people.', 'Stops fraud and mistakes.')
K.quiz('x', 'Interview: your company has 900 roles for 1200 people. What do you do?', ['Add more roles', 'Mine actual usage, merge and remove roles, move fine rules into ABAC or ReBAC policies, add owners and reviews, and use JIT for admin', 'Make everyone admin', 'Ignore it'], 1, 'Role explosion.', 'Clean up with data.')

K.calc('e', 'A team has 6 people and 3 roles. If each person gets exactly 1 role, how many role assignments?', '6', 'One each.', ['6 people.', '1 role each.', eq('6')], check=6)
K.calc('e', 'Admin access is granted for 2 hours, 3 times a week. How many admin hours a week?', '6', 'Multiply.', ['2 &times; 3.', 'Hours.', eq('6 hours, instead of 168 standing')], check=6)
K.calc('m', 'Standing admin is 168 hours a week. JIT gives 6. What percent less exposure, rounded?', '96', '(168 - 6) / 168.', ['162 / 168 = 0.964.', '&times; 100.', eq('about 96 percent')], check=96)
K.calc('m', 'An ABAC rule checks 4 attributes, each with 2 values. How many combinations?', '16', '2 to the 4.', ['2 &times; 2 &times; 2 &times; 2.', 'Combinations.', eq('16')], check=16)
K.calc('h', '900 roles for 1200 people. After clean up there are 120 roles. What percent fewer roles?', '87', '780 / 900.', ['900 - 120 = 780.', '780 / 900 = 0.867.', eq('about 87 percent')], check=87)
K.calc('h', 'A review finds 18 percent of 2500 grants unused. How many grants removed?', '450', 'Percent.', ['2500 &times; 0.18.', 'Grants.', eq('450')], check=450)

K.assign('rbac', 'e', 'An RBAC check',
         '<p>Write <code>allowed(roles_of_user, perms_of_role, perm)</code>. roles_of_user is a list of role names, perms_of_role a dict from role to a list of permissions. Return True if any role has perm.</p>',
         '''
def allowed(roles_of_user, perms_of_role, perm):
    # your code here
    pass
''', [('allowed(["teacher"], {"teacher": ["grade", "read"]}, "grade")', True), ('allowed(["pupil"], {"pupil": ["read"]}, "grade")', False), ('allowed([], {}, "read")', False), ('allowed(["x", "y"], {"x": [], "y": ["read"]}, "read")', True)],
         '''
def allowed(roles_of_user, perms_of_role, perm):
    return any(perm in perms_of_role.get(r, []) for r in roles_of_user)
''', 'any() over roles.', '<p>Use get with a default so an unknown role gives no permissions.</p>')
K.assign('abac', 'm', 'An ABAC rule',
         '<p>Write <code>decide(user, res, ctx)</code>. Deny if ctx["mfa"] is False. Permit if user["dept"] equals res["dept"] or res["label"] is "public". Otherwise deny. Return "permit" or "deny".</p>',
         '''
def decide(user, res, ctx):
    # your code here
    pass
''', [('decide({"dept": "a"}, {"dept": "a", "label": "x"}, {"mfa": True})', 'permit'), ('decide({"dept": "a"}, {"dept": "b", "label": "public"}, {"mfa": True})', 'permit'), ('decide({"dept": "a"}, {"dept": "b", "label": "x"}, {"mfa": True})', 'deny'), ('decide({"dept": "a"}, {"dept": "a", "label": "x"}, {"mfa": False})', 'deny')],
         '''
def decide(user, res, ctx):
    if not ctx["mfa"]:
        return "deny"
    if user["dept"] == res["dept"] or res["label"] == "public":
        return "permit"
    return "deny"
''', 'Context first, then rules, then default deny.', '<p>Putting the context check first means no rule can skip it.</p>')

K.must('Authorisation', 'What you may do, decided on every request. Least privilege and default deny.')
K.must('Models', 'RBAC roles, ABAC attributes and context (NIST SP 800-162), ReBAC relationships (Google Zanzibar 2019, OpenFGA).')
K.must('Policies as code', 'OPA and Rego (CNCF graduated), Cedar (AWS, open sourced May 2023, Amazon Verified Permissions). PDP decides, PEP enforces.')
K.must('Time', 'Just in time admin (Entra PIM, AWS temporary elevated access, Google Privileged Access Manager), break glass accounts, access reviews.')
K.must('Separation of duties', 'Request and approve by different people for risky actions.')

T = K.topic(
    slug='zt-access', topic='zt-access', step=(1, 'Who may do what', 'zt-i1', 'Access models, then how AWS decides every request.', 'Cloud IAM'),
    title='Access control models: RBAC, ABAC, ReBAC, policies as code and just in time access', short='Access models', badge='1.1', minutes=45,
    lead='What authorisation means, how role, attribute and relationship based models decide, writing policies as code with OPA and Cedar, and keeping privilege small in time with just in time access.',
    desc='authorization, least privilege, default deny, RBAC, ABAC, ReBAC, NIST SP 800-162, Zanzibar, OpenFGA, Open Policy Agent, Rego, Cedar, Amazon Verified Permissions, PDP, PEP, just in time access, PIM, separation of duties',
    summary='RBAC, ABAC, ReBAC, policy as code and JIT access.',
    keywords=['RBAC', 'ABAC', 'ReBAC', 'policy as code', 'least privilege'],
    recap='<p>The right key, for the right door, for the right time, checked every time.</p>',
    added='2026-12-07')
