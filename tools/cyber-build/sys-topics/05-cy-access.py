# Network and Systems 2.2: access control models. Checked against Lampson, Protection (1971), Anderson (1972),
# Saltzer and Schroeder (1975), Harrison, Ruzzo and Ullman (1976), Bell and LaPadula (1973 to 1976), Biba (1977),
# Clark and Wilson (1987), Brewer and Nash (1989), Ferraiolo and Kuhn (1992), ANSI INCITS 359-2004 (RBAC),
# NIST SP 800-162 (ABAC, 2014), Hardy, The Confused Deputy (1988) and Pang et al., Zanzibar (2019).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-access')
K = Kit()

K.code('access_matrix', r'''
# Lampson's access matrix (1971), and the two ways systems store it: ACLs and capability lists
matrix = {                               # matrix[subject][object] = set of rights
    "asha":  {"payroll.xlsx": {"read", "write"}, "wiki": {"read", "write"}},
    "ravi":  {"payroll.xlsx": {"read"},          "wiki": {"read"}},
    "build": {"repo": {"read"},                  "wiki": {"read"}},
}

# ACL: store each COLUMN with its object (what Linux, Windows and S3 buckets do)
acl = {}
for subject, row in matrix.items():
    for obj, rights in row.items():
        acl.setdefault(obj, {})[subject] = rights
# Capability list: store each ROW with its subject (like file descriptors or signed tokens)
caps = {subject: dict(row) for subject, row in matrix.items()}

print("ACL of payroll.xlsx:", {s: sorted(r) for s, r in acl["payroll.xlsx"].items()})
print("capabilities of ravi:", {o: sorted(r) for o, r in caps["ravi"].items()})

def check(subject, obj, right):
    return right in matrix.get(subject, {}).get(obj, set())

for s, o, r in [("ravi", "payroll.xlsx", "read"), ("ravi", "payroll.xlsx", "write"), ("build", "payroll.xlsx", "read")]:
    print(f"{s} {r} {o}: {'allowed' if check(s, o, r) else 'denied'}")

# Questions each layout answers quickly
print("who can touch payroll? (easy with ACLs):", sorted(acl["payroll.xlsx"]))
print("what can ravi touch?  (easy with capabilities):", sorted(caps["ravi"]))
''', long=True)

K.code('blp_biba', r'''
# Bell-LaPadula (secrecy) and Biba (integrity) on a lattice of levels and categories
LEVELS = {"UNCLASSIFIED": 0, "CONFIDENTIAL": 1, "SECRET": 2, "TOP SECRET": 3}

def dominates(a, b):
    # label a dominates b when its level is at least b's and it holds every category of b
    return LEVELS[a[0]] >= LEVELS[b[0]] and set(b[1]) <= set(a[1])

def blp(subject, obj, op):
    if op == "read":
        return dominates(subject, obj)   # simple security property: no read up
    return dominates(obj, subject)       # star property: no write down

officer = ("SECRET", {"NUCLEAR"})
files = {
    "lunch menu": ("UNCLASSIFIED", set()),
    "reactor plan": ("SECRET", {"NUCLEAR"}),
    "missile codes": ("TOP SECRET", {"NUCLEAR"}),
    "spy list": ("SECRET", {"CRYPTO"}),
}
for name, label in files.items():
    r = "yes" if blp(officer, label, "read") else "no"
    w = "yes" if blp(officer, label, "write") else "no"
    print(f"{name:14} {label[0]:13} {sorted(label[1])!s:12} read {r:3} write {w}")

# Biba flips the arrows to protect integrity: no read down, no write up
INTEGRITY = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
def biba(subject, obj, op):
    if op == "read":
        return INTEGRITY[obj] >= INTEGRITY[subject]     # never read less trusted data
    return INTEGRITY[subject] >= INTEGRITY[obj]          # never write to more trusted data
print("browser (LOW) writes system file (HIGH):", biba("LOW", "HIGH", "write"))
print("installer (HIGH) reads downloaded file (LOW):", biba("HIGH", "LOW", "read"))
''', long=True)

K.code('chinese_wall', r'''
# The Chinese Wall model (Brewer and Nash, 1989): what you may see depends on what you have already seen
conflict_classes = {
    "banks": {"Bank A", "Bank B", "Bank C"},
    "oil": {"Oil X", "Oil Y"},
}
history = {"consultant": set()}          # companies whose data this person has already opened

def company_class(company):
    return next(name for name, members in conflict_classes.items() if company in members)

def may_read(person, company):
    cls = conflict_classes[company_class(company)]
    seen_rivals = (history[person] & cls) - {company}
    return not seen_rivals               # allowed unless a competitor in the same class was already seen

for company in ["Bank A", "Oil X", "Bank A", "Bank B", "Oil Y"]:
    ok = may_read("consultant", company)
    if ok:
        history["consultant"].add(company)
    print(f"open {company:7}: {'allowed' if ok else 'BLOCKED (conflict of interest)'}  seen so far: {sorted(history['consultant'])}")
''', long=True)

K.code('rbac', r'''
# Role based access control (RBAC) with a role hierarchy and separation of duties
role_perms = {
    "employee":   {"read:wiki", "submit:expense"},
    "manager":    {"approve:expense"},
    "accountant": {"pay:expense", "read:ledger"},
    "auditor":    {"read:ledger", "read:logs"},
}
juniors = {"manager": ["employee"], "accountant": ["employee"], "auditor": ["employee"]}   # seniors inherit
user_roles = {"asha": {"manager"}, "ravi": {"accountant"}, "meera": {"auditor"}, "dev": {"employee"}}
conflicts = [("manager", "accountant")]  # the same person must not approve AND pay (separation of duties)

def all_roles(role):
    found = {role}
    for j in juniors.get(role, []):
        found |= all_roles(j)
    return found

def perms(user):
    out = set()
    for r in user_roles.get(user, set()):
        for rr in all_roles(r):
            out |= role_perms[rr]
    return out

for user in user_roles:
    print(f"{user:6} roles {sorted(user_roles[user])} -> {sorted(perms(user))}")

def assign(user, role):
    new = user_roles[user] | {role}
    for a, b in conflicts:
        if a in new and b in new:
            return f"refused: {a} and {b} conflict (separation of duties)"
    user_roles[user] = new
    return "assigned"

print("give asha the accountant role:", assign("asha", "accountant"))
print("give dev the manager role:   ", assign("dev", "manager"))
print("asha may pay expenses:", "pay:expense" in perms("asha"))
''', long=True)

