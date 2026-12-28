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
<h3>A hotel with four kinds of people</h3>
<p>A large hotel has a master key. It opens every door, and it is in the safe of the manager. Nobody walks around with it. The guests have cards that open their own room, until the day of their departure at eleven o&rsquo;clock. The cleaning staff have a card for their floor, only during their shift. And somewhere in a drawer there are still two old metal keys from the time before the renovation, and nobody knows exactly who has copies.</p>
{scene('the hotel key cards', '<p>A hotel gives guests key cards that open their room until checkout day, never a master key. AWS roles are those key cards: temporary, limited, and they stop working by themselves. The root user is the master key, kept in the safe.</p>')}
<p>In AWS there are the same four. The root user is the master key. It comes into being with the account and can do everything, even close the account. The cards are the IAM roles: they are taken on for a limited time and then expire. The people get theirs through the IAM Identity Center, at which they log in with their company account. And the old metal keys are the IAM users with access keys, two long texts that are valid until somebody deletes them.</p>
{table(['Principal', 'Use it for', 'Avoid'], [
    ['Root user', 'A few account tasks only, protected with MFA such as a passkey', 'Daily work, access keys'],
    ['IAM Identity Center users', 'People, through your identity provider', 'Separate passwords per account'],
    ['IAM roles', 'Workloads and people, with temporary credentials', 'Wildcard trust policies'],
    ['IAM users with access keys', 'Rare legacy cases only', 'Long lived keys in code']])}
