# Cloud IAM 1.2: AWS IAM. Checked against the AWS IAM User Guide (policy evaluation logic: explicit deny, SCPs, RCPs,
# resource based policies, identity based policies, permissions boundaries, session policies), the AWS announcements of
# resource control policies (Nov 2024), centralized root access for member accounts (Nov 2024), root user MFA enforcement
# (management accounts May 2024, standalone June 2024, all account types announced 17 Jun 2025, passkeys supported, up to
# 8 MFA devices), IAM Access Analyzer unused access findings (Nov 2023), IMDSv2 (Nov 2019), and public reports on the
# Capital One breach (July 2019, SSRF to instance metadata role credentials, about 106 million people). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, setup

chapter('zt-aws')
K = Kit()

K.code('policy', r'''
# Read an IAM policy the way AWS does: find statements that match the action and resource
import fnmatch, json

policy = json.loads("""{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow", "Action": ["s3:GetObject", "s3:ListBucket"], "Resource": ["arn:aws:s3:::reports", "arn:aws:s3:::reports/*"]},
    {"Effect": "Deny", "Action": "s3:*", "Resource": "arn:aws:s3:::reports/salaries/*"}
  ]
}""")

def as_list(x):
    return x if isinstance(x, list) else [x]

def decide(action, resource):
    allow = False
    for s in policy["Statement"]:
        if any(fnmatch.fnmatchcase(action, a) for a in as_list(s["Action"])) and any(fnmatch.fnmatchcase(resource, r) for r in as_list(s["Resource"])):
            if s["Effect"] == "Deny":
                return "explicit deny"
            allow = True
    return "allow" if allow else "implicit deny"

for action, res in [("s3:GetObject", "arn:aws:s3:::reports/q3.pdf"), ("s3:GetObject", "arn:aws:s3:::reports/salaries/ana.pdf"), ("s3:PutObject", "arn:aws:s3:::reports/q3.pdf")]:
    print(f"{action:13} {res.split(':::')[1]:24} -> {decide(action, res)}")
''')

K.lesson('basics', 'The pieces of AWS IAM', f'''
{talk('In AWS, everything that can act is a principal: the root user that owns the account, IAM users, IAM roles, and federated people who sign in through your identity provider. Permissions come from JSON policies. A policy says Effect Allow or Deny, a list of Actions such as s3:GetObject, a list of Resources named by ARN, and optional Conditions. The modern way is to avoid long lived IAM users. People sign in through IAM Identity Center with your company identity provider and get short lived role sessions. Workloads use roles too, so nobody stores access keys.')}
{table(['Principal', 'Use it for', 'Avoid'], [
    ['Root user', 'A few account tasks only, protected with MFA such as a passkey', 'Daily work, access keys'],
    ['IAM Identity Center users', 'People, through your identity provider', 'Separate passwords per account'],
    ['IAM roles', 'Workloads and people, with temporary credentials', 'Wildcard trust policies'],
    ['IAM users with access keys', 'Rare legacy cases only', 'Long lived keys in code']])}
{run('policy')}
{scene('the hotel key cards', '<p>A hotel gives guests key cards that open their room until checkout day, never a master key. AWS roles are those key cards: temporary, limited, and they stop working by themselves. The root user is the master key, kept in the safe.</p>')}
''', kw=['AWS IAM', 'principal', 'root user', 'IAM user', 'IAM role', 'IAM Identity Center', 'policy', 'ARN', 'Effect', 'Action', 'Resource', 'Condition'])