K.code('abac', r'''
# Attribute based access control (ABAC): decide from attributes of user, resource, action and context
POLICY = [                               # checked in order, deny rules win (deny overrides)
    ("deny",  lambda u, r, a, c: not c["device_managed"], "unmanaged device"),
    ("deny",  lambda u, r, a, c: r["classification"] == "restricted" and u["clearance"] < 2, "clearance too low"),
    ("allow", lambda u, r, a, c: u["dept"] == r["dept"] and a in ("read", "edit"), "same department"),
    ("allow", lambda u, r, a, c: u["role"] == "auditor" and a == "read", "auditors may read"),
]

def decide(u, r, a, c):
    allow_reason = None
    for effect, test, why in POLICY:
        if test(u, r, a, c):
            if effect == "deny":
                return "DENY", why
            allow_reason = allow_reason or why
    return ("ALLOW", allow_reason) if allow_reason else ("DENY", "no rule allows it (default deny)")

doc = {"dept": "finance", "classification": "restricted"}
people = {
    "asha (finance, clearance 2)": {"dept": "finance", "clearance": 2, "role": "staff"},
    "ravi (finance, clearance 1)": {"dept": "finance", "clearance": 1, "role": "staff"},
    "meera (audit, clearance 2)":  {"dept": "audit", "clearance": 2, "role": "auditor"},
    "dev (sales, clearance 2)":    {"dept": "sales", "clearance": 2, "role": "staff"},
}
for name, user in people.items():
    print(f"{name:28} edit: {decide(user, doc, 'edit', {'device_managed': True})}")
print("asha on a personal laptop:", decide(people["asha (finance, clearance 2)"], doc, "read", {"device_managed": False}))
''', long=True)

K.lesson('idea', 'Subjects, objects and the reference monitor', f'''
<h3>The ticket is not a pass for backstage</h3>
<p>You are going to the theatre. At the entrance your ticket is torn. It is genuine, it is valid, you are inside. During the interval you see a door that says &ldquo;Stage&rdquo;. You open it, and there is a woman sitting on a chair. &ldquo;Ticket?&rdquo; You show it. &ldquo;This is for row 7. Not for here.&rdquo;</p>
<p>That she has checked your ticket does not mean that you may go everywhere. Whether you are somebody is one question. What you may do is another. The last chapter was about the first one. This one is about the woman on the chair.</p>
<p>She does three things right. She is sitting at the only door, so that nobody can get past her. You cannot talk her out of it. And her rule is so simple that you can check whether she is following it. More than fifty years ago somebody wrote down that every secure system needs exactly this. It is called the reference monitor.</p>
{wwh('<b>Access control</b> decides whether a subject may perform an operation on an object, according to a policy, and enforces that decision on every access.',
     'Authentication only says who you are. Without correct authorisation, any logged in user, or any process an attacker hijacks, could do anything.',
     'A reference monitor intercepts each request and checks it against stored policy: an access matrix kept as ACLs or capabilities, security labels, roles or attributes.')}
<h3>Three words that keep coming up</h3>
<p>Who wants something, that is the subject. What they want it from is the object. What they want to do is the right. &ldquo;You, the stage, enter.&rdquo; &ldquo;Ravi, the salary table, read.&rdquo; Every question in this chapter has this form. The answer is always yes or no.</p>
{table(['Saltzer and Schroeder principle', 'Meaning', 'Example today'], [
    ['Least privilege', 'Give only the rights needed for the task', 'Cloud roles scoped to one bucket'],
    ['Fail safe defaults', 'Deny unless explicitly allowed', 'Default deny firewall and IAM policies'],
    ['Complete mediation', 'Check every access', 'Authorisation on every API call, not only the menu'],
    ['Separation of privilege', 'Require two conditions or people', 'Two person approval for payments'],
    ['Economy of mechanism', 'Keep the checker small and simple', 'A small kernel or policy engine'],
    ['Open design', 'Security must not depend on secret design', 'Public algorithms and policy languages']])}
<h3>The table on the wall</h3>
<p>Imagine a sheet of paper as big as a wall. On the left there is a row for each person, at the top a column for each thing. In each cell it says what is allowed. With this sheet every question would be answered. With 10,000 people and a million files it would have ten billion cells, and almost all would be empty.</p>
{fxs(fx('Access matrix', 'A[s, o] = set of rights subject s has on object o', '10000 users and 10<sup>6</sup> objects give 10<sup>10</sup> cells, almost all empty, so systems store only the non empty ones.', key=True),
     fx('Reference monitor requirements', 'always invoked + tamper proof + verifiable', 'Complete mediation: check every access, not only the first one, or a cached decision can be abused.'))}
<p>So nobody writes down the sheet. The rest of the chapter is about how you can get by without it, and about the different ways of thinking up what should be in the cells.</p>
{src('Lampson, Protection (1971), Anderson, Computer Security Technology Planning Study (1972), Saltzer and Schroeder, The Protection of Information in Computer Systems (1975), Harrison, Ruzzo and Ullman (1976), Bell and LaPadula (MITRE 1973 to 1976), Biba (1977), Clark and Wilson (IEEE S&amp;P 1987), Brewer and Nash (1989), Ferraiolo and Kuhn (1992), ANSI INCITS 359-2004, NIST SP 800-162 (2014), Hardy (1988), Pang et al., Zanzibar (USENIX ATC 2019), OWASP Top 10 (2021).')}
''', kw=['access control', 'authorisation', 'subject', 'object', 'rights', 'access matrix', 'Lampson', 'reference monitor', 'Anderson report', 'Saltzer and Schroeder', 'least privilege', 'complete mediation', 'fail safe defaults', 'broken access control', 'Capital One'])

