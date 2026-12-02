# Web 1.1: access control and IDOR defence (OWASP A01:2025, which now also covers SSRF). Checked against the
# OWASP Top 10:2025 list (presented November 2025), the OWASP Authorization Cheat Sheet, the OWASP Insecure Direct
# Object Reference Prevention Cheat Sheet, the OWASP SSRF Prevention Cheat Sheet, NIST SP 800-162 (ABAC),
# KrebsOnSecurity on First American Financial (24 May 2019, about 885 million documents) and the US SEC order
# against First American (June 2021, a penalty of 487,616 dollars), and the AWS documentation on IMDSv2.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-access')
K = Kit()

K.code('policy', r'''
# One shared policy function that every endpoint calls (deny by default)
ALLOW = {"view": {"customer", "support", "admin"}, "edit": {"customer", "admin"}, "delete": {"admin"}}

def can(user, action, obj):
    if user is None:
        return False, "not signed in"
    if user["role"] not in ALLOW.get(action, set()):      # unknown actions are refused
        return False, "role may not " + action
    if user["tenant"] != obj["tenant"]:
        return False, "different tenant"
    if user["role"] == "customer" and obj["owner"] != user["name"]:
        return False, "not the owner"
    return True, "ok"

order = {"id": 1002, "owner": "asha", "tenant": "shop"}
people = [None, {"name": "asha", "role": "customer", "tenant": "shop"},
          {"name": "ravi", "role": "customer", "tenant": "shop"},
          {"name": "meena", "role": "support", "tenant": "shop"},
          {"name": "priya", "role": "admin", "tenant": "other"}]
for u in people:
    who = u["name"] if u else "anonymous"
    row = [f"{a}:{'Y' if can(u, a, order)[0] else '-'}" for a in ("view", "edit", "delete", "refund")]
    print(f"{who:10s}", "  ".join(row))
''')

K.code('two_user_test', r'''
# The two user test: user A must never read or change user B's objects. Run it for every endpoint.
ORDERS = {1001: "ravi", 1002: "asha"}

def get_order(caller, oid):                 # the endpoint under test, with the owner check
    owner = ORDERS.get(oid)
    return 200 if owner == caller else 404

failures = []
for a, b in [("asha", "ravi"), ("ravi", "asha")]:
    for oid, owner in ORDERS.items():
        if owner == b and get_order(a, oid) != 404:
            failures.append((a, oid))
print("two user test:", "PASS" if not failures else f"FAIL {failures}")
''')

K.code('enum_detect', r'''
# Detect object enumeration in the access log: one user refused on many different IDs in a short time
from collections import defaultdict

log = [  # (minute, user, object id, status)
    (1, "ravi", 1001, 200), (2, "ravi", 1002, 404), (2, "ravi", 1003, 404), (2, "ravi", 1004, 404),
    (3, "ravi", 1005, 404), (3, "ravi", 1006, 404), (3, "ravi", 1007, 404), (4, "asha", 1002, 200),
    (5, "asha", 1009, 404), (9, "ravi", 1001, 200),
]
WINDOW, LIMIT = 5, 4

refused = defaultdict(set)
for minute, user, oid, status in log:
    if status in (403, 404) and minute <= WINDOW:
        refused[user].add(oid)
for user, ids in refused.items():
    flag = "ALERT: possible ID enumeration" if len(ids) > LIMIT else "normal"
    print(f"{user:6s} refused on {len(ids)} different ids in {WINDOW} min -> {flag}")
''')

