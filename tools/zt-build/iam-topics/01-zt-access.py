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
<h3>The ring of keys</h3>
<p>The caretaker of a school has a ring with forty keys. They open the gym, the cellar, the headteacher&rsquo;s office and the cupboard with the examination papers. This is all right, because it is their job to be able to get in everywhere.</p>
<p>On Monday a new teacher begins. The caretaker is in a hurry and says: &ldquo;Take a copy of my ring, then you will certainly have the right one.&rdquo; The teacher needs one key. Now they have forty. For a year nothing happens. Then the ring is left lying in the bus.</p>
{scene('keys on a caretaker’s ring', '<p>A school caretaker carries a ring of keys. A new teacher should get one key, for their classroom, not the whole ring. When they change classrooms, the old key should come back. Least privilege is giving the right key, for the right time, and taking it back.</p>')}
<p>At the login the question was: &ldquo;Who are you?&rdquo; The teacher really is the teacher, this has been proven without doubt. Now comes the second question: &ldquo;What may you do?&rdquo; It is called authorisation. A perfect answer to the first does not make a careless answer to the second any better. Most large data thefts became large only because an account that was stolen could do far more than it needed.</p>
{wwh('Rules that decide what each person or machine may do with each resource.',
     'Too much access turns one stolen account into a disaster. Too little stops work.',
     'Write rules with roles, attributes or relationships, check them on every request, and review them often.')}
<h3>Two directions in which one can go wrong</h3>
<p>If people have too little access, they cannot work. They call the help desk, wait for two days, and in the meantime borrow a colleague&rsquo;s account. If they have too much, nobody notices anything. No one has ever called and said: &ldquo;I can see too much.&rdquo; That is why the errors always collect on one side. Without somebody who actively tidies up, access only ever grows.</p>
<p>The basic rule is called least privilege: everybody gets exactly what they need for their task, and only for as long as they need it. It is easy to say and hard to do, since nobody knows by heart what a person needs. This chapter shows the tools.</p>
<p>And zero trust adds: ask with every request and not only once in the morning. The teacher was allowed in at nine. If at ten they have moved to a different school, then the door at eleven must know.</p>
''', kw=['authorization', 'authorisation', 'access control', 'least privilege', 'need to know', 'per request decision'])

K.lesson('models', 'RBAC, ABAC and ReBAC', f'''
<h3>Three ways of formulating a rule</h3>
<p>&ldquo;May Ana open the examination paper for Year 9?&rdquo; There are three quite different ways of answering this question.</p>
<p>The first asks what Ana is. Ana is a teacher. Teachers may open examination papers. So yes. This is RBAC, role based access control. One gives the rights to roles, and the roles to people. If a new teacher comes, they get the role and with it everything they need. If they leave, one takes away the role. Everybody understands this, and one can print out the list.</p>
<p>The second asks what the situation is like. Ana is a teacher, it is Tuesday morning, she is sitting at a school laptop, and the paper is marked as &ldquo;confidential&rdquo;. From all these properties the rule calculates an answer. This is ABAC, attribute based access control. With it one can say things that no role can express: &ldquo;Confidential papers only on devices of the school, and only between seven and eighteen o&rsquo;clock.&rdquo;</p>
<p>The third asks how things are connected. Ana is an editor of the folder &ldquo;Year 9 Maths&rdquo;. The paper is in this folder. So she may open it. This is ReBAC, relationship based access control. You know it from sharing documents: you share a folder with somebody, and they see everything that is in it.</p>
{viz('ztabac')}
<p>Play the animation with the first model. Ana is a teacher, so the answer is yes, although she is sitting at a private tablet at home. The remark in the last step says it: RBAC did not look at the device at all. Change to the second model, and the same request is refused. In the third only the connection to the folder counts. Switch the facts back and forth, and pay attention to which ones have an influence in which model.</p>
<h3>A walk through the connections</h3>
{run('rebac')}
<p>There are only three facts in the program: ana is an editor of the folder maths, the folder maths contains the document exam, and ben may view the document notes. From this the program derives that ana may see the document exam, although nobody has ever written this down directly. It follows the arrows: from ana to the folder, from the folder to the document. With ben there is no path, so no.</p>
<p>Google describes in a paper from 2019 how it does this for all its services with one single system, with trillions of such connections and an answer within a few milliseconds.</p>
{table(['Model', 'Decides with', 'Good for', 'Watch out for'], [
    ['RBAC', 'Roles', 'Staff job functions', 'Role explosion, stale roles'],
    ['ABAC', 'Attributes and context', 'Fine rules, device and time checks', 'Rules are hard to review'],
    ['ReBAC', 'Relationships in a graph', 'Sharing in apps like documents', 'Needs a graph service'],
    ['Policy based (PBAC)', 'Policies in a language such as Cedar or Rego', 'Central, testable rules', 'Policy sprawl without tests']])}