K.lesson('matrix', 'ACLs and capabilities', f'''
<h3>Who may collect the child</h3>
<p>At a kindergarten there are two ways to arrange who may collect a child. In the first there is a list for each child: &ldquo;Emma: mother, father, grandma.&rdquo; Whoever comes says their name, and the teacher looks at Emma&rsquo;s list. In the second the parents hand out slips: &ldquo;Whoever has this slip may collect Emma.&rdquo; The teacher only looks at the slip.</p>
<p>Both work. And they fail in different ways.</p>
<p>With the list you see at a glance who may collect Emma. If the parents fall out with the uncle, he is crossed off, done. But if you want to know which children grandma may collect, you have to go through all the lists. With the slips it is the other way round. Grandma turns out her handbag and knows at once. If she is ill, she gives the slip to the neighbour, without a phone call. But if a slip is lost, nobody can call it back.</p>
{viz('cymatrix')}
<h3>The same wall, cut in two ways</h3>
<p>In the animation there is the sheet with three people and three things. With &ldquo;ACLs&rdquo; it is cut into columns, and each file takes its strip with it. With &ldquo;Capabilities&rdquo; it is cut into rows, and each person takes theirs. There is exactly the same on them. Only the question that is quick to answer is a different one.</p>
<p>The strip that stays with the thing is called an access control list, ACL for short. The strip that the person carries is called a list of capabilities. An open file in a running program is such a slip: once the program holds it, nobody asks again who it is.</p>
{run('access_matrix')}
<h3>Two easy questions</h3>
<p>In the program the last two lines are the point. &ldquo;Who can touch payroll?&rdquo; With the lists you read off one line. &ldquo;What can ravi touch?&rdquo; With the slips you read off one line. If you turn it round, you have to look through everything.</p>
<p>This is not only theory. If somebody leaves the company and the boss asks &ldquo;What did he have access to?&rdquo;, then this is the second question. Most systems work with lists. So the answer takes three days.</p>
{table(['', 'Access control list', 'Capability list'], [
    ['Stored with', 'The object (column)', 'The subject (row)'],
    ['Quick question', 'Who can access this object?', 'What can this subject access?'],
    ['Revocation', 'Easy: edit one list', 'Hard: copies may exist'],
    ['Delegation', 'Needs an admin or owner to edit the list', 'Easy: pass the capability'],
    ['Examples', 'Unix bits, Windows ACLs, S3 bucket policies', 'File descriptors, Capsicum, seL4, signed bearer tokens']])}
<h3>The caretaker who is too helpful</h3>
<p>An apprentice is not allowed into the archive. He goes to the caretaker and says: &ldquo;Could you quickly fetch me the blue folder from the archive?&rdquo; The caretaker is allowed in. He fetches it. Nobody has picked a lock. Somebody with a lot of keys has done something for somebody with few and has not asked whether that person may.</p>
<p>This is called the confused deputy, and programs do it all the time. A program with extensive rights gets a request from outside and carries it out, with its own rights. The question &ldquo;May you do this?&rdquo; is asked about the program. It ought to be asked about the one who sent it.</p>
{note('A confused deputy is a program with authority that acts on a request without checking the requester’s authority. A web server that fetches any URL a user gives it, including the cloud metadata service, is a confused deputy. Fix it by checking on behalf of whom an action is done, or by passing capabilities instead of names.', 'warn')}
''', kw=['ACL', 'access control list', 'capability', 'capability list', 'file descriptor', 'Unix permissions', 'revocation', 'delegation', 'confused deputy', 'Hardy', 'SSRF', 'Capsicum', 'seL4'])

K.lesson('mac', 'DAC and MAC: Bell-LaPadula and Biba', f'''
<h3>The secret birthday party</h3>
<p>A surprise party is being planned for Aunt Rosa. Some people know about it and some do not. For those in the know there are two rules, and nobody has to explain them. You may listen to everybody, including those who know nothing. And you may not talk about it to anybody who does not know.</p>
<p>The second rule is the one that matters. Nobody has to break into the house to give the secret away. It is enough for somebody who knows to tell somebody who does not.</p>
<p>This is the rule from the 1970s that was thought up for the military. Never read upwards. Never write downwards. The first is obvious to everyone. The second surprises people.</p>
{viz('cyblp')}
<h3>The lines on the levels</h3>
<p>The person in the middle stands on &ldquo;Secret&rdquo;. Go through the four levels. Above: they may not read, but they may write. That sounds strange, but it is right: you may drop a letter into the box upstairs, you just may not open it. On their own level: both. Below: read, yes, write, no.</p>
<p>Move the slider down to 0. Now somebody may read almost nothing and write everywhere. It is like the suggestion box at the town hall.</p>
{deep('Why the star property is needed', '<p>With only no read up, a Secret user could run a program that reads a Secret file and writes its contents into an Unclassified file, which Unclassified users can read. The leak needs no read up at all, just a write down. The star property forbids that write. It does make life awkward: a Secret user cannot even send an email to an Unclassified colleague. Real systems add trusted subjects that may downgrade after review. Even then, covert channels, such as a high process varying CPU load or file locks that a low process can observe, can leak bits, which is why high assurance systems also measure and limit covert channel bandwidth.</p>')}
<h3>The kitchen turns it round</h3>
<p>Now switch to &ldquo;Biba&rdquo;. All the arrows are reversed, and there is a much better picture for this one: a kitchen. Raw chicken is lying on one board, on the other there is salad. A drop from the salad onto the chicken does no harm. A drop from the chicken onto the salad does.</p>
<p>Here it is not about anything secret. It is about something staying clean. What is clean may flow downwards. What is dirty may not flow upwards. So: do not read anything that is less trustworthy than you are, and do not write to anything that is more trustworthy.</p>
{wwh('<b>Bell-LaPadula</b> (secrecy): read if L(s) &ge; L(o), write if L(o) &ge; L(s). <b>Biba</b> (integrity): read if I(o) &ge; I(s), write if I(s) &ge; I(o).',
     'They give guarantees that hold even when users make mistakes or run malicious code, which DAC cannot.',
     'Give every subject and object a label (level plus a set of categories). The reference monitor compares labels with the dominance relation on every read and write.')}
{run('blp_biba')}
<h3>The six lines</h3>
<p>The first four are the party. The person has the level SECRET and belongs to the group NUCLEAR. They may read the lunch menu but may not write anything on it. The reactor plan is their own. They may not read the missile codes, but they could drop something in. With the spy list both are &ldquo;no&rdquo;, although the level is the same. The person belongs to a different group. So it is not enough to stand high enough. It also has to be your business.</p>
<p>The last two lines are the kitchen. The browser, which touches everything on the internet, may not write to a system file. And the installation program may not simply take over what has just been downloaded. False, False. Your computer does something similar when it asks: &ldquo;This file comes from the internet. Do you really want to open it?&rdquo;</p>
{fxs(fx('Dominance', '(l<sub>1</sub>, C<sub>1</sub>) &ge; (l<sub>2</sub>, C<sub>2</sub>) iff l<sub>1</sub> &ge; l<sub>2</sub> and C<sub>2</sub> &sube; C<sub>1</sub>', 'SECRET {NUCLEAR} dominates UNCLASSIFIED {}, but not SECRET {CRYPTO}: the categories do not nest.', key=True),
     fx('Number of labels', '|levels| &times; 2<sup>|categories|</sup>', '4 levels and 3 categories: 4 &times; 8 = 32 labels.', key=True),
     fx('Lattice operations', 'join = (max level, union of categories), meet = (min level, intersection)', 'Data combined from two labels must carry their join.'))}
<h3>Why your computer at home is different</h3>
<p>At home you decide yourself who may see your files. That is comfortable, and it has a catch: every program that you start may do everything that you may. If you start a game that is not only a game, it can read your letters. With the strict rules from this lesson it could not, no matter what you click. That is why these rules sit deep down in every phone today, and each app has its own small room.</p>
''', kw=['DAC', 'discretionary access control', 'MAC', 'mandatory access control', 'Bell-LaPadula', 'no read up', 'no write down', 'star property', 'Biba', 'integrity', 'lattice', 'dominance', 'clearance', 'categories', 'SELinux', 'AppArmor', 'Mandatory Integrity Control', 'covert channel', 'Trojan horse'])

