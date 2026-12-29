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
<h3>The hotel in which every card opens every door</h3>
<p>You are in a hotel. At the reception you have shown your passport and got a card. The lift only works with a card. The gym only opens with a card. All of this is well guarded. Now, for fun, you hold your card against the door of room 214. You live in 215. The door opens.</p>
<p>The hotel has checked who you are. It has checked this very well. It has only forgotten to ask whether this room is yours.</p>
<p>This is precisely the mistake that has been at the top of the OWASP list since 2021, and again in 2025. A page asks, &ldquo;Are you logged in?&rdquo; and is content with a yes. It does not ask, &ldquo;Is this invoice yours?&rdquo; Whoever is logged in and changes a number in the address sees somebody else&rsquo;s.</p>
<p>It is a quiet mistake. Nothing crashes, no window is broken. In a test everything works, since the person who is testing is of course looking at their own invoices. In 2019 a large insurance company in America had about 885 million documents online in this way, among them bank statements and social security numbers. One only had to change a digit in the link. There was no locked door that anybody had to break open.</p>
{risk('When access control is missing, one signed in user can read, change or delete other people’s data, or use admin functions, simply by asking for them. With SSRF, the server itself can be made to fetch internal pages that outsiders should never reach.')}
{wwh('Access control is the set of checks that decide, on the server, whether this user may do this action to this object.',
     'Being signed in only proves who you are. Every object and every function still needs its own check, or anyone can reach anything.',
     'Deny by default, put every check in one shared policy layer, check role, tenant and owner on every request, test with two users, and log and alert on refusals.')}
<h3>Six questions at one door</h3>
{table(['Kind of check', 'Question', 'If it is missing'], [
    ['Authentication', 'Who are you?', 'Anyone can use the app'],
    ['Function level', 'May your role use this function?', 'A customer can call an admin function'],
    ['Tenant level', 'Is this object in your organisation?', 'One company sees another company’s data'],
    ['Object level', 'Is this object yours, or are you staff for it?', 'IDOR: change an ID, see a stranger’s record'],
    ['Field level', 'May you see or change this field?', 'Hidden fields like role or price are changed'],
    ['Outbound (SSRF)', 'May the server fetch this address for you?', 'The server reads internal systems on your behalf']])}
<p>Go through the table with the hotel. Are you a guest at all? Are you allowed into the kitchen as a guest? Is it this hotel or the one across the road that belongs to the same chain? Is it your room? May you open the safe in it as well, or only look at it? And the last one: may you ask the porter to fetch something for you from the director&rsquo;s office?</p>
<p>Most apps ask the first two and are proud of it. The damage happens at the fourth. The word for this is IDOR, and in plain words it means, &ldquo;One could see it by changing the number.&rdquo;</p>
''', kw=['access control', 'A01:2025', 'OWASP Top 10 2025', 'authorisation', 'IDOR', 'First American 2019', 'SSRF', 'function level', 'object level', 'tenant'])

K.lesson('design', 'Designing access control that holds', f'''
<h3>Who gets through is decided at one place</h3>
<p>A theatre with 20 doors and at each door somebody else who decides according to their own feeling. At door 7 one is let in without a ticket, because the woman there is kind. At door 12 nobody is standing at all, since it was only built last week and nobody thought of it.</p>
<p>And another theatre. There all of them ask at one desk. &ldquo;Seat 14, row F, this ticket, may they?&rdquo; &ldquo;Yes.&rdquo; Or &ldquo;No.&rdquo; If a new door is built, then it asks there as well, because it cannot open by itself at all.</p>
<p>These are the first two rules. If nobody has said yes, then the answer is no. And the decision is made at one single place.</p>
{viz('ehaccess')}
<h3>Following Ravi</h3>
<p>In the animation Ravi asks for order 1002. Who is he? Logged in, all right. May customers look at orders? Yes. Is it the right shop? Yes. Is the order his? No, it is Asha&rsquo;s. Refused.</p>
<p>Look at the answer: 404, &ldquo;does not exist&rdquo;, and not 403, &ldquo;not allowed&rdquo;. 403 would tell him, &ldquo;There is something here, only not for you.&rdquo; With this somebody could find out by trying which numbers exist. With 404 all the wrong numbers look the same.</p>
<p>Now take Asha and &ldquo;Change the address&rdquo;. All four are green. Then take Priya. She is an administrator, and nevertheless she is stopped, already at question three. She administers a different shop. This is the point most often forgotten when several companies use the same software: an administrator is only one in their own house.</p>
{run('policy')}
<h3>Reading the table of Y and dashes</h3>
<p>Everybody against everything, for one order that belongs to Asha. Without logging in: four dashes. Asha may look at it and change it. Ravi nothing. Meena works in support, she may look but not change. Priya nothing.</p>
<p>And now look at the last two columns. Nobody may delete, and nobody may refund. Was this forgotten? For <code>delete</code> there is a rule that none of these five fulfils. For <code>refund</code> there is no rule at all, and here the first principle shows what it is worth. Somebody will build a button for refunds next month and forget the rule for it. Then it simply does not work, and after five minutes somebody complains. This is annoying. The other way round, it would work for everybody, and nobody would complain.</p>
{versus('Access control models', ['', 'RBAC', 'ABAC', 'ReBAC'], [
    ['Decides by', 'The user’s role', 'Attributes of user, object and context', 'Relationships between users and objects'],
    ['Example rule', 'Admins may delete orders', 'Staff may view records of their own department during work hours', 'Members of a folder’s team may edit its files'],
    ['Strength', 'Simple to understand and audit', 'Very flexible', 'Fits sharing and teams naturally'],
    ['Weakness', 'Role explosion in big systems', 'Rules get complex', 'Needs a relationship store']],
    'Start with RBAC for functions plus an owner and tenant check for every object. Move to ABAC or ReBAC when sharing rules grow.')}