K.lesson('eval', 'How AWS decides: the evaluation logic', f'''
{talk('AWS starts from deny. An explicit Deny anywhere always wins. In an organisation, service control policies, or SCPs, set the most that principals in an account may do, and resource control policies, or RCPs, added in November 2024, set the most anyone may do to resources in the account. Inside that, an Allow must come from an identity policy or, in many same account cases, a resource policy such as an S3 bucket policy. A permissions boundary and a session policy can only narrow it further. The animation walks one request through each layer. Real evaluation has a few more details, such as cross account rules, which the AWS documentation lists in full.')}
{viz('ztawseval')}
{poly('evalaws', 'A simplified AWS policy evaluation', py=r"""
def evaluate(r):
    if r["explicit_deny"]:
        return "DENY: explicit deny"
    for layer in ("scp", "rcp"):
        if not r[layer]:
            return f"DENY: {layer.upper()} does not allow"
    if not (r["identity"] or r["resource"]):
        return "DENY: no allow in identity or resource policy"
    for layer in ("boundary", "session"):
        if r[layer] is False:
            return f"DENY: {layer} does not allow"
    return "ALLOW"

base = {"explicit_deny": False, "scp": True, "rcp": True, "identity": True, "resource": False, "boundary": None, "session": None}
print(evaluate(base))
print(evaluate({**base, "scp": False}))
print(evaluate({**base, "identity": False}))
print(evaluate({**base, "boundary": False}))
print(evaluate({**base, "explicit_deny": True}))
""", js=r"""
function evaluate(r) {
  if (r.explicit_deny) return "DENY: explicit deny";
  for (const layer of ["scp", "rcp"]) {
    if (!r[layer]) return `DENY: ${layer.toUpperCase()} does not allow`;
  }
  if (!(r.identity || r.resource)) return "DENY: no allow in identity or resource policy";
  for (const layer of ["boundary", "session"]) {
    if (r[layer] === false) return `DENY: ${layer} does not allow`;
  }
  return "ALLOW";
}

const base = { explicit_deny: false, scp: true, rcp: true, identity: true, resource: false, boundary: null, session: null };
console.log(evaluate(base));
console.log(evaluate({ ...base, scp: false }));
console.log(evaluate({ ...base, identity: false }));
console.log(evaluate({ ...base, boundary: false }));
console.log(evaluate({ ...base, explicit_deny: true }));
""", ts=r"""
interface Req {
  explicit_deny: boolean; scp: boolean; rcp: boolean; identity: boolean; resource: boolean;
  boundary: boolean | null; session: boolean | null;
}

function evaluate(r: Req): string {
  if (r.explicit_deny) return "DENY: explicit deny";
  for (const layer of ["scp", "rcp"] as const) {
    if (!r[layer]) return `DENY: ${layer.toUpperCase()} does not allow`;
  }
  if (!(r.identity || r.resource)) return "DENY: no allow in identity or resource policy";
  for (const layer of ["boundary", "session"] as const) {
    if (r[layer] === false) return `DENY: ${layer} does not allow`;
  }
  return "ALLOW";
}

const base: Req = { explicit_deny: false, scp: true, rcp: true, identity: true, resource: false, boundary: null, session: null };
console.log(evaluate(base));
console.log(evaluate({ ...base, scp: false }));
console.log(evaluate({ ...base, identity: false }));
console.log(evaluate({ ...base, boundary: false }));
console.log(evaluate({ ...base, explicit_deny: true }));
""")}
''', kw=['policy evaluation logic', 'explicit deny', 'implicit deny', 'SCP', 'service control policy', 'RCP', 'resource control policy', 'permissions boundary', 'session policy', 'resource based policy'])

K.lesson('capone', 'Capital One and the instance metadata lesson', f'''
{talk('In July 2019, Capital One disclosed that data on about 106 million people in the US and Canada had been taken. A misconfigured web application firewall let the attacker make the server send requests on her behalf, a server side request forgery. She asked the EC2 instance metadata service for the credentials of the role attached to the server, and that role could list and read many S3 buckets. In November 2019, AWS released IMDSv2, which needs a session token obtained with a PUT request, blocking most such tricks. Today you should require IMDSv2 and keep instance roles narrow.')}
{case('Capital One', 'Disclosed July 2019', 'SSRF through a misconfigured firewall reached the instance metadata service, took the role credentials, and the role could read too many buckets.', 'Require IMDSv2, give each instance role only what it needs, alert on role credentials used from outside AWS, and block public bucket access.')}
{risk('A workload role is an identity. If a web server’s role can read every bucket, one bug in the web app becomes a data breach.')}
''', kw=['Capital One', 'SSRF', 'instance metadata service', 'IMDSv1', 'IMDSv2', 'EC2 role', 'S3 bucket'])