K.lesson('commercial', 'Commercial models: Clark-Wilson and the Chinese Wall', f'''
<h3>The club&rsquo;s cash box</h3>
<p>In almost every club there is a rule that nobody finds odd: two people have to sign for a transfer. Not because anybody distrusts the treasurer. It is so that one mistake is noticed, and so that nobody is led into temptation.</p>
<p>In 1987 two people looked at how accountants have been working for centuries and made a model out of it. Money may not simply be changed. It may only be moved with certain fixed procedures, in which each amount appears twice. Whoever enters it does not approve it. And every step is written down, in ink.</p>
<p>It is a completely different aim from that of the secret party. With the club&rsquo;s cash box everybody may see everything. It just has to be right.</p>
{table(['Model', 'Year', 'Protects', 'Key rule'], [
    ['Clark-Wilson', '1987', 'Integrity of business data', 'Only certified transactions change data, duties are separated, everything is logged'],
    ['Chinese Wall (Brewer-Nash)', '1989', 'Conflicts of interest', 'After reading one company in a class, rivals in that class are blocked'],
    ['Bell-LaPadula', '1973', 'Secrecy', 'No read up, no write down'],
    ['Biba', '1977', 'Integrity', 'No read down, no write up']])}
<h3>The seamstress before carnival</h3>
<p>In a carnival town a seamstress sews costumes. Two groups have been rivals for generations, and each wants to know what the other one will be wearing. Before the season she could have taken on either. Once she has seen the drawings of the first, the second would never let her into its workshop again. The brass band she may still work for, it is not in the competition.</p>
{run('chinese_wall')}
<h3>The rule has a memory</h3>
<p>Read the five lines. Bank A: allowed. Oil company X: allowed, that is a different business. Bank A once more: of course. Bank B: blocked. Not because the person has too low a level. It is because of what they opened on line 1. If they had started with Bank B, it would be the other way round.</p>
<p>All the other rules in this chapter look at who you are. This one looks at what you have already done.</p>
{fxs(fx('Chinese Wall choices', 'possible sets of companies one person can end up with = product of class sizes', 'Classes of 4, 3 and 5 companies: 4 &times; 3 &times; 5 = 60 possible final sets, each with at most one company per class.', key=True))}
''', kw=['Clark-Wilson', 'well formed transaction', 'separation of duties', 'audit', 'Chinese Wall', 'Brewer-Nash', 'conflict of interest', 'dynamic policy'])

K.lesson('rbac', 'Role based access control', f'''
<h3>The hooks in the ferry&rsquo;s crew room</h3>
<p>In the crew room of a ferry there are no hooks with names. There are hooks with tasks: engine, deck, kitchen, cash desk. On each hook hang the keys that you need for this task. Whoever has kitchen duty takes the kitchen bunch. If somebody new comes, nobody has to think about which seventeen keys they need. &ldquo;You are in the kitchen,&rdquo; that is enough.</p>
<p>This is role based access, and it is the most widespread way of all. Between the people and the keys there is a hook.</p>
{viz('cyrbac')}
<h3>Ask the four questions</h3>
<p>May asha approve an expense? The animation goes from her to the hook &ldquo;manager&rdquo; and from there to the key. Yes. May she pay it? The way ends. May ravi read the wiki? He is an accountant, and every accountant is also an employee, so the smaller bunch hangs on the larger one.</p>
<p>The fourth question is the most interesting. Somebody wants to hang asha on the hook &ldquo;accountant&rdquo; as well. The system refuses. She would then be able to approve an expense and pay it herself, and that is the club&rsquo;s cash box with only one signature.</p>
{wwh('<b>RBAC</b>: users &rarr; roles &rarr; permissions, with role hierarchies and separation of duty constraints (ANSI INCITS 359-2004).',
     'It matches how organisations think about jobs, cuts administration, and makes reviews and audits practical.',
     'Store user assignment (UA) and permission assignment (PA) relations. A user has permission p if some role they hold, or a role that role inherits, has p. Refuse assignments that break conflict rules.')}
{run('rbac')}
<h3>What it saves</h3>
<p>With 1000 people and 80 keys each there would be 80,000 single entries. With 20 hooks, two per person and 40 keys on each, it is 2000 plus 800. This is not only less work. It is so little that somebody can still read it through once a year.</p>
{fxs(fx('Administration saving', 'direct: |users| &times; perms per user, RBAC: |UA| + |PA|', '1000 users with 80 permissions each: 80000 direct entries. With 20 roles: 2000 user role links + 800 role permission links = 2800.', key=True),
     fx('Possible conflicting pairs', 'C(r, 2) = r(r &minus; 1)/2', '6 roles give 15 pairs to consider for separation of duties.'))}
<h3>The bunch that only gets heavier</h3>
<p>There is a sickness that every company gets. Somebody starts in the kitchen, moves to the deck two years later and then to the cash desk. Each time they get a new bunch. The old one is never collected, because on the day of the change everybody is thinking of the new job. After ten years they have all the keys to the ship, and nobody ever decided that.</p>
<p>Only one thing helps. Once a year somebody goes along the hooks with a list and asks about every single one: &ldquo;Do you still need this?&rdquo;</p>
''', kw=['RBAC', 'role based access control', 'Ferraiolo and Kuhn', 'role hierarchy', 'separation of duties', 'static SoD', 'dynamic SoD', 'role explosion', 'permission creep', 'access review', 'Kubernetes RBAC'])