<h3>Which one is right</h3>
<p>Begin with roles. For a company with 100 people a dozen roles are usually enough. But look out for the point at which it tips over. Somebody says: &ldquo;We need teacher, but only for Year 9.&rdquo; Then: &ldquo;Teacher for Year 9, but without the marks.&rdquo; After three years there are 400 roles for 300 people, and nobody knows what &ldquo;teacher_9_new_v2&rdquo; may do. This is called role explosion.</p>
<p>At this point you should not create the 401st role but mix. The role says roughly what somebody does. Attributes refine it: which device, which department, what time. And if your application itself is about sharing, like folders, projects or groups, then connections are the natural way.</p>
<h3>The same rule in three languages</h3>
<p>Take one sentence: &ldquo;Teachers may read the examination papers of their own year, but only at school.&rdquo; How does each model express it?</p>
<p>With roles you need a role for each year: teacher-7, teacher-8, teacher-9. That is manageable. But &ldquo;at school&rdquo; cannot be said at all, because a role knows nothing about places. You would have to do this somewhere else.</p>
<p>With attributes it is one rule: the person has the property teacher, the year of the person is the same as the year of the paper, and the network is that of the school. One sentence for all years. In exchange every person and every paper must carry the right year. If somebody forgets to enter it, access does not work, and the reason is not in the rule but in the data.</p>
<p>With connections you draw a line from Ana to the folder Year 9. &ldquo;At school&rdquo; is missing here as well, and you would add it as a condition.</p>
<p>You see that no model can do everything. When you compare products, do not ask which model they use. Bring three real sentences from your company and have them shown to you.</p>
''', kw=['RBAC', 'ABAC', 'ReBAC', 'NIST SP 800-162', 'Zanzibar', 'OpenFGA', 'roles', 'attributes', 'relationships', 'role explosion'])

K.lesson('policy', 'Policies as code', f'''
<h3>Rules do not belong in the walls</h3>
<p>In many programs the rules are scattered. In file A it says <code>if user.role == "teacher"</code>. In file B it says <code>if user.role == "teacher" or user.id == 17</code>, because somebody needed an exception in 2021. Nobody can say any more who is allowed to do what. In order to change a rule one has to search through the entire program and hope to have found every place.</p>
<p>The way out is to take the rules out of the program and put them in one place. The program only asks: &ldquo;May ana do this with that?&rdquo; A separate component answers yes or no. You recognise the two from the chapter on the principles: the place that decides, and the place that carries it out.</p>
<p>Because the rules are now in text files, they can be treated like program code. They are in version control, so one can see who changed what and why. A colleague reads every change. And, most important, they can be tested. &ldquo;A pupil must never be able to change a mark&rdquo; becomes a test that runs before each change.</p>
<p>There are languages of their own for such rules. Rego belongs to the Open Policy Agent, which is widespread in the world of Kubernetes. Cedar comes from AWS and was made so that one can read it almost like a sentence.</p>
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
<p>Read the program from top to bottom, for the order is important. First comes a prohibition: without a device managed by the company nothing works at all. Then three permissions. And right at the end is the most important line: if no rule fitted, then no.</p>
<p>Go through the four cases. Ana from finance reads something from finance: permitted. She reads something from the personnel department: no rule fits, so no. She wants to approve 9,000, and her limit is 5,000: no. And the first request again, but from a private device: refused at the very first line.</p>
<h3>Why the last line is the most important</h3>
<p>This last line is called default deny. Imagine that it were the other way round: everything is allowed that is not forbidden. Then somebody adds a new kind of document next month and forgets to write a rule. From this moment everybody can read it, and nobody notices. With default deny the opposite happens: nobody can read it, somebody complains after ten minutes, and the rule is added. A mistake that gets noticed is better than one that does not.</p>
<p>Also have the reason returned, as the program does. &ldquo;deny: unmanaged device&rdquo; helps the person at the help desk within a second. A plain &ldquo;no&rdquo; costs an hour.</p>
<h3>Writing a rule so that one can test it</h3>
<p>Here is a rule in ordinary words: &ldquo;Managers can approve invoices.&rdquo; It sounds clear. Now ask a few questions. Up to what amount? Their own too? Those of other departments? On holiday, from a hotel computer?</p>
<p>After ten minutes with the head of the finance department it reads: &ldquo;A manager may approve invoices of their own department up to 5,000, but never one that they submitted themselves, and only from a managed device.&rdquo; This is a sentence from which you can make tests.</p>
<p>Write a yes and a no for every part. Manager, own department, 4,000, submitted by somebody else, managed device: yes. The same with 5,001: no. With another department: no. Submitted by themselves: no. Private laptop: no. That is five tests for one rule, and four of them expect a no.</p>
<p>This proportion is right. With ordinary programs one mostly tests that something works. With rights the dangerous mistake is a yes too many, and it is found only by somebody who asks for something that should not be allowed.</p>
''', kw=['policy as code', 'Open Policy Agent', 'OPA', 'Rego', 'Cedar', 'Amazon Verified Permissions', 'PDP', 'PEP', 'default deny'])

K.lesson('jit', 'Least privilege in time: just in time access', f'''
<h3>The key for two hours</h3>
<p>A surgeon has a scalpel in their hand during the operation. They do not carry it with them in the supermarket. Not because one does not trust them but because it is not needed there, and because something could happen.</p>
<p>Many administrators run around in the supermarket with the scalpel. Their account has all rights, around the clock, on holidays too. But they need them perhaps for three hours a week. During the other 165 hours the full power only lies around. If the account is stolen in this time, the attacker has everything.</p>
<p>Just in time access changes this. In the normal state the account of the administrator is quite ordinary. If they need more, they make a request: &ldquo;Administrator for the database, two hours, reason: ticket 4711.&rdquo; Depending on how delicate it is, it is granted automatically, or a colleague confirms. After two hours the right disappears by itself.</p>
{table(['Practice', 'What it means'], [
    ['Default deny', 'If no rule allows it, the answer is no'],
    ['Just in time', 'Admin rights only for a short window after a request'],
    ['Just enough', 'The smallest role that does the job'],
    ['Break glass accounts', 'Two emergency accounts, strongly protected, watched closely'],
    ['Access reviews', 'Owners confirm who still needs access, regularly'],
    ['Separation of duties', 'The person who requests a payment is not the one who approves it']])}