<h3>Three ways of drawing up rules</h3>
<p>By role: &ldquo;Whoever is a nurse may open the medicine cupboard.&rdquo; By attributes: &ldquo;Whoever is on the ward today, and it is during their shift.&rdquo; By relationship: &ldquo;Whoever belongs to the team that looks after this patient.&rdquo;</p>
<p>Begin with roles, and in addition &ldquo;does it belong to you&rdquo;. This is enough for most apps. If one day you have 140 roles, such as &ldquo;nurse, ward 3, night, without weekends&rdquo;, then this is the sign that the second or the third would be a better fit.</p>
{steps('Design rules', ['Deny by default, including unknown actions.',
       'One shared policy function, called by every endpoint, never copied into each page.',
       'Check on the server for every request. Hiding a button is not a check.',
       'Look up the object first, then check tenant and owner against the real record, not against IDs sent by the client.',
       'Use random identifiers such as UUIDs as an extra layer, never as the only protection.',
       'Return 404 for objects the caller may not see, so IDs cannot be mapped.'])}
''', kw=['deny by default', 'policy layer', 'middleware', 'RBAC', 'ABAC', 'NIST SP 800-162', 'ReBAC', 'Zanzibar', 'UUID', '404 vs 403', 'server side checks'])

K.lesson('idor', 'IDOR defence in code and in tests', f'''
<h3>The one line and the 300 places</h3>
<p>The repair for IDOR is a single line. &ldquo;If the owner of this invoice is not the person who is asking, then refuse.&rdquo; It takes one minute to write.</p>
<p>The difficulty is that an app has 300 places at which a number comes in. Invoice, address, photo, message, export as PDF. If the line is in 299 of them, then the app is open. And next week number 301 is added, by somebody who is new.</p>
<p>So one builds it in such a way that one cannot forget it. Nobody fetches an invoice with &ldquo;give me number 1002&rdquo;. There is only one function for it, &ldquo;give me number 1002 of this person&rdquo;, and it always hangs the owner onto the question to the database. Whoever uses it cannot do it wrong.</p>
{run('two_user_test')}
<h3>Two people who do not know each other</h3>
<p><code>two user test: PASS</code>. A short line for something important. The test makes two people, A and B. A creates something. Then B tries to get at it, through every door. Each time a refusal has to come. If only one of them opens, the test fails and nothing is delivered.</p>
<p>Why does an ordinary test not find this? Because in ordinary tests there is only one person. With one person everything belongs to them. This is why this mistake survives for years in companies with thousands of tests.</p>
{steps('Making IDOR fixes stick', ['Write the owner and tenant check once, in the policy layer.',
       'Fetch objects through a helper that always adds “and owner = current user” or “and tenant = current tenant” to the query.',
       'Add two user tests for every endpoint that takes an ID, including file downloads and exports.',
       'Run them in CI on every change.',
       'Review new endpoints against a checklist that asks “which check protects this ID?”.'])}