K.lesson('abac', 'Attribute based and relationship based access control', f'''
<h3>The sign at the water slide</h3>
<p>At the big water slide there is a sign: &ldquo;From 1.20 m tall, from 8 years, or from 6 with an adult. Not during a thunderstorm. Not after 7 p.m.&rdquo; There is no name on this sign and no role. There are only properties: of the child, of the slide, of the weather and of the time.</p>
<p>This is the finer way. For each request the question is: do the properties fit the rule? The same child may slide at three and not at seven. No list was changed for this.</p>
{wwh('<b>ABAC</b>: allow or deny from rules over subject, resource, action and environment attributes. <b>ReBAC</b>: decide from relationships in a graph.',
     'It expresses context such as time, location, device health and ownership that roles alone cannot, which zero trust needs.',
     'A policy decision point evaluates rules, combines results (often deny overrides with default deny), and a policy enforcement point applies the result.')}
{run('abac')}
<h3>Five children at the slide</h3>
<p>asha: right department, right level. Allowed, and the reason is given too. ravi is in the same department, but the level is too low. meera has the level, but no rule mentions her department. Then the sentence that you know from the campsite applies: whatever is not mentioned is not allowed.</p>
<p>And then asha once more. The same person, the same file. But this time with her private laptop. No. One rule that forbids beats all the rules that allow. That is important, so that nobody gets round a ban by finding a second, friendlier rule.</p>
{fxs(fx('Attribute combinations', 'cases = product of the number of values of each attribute', '5 departments &times; 3 clearances &times; 2 device states = 30 cases a policy must handle correctly.', key=True))}
<h3>The price</h3>
<p>Three properties with 5, 3 and 2 values already make 30 cases. With ten properties nobody can keep them in their head any more. If you ask &ldquo;Who may read this file?&rdquo;, the honest answer is: &ldquo;It depends.&rdquo; On the list from the kindergarten you could simply look it up. That is why there is the note in the box.</p>
{note('More expressive policies are harder to audit. Test policies like code: write cases that must be allowed and must be denied, and run them on every change.', 'tip')}
<h3>The third way: friends of friends</h3>
<p>You know one more kind from every day life with shared documents. &ldquo;May she edit this file? She is in the group Holidays, and the group owns the folder, and the file is in the folder.&rdquo; Nobody has given her a right to the file. It follows from the relationships. At a very large provider billions of such questions are answered every second in this way.</p>
''', kw=['ABAC', 'attribute based access control', 'NIST SP 800-162', 'policy engine', 'Open Policy Agent', 'XACML', 'AWS IAM', 'deny overrides', 'ReBAC', 'relationship based access control', 'Zanzibar', 'SpiceDB', 'OpenFGA'])