K.lesson('harden', 'Hardening an AWS organisation', f'''
{talk('AWS now enforces MFA for root users in every account type, and supports passkeys and up to eight MFA devices. With centralized root access, from November 2024, member accounts can have no root password at all, and the management account performs the rare root tasks. Use IAM Identity Center for people, roles for workloads, SCPs and RCPs as guard rails, and IAM Access Analyzer to find public or cross account access and permissions that are never used. The setup steps below run read only checks with the AWS CLI.')}
{setup('Read only IAM checks with the AWS CLI', [
    ('Install', 'Follow the AWS CLI v2 install guide for your system, then run <code>aws --version</code>.'),
    ('Sign in', 'Use IAM Identity Center: <code>aws configure sso</code>, then <code>aws sso login</code>. No access keys needed.'),
    ('Who am I', '<code>aws sts get-caller-identity</code> shows the role you are using.'),
    ('Root MFA status', '<code>aws iam get-account-summary</code> and look at AccountMFAEnabled.'),
    ('Unused access', 'In IAM Access Analyzer, create an unused access analyzer and review its findings.'),
    ('Old keys', '<code>aws iam generate-credential-report</code>, then <code>aws iam get-credential-report</code>.')])}
{ladder(
    '<p>Roles are hotel key cards. Root is the master key in the safe.</p>',
    '<p>Policies, Allow and Deny, explicit deny wins.</p>',
    '<p>SCPs, RCPs, boundaries, IMDSv2, Access Analyzer.</p>',
    '<p>Organisation wide guard rails, centralized root, data perimeters.</p>')}
{grow('Explain hotel key cards.', 'Evaluate a policy by hand.', 'Design guard rails for 200 accounts.')}
''', kw=['root MFA', 'centralized root access', 'IAM Access Analyzer', 'unused access', 'credential report', 'AWS CLI', 'aws configure sso', 'guard rails', 'data perimeter'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Principals</b>: root (MFA, rare use), Identity Center people, roles for everything else.',
    '<b>Policies</b>: Effect, Action, Resource, Condition. Explicit deny wins, default is deny.',
    '<b>Layers</b>: SCPs and RCPs (Nov 2024) cap, identity or resource policies allow, boundaries and sessions narrow.',
    '<b>Capital One</b> (2019): SSRF to metadata role credentials. Require IMDSv2, narrow roles.',
    '<b>Hardening</b>: root MFA everywhere (June 2025), centralized root, Access Analyzer, no long lived keys.'],
    'Cloud IAM 2.1: Microsoft Entra ID and Azure RBAC.')}
{files('Two tasks: match a wildcard action and evaluate layers.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What should people use to reach AWS today?', ['Root user', 'IAM Identity Center with the company identity provider', 'Shared IAM user', 'Access keys in email'], 1, 'Central sign in.', 'Short lived role sessions.')
K.quiz('e', 'In an AWS policy, which wins?', ['Allow', 'Explicit Deny', 'The newest', 'The longest'], 1, 'Deny wins.', 'Always.')
K.quiz('e', 'What gives workloads permissions without stored keys?', ['IAM users', 'IAM roles', 'Root', 'Passwords'], 1, 'Temporary credentials.', 'Attached to the instance or function.')
K.quiz('m', 'An SCP does what?', ['Grants permissions', 'Sets the maximum permissions for principals in an account', 'Encrypts data', 'Logs requests'], 1, 'Guard rail.', 'It never grants by itself.')
K.quiz('m', 'RCPs, added in November 2024, limit', ['Principals only', 'What anyone may do to resources in the account', 'Billing', 'Regions'], 1, 'Resource side.', 'Pairs with SCPs.')
K.quiz('m', 'A permissions boundary', ['Adds permissions', 'Caps what an identity policy can allow', 'Is a firewall', 'Is a VPC'], 1, 'Ceiling.', 'Useful for delegated admins.')
K.quiz('m', 'IMDSv2 requires', ['A password', 'A session token from a PUT request', 'MFA', 'Nothing'], 1, 'Session token.', 'Blocks most SSRF tricks.')
K.quiz('h', 'In the Capital One breach, the credentials came from', ['A phished admin', 'The EC2 instance metadata service via SSRF', 'GitHub', 'A USB stick'], 1, 'Metadata.', 'The role could read too many buckets.')
K.quiz('h', 'Centralized root access lets member accounts', ['Share a root password', 'Have no root credentials, with rare tasks done centrally', 'Skip MFA', 'Delete IAM'], 1, 'No root password.', 'Launched November 2024.')
K.quiz('h', 'IAM Access Analyzer unused access findings show', ['Bills', 'Roles, keys and permissions that are not used', 'Malware', 'Network flows'], 1, 'Unused.', 'Remove them.')
K.quiz('x', 'Interview: a developer asks for AdministratorAccess on production. Your answer?', ['Grant it', 'Find the exact actions needed, grant a scoped role through Identity Center, use JIT elevation for rare tasks, keep SCP guard rails, and review with Access Analyzer', 'Give root', 'Share your login'], 1, 'Least privilege.', 'Admin by exception only.')

K.calc('e', 'Root can register up to 8 MFA devices. Ana registers 3. How many more can she add?', '5', 'Subtract.', ['8 - 3.', 'Devices.', eq('5')], check=5)
K.calc('e', 'A role session lasts 1 hour. How many sessions does an 8 hour shift need?', '8', 'Divide.', ['8 / 1.', 'Sessions.', eq('8')], check=8)
K.calc('m', 'A policy allows 40 actions. Access Analyzer shows 6 used in 90 days. What percent unused?', '85', '34 / 40.', ['40 - 6 = 34.', '34 / 40 = 0.85.', eq('85 percent')], check=85)
K.calc('m', 'An org has 120 accounts and 3 SCPs at the root. How many accounts are covered?', '120', 'Root covers all.', ['SCPs at the root apply to every account below.', 'All 120.', eq('120')], check=120)
K.calc('h', 'Capital One reported about 100 million in the US and 6 million in Canada. Total in millions?', '106', 'Add.', ['100 + 6.', 'Millions.', eq('106 million')], check=106)
K.calc('h', 'A request passes 6 layers, each allowing with chance 0.9 independently. Chance all allow, as a percent rounded?', '53', '0.9 to the 6.', ['0.9 to the 6 = 0.531.', '&times; 100.', eq('about 53 percent')], check=53)

K.assign('wild', 'e', 'Match an action',
         '<p>Write <code>matches(pattern, action)</code> where pattern may use * as a wildcard, like "s3:Get*". Use fnmatch.fnmatchcase.</p>',
         '''
import fnmatch

def matches(pattern, action):
    # your code here
    pass
''', [('matches("s3:Get*", "s3:GetObject")', True), ('matches("s3:Get*", "s3:PutObject")', False), ('matches("*", "ec2:RunInstances")', True), ('matches("s3:getobject", "s3:GetObject")', False)],
         '''
import fnmatch

def matches(pattern, action):
    return fnmatch.fnmatchcase(action, pattern)
''', 'fnmatchcase keeps case.', '<p>AWS matches action names without caring about case, but keeping case here makes the rule easy to test.</p>')
K.assign('layers', 'm', 'Evaluate the layers',
         '<p>Write <code>evaluate(deny, scp, identity, boundary)</code> with booleans (boundary may be None for no boundary). Return "deny" if deny is True, or scp is False, or identity is False, or boundary is False. Otherwise "allow".</p>',
         '''
def evaluate(deny, scp, identity, boundary):
    # your code here
    pass
''', [('evaluate(False, True, True, None)', 'allow'), ('evaluate(True, True, True, None)', 'deny'), ('evaluate(False, False, True, None)', 'deny'), ('evaluate(False, True, True, False)', 'deny'), ('evaluate(False, True, False, True)', 'deny')],
         '''
def evaluate(deny, scp, identity, boundary):
    if deny or not scp or not identity or boundary is False:
        return "deny"
    return "allow"
''', 'None is not False.', '<p>A missing boundary does not limit anything, so test for False exactly.</p>')

K.must('Principals', 'Root (MFA enforced for all account types, June 2025, rare use), IAM Identity Center for people, roles for workloads. Avoid long lived access keys.')
K.must('Policies', 'JSON with Effect, Action, Resource, Condition. Default deny, explicit deny always wins.')
K.must('Layers', 'SCPs cap principals, RCPs (Nov 2024) cap resources, identity or resource policies allow, permission boundaries and session policies narrow.')
K.must('Capital One', 'July 2019: SSRF reached instance metadata, role credentials read many buckets. IMDSv2 (Nov 2019) needs a session token.')
K.must('Hardening', 'Centralized root access (Nov 2024), Access Analyzer unused access, credential reports, guard rails across the organisation.')

T = K.topic(
    slug='zt-aws', topic='zt-aws', step=(1, 'Who may do what', 'zt-i1', 'Access models, then how AWS decides every request.', 'Cloud IAM'),
    title='AWS IAM: principals, policies, evaluation logic and guard rails', short='AWS IAM', badge='1.2', minutes=50,
    lead='The principals of AWS, how JSON policies work, the full evaluation order from explicit deny to session policies, the Capital One metadata breach, and how to harden an AWS organisation with root MFA, SCPs, RCPs and Access Analyzer.',
    desc='AWS IAM, root user, IAM Identity Center, IAM role, policy, Effect, Action, Resource, explicit deny, SCP, RCP, permissions boundary, session policy, IMDSv2, Capital One, Access Analyzer, centralized root access',
    summary='AWS principals, policies, evaluation and hardening.',
    keywords=['AWS IAM', 'SCP', 'RCP', 'IMDSv2', 'roles'],
    recap='<p>Start from deny, let guard rails cap, let narrow policies allow, and keep the master key in the safe.</p>',
    added='2026-12-07')