<h3>Do long numbers help</h3>
<p>Some say, "We do not use 1002 but a UUID, <code>7f3a...</code>, nobody will guess that." This is right, and it is a good second layer. But such addresses are passed on. They are in emails, in the history of a shared computer, in a screenshot. If the number is the only lock, then everybody who has ever seen it has a key. So use it in addition and never instead.</p>
{scene('Around you', '<p>A hotel key card opens only your room. The front desk computer still checks your name against the room every time a card is made. A website that shows your invoice at a link ending in 1002 must check your name against invoice 1002 every time, just like that desk.</p>')}
''', kw=['IDOR', 'insecure direct object reference', 'owner check', 'two user test', 'CI', 'scoped query', 'tenant filter', 'regression test'])

K.lesson('detect', 'Detecting access control abuse', f'''
<h3>The guest who tries every handle</h3>
<p>At eleven in the evening somebody is walking along the corridor of the hotel and presses down each handle. 211. 212. 213. All of them are locked, the cards work now. Nothing has happened. But at the reception somebody would like to know about it, wouldn&rsquo;t they?</p>
<p>An ordinary customer is practically never refused. The app shows them links to their own things only, and so they never land at something foreign. This makes this alert one of the best there is. There is almost nothing that sets it off by mistake.</p>
{run('enum_detect')}
<p>Ravi was refused at six different numbers within five minutes. Asha once. Perhaps Asha clicked on an old link or made a typing mistake. This happens to everyone. Six different ones in five minutes do not happen by themselves.</p>
<p>Notice that the numbers have to be different. If somebody reloads the same broken link ten times, then this is an impatient person and not a curious one. This little word &ldquo;different&rdquo; makes the rule useful.</p>
{detect('Signals of access control abuse', [
    ['Many 403 or 404 answers for different IDs from one user', 'Application or API gateway logs', 'Alert, slow the account down, review what it did'],
    ['IDs requested in sequence (1001, 1002, 1003)', 'Access logs', 'Raise the severity, check for any successes'],
    ['A normal role calling admin paths', 'Web server logs', 'Alert and confirm the role checks'],
    ['Staff opening far more records than usual', 'Audit log of data access', 'Review with their manager'],
    ['The server fetching internal addresses', 'Egress proxy or firewall logs', 'Block and investigate as possible SSRF']])}
<h3>The one who may do it</h3>
<p>The fourth line in the table is about something else. An employee in support is allowed to open customers&rsquo; files, this is their work. Normally 40 a day. On Thursday it is 900, at eleven at night. No refusal, everything allowed. One only sees it if one also writes down what was permitted. So a good log contains both: who was refused, and who looked at what.</p>
{attck([
    ['Initial Access: exploit public facing application (T1190)', 'Harden: policy layer and two user tests. Detect: refusal spikes.'],
    ['Collection: data from information repositories (T1213)', 'Detect: unusual volume of record access per user.'],
    ['Discovery: cloud instance metadata through SSRF', 'Isolate: egress allow lists. Harden: IMDSv2 with a hop limit of 1.']])}