K.lesson('versus', 'Access control models compared', f'''
<h3>Which one for what</h3>
<p>Do not look for the best one. Look for the sentence with which your problem begins. &ldquo;It must not get out&rdquo; is the birthday party. &ldquo;It has to be right&rdquo; is the cash box. &ldquo;He must not see both&rdquo; is the seamstress. &ldquo;She works in the kitchen&rdquo; is the hook. &ldquo;It depends&rdquo; is the slide.</p>
{versus('Access control models side by side', ['', 'DAC', 'MAC (BLP, Biba)', 'RBAC', 'ABAC', 'Capabilities'], [
    ['Who decides', 'Object owner', 'System policy and labels', 'Admins via roles', 'Policy over attributes', 'Whoever holds and passes the token'],
    ['Strength', 'Flexible, simple', 'Strong guarantees against Trojans', 'Scales with organisations', 'Context aware, fine grained', 'Easy delegation, no confused deputy'],
    ['Weakness', 'Trojans, mistakes spread', 'Rigid, awkward to use', 'Role explosion, creep', 'Hard to audit', 'Hard to revoke'],
    ['Example', 'Unix permissions, file sharing', 'SELinux, military systems', 'Kubernetes, databases', 'AWS IAM conditions, OPA', 'File descriptors, seL4, signed URLs'],
    ['Exam phrase', 'Owner discretion', 'No read up, no write down', 'Users to roles to permissions', 'Rules over attributes', 'Unforgeable token']],
    'Combine them: least privilege roles, attribute conditions for context, MAC for the most sensitive systems, and regular reviews.')}
<p>Hardly any system has only one of them. On a normal server there is a list on every file, strict rooms for the programs, and a few hooks for the administrators. In the row &ldquo;Weakness&rdquo; you can see why. Each one is weak in a place where another one is strong.</p>
''', kw=['comparison', 'DAC', 'MAC', 'RBAC', 'ABAC', 'capabilities'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The new guard in the museum</h3>
<p>On the first day the new guard learns: do not touch the pictures. After a month she knows who may go through which door, and why the restorer needs two signatures. After years she sees from the plan of the building that there is a way from the café to the depot that nobody thought of. In the end she plans the doors.</p>
{ladder(
    '<p>Logging in is not permission. Give people only the access they need, and remove it when they change jobs.</p>',
    '<p>Access matrix, ACLs versus capabilities, DAC and MAC, Bell-LaPadula and Biba rules with dominance, Chinese Wall, RBAC with SoD, ABAC with deny overrides.</p>',
    '<p>Lattices and information flow, HRU undecidability, Clark-Wilson, SELinux type enforcement, IAM policy evaluation, confused deputies and SSRF, access reviews.</p>',
    '<p>Verified kernels (seL4), SMT based policy analysis, information flow type systems, Zanzibar style ReBAC at scale, and covert channel analysis.</p>')}
{grow('Explain least privilege and spot over broad access.',
      'Apply each model to a scenario and code a checker.',
      'Analyse and verify policies and information flow.')}
<p>The question of whether a right can ever get to somebody it was not meant for cannot be answered in general by any program. This has been proved. So the last word stays with somebody who walks through the building with their eyes open.</p>
''', kw=['beginner', 'expert', 'HRU', 'undecidable', 'type enforcement', 'SMT', 'information flow control', 'seL4'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the community hall in Te Anau</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small town at a lake in New Zealand there is a community hall. There are weddings, a choir, a food bank and a small museum in it. Bookings, money, door codes and the list of helpers are in one system. Mereana takes over the administration from her predecessor and has the list printed out: 31 people, 214 rights, given one by one over nine years.</p>
<p>She goes through it with a pencil. The former treasurer moved to Australia three years ago and can still make transfers. A choir singer can change the door codes, because once somebody had locked themselves out on a Sunday. Somebody called &ldquo;Test&rdquo; can do everything.</p>
<p>Tom, who looks after the computers at the school, suggests hooks. They sit down for an evening and find five: helper, bookings, money, building, museum. Together there are 28 rights on the five hooks. For the 31 people they need 36 assignments, as a few do two jobs. Instead of 214 entries there are now 64.</p>
<p>When it comes to money there is an argument. Mereana wants to enter invoices and pay them, because otherwise she would always have to wait for somebody. Tom is against it. &ldquo;It is not about you,&rdquo; he says. &ldquo;It is about the one who comes after you, and about the one who steals your laptop.&rdquo; So one person enters, and another one pays. It costs half a day per week, and in the second month the other one notices that an invoice from the electrician came twice.</p>
<p>Two things they solve with the slide. The door codes can only be changed from inside the building. And the list with the people who get food from the food bank can only be opened by somebody from the food bank, and only on the days when it is open. Mereana herself can no longer see it. She finds that this is quite right.</p>
<p>&ldquo;Test&rdquo; was deleted on the same evening. The next morning the heating did not start. It had been called &ldquo;Test&rdquo;.</p>
<h3>A wrong belief: &ldquo;There is no button for it, so nobody can do it&rdquo;</h3>
<p>The programmer hides the button &ldquo;Delete&rdquo; from everyone who is not allowed to delete. It looks tidy. But a button is only a convenience. Behind it there is a request that is sent to the server, and everyone can send a request without a button.</p>
<p>This is the theatre again. The door to the stage does not appear on the plan that is handed out to visitors. That does not lock it. The woman has to sit on the chair, at the door itself, and she has to ask each time. In the list of the most common gaps in websites this one is in first place, and it still was in the 2025 edition.</p>
<h3>What you should take with you</h3>
<ul><li>Being let in and being allowed to do something are two questions.</li><li>List at the thing: quick to see who may, easy to cross out. Slip in the hand: easy to pass on, hard to call back.</li><li>What is secret may not flow downwards. What is clean may not get anything dirty from below.</li><li>Whoever approves does not pay.</li><li>Hooks for tasks instead of keys for names: 2800 entries instead of 80,000.</li><li>Whatever is not mentioned is not allowed, and a ban beats every permission.</li><li>The check belongs at the door. A hidden button is not a check.</li></ul>
<p>Something for today: open a folder or a document that you have shared with others, in the cloud or in a family group. Look at the list of people who may see it. Go through it name by name and ask: &ldquo;Do you still need this?&rdquo; And if it says &ldquo;Anyone with the link&rdquo;, then you have handed out a slip that nobody can call back any more, except by getting a new lock.</p>
{recap([
    '<b>Basics</b>: subjects, objects, rights. Lampson’s matrix (1971), Anderson’s reference monitor (1972), Saltzer and Schroeder’s principles (1975).',
    '<b>ACLs and capabilities</b>: columns with objects (easy revoke) or rows with subjects (easy delegate). Confused deputy and SSRF.',
    '<b>DAC and MAC</b>: owner decides, or labels decide. Bell-LaPadula: no read up, no write down. Biba: no read down, no write up.',
    '<b>Dominance</b>: level &ge; and categories &sube;. Labels = levels &times; 2<sup>categories</sup>. SELinux, AppArmor, Windows integrity levels.',
    '<b>Commercial</b>: Clark-Wilson (certified transactions, SoD, audit), Chinese Wall (rivals blocked after first access).',
    '<b>RBAC</b>: users to roles to permissions, hierarchy, static and dynamic SoD. Watch role explosion and creep.',
    '<b>ABAC and ReBAC</b>: rules over attributes (NIST SP 800-162, deny overrides) and relationship graphs (Zanzibar).'],
    'Next, Network and Systems 3.1: malware, how it spreads, how detection works and the maths of epidemics.')}
{files('Three tasks: an ACL check, Bell-LaPadula with categories, and RBAC with role inheritance.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is the principle of least privilege?', ['Give everyone admin', 'Give each user or program only the rights it needs for its task', 'Use the fewest passwords', 'Deny everything'], 1, 'Minimum.', 'It limits the damage from mistakes and stolen accounts.')
K.quiz('e', 'In discretionary access control (DAC), who decides who may use a file?', ['The government', 'The file’s owner', 'The CPU', 'Nobody'], 1, 'Discretion.', 'Owners grant and revoke access themselves.')
K.quiz('e', 'Bell-LaPadula mainly protects', ['Availability', 'Secrecy (confidentiality)', 'Integrity', 'Speed'], 1, 'Military secrets.', 'Biba is the integrity counterpart.')
K.quiz('e', 'In RBAC, permissions are given to', ['Each user directly', 'Roles, and users get roles', 'Files', 'Networks'], 1, 'Middle layer.', 'Change a role once and everyone in it changes.')
K.quiz('m', 'Under Bell-LaPadula, a Secret user may', ['Read Top Secret', 'Write to an Unclassified file', 'Read Confidential and write Top Secret', 'Read and write anything'], 2, 'Up only.', 'No read up, no write down. Reading lower and writing higher are both allowed.')
K.quiz('m', 'Why is the star property (no write down) needed?', ['To save disk space', 'Without it a Trojan horse could copy secret data into a lower level file', 'To stop reading', 'For speed'], 1, 'Trojan.', 'No read up alone does not stop leaks through writes.')
K.quiz('m', 'An ACL is stored with', ['The subject', 'The object', 'The network', 'The CPU'], 1, 'Column.', 'Capability lists are stored with the subject.')
K.quiz('m', 'Separation of duties stops', ['Slow logins', 'One person both approving and paying an expense', 'Encryption', 'Backups'], 1, 'Fraud.', 'Two conflicting roles must be held by different people.')
K.quiz('m', 'In the Chinese Wall model, after reading Bank A’s files a consultant may still read', ['Bank B', 'An oil company’s files', 'Every bank', 'Nothing'], 1, 'Other class.', 'Only rivals in the same conflict of interest class are blocked.')
K.quiz('h', 'Does SECRET {NUCLEAR} dominate SECRET {CRYPTO}?', ['Yes', 'No, their category sets do not nest', 'Only on weekends', 'Yes, same level'], 1, 'Both conditions.', 'Dominance needs level &ge; and category subset. Neither label dominates the other.')
K.quiz('h', 'Biba’s rules are', ['No read up, no write down', 'No read down, no write up', 'Read anything', 'Write anything'], 1, 'Flipped.', 'Trusted processes must not read untrusted data or be written by untrusted processes.')
K.quiz('h', 'A web server fetches any URL a user supplies, including the cloud metadata service. This is an example of', ['Least privilege', 'A confused deputy', 'Biba', 'RBAC'], 1, 'Borrowed authority.', 'The server uses its own authority on the attacker’s behalf, the pattern behind SSRF breaches such as Capital One 2019.')
K.quiz('h', 'Which is hardest to do with pure capabilities?', ['Delegation', 'Revocation', 'Checking access', 'Passing rights to a child process'], 1, 'Copies.', 'Once handed out, a capability may be copied anywhere.')
K.quiz('x', 'In the style of a Stanford CS 155 question: Harrison, Ruzzo and Ullman (1976) proved that in the general access matrix model', ['Every system is safe', 'Deciding whether a right can ever leak to a subject is undecidable', 'ACLs are faster', 'MAC is impossible'], 1, 'Safety problem.', 'It reduces to the halting problem, so restricted models are used when safety must be decidable.')
K.quiz('x', 'In the style of an IIT Madras OS security exam: with levels {L, H} and categories {a, b}, how many ordered pairs of labels (x, y) have x dominating y?', ['16', '27', '64', '8'], 1, '3 &times; 9.', 'Level pairs with l<sub>x</sub> &ge; l<sub>y</sub>: 3. Category pairs with C<sub>y</sub> &sube; C<sub>x</sub>: 3<sup>2</sup> = 9. Total 27.')

K.calc('e', 'An access matrix for 50 users and 200 files has how many cells?', '10000', 'Rows &times; columns.', ['50 &times; 200.', 'Most are empty in practice.', eq('10000 cells')], check=50 * 200)
K.calc('e', 'Levels U = 0, C = 1, S = 2, TS = 3. Under Bell-LaPadula, how many of these levels may a Secret subject read?', '3', 'At or below.', ['U, C and S.', 'Not TS.', eq('3 levels')], check=3)
K.calc('e', 'Same levels. How many levels may a Secret subject write to under the star property?', '2', 'At or above.', ['S and TS.', 'Not U or C.', eq('2 levels')], check=2)
K.calc('m', '4 levels and 3 categories. How many different security labels exist?', '32', 'levels &times; 2<sup>categories</sup>.', ['Category subsets: 2<sup>3</sup> = 8.', '4 &times; 8.', eq('32 labels')], check=4 * 2 ** 3)
K.calc('m', 'Biba with integrity Low = 0, Medium = 1, High = 2. How many levels may a Medium subject read?', '2', 'At or above.', ['Medium and High.', 'Not Low.', eq('2 levels')], check=2)
K.calc('m', '1000 users, each in 2 roles. 20 roles, each with 40 permissions. How many RBAC assignment entries (UA + PA)?', '2800', '2000 + 800.', ['UA: 1000 &times; 2 = 2000.', 'PA: 20 &times; 40 = 800.', eq('2800 entries')], check=1000 * 2 + 20 * 40)
K.calc('m', 'Without roles, the same 1000 users each need 80 permissions. How many direct entries?', '80000', '1000 &times; 80.', ['One entry per user and permission.', '1000 &times; 80.', eq('80000 entries')], check=1000 * 80)
K.calc('m', 'How many pairs of roles must be considered for separation of duties among 6 roles?', '15', 'C(6, 2).', ['6 &times; 5 / 2.', '= 15.', eq('15 pairs')], check=6 * 5 // 2)
K.calc('h', 'Chinese Wall classes with 4 banks, 3 oil firms and 5 airlines. How many different final sets of companies can one consultant end up with, one per class?', '60', 'Product.', ['One choice in each class.', '4 &times; 3 &times; 5.', eq('60 sets')], check=4 * 3 * 5)
K.calc('h', 'ABAC attributes: 5 departments, 3 clearances, 2 device states. How many combinations?', '30', 'Product.', ['5 &times; 3 = 15.', '&times; 2 = 30.', eq('30 combinations')], check=5 * 3 * 2)
K.calc('h', 'Unix permission bits give an ACL with how many entries (owner, group, others)?', '3', 'Three classes.', ['Owner, group, others.', 'Each with r, w, x.', eq('3 entries')], check=3)
K.calc('h', '10000 users and 10<sup>6</sup> objects. If each object has on average 3 ACL entries, how many ACL entries are stored?', '3000000', '10<sup>6</sup> &times; 3.', ['Store only non empty cells.', '3 &times; 10<sup>6</sup>, against 10<sup>10</sup> matrix cells.', eq('3000000')], check=3 * 10 ** 6)
K.calc('x', 'Levels {L, H} and categories {a, b}. How many ordered pairs (x, y) of labels have x dominating y?', '27', 'Level pairs &times; category pairs.', ['Level pairs with l<sub>x</sub> &ge; l<sub>y</sub>: (L,L), (H,L), (H,H) = 3.', 'Category pairs with C<sub>y</sub> &sube; C<sub>x</sub>: each element in neither, only x, or both: 3<sup>2</sup> = 9.', eq('3 &times; 9 = 27')], check=3 * 3 ** 2)
K.calc('x', 'With n categories, how many ordered pairs (A, B) of category sets satisfy B &sube; A? Give the value for n = 4.', '81', '3<sup>n</sup>.', ['Each category is in neither, in A only, or in both.', '3<sup>4</sup> = 81.', eq('81')], check=3 ** 4)

K.assign('acl_allows', 'e', 'Check an ACL',
         '<p>Write <code>acl_allows(acl, user, obj, op)</code>. <code>acl</code> maps each object to a dict that maps users to a list of operations. Return True if the user may do op on obj, and False otherwise, including when the object or user is missing.</p>',
         '''
def acl_allows(acl, user, obj, op):
    # your code here
    pass
''', [('acl_allows({"payroll": {"asha": ["read", "write"], "ravi": ["read"]}}, "ravi", "payroll", "read")', True), ('acl_allows({"payroll": {"asha": ["read", "write"], "ravi": ["read"]}}, "ravi", "payroll", "write")', False), ('acl_allows({"payroll": {"asha": ["read"]}}, "dev", "wiki", "read")', False)],
         '''
def acl_allows(acl, user, obj, op):
    return op in acl.get(obj, {}).get(user, [])
''', 'Chain .get with empty defaults so missing objects and users fall through to False.', '<p>Default deny comes for free: anything not listed is refused.</p>')
K.assign('blp_ok', 'm', 'Bell-LaPadula with categories',
         '<p>A label is [level, categories] with level a number and categories a list. Write <code>blp_ok(subject, obj, op)</code>. Label a dominates b if a’s level &ge; b’s level and every category of b is in a. Reading is allowed if the subject dominates the object, writing if the object dominates the subject.</p>',
         '''
def blp_ok(subject, obj, op):
    # your code here
    pass
''', [('blp_ok([2, ["NUC"]], [0, []], "read")', True), ('blp_ok([2, ["NUC"]], [0, []], "write")', False), ('blp_ok([2, ["NUC"]], [3, ["NUC"]], "write")', True), ('blp_ok([2, ["NUC"]], [2, ["CRY"]], "read")', False)],
         '''
def dominates(a, b):
    return a[0] >= b[0] and set(b[1]) <= set(a[1])

def blp_ok(subject, obj, op):
    if op == "read":
        return dominates(subject, obj)
    return dominates(obj, subject)
''', 'Write a helper dominates(a, b) using set(b[1]) <= set(a[1]) for the subset test.', '<p>The last test shows incomparable labels: neither dominates the other, so neither read nor write is allowed.</p>')
K.assign('rbac_has', 'h', 'RBAC with role inheritance',
         '<p>Write <code>rbac_has(user_roles, juniors, role_perms, user, perm)</code>. <code>user_roles</code> maps users to lists of roles, <code>juniors</code> maps a role to the roles it inherits (which may inherit further), and <code>role_perms</code> maps roles to lists of permissions. Return True if any role of the user, or any role reachable through inheritance, holds perm.</p>',
         '''
def rbac_has(user_roles, juniors, role_perms, user, perm):
    # your code here
    pass
''', [('rbac_has({"ravi": ["accountant"]}, {"accountant": ["employee"]}, {"employee": ["read wiki"], "accountant": ["pay"]}, "ravi", "read wiki")', True),
      ('rbac_has({"ravi": ["accountant"]}, {"accountant": ["employee"]}, {"employee": ["read wiki"], "accountant": ["pay"]}, "ravi", "approve")', False),
      ('rbac_has({"cfo": ["director"]}, {"director": ["manager"], "manager": ["employee"]}, {"employee": ["read wiki"], "manager": ["approve"], "director": []}, "cfo", "read wiki")', True)],
         '''
def rbac_has(user_roles, juniors, role_perms, user, perm):
    seen = set()
    stack = list(user_roles.get(user, []))
    while stack:
        role = stack.pop()
        if role in seen:
            continue
        seen.add(role)
        if perm in role_perms.get(role, []):
            return True
        stack.extend(juniors.get(role, []))
    return False
''', 'Walk the role graph with a stack or recursion, keep a seen set to avoid loops, and check each role’s permissions.', '<p>The third test needs two levels of inheritance: director to manager to employee.</p>')

K.must('Foundations', 'Subject, object, right. Lampson matrix 1971. Reference monitor: always invoked, tamper proof, verifiable. Least privilege, fail safe defaults, complete mediation.')
K.must('ACL and capability', 'ACL = column with object (easy revoke). Capability = row with subject (easy delegate, hard revoke). Confused deputy (Hardy 1988), SSRF.')
K.must('BLP and Biba', 'BLP: read if L(s) &ge; L(o), write if L(o) &ge; L(s). Biba flips. Dominance: level &ge; and categories &sube;. Labels = levels &times; 2<sup>k</sup>.')
K.must('Commercial', 'Clark-Wilson 1987: certified transactions, SoD, audit. Chinese Wall 1989: rivals in a class blocked after first access.')
K.must('RBAC', 'Users to roles to permissions (Ferraiolo and Kuhn 1992, ANSI 2004). Hierarchy, static and dynamic SoD. Role explosion, creep, reviews.')
K.must('ABAC and more', 'NIST SP 800-162: attributes of subject, resource, action, environment. Deny overrides. ReBAC (Zanzibar 2019). HRU 1976: safety undecidable.')

T = K.topic(
    slug='cy-access', topic='cy-access', step=(2, 'Identity and access', 'cy-s2', 'How systems prove who you are, from passwords and MFA to passkeys and Kerberos, and how they decide what you may do.', 'Intermediate'),
    title='Access control models: from the access matrix to RBAC and ABAC', short='Access control', badge='2.2', minutes=75,
    lead='How systems decide what an authenticated user may do: Lampson’s access matrix, the reference monitor and Saltzer and Schroeder’s principles, ACLs against capabilities and the confused deputy, Bell-LaPadula and Biba with lattice maths, Clark-Wilson and the Chinese Wall, RBAC with separation of duties, and ABAC and relationship based policies.',
    desc='access control, authorisation, access matrix, Lampson, reference monitor, Saltzer and Schroeder, least privilege, complete mediation, ACL, capability, confused deputy, DAC, MAC, Bell-LaPadula, no read up, no write down, star property, Biba, integrity, lattice, dominance, SELinux, AppArmor, Clark-Wilson, Chinese Wall, Brewer-Nash, RBAC, role hierarchy, separation of duties, ABAC, NIST SP 800-162, XACML, Open Policy Agent, ReBAC, Zanzibar, HRU, broken access control',
    summary='the access matrix, ACLs and capabilities, Bell-LaPadula and Biba, Clark-Wilson, Chinese Wall, RBAC and ABAC.',
    keywords=['access control', 'access matrix', 'ACL', 'capability', 'Bell-LaPadula', 'Biba', 'Chinese Wall', 'RBAC', 'ABAC', 'least privilege'],
    recap='<p>Authorisation turns identity into permissions. Choose the model that fits the goal, keep privileges minimal, and check every access.</p>',
    added='2026-11-15')