K.code('egress_guard', r'''
# SSRF defence: the server may only fetch from an allow list, and never from internal addresses
import ipaddress
from urllib.parse import urlsplit

ALLOWED_HOSTS = {"images.partner.example", "cdn.partner.example"}

def may_fetch(url, resolved_ip):
    u = urlsplit(url)
    if u.scheme != "https":
        return "refuse: https only"
    if u.hostname not in ALLOWED_HOSTS:
        return "refuse: host not on the allow list"
    ip = ipaddress.ip_address(resolved_ip)
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
        return f"refuse: {ip} is internal (possible DNS trick)"
    return "allow"

tests = [("https://images.partner.example/a.png", "93.184.215.14"),
         ("https://images.partner.example/a.png", "10.0.0.5"),
         ("https://intranet.local/admin", "10.0.0.8"),
         ("http://cdn.partner.example/x.js", "93.184.215.15")]
for url, ip in tests:
    print(f"{url:42s} {ip:14s} {may_fetch(url, ip)}")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'A01: why access control comes first', f'''
{talk('Access control decides what each signed in person is allowed to see and do. It is number one on the OWASP Top 10 for 2025, as it was in 2021, because it is easy to get wrong and the damage is large. The usual mistake is not a missing login. It is a page or an API that checks that you are signed in, but never checks whether the thing you asked for is yours. In May 2019 the journalist Brian Krebs reported that First American Financial, a large US property insurance company, had about 885 million documents, such as bank statements and social security numbers, readable by anyone who changed a number in a document link. In 2021 the US Securities and Exchange Commission fined the company for weak controls around it. In the 2025 list, OWASP also folded server side request forgery, SSRF, into this category, because it is another case of the server doing something on behalf of a user that the user should not be allowed to do.')}
{risk('When access control is missing, one signed in user can read, change or delete other people’s data, or use admin functions, simply by asking for them. With SSRF, the server itself can be made to fetch internal pages that outsiders should never reach.')}
{wwh('Access control is the set of checks that decide, on the server, whether this user may do this action to this object.',
     'Being signed in only proves who you are. Every object and every function still needs its own check, or anyone can reach anything.',
     'Deny by default, put every check in one shared policy layer, check role, tenant and owner on every request, test with two users, and log and alert on refusals.')}
{table(['Kind of check', 'Question', 'If it is missing'], [
    ['Authentication', 'Who are you?', 'Anyone can use the app'],
    ['Function level', 'May your role use this function?', 'A customer can call an admin function'],
    ['Tenant level', 'Is this object in your organisation?', 'One company sees another company’s data'],
    ['Object level', 'Is this object yours, or are you staff for it?', 'IDOR: change an ID, see a stranger’s record'],
    ['Field level', 'May you see or change this field?', 'Hidden fields like role or price are changed'],
    ['Outbound (SSRF)', 'May the server fetch this address for you?', 'The server reads internal systems on your behalf']])}
''', kw=['access control', 'A01:2025', 'OWASP Top 10 2025', 'authorisation', 'IDOR', 'First American 2019', 'SSRF', 'function level', 'object level', 'tenant'])

K.lesson('design', 'Designing access control that holds', f'''
{talk('Good access control is designed, not sprinkled. The first rule is deny by default: if no rule says yes, the answer is no, including for new endpoints and new actions nobody thought about. The second rule is to put every decision in one shared place, a policy function or middleware, so that a developer adding a new page cannot forget the check. Then choose a model. Role based access control, RBAC, gives permissions to roles such as customer, support and admin. Attribute based access control, ABAC, described by NIST in SP 800-162, decides using attributes of the user, the object and the situation, such as department, owner, time or location. Relationship based access control, ReBAC, decides by relationships, such as “is a member of the team that owns this document”, the model used by Google’s Zanzibar system and its open source followers. Many real apps mix RBAC for functions with owner checks for objects.')}
{viz('ehaccess')}
{run('policy')}
{versus('Access control models', ['', 'RBAC', 'ABAC', 'ReBAC'], [
    ['Decides by', 'The user’s role', 'Attributes of user, object and context', 'Relationships between users and objects'],
    ['Example rule', 'Admins may delete orders', 'Staff may view records of their own department during work hours', 'Members of a folder’s team may edit its files'],
    ['Strength', 'Simple to understand and audit', 'Very flexible', 'Fits sharing and teams naturally'],
    ['Weakness', 'Role explosion in big systems', 'Rules get complex', 'Needs a relationship store']],
    'Start with RBAC for functions plus an owner and tenant check for every object. Move to ABAC or ReBAC when sharing rules grow.')}
{steps('Design rules', ['Deny by default, including unknown actions.',
       'One shared policy function, called by every endpoint, never copied into each page.',
       'Check on the server for every request. Hiding a button is not a check.',
       'Look up the object first, then check tenant and owner against the real record, not against IDs sent by the client.',
       'Use random identifiers such as UUIDs as an extra layer, never as the only protection.',
       'Return 404 for objects the caller may not see, so IDs cannot be mapped.'])}
''', kw=['deny by default', 'policy layer', 'middleware', 'RBAC', 'ABAC', 'NIST SP 800-162', 'ReBAC', 'Zanzibar', 'UUID', '404 vs 403', 'server side checks'])

K.lesson('idor', 'IDOR defence in code and in tests', f'''
{talk('An insecure direct object reference, IDOR, happens when an app uses an ID from the request, such as an order number in the address bar, to fetch a record, and never checks the record belongs to the caller. The defence is one line of logic, compare the record’s owner with the signed in user, but it must be on every endpoint, which is why the shared policy layer matters. The most reliable way to keep it there is testing. A two user test creates two accounts, A and B, and checks automatically that A gets refused for every object of B, on every endpoint, in every build. If a developer ever removes the check, the build fails before anything reaches customers.')}
{run('two_user_test')}
{steps('Making IDOR fixes stick', ['Write the owner and tenant check once, in the policy layer.',
       'Fetch objects through a helper that always adds “and owner = current user” or “and tenant = current tenant” to the query.',
       'Add two user tests for every endpoint that takes an ID, including file downloads and exports.',
       'Run them in CI on every change.',
       'Review new endpoints against a checklist that asks “which check protects this ID?”.'])}
{scene('Around you', '<p>A hotel key card opens only your room. The front desk computer still checks your name against the room every time a card is made. A website that shows your invoice at a link ending in 1002 must check your name against invoice 1002 every time, just like that desk.</p>')}
''', kw=['IDOR', 'insecure direct object reference', 'owner check', 'two user test', 'CI', 'scoped query', 'tenant filter', 'regression test'])

K.lesson('detect', 'Detecting access control abuse', f'''
{talk('Even with good checks, defenders want to know when someone is probing them. Access control abuse leaves a clear pattern in the logs: one user or one session is refused on many different object IDs in a short time, often in a neat sequence. A normal customer is almost never refused, because the app only shows them links to their own things. So a rule such as “more than a handful of refusals on different IDs within five minutes” has very few false alarms. Log every refusal with the user, the object, the action and the rule that refused it. Also watch for successful access that looks wrong, such as a support agent opening hundreds of customer records late at night.')}
{run('enum_detect')}
{detect('Signals of access control abuse', [
    ['Many 403 or 404 answers for different IDs from one user', 'Application or API gateway logs', 'Alert, slow the account down, review what it did'],
    ['IDs requested in sequence (1001, 1002, 1003)', 'Access logs', 'Raise the severity, check for any successes'],
    ['A normal role calling admin paths', 'Web server logs', 'Alert and confirm the role checks'],
    ['Staff opening far more records than usual', 'Audit log of data access', 'Review with their manager'],
    ['The server fetching internal addresses', 'Egress proxy or firewall logs', 'Block and investigate as possible SSRF']])}
{attck([
    ['Initial Access: exploit public facing application (T1190)', 'Harden: policy layer and two user tests. Detect: refusal spikes.'],
    ['Collection: data from information repositories (T1213)', 'Detect: unusual volume of record access per user.'],
    ['Discovery: cloud instance metadata through SSRF', 'Isolate: egress allow lists. Harden: IMDSv2 with a hop limit of 1.']])}
''', kw=['enumeration', 'refusal spike', '403', '404', 'audit log', 'access logs', 'alert rule', 'T1190', 'T1213'])

K.lesson('ssrf', 'SSRF defence: controlling what the server fetches', f'''
{talk('Many apps fetch things from the internet for their users: a picture from a link, a web page preview, a webhook. Server side request forgery, SSRF, is when a user can make the server fetch an address it should not, such as an internal admin page or the cloud metadata service that hands out temporary keys. The Capital One breach of 2019 involved exactly that metadata service. The strongest defences work at several layers. In code, allow only the hosts you really need, require https, resolve the name and refuse private, loopback and link local addresses, and connect to the address you checked. In the network, send all outbound traffic from the app through a proxy that only allows the approved hosts. In the cloud, use AWS IMDSv2, which needs a session token obtained with a PUT request and, with a hop limit of 1, cannot be reached through a typical forwarding proxy or container hop.')}
{run('egress_guard')}
{steps('Layers of SSRF defence', ['Code: allow list of hosts, https only, no automatic redirects.',
       'Code: resolve the name, refuse internal ranges, connect to the checked IP.',
       'Network: an egress proxy or firewall that allows only approved destinations.',
       'Cloud: IMDSv2 required, hop limit 1, and the least privilege role on the server.',
       'Monitoring: alert when an app server connects to an internal or metadata address.'])}
{risk('A server that fetches any address it is given can be turned into a window onto internal systems that outsiders were never meant to see.')}
''', kw=['SSRF', 'server side request forgery', 'allow list', 'egress proxy', 'IMDSv2', 'hop limit', 'metadata service', 'Capital One 2019', 'DNS rebinding', 'redirects'])

K.lesson('teams', 'Red, Blue and Purple on access control', f'''
{talk('Access control is where the three teams work together most simply. In an authorised test, the Red team signs in as two test users and checks whether one can reach the other’s objects. The Blue team owns the policy layer, the two user tests and the alerts on refusal spikes. A Purple exercise can be as simple as this: the Red side runs a scripted walk through ten test object IDs as the wrong test user, while the Blue side watches the dashboard to confirm every request was refused and that the alert fired within five minutes.')}
{teams('With written permission and two test accounts, checks whether user A can reach user B’s objects or staff functions, and records every request with its time.',
       'Owns the shared policy layer, the two user tests in CI, the refusal logs and the enumeration alert, and fixes any gap at its root.',
       'Runs the agreed test walk and the alert check side by side, then adds each missed endpoint to the two user test suite.')}
{lab('In your own copy of OWASP Juice Shop, create two accounts and use the app normally while watching its server log in the terminal. Note which requests carry an ID. Then read the matching chapters of the OWASP Authorization Cheat Sheet and the IDOR Prevention Cheat Sheet and write down which check would protect each request.')}
''', kw=['red team', 'blue team', 'purple team', 'two user test', 'test accounts', 'Juice Shop', 'OWASP Authorization Cheat Sheet'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that being signed in is not the same as being allowed. A student can write an owner check and a two user test. A professional designs a shared policy layer with RBAC and tenant checks, plus logging and alerts. An expert builds organisation wide authorisation services using ABAC or ReBAC and proves their rules correct.')}
{ladder(
    '<p>The server must check, every time, that the thing you ask for is yours or that your role allows it. Hidden buttons are not security.</p>',
    '<p>Deny by default, one policy function, role, tenant and owner checks, 404 for not yours, two user tests, refusal logging, SSRF allow lists.</p>',
    '<p>Design RBAC plus object checks for a product, run authorisation tests in CI, build enumeration alerts, enforce egress through a proxy and IMDSv2.</p>',
    '<p>Run central policy engines (ABAC, ReBAC in the style of Zanzibar), formally check policies, and measure access control coverage across hundreds of services.</p>')}
{grow('Explain why every request needs an owner check.', 'Write the policy function and two user tests.', 'Design and monitor authorisation for a whole product.')}
''', kw=['beginner', 'expert', 'authorisation career'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>A01:2025</b>: broken access control is still number one, and now includes SSRF. First American 2019, about 885 million documents.',
    '<b>Design</b>: deny by default, one shared policy layer, checks on the server for role, tenant and owner on every request.',
    '<b>Models</b>: RBAC for functions, ABAC (NIST SP 800-162) for attributes, ReBAC for relationships.',
    '<b>IDOR</b>: compare the real record’s owner with the caller, return 404, two user tests in CI.',
    '<b>Detect</b>: many refusals on different IDs from one user in minutes, staff reading far more than usual.',
    '<b>SSRF</b>: host allow list, https only, refuse internal IPs after resolving, egress proxy, IMDSv2 with hop limit 1.'],
    'Web 1.2: security misconfiguration and secure headers (A02).')}
{files('Two tasks: a deny by default policy function and an enumeration detector.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which risk is number one on the OWASP Top 10:2025?', ['Injection', 'Broken access control', 'Cryptographic failures', 'Security logging failures'], 1, 'Same as 2021.', 'A01:2025 is broken access control.')
K.quiz('e', 'Is hiding the Delete button from normal users enough to protect the delete function?', ['Yes', 'No, the server must check the role on every request', 'Only on phones', 'Only for admins'], 1, 'Requests can be sent directly.', 'Checks must run on the server.')
K.quiz('e', 'What does “deny by default” mean?', ['Refuse everyone', 'If no rule allows an action, it is refused', 'Allow everything first', 'Ask the user'], 1, 'No rule, no access.', 'New endpoints are safe until someone allows them on purpose.')
K.quiz('e', 'What is IDOR?', ['A type of password', 'Fetching an object by its ID without checking it belongs to the caller', 'A firewall', 'An encryption mode'], 1, 'Insecure direct object reference.', 'Change the number, see a stranger’s record.')
K.quiz('m', 'Why return 404 instead of 403 for another user’s order?', ['404 is faster', 'It does not confirm that the ID exists', 'Browsers need it', '403 is not allowed'], 1, 'Reveal less.', 'Attackers cannot map which IDs are real.')
K.quiz('m', 'What does a two user test check?', ['Two passwords', 'That user A is refused for every object of user B', 'Two browsers', 'Two servers'], 1, 'A against B.', 'Run it in CI for every endpoint with an ID.')
K.quiz('m', 'Which model decides access by attributes such as department and time of day?', ['RBAC', 'ABAC', 'MAC', 'DAC'], 1, 'NIST SP 800-162.', 'Attribute based access control.')
K.quiz('m', 'An admin of shop A tries to delete an order of shop B. Which check should stop them?', ['Authentication', 'Function level', 'Tenant check', 'None'], 2, 'Different organisation.', 'Admin rights apply only inside your own tenant.')
K.quiz('m', 'Which log pattern suggests ID enumeration?', ['One success a day', 'Many refusals for different IDs from one user in minutes', 'A password change', 'A new user sign up'], 1, 'Sequence of refusals.', 'Normal users are rarely refused.')
K.quiz('h', 'Which category did OWASP fold into A01 in the 2025 list?', ['XSS', 'SSRF', 'CSRF', 'Cryptographic failures'], 1, 'Server fetches.', 'SSRF is the server acting beyond what the user should be allowed.')
K.quiz('h', 'Why should an SSRF guard check the IP address after resolving the host name?', ['It is faster', 'An allowed name could resolve to an internal address', 'IPs are shorter', 'It is not needed'], 1, 'DNS can lie.', 'Then connect to the checked address so the answer cannot change.')
K.quiz('h', 'What does IMDSv2 with a hop limit of 1 add?', ['Encryption at rest', 'A session token from a PUT request that cannot pass through an extra network hop', 'Faster metadata', 'Free storage'], 1, 'Token and hop limit.', 'It blocks most SSRF paths to the metadata service.')
K.quiz('x', 'In the style of a secure design exam: where is the safest place for owner checks?', ['In each page’s JavaScript', 'In one shared server side policy layer or scoped data access helper', 'In the database password', 'In the CDN'], 1, 'One place, every request.', 'A shared layer cannot be forgotten on a new endpoint.')
K.quiz('x', 'Why are UUIDs not enough on their own to stop IDOR?', ['They repeat', 'IDs leak in links, logs and other responses, and the owner is still not checked', 'They are too short', 'They are slow'], 1, 'Hidden is not checked.', 'Random IDs help but are not access control.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An app has 40 endpoints that take an object ID. A two user test checks each with 2 directions (A on B, B on A). How many test cases?', '80', '40 &times; 2.', ['Each endpoint needs both directions.', '40 &times; 2.', eq('80 tests')], check=80)
K.calc('e', 'Order IDs run from 1001 to 2000. How many could be tried if IDs are sequential?', '1000', '2000 &minus; 1001 + 1.', ['Inclusive range.', '2000 &minus; 1001 + 1.', eq('1,000 IDs')], check=1000)
K.calc('e', 'First American exposed about 885 million documents. Written in full, how many is that?', '885000000', '885 &times; 1,000,000.', ['One million = 1,000,000.', '885 &times; 1,000,000.', eq('885,000,000')], check=885_000_000)
K.calc('m', 'An alert fires when one user is refused on more than 4 different IDs in 5 minutes. A user is refused on IDs 1002 to 1007 in 3 minutes. Does it fire? Give the count of IDs.', '6', 'Count the IDs.', ['1007 &minus; 1002 + 1 = 6.', '6 is more than 4.', eq('6 IDs, so the alert fires')], check=6)
K.calc('m', 'A role table has 4 roles and 6 actions. How many yes or no cells must be decided?', '24', '4 &times; 6.', ['One cell per role and action.', '4 &times; 6.', eq('24 decisions')], check=24)
K.calc('m', 'A UUID v4 has 122 random bits. A bot tries 10<sup>9</sup> IDs a second. How many years to try them all, as a power of 10 (rounded down)?', '20', '2<sup>122</sup> / 10<sup>9</sup> / seconds in a year.', ['2<sup>122</sup> &asymp; 5.3 &times; 10<sup>36</sup>.', 'Divide by 10<sup>9</sup>: 5.3 &times; 10<sup>27</sup> seconds.', 'Divide by 3.16 &times; 10<sup>7</sup> seconds a year: &asymp; 1.7 &times; 10<sup>20</sup>.', eq('10<sup>20</sup> years, so the answer is 20')], check=20)
K.calc('h', 'A refusal alert has 2 false alarms a week and the team finds 1 real case a month. Over a 4 week month, what share of alerts are real? Round to 2 decimals.', '0.11', '1 / (8 + 1).', ['False alarms: 2 &times; 4 = 8.', 'Real: 1, total 9.', eq('1 / 9 &asymp; 0.11')], check=round(1 / 9, 2))
K.calc('h', 'Two user tests found 6 broken endpoints out of 48. After fixing, what share of endpoints were broken before? Give a percent.', '12.5', '6 / 48.', ['6 / 48 = 0.125.', 'Times 100.', eq('12.5%')], check=12.5)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('can_fn', 'e', 'A deny by default policy',
         '<p>Write <code>can(user, action, obj, allow)</code>. user is None or a dict with name, role and tenant. allow maps actions to sets of roles. Return True only if user is not None, the role is in allow for this action (unknown actions refuse), the tenants match, and either the role is not "customer" or the owner equals the user’s name.</p>',
         '''
def can(user, action, obj, allow):
    # your code here
    pass
''', [('can({"name": "a", "role": "customer", "tenant": "t"}, "view", {"owner": "a", "tenant": "t"}, {"view": {"customer"}})', True),
      ('can({"name": "b", "role": "customer", "tenant": "t"}, "view", {"owner": "a", "tenant": "t"}, {"view": {"customer"}})', False),
      ('can({"name": "s", "role": "admin", "tenant": "u"}, "view", {"owner": "a", "tenant": "t"}, {"view": {"admin"}})', False),
      ('can(None, "view", {"owner": "a", "tenant": "t"}, {"view": {"customer"}})', False),
      ('can({"name": "a", "role": "customer", "tenant": "t"}, "refund", {"owner": "a", "tenant": "t"}, {"view": {"customer"}})', False)],
         '''
def can(user, action, obj, allow):
    if user is None:
        return False
    if user["role"] not in allow.get(action, set()):
        return False
    if user["tenant"] != obj["tenant"]:
        return False
    if user["role"] == "customer" and obj["owner"] != user["name"]:
        return False
    return True
''', 'Check each condition in order and return False as soon as one fails. Use allow.get(action, set()) so unknown actions refuse.', '<p>One function like this, called from every endpoint, is the heart of good access control.</p>')
K.assign('enum', 'm', 'An enumeration detector',
         '<p>Write <code>suspects(log, limit)</code>. log is a list of <code>(user, object_id, status)</code>. Return the sorted list of users who were refused (status 403 or 404) on more than limit different object IDs.</p>',
         '''
def suspects(log, limit):
    # your code here
    pass
''', [('suspects([("r", 1, 404), ("r", 2, 404), ("r", 3, 403), ("a", 1, 200)], 2)', ['r']),
      ('suspects([("r", 1, 404), ("r", 1, 404), ("r", 1, 404)], 2)', []),
      ('suspects([], 1)', [])],
         '''
def suspects(log, limit):
    seen = {}
    for user, oid, status in log:
        if status in (403, 404):
            seen.setdefault(user, set()).add(oid)
    return sorted(u for u, ids in seen.items() if len(ids) > limit)
''', 'Use a set per user so repeated requests for the same ID count once.', '<p>Counting distinct IDs, not requests, keeps a user who refreshes one page from triggering the alert.</p>')

K.must('A01:2025', 'Broken access control is number one and now includes SSRF. First American 2019 (about 885 million documents, SEC penalty 2021).')
K.must('Design', 'Deny by default, one shared server side policy layer, check role, tenant and owner on every request, 404 for not yours, UUIDs only as an extra.')
K.must('Models', 'RBAC (roles), ABAC (attributes, NIST SP 800-162), ReBAC (relationships, Zanzibar style).')
K.must('Testing and detection', 'Two user tests in CI for every endpoint with an ID. Alert on many refusals for different IDs from one user. Audit staff access.')
K.must('SSRF', 'Host allow list, https only, no blind redirects, refuse internal IPs after resolving, egress proxy, IMDSv2 with hop limit 1, alert on internal fetches.')

T = K.topic(
    slug='eh-access', topic='eh-access', step=(1, 'Who may do what', 'eh-w1', 'Access control, configuration and the software supply chain: the top three risks of the OWASP Top 10:2025.', 'Defending web applications'),
    title='Access control and IDOR defence (OWASP A01:2025, with SSRF)', short='Access control and IDOR', badge='1.1', minutes=75,
    lead='How defenders build access control that holds: deny by default, one shared policy layer, role, tenant and owner checks, RBAC, ABAC and ReBAC, two user tests, alerts on ID enumeration, and layered SSRF defences.',
    desc='broken access control, A01:2025, OWASP Top 10 2025, IDOR, insecure direct object reference, deny by default, policy layer, RBAC, ABAC, ReBAC, Zanzibar, tenant, owner check, two user test, enumeration detection, SSRF, egress proxy, IMDSv2, First American',
    summary='Why access control is A01, design rules and models, IDOR fixes and two user tests, detecting enumeration, SSRF defence in layers, and team roles.',
    keywords=['access control', 'IDOR', 'RBAC', 'ABAC', 'two user test', 'SSRF', 'IMDSv2', 'A01:2025'],
    recap='<p>Deny by default, check role, tenant and owner in one shared place on every request, prove it with two user tests, alert on refusal spikes and control every fetch the server makes.</p>',
    added='2026-12-02')