''', kw=['enumeration', 'refusal spike', '403', '404', 'audit log', 'access logs', 'alert rule', 'T1190', 'T1213'])

K.lesson('ssrf', 'SSRF defence: controlling what the server fetches', f'''
<h3>The obliging porter</h3>
<p>In an office building there is a porter who fetches things for visitors. &ldquo;Would you please bring me the brochure from the shop next door?&rdquo; He does it gladly. Then somebody says, &ldquo;Would you please bring me the red folder from the director&rsquo;s desk?&rdquo; The visitor himself would never get in there. But the porter has the key. And he has been told to be obliging.</p>
<p>Many apps have such a porter. You enter a link, and the server fetches the picture or makes a preview. The server stands inside the building. It can reach things that nobody from outside can reach. If it fetches everything that one asks it for, then it fetches things from the director&rsquo;s desk as well. This is called server side request forgery, and in the list of 2025 it belongs to access control, because it is the same mistake: nobody asked, &ldquo;Is this person allowed to have this?&rdquo;</p>
<p>In 2019 an American bank lost data of more than 100 million people, and a service in the cloud played a part in it which gives machines a key without their asking for it nicely.</p>
{run('egress_guard')}
<h3>Four errands for the porter</h3>
<p>The first is on the list, comes over https, and leads to an ordinary address outside. Allowed.</p>
<p>The second has precisely the same name! And yet it is refused, since behind the name there is suddenly 10.0.0.5, an address inside. Whoever owns a name may let it point wherever they want, and may change it from one second to the next. This is why it is not enough to check the name. One looks at where it leads, and then goes precisely there and does not look it up again.</p>
<p>The third is not on the list. The fourth is on it but comes without encryption.</p>
<p>The list says what is allowed, and not what is forbidden. If somebody wrote down everything that is forbidden, then there would always be one more spelling of which they had not thought. With &ldquo;only these two&rdquo; this question does not come up.</p>
{steps('Layers of SSRF defence', ['Code: allow list of hosts, https only, no automatic redirects.',
       'Code: resolve the name, refuse internal ranges, connect to the checked IP.',
       'Network: an egress proxy or firewall that allows only approved destinations.',
       'Cloud: IMDSv2 required, hop limit 1, and the least privilege role on the server.',
       'Monitoring: alert when an app server connects to an internal or metadata address.'])}
<h3>Not only in the code</h3>
<p>Suppose that the check in the program has a mistake. Then the network should stop it. The server for the app only has to speak to the database and to two partners. So the firewall allows precisely this. And in the cloud there is a newer version of that key service, IMDSv2, in which one has to show a slip that one has fetched beforehand. A simple &ldquo;please fetch me this&rdquo; does not get you there any more.</p>
<p>Three layers, and each of them could have a hole. That all three have one at the same place is rare.</p>
{risk('A server that fetches any address it is given can be turned into a window onto internal systems that outsiders were never meant to see.')}
''', kw=['SSRF', 'server side request forgery', 'allow list', 'egress proxy', 'IMDSv2', 'hop limit', 'metadata service', 'Capital One 2019', 'DNS rebinding', 'redirects'])

K.lesson('teams', 'Red, Blue and Purple on access control', f'''
<h3>An afternoon with three people</h3>
<p>In access control the three colours can work together with little effort. No special equipment is needed. Two test accounts are enough.</p>
{teams('With written permission and two test accounts, checks whether user A can reach user B’s objects or staff functions, and records every request with its time.',
       'Owns the shared policy layer, the two user tests in CI, the refusal logs and the enumeration alert, and fixes any gap at its root.',
       'Runs the agreed test walk and the alert check side by side, then adds each missed endpoint to the two user test suite.')}