<p>Everything that can do something in AWS is called a principal. If you remember only one thing from this lesson, then this: prefer roles. When somebody takes on a role, AWS issues temporary credentials that are valid for between 15 minutes and 12 hours. If they are stolen, they expire by themselves. An access key from 2019 still works today.</p>
<h3>How a permission is written</h3>
<p>A permission is a small text in the format JSON. It is called a policy, and it consists of sentences, each with three or four parts. Effect: allow or deny. Action: what is done, for example <code>s3:GetObject</code>, reading an object from the storage service S3. Resource: with what, named by an ARN, the full address of a thing in AWS. And, if you like, Condition: under what circumstances, for example only with a second factor.</p>
{run('policy')}
<p>In the program there are two sentences. The first allows reading in <code>reports</code>. The second forbids everything in <code>reports/salaries</code>. Now look at the three requests. Reading the quarterly report is allowed. Reading Ana&rsquo;s salary would be allowed by the first sentence, but the second forbids it, and a prohibition always wins. And writing the quarterly report is not mentioned by either of them, so no.</p>
<p>Note the two different words for no in the output. &ldquo;explicit deny&rdquo; means that somebody has forbidden it. &ldquo;implicit deny&rdquo; means that nobody has allowed it. If you are searching for a mistake, this makes a great difference. In the second case you add a permission. In the first you can add as many as you like, and it will not help.</p>
<p>And look at the resources: <code>reports</code> and <code>reports/*</code> are both there. The first is the bucket itself, needed for listing what is in it. The second is the objects inside. If one of the two is missing, then either listing or reading does not work. This is probably the most frequent puzzle for beginners in AWS.</p>
''', kw=['AWS IAM', 'principal', 'root user', 'IAM user', 'IAM role', 'IAM Identity Center', 'policy', 'ARN', 'Effect', 'Action', 'Resource', 'Condition'])

K.lesson('eval', 'How AWS decides: the evaluation logic', f'''
<h3>Six doors, one behind the other</h3>
<p>A single policy is easy to understand. In reality there are several that apply at the same time, written by different people. The security department has set limits for the entire company. The team has given its role rights. The owner of the data has attached a rule to the data. What applies if they contradict each other?</p>
<p>Imagine a corridor with several doors. Your request has to get through all of them. If one stays shut, that is the end.</p>
{viz('ztawseval')}
<p>In the animation a role wants to read a report. First AWS searches everywhere for an explicit prohibition. If there is one, everything else is irrelevant.</p>
<p>Then come the limits of the organisation. With an SCP, a service control policy, the security department lays down what is possible at the very most in this account. An SCP never gives a right. It only draws a fence. Within the fence you still need a permission. The RCP does the same from the other side: not &ldquo;what may our people do at most&rdquo; but &ldquo;what may anyone at all do with our data at most&rdquo;. With it one can say, for example: nobody outside our organisation can read our storage, whatever any individual team writes by mistake.</p>
<p>Then comes the actual permission, on the role or on the data. And finally there may be a permissions boundary, one more fence around this one role.</p>
<p>Go through the four suggestions. With the third you see the case that costs most time in everyday life: the team has set the right policy, everything looks correct, and still it does not work, because an SCP further up does not allow it. If you have such a case, do not look only in your own account.</p>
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
<p>The program contains the same as five questions one after another. The five lines of output are: everything open, then SCP closed, then no permission, then the boundary closed, and at the end a prohibition. Notice how the order in the program corresponds to the one in the corridor.</p>
<h3>Allow and limit</h3>
<p>Keep two kinds of rules apart in your mind. Some give: the policy on the role and the policy on the bucket. Others only limit: SCP, RCP, boundary and session. If you have only limits and nothing that gives, then you have nothing. If you have something that gives and no limits, everything depends on nobody making a mistake.</p>
<p>What is a boundary good for in practice? You want to let a team create roles by itself, so that it does not have to ask you every time. But then somebody could create a role with all rights and take it on. So you say: &ldquo;You may create roles, but each must have this boundary.&rdquo; With this the team is free within the fence.</p>
<p>For requests between two accounts there is one more rule: here both sides have to agree, the account of the one asking and the owner of the data. It is like a visit abroad: your own country has to let you out, and the other has to let you in.</p>
<h3>A search for a mistake, step by step</h3>
<p>The most frequent task in AWS is: &ldquo;I get AccessDenied, and I do not know why.&rdquo; Here is a way that leads to the goal nearly every time.</p>
<p>First ask who you are: <code>aws sts get-caller-identity</code>. In a surprising number of cases it is not the role that you believed. Then read the error message to the end. For some years now it has often said which kind of policy was responsible: &ldquo;with an explicit deny in a service control policy&rdquo; or &ldquo;because no identity-based policy allows&rdquo;. These two sentences send you to completely different places.</p>
<p>If nothing allows it, compare the action and the resource letter by letter. Is the action called <code>s3:ListBucket</code> and not <code>s3:ListObjects</code>? Is the slash with the asterisk at the end there for objects? Is it the right account number?</p>
<p>If something forbids it, go up the corridor: policy on the role, boundary, policy on the data, SCP, RCP. If the data are encrypted, remember that the key also has its own policy. A role may be allowed to read the object and still fail because it is not allowed to use the key.</p>
<p>What you should not do is write an asterisk everywhere until it works. It will work, and nobody will ever take the asterisk away again.</p>
''', kw=['policy evaluation logic', 'explicit deny', 'implicit deny', 'SCP', 'service control policy', 'RCP', 'resource control policy', 'permissions boundary', 'session policy', 'resource based policy'])

K.lesson('capone', 'Capital One and the instance metadata lesson', f'''
<h3>The lift that brought its own key</h3>
<p>In July 2019 the bank Capital One announced that data about 106 million people had been taken. Let us go through how it happened, since it explains three things at once.</p>
<p>A server in AWS needs rights in order to read data. It gets them through a role. But how does the program on the server get hold of the temporary credentials? For this there is a special address, 169.254.169.254. It can only be reached from the server itself. Whoever asks there receives the credentials of the role. It is as if there were a small box inside the lift with the key to the building. This is all right as long as only the lift can reach into it.</p>
<p>In front of the bank&rsquo;s application there was a firewall that inspected requests. It was set up wrongly. The attacker could get it to fetch an address of her choice and show her the result. This is called server side request forgery, SSRF: you do not ask yourself, you get the server to ask. She had it ask at the special address. And the server, which was allowed to do this, brought her its own key.</p>
{case('Capital One', 'Disclosed July 2019', 'SSRF through a misconfigured firewall reached the instance metadata service, took the role credentials, and the role could read too many buckets.', 'Require IMDSv2, give each instance role only what it needs, alert on role credentials used from outside AWS, and block public bucket access.')}
<p>With this key she looked at what the role was allowed to do. And here is the actual mistake. A firewall needs practically no data. But this role could list and read several hundred storage areas.</p>
{risk('A workload role is an identity. If a web server’s role can read every bucket, one bug in the web app becomes a data breach.')}
<h3>Three lessons in one case</h3>
<p>First, the box in the lift has been rebuilt. IMDSv2, introduced in November 2019, demands that one first fetches a pass with a special kind of request, and only then may one ask for the key. A server that is being misused as a messenger can usually only fetch addresses, not carry out this sequence of two steps. There is a setting with which the old way is switched off. Check that it is active everywhere.</p>
<p>Second, the role was too large. If it had only been allowed to do what a firewall needs, then the attacker would have had a worthless key, in spite of the wrong configuration and in spite of the old box. This is &ldquo;assume breach&rdquo; in practice: you plan as if somebody will one day hold this key in their hand.</p>
<p>Third, the key was used from outside. Credentials that belong to a server inside AWS suddenly appeared at an address on the internet. This is one of the clearest signals that there are, and today GuardDuty, a service from AWS, reports it by itself.</p>
<h3>How one would build it today</h3>
<p>Let us build the same web page with what is known today, and see at which points the attack would have ended.</p>
<p>The firewall gets a role of its own that may only write to its log. If somebody steals its credentials, they can write log entries. IMDSv2 is compulsory, so the server cannot be used so easily as a messenger. The customer data are in a storage that can be reached only from the network of the application, by means of a condition in the policy of the bucket. So even the right credentials are useless from outside. The sensitive columns are encrypted with a separate key, and only the program that really needs them may use it. And if somebody lists hundreds of storage areas one after another, a message goes out after the tenth.</p>
<p>That is five layers, and none of them is expensive. Each one alone would have reduced the damage or prevented it. This way of thinking, &ldquo;and what if this layer fails?&rdquo;, is what separates somebody with experience from somebody who has ticked off a list.</p>
''', kw=['Capital One', 'SSRF', 'instance metadata service', 'IMDSv1', 'IMDSv2', 'EC2 role', 'S3 bucket'])

K.lesson('harden', 'Hardening an AWS organisation', f'''
<h3>The house rules for a new account</h3>
<p>What do you do first if you are responsible for an AWS organisation? Here is an order that has proved itself.</p>
<p>Begin with the master key. The root user of the main account gets a long password and at least two security keys. There must not be an access key for it. For the other accounts in the organisation you can remove the root login altogether since November 2024. A door that does not exist does not have to be guarded.</p>
<p>Then the people. They log in with the IAM Identity Center, which is connected to your identity provider. If somebody leaves the company, their account there is closed, and with it the way into all AWS accounts is closed as well. No separate IAM users.</p>
<p>Then the fences. A handful of SCPs is enough for a start: nobody may switch off the log. Nobody may use regions in which we do not work. Nobody may leave the organisation with their account. Try out each one first in an account in which nothing important is running, since a mistake in an SCP affects everybody.</p>
<p>After that the tidying up. The IAM Access Analyzer finds two things for you: what is accessible from outside, and which rights nobody has used for a long time. The second is worth its weight in gold. It does away with the guessing about what somebody needs, because it shows what they have really done in the last 90 days.</p>
{setup('Read only IAM checks with the AWS CLI', [
    ('Install', 'Follow the AWS CLI v2 install guide for your system, then run <code>aws --version</code>.'),
    ('Sign in', 'Use IAM Identity Center: <code>aws configure sso</code>, then <code>aws sso login</code>. No access keys needed.'),
    ('Who am I', '<code>aws sts get-caller-identity</code> shows the role you are using.'),
    ('Root MFA status', '<code>aws iam get-account-summary</code> and look at AccountMFAEnabled.'),
    ('Unused access', 'In IAM Access Analyzer, create an unused access analyzer and review its findings.'),
    ('Old keys', '<code>aws iam generate-credential-report</code>, then <code>aws iam get-credential-report</code>.')])}
<p>All the commands in the box only read. You cannot break anything with them. Begin with <code>aws sts get-caller-identity</code>. It answers the question &ldquo;Who am I at the moment?&rdquo;, and you will need it more often than you think, because you will have several roles.</p>
<p>The last one, the credential report, is a table of all IAM users with the age of their keys. In almost every older account you will find something there from people who left years ago. Do not delete it straight away. First deactivate the key, wait for a week to see whether anything stops working, and only then delete it.</p>
{ladder(
    '<p>Roles are hotel key cards. Root is the master key in the safe.</p>',
    '<p>Policies, Allow and Deny, explicit deny wins.</p>',
    '<p>SCPs, RCPs, boundaries, IMDSv2, Access Analyzer.</p>',
    '<p>Organisation wide guard rails, centralized root, data perimeters.</p>')}
<p>A wrong belief: &ldquo;AWS takes care of the security, that is what we pay for.&rdquo; AWS takes care of the building: the computers, the network, the separation between customers. Who gets which key is something that you decide. In practically all known cases of data theft from the cloud the building was sound, and the key had been handed out too generously.</p>
{grow('Explain hotel key cards.', 'Evaluate a policy by hand.', 'Design guard rails for 200 accounts.')}
''', kw=['root MFA', 'centralized root access', 'IAM Access Analyzer', 'unused access', 'credential report', 'AWS CLI', 'aws configure sso', 'guard rails', 'data perimeter'])

K.lesson('recap', 'Chapter summary', f'''
<p>In AWS principals act, and they get their rights from policies with effect, action, resource and condition. Roles give temporary credentials and are nearly always the right choice, while root is locked away. An explicit prohibition always wins, and what nobody allows is not possible. SCPs, RCPs and boundaries only limit and never give anything. The Capital One case shows a server that handed out its own key, and a role that was far too large. Require IMDSv2, log people in through the Identity Center, and remove rights that nobody uses.</p>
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