<p>Let us calculate the gain. Ten administrators with permanent rights: 10 × 168 = 1,680 hours per week in which a stolen account can do everything. With just in time, at three hours per person, it is 30. That is less than 2 percent. And there is a second gain: each of these requests is in the log with a reason. If one is made at three in the morning, and nobody knows of any maintenance, this is an alarm that is almost always right.</p>
<h3>The key behind the glass</h3>
<p>What if the system that grants the rights has itself broken down? Then you need break glass accounts. Like the hammer in the train they hang behind a pane of glass. There are two of them, with a long password in a safe and a security key next to it. They are not used in everyday life. If one of them logs in, everybody is informed at once. Try them out twice a year, because an emergency account that nobody has ever tested is only a hope.</p>
<h3>Two pairs of eyes</h3>
<p>Separation of duties means that one person alone cannot do a dangerous thing. In the bank one person enters the transfer and another releases it. This does not protect against only dishonest employees. It also protects against stolen accounts, because the attacker needs two. And it protects honest people against their own mistakes and against pressure from outside.</p>
{ladder(
    '<p>Authorisation decides who may do what.</p>',
    '<p>RBAC, ABAC and ReBAC with examples.</p>',
    '<p>Policies as code, default deny, just in time access.</p>',
    '<p>Central PDP and PEP design, Cedar and Rego testing, separation of duties at scale.</p>')}
<p>A wrong belief: &ldquo;Taking away rights from people shows that we do not trust them.&rdquo; Explain it the other way round. Whoever has fewer rights has less to fear. If something happens in the night, then nobody will ask the person who could not have done it. Many experienced administrators are happy when they are rid of permanent rights.</p>
{grow('Explain the caretaker’s keys.', 'Write an ABAC rule with default deny.', 'Design authorisation for a large platform.')}
''', kw=['just in time access', 'JIT', 'PIM', 'standing privileges', 'break glass', 'access review', 'separation of duties'])

K.lesson('recap', 'Chapter summary', f'''
<p>Authorisation decides what somebody may do, for each request anew. RBAC asks about the role, ABAC about the circumstances, ReBAC about the connections, and in practice they are mixed. Rules belong in one place, in version control and under test, and if no rule fits, the answer is no. Powerful rights are given only for a short time and for a reason. Two emergency accounts lie ready, and dangerous actions need two people. Without regular tidying up access only ever grows.</p>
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