<p>At two o&rsquo;clock Red says, &ldquo;I am now going through ten orders of the other account, starting.&rdquo; At 2:01 Blue sees ten refusals in the log. At 2:03 the alert comes. Then Red says, &ldquo;And now the same thing with the download of the PDF.&rdquo; No refusal. Ten files. There is silence for a moment.</p>
<p>Nobody had thought about the PDF. It was built by a different team, two years later. At three o&rsquo;clock the line is in, at half past three a test, and Red tries again. Ten refusals. This afternoon was worth more than a report of 80 pages.</p>
{lab('In your own copy of OWASP Juice Shop, create two accounts and use the app normally while watching its server log in the terminal. Note which requests carry an ID. Then read the matching chapters of the OWASP Authorization Cheat Sheet and the IDOR Prevention Cheat Sheet and write down which check would protect each request.')}
''', kw=['red team', 'blue team', 'purple team', 'two user test', 'test accounts', 'Juice Shop', 'OWASP Authorization Cheat Sheet'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>The server must check, every time, that the thing you ask for is yours or that your role allows it. Hidden buttons are not security.</p>',
    '<p>Deny by default, one policy function, role, tenant and owner checks, 404 for not yours, two user tests, refusal logging, SSRF allow lists.</p>',
    '<p>Design RBAC plus object checks for a product, run authorisation tests in CI, build enumeration alerts, enforce egress through a proxy and IMDSv2.</p>',
    '<p>Run central policy engines (ABAC, ReBAC in the style of Zanzibar), formally check policies, and measure access control coverage across hundreds of services.</p>')}
{grow('Explain why every request needs an owner check.', 'Write the policy function and two user tests.', 'Design and monitor authorisation for a whole product.')}
<h3>How long would it take to notice</h3>
<p>Think it through with numbers. An app has 50,000 customers with consecutive numbers. Somebody notices the mistake and writes a small loop which asks 5 times per second. 50,000 divided by 5 are 10,000 seconds, not quite three hours. Then they have everything.</p>
<p>If you have the alert after five refusals but the check is missing, does it help? No! Without a check there is no refusal. Everything is answered with a friendly 200. The alert is only as good as the lock that it is attached to.</p>
<p>So you need a second one: how many different customers does one account look at per hour? Normal is one, namely itself. Set the limit at 20, and the loop is noticed after four seconds. After 20 people instead of 50,000. Two rules, one for &ldquo;refused&rdquo;, one for &ldquo;strangely much&rdquo;. Together they cost one day of work.</p>
<h3>A second example: the allotments at the river Lech</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Near Augsburg there are 140 allotments. At the entrance there is a gate with a lock, and each tenant has a key. Inside there are paths, and no fences between the plots. &ldquo;We all know each other here,&rdquo; said the chairman, Alois Brandl, for thirty years.</p>
<p>One summer the plums from plot 62 were gone. It was nobody from outside. The lock on the gate was fine. A new tenant had thought that whoever has a key may pick. &ldquo;Nobody told me that,&rdquo; he said, and he meant it. &ldquo;I came in, so I thought it was all right.&rdquo;</p>
<p>They talked about it for an entire evening. Someone suggested better locks at the gate. &ldquo;What for?&rdquo; said Zeynep Aydın, who had plot 17. &ldquo;He had a key.&rdquo; So now there is a small sign on each plot, with a name. And there is one rule, which hangs in the clubhouse: whoever takes something looks at the sign first. For the compost, the well and the tool shed there are signs as well. &ldquo;What if there is no sign?&rdquo; somebody asked. &ldquo;Then you do not take anything,&rdquo; said Zeynep.</p>
<p>Then came the business with the shed. For the tools one needs the key of the shed, and Herr Brandl has it. He is a friendly man. A visitor asked him, &ldquo;Would you bring me the big hedge trimmer?&rdquo; He brought it. Then the visitor asked, &ldquo;And the cash box, please, I want to put something in.&rdquo; Herr Brandl already had it in his hand when Zeynep came round the corner. &ldquo;To whom are you just bringing that?&rdquo; Since then a list has hung on the inside of the door with what he may bring to somebody. There are seven things on it. &ldquo;It is not that I do not trust you, Alois,&rdquo; said Zeynep. &ldquo;It is only that everybody knows how nice you are.&rdquo;</p>
<p>Each spring, before the new ones get their keys, two members do something odd. Zeynep plants a marrow. Then her nephew, whom hardly anybody knows, goes along the path with a basket and tries to take things, a marrow here, two tomatoes there, a rake. She counts how often somebody says something. In the first year it was four times out of ten. In the third it was nine. The one that was missing was at the new greenhouse. It belongs to everybody and nobody had put a sign on it.</p>
<p>And once, in August, Frau Lindner noticed a man who went from one garden gate to the next and looked at the signs. He did not take anything. But he went to eleven of them. &ldquo;Are you looking for somebody?&rdquo; she asked. He was not looking for anybody. &ldquo;Whoever has a plot here,&rdquo; she says, &ldquo;knows where it is.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;The button is not visible for customers, so they cannot do it.&rdquo; The button is only a picture on the customer&rsquo;s screen. What is behind it is an address, and one can send something to an address without the button. Everything that you hide in the browser is a politeness. What the server checks is a lock. Always build both, and never confuse one with the other.</p>
''', kw=['beginner', 'expert', 'authorisation career'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through an app that you use with two pairs of eyes. At which places does a number stand in the address or in a download link? For each, say which sentence the server has to ask. &ldquo;Is this order yours?&rdquo; &ldquo;Is this photo from an album that somebody has shared with you?&rdquo;</p>
<p>Do not try it out with somebody else&rsquo;s app! You have learned in the first chapter why not. But with a program of your own you may. Make two accounts and see how far the second one gets.</p>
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
