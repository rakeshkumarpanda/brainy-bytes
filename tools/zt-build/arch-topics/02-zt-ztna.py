# Practice 1.2: zero trust network access. Checked against Google's BeyondCorp papers (;login:, from December 2014,
# started after Operation Aurora in 2009 to 2010), NIST SP 800-207 (Aug 2020), CISA Emergency Directive 24-01 on Ivanti
# Connect Secure (19 Jan 2024, CVE-2023-46805 and CVE-2024-21887), Colonial Pipeline CEO testimony (8 to 9 June 2021:
# a legacy VPN account without MFA, a password also found in a leak), Gartner's SASE term (2019) and vendor docs for
# identity aware proxies (Google IAP, Microsoft Entra Private Access, Cloudflare Access, Zscaler Private Access).
# Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, setup

chapter('zt-ztna')
K = Kit()

K.code('reach', r'''
# What a stolen password reaches: a flat VPN versus per app access
network = {"mail": "10.0.1.5", "wiki": "10.0.1.9", "payroll": "10.0.2.4", "backup": "10.0.3.7", "domain-controller": "10.0.0.2"}

def vpn_reach(user):
    return sorted(network)                       # inside the network, every host answers

def ztna_reach(user, entitlements):
    return sorted(entitlements.get(user, []))    # only the apps this person may use, one at a time

entitlements = {"ana": ["mail", "wiki"]}
print("VPN  reach for ana:", vpn_reach("ana"))
print("ZTNA reach for ana:", ztna_reach("ana", entitlements))
print("hosts hidden by ZTNA:", len(network) - len(ztna_reach("ana", entitlements)))
''')

K.lesson('vpn', 'What is wrong with the old VPN', f'''
<h3>One ticket for the whole building</h3>
<p>A museum has one entrance. Whoever has got through it may go everywhere: into the exhibition, into the storeroom, into the director&rsquo;s office. On the doors inside there is no lock, because after all everybody inside has shown a ticket. This is quite pleasant as long as nobody finds a lost ticket.</p>
<p>A classic VPN is this entrance. The letters stand for virtual private network. It lays an encrypted tunnel from your laptop at home into the network of the company. As soon as it is standing, it is as if you had plugged your cable into the wall in the office. In the years after 2000 this was exactly right: all programs were in the cellar, and the only question was how to get at them from home.</p>
<p>Today most programs are in the cloud, and for the few in the cellar one hands out the key to the entire cellar.</p>
<h3>An account that nobody needed any more</h3>
{case('Colonial Pipeline', 'May 2021, testimony June 2021', 'A legacy VPN account without MFA, with a password found in a leak, opened the network to ransomware.', 'MFA on every remote access path, remove unused accounts, and replace network wide VPN access with per app access.')}
<p>Read once more the words &ldquo;legacy VPN account&rdquo;. It was an old access that was no longer in use. Nobody had thought of removing it. There was no second factor on it, because it came from a time before that. And the password was in a list of stolen passwords. Each of these three facts is harmless on its own, and any one of them would have been easy to put right.</p>
<p>What came after this was the consequence of the open building. The attackers did not have to break in anywhere again. They were in the network, looked around, and encrypted computers. The company switched off the pipeline as a precaution. In the following days there were queues at petrol stations on the East Coast.</p>
<h3>The doorman himself becomes the target</h3>
<p>There is a second problem. A VPN gateway has to be reachable from the internet, or else nobody could use it. So it is a program that anyone in the world can speak to, before they have proved anything at all. If there is a mistake in this program, then an attacker does not need a password.</p>
{case('Ivanti Connect Secure', 'January 2024, CISA ED 24-01', 'Internet facing VPN gateways were exploited through two chained flaws before patches were ready.', 'Reduce internet facing appliances, patch fast, and prefer designs where apps are not reachable without identity checks.')}
<p>In this case there were two mistakes that together led to somebody being able to take over the device without logging in. The authorities of the USA were ordered to disconnect such devices from the network. Imagine that you have to do this on a Friday afternoon in a company in which 4,000 people work from home.</p>
<h3>When a VPN is still the right thing</h3>
<p>It would be dishonest to condemn VPNs in general. There are situations in which they are the right tool. Two branches of a company whose networks are to be permanently connected. A machine in a factory that speaks an old protocol for which there is no intermediary. A technician who has to look at an entire network because their task is precisely the network. And your own VPN at home, with which you reach your own devices.</p>
<p>What matters is what one makes of it. If you need one, then give it a second factor that is resistant to phishing, give each group only the part of the network that it needs, keep the device up to date within days, and go through the list of accounts every month. A VPN operated in this way is better than a ZTNA that somebody set up in a hurry with the rule &ldquo;everybody may do everything&rdquo;.</p>
''', kw=['VPN', 'castle and moat', 'flat network', 'Colonial Pipeline', 'Ivanti Connect Secure', 'CVE-2023-46805', 'CVE-2024-21887', 'CISA ED 24-01'])

K.lesson('ztna', 'Zero trust network access: one app at a time', f'''
<h3>You are taken to the room</h3>
<p>Let us rebuild the museum. There is no big entrance any more. At the reception somebody asks: &ldquo;Which room do you want to go to?&rdquo; You say: &ldquo;To the picture restoration.&rdquo; They check your identity card, look at whether you have an appointment, and then somebody takes you there. On the way you do not see any other doors. When you are finished, you are taken out again. If you want to go to the storeroom, everything begins anew.</p>
<p>This is zero trust network access, ZTNA for short. In front of the programs stands an intermediary, the identity aware proxy. You never speak to the network. You speak to the intermediary, and it connects you with a single program, after it has checked who you are and how your device is doing.</p>
{viz('ztzna')}
<p>In the animation somebody has bought Ana&rsquo;s password. First with the classic VPN: the attacker lands in the network, and six systems answer, among them the backup and the domain controller, the computer that manages all the accounts. Ana has never worked with most of them.</p>
<p>With ZTNA the attacker reaches the same two programs that Ana may use. This is still bad, but it is a different order of magnitude. And with a passkey in addition they reach nothing at all.</p>
{run('reach')}
<p>The program puts it in numbers: five systems against two, three are invisible. Invisible is meant literally. The attacker does not see a closed door. They do not see a door. It is hard to attack something about whose existence you do not know.</p>
<h3>How a program hides</h3>
<p>How can a program be reachable and invisible at the same time? With a trick of direction. Next to the program in the cellar a small helper runs, the connector. It calls the intermediary from inside to outside and keeps this line open. In the firewall of the company there does not have to be a single opening for calls from outside. If Ana wants to go to the program, her request comes to the intermediary, and this sends it through the line that is already open.</p>
{versus('VPN', 'ZTNA', [
    ['Connects you to', 'The network', 'One application'],
    ['Decided', 'Once, at connect', 'Per request or session, with device and context'],
    ['Apps visible from the internet', 'The VPN gateway is', 'No, only the broker is'],
    ['Stolen password reaches', 'Everything routable', 'Only that person’s apps'],
    ['Lateral movement', 'Easy', 'Hard']])}
<p>Google built this for itself after it had been attacked in 2009. Since then its employees have worked from any café as if they were in the office, because the office network does not give any advantages any more. The company described this publicly from 2014 under the name BeyondCorp. Today you can rent such an intermediary from many providers.</p>
<h3>One click, seen from inside</h3>
<p>What happens between Ana&rsquo;s click on &ldquo;Wiki&rdquo; and the first line on the screen? Let us follow the half second.</p>
<p>Ana&rsquo;s browser opens wiki.example. The name does not lead to the company but to the intermediary. This sees no session and sends her to the identity provider. She lays her finger on the sensor. The identity provider asks the device management how the laptop is doing: healthy. It sends her back with a token.</p>
<p>The intermediary now looks in its rules: may Ana go to the wiki, with this device, from here? Yes. It looks for the connector that has opened a line from the cellar, and sends the request through it. The connector gives it to the wiki. The wiki answers, and the same way leads back.</p>
<p>From the second click on it is faster, since the session exists. But the intermediary continues to look at every request. If a message arrives in the meantime that the laptop is infected, then the next click ends at a login page.</p>
<p>Notice who knew the address of the wiki in the cellar: only the connector. Ana&rsquo;s laptop never learned it.</p>
''', kw=['ZTNA', 'zero trust network access', 'identity aware proxy', 'BeyondCorp', 'Operation Aurora', 'Google IAP', 'Entra Private Access', 'Cloudflare Access', 'Zscaler Private Access', 'connector'])

K.lesson('sase', 'SASE, SSE and microsegmentation', f'''
<h3>Letters that you will meet in brochures</h3>
<p>In this field manufacturers like abbreviations. Behind most of them there is something simple.</p>
{table(['Term', 'Means'], [
    ['ZTNA', 'Per app access after identity and device checks'],
    ['SWG', 'Secure web gateway: filters web traffic'],
    ['CASB', 'Cloud access security broker: controls SaaS use and data'],
    ['SSE', 'ZTNA plus SWG plus CASB from the cloud'],
    ['SASE', 'SSE plus wide area networking (SD-WAN)'],
    ['Microsegmentation', 'Allow lists between workloads inside the data centre']])}
<p>Imagine an employee in a hotel. If they go to a company program, ZTNA is responsible. If they go to an ordinary website, the secure web gateway looks at whether the page is known to be malicious. If they go to an external service such as an online storage, the CASB looks at whether they are putting company data there that do not belong there. All three together, rented from the cloud, are called SSE. If the lines between the branches are included as well, it is called SASE, spoken &ldquo;sassy&rdquo;.</p>
<p>You do not need everything. Ask with each offer: which of my problems does this solve? If the answer consists of further abbreviations, ask again.</p>
<h3>Doors between the servers</h3>
<p>Up to now it was about people who want to go to a program. But inside, programs speak to each other. In most data centres any server can talk to any other. If an attacker takes over the web server, they can reach the backup from there.</p>
<p>Microsegmentation puts doors in between. For each program it is written down with whom it has to speak, and everything else is closed.</p>
{poly('segment', 'Microsegmentation: an allow list between workloads', py=r"""
ALLOW = {("web", "api", 443), ("api", "db", 5432), ("backup", "db", 5432)}

def flow_ok(src, dst, port):
    return (src, dst, port) in ALLOW

tests = [("web", "api", 443), ("web", "db", 5432), ("api", "db", 5432), ("web", "backup", 22)]
for src, dst, port in tests:
    print(f"{src:6} -> {dst:6} :{port:<5} {'allow' if flow_ok(src, dst, port) else 'drop and alert'}")
""", js=r"""
const ALLOW = new Set(["web|api|443", "api|db|5432", "backup|db|5432"]);

function flowOk(src, dst, port) {
  return ALLOW.has(`${src}|${dst}|${port}`);
}

for (const [src, dst, port] of [["web", "api", 443], ["web", "db", 5432], ["api", "db", 5432], ["web", "backup", 22]]) {
  console.log(`${src.padEnd(6)} -> ${dst.padEnd(6)} :${String(port).padEnd(5)} ${flowOk(src, dst, port) ? "allow" : "drop and alert"}`);
}
""", ts=r"""
const ALLOW = new Set<string>(["web|api|443", "api|db|5432", "backup|db|5432"]);

function flowOk(src: string, dst: string, port: number): boolean {
  return ALLOW.has(`${src}|${dst}|${port}`);
}

const tests: [string, string, number][] = [["web", "api", 443], ["web", "db", 5432], ["api", "db", 5432], ["web", "backup", 22]];
for (const [src, dst, port] of tests) {
  console.log(`${src.padEnd(6)} -> ${dst.padEnd(6)} :${String(port).padEnd(5)} ${flowOk(src, dst, port) ? "allow" : "drop and alert"}`);
}
""")}
<p>In the program there are three permitted connections. The web server may speak to the interface. The interface may speak to the database. The backup may speak to the database. Now look at the tests. The web server wants to go directly to the database: no, that is not its way. The web server wants to go to the backup: no.</p>
<p>Notice the words &ldquo;drop and alert&rdquo;. This is the hidden benefit. In a flat network such an attempt drowns among millions of permitted connections. With a list of what is normal every deviation is a message. A web server that suddenly wants to talk to the backup is almost certainly no longer working for you.</p>
<p>The effort lies in finding out what is normal. Nobody knows by heart who is talking to whom. So one records for several weeks first, builds the list from this, and lets it run in a mode in which it only reports. Whoever switches it on at once learns on the same day which connection has been forgotten.</p>
<h3>Finding out who is talking to whom</h3>
<p>Suppose you have 200 servers. How do you get the list of permitted connections? Nobody can write it down. So you let the network tell you.</p>
<p>For four weeks you record who opens a connection to whom, on which port. After the first week you have 9,000 different pairs, and that looks hopeless. But if you group the servers by task, &ldquo;web&rdquo;, &ldquo;interface&rdquo;, &ldquo;database&rdquo;, &ldquo;backup&rdquo;, then 9,000 turn into 60. And of these 60 one can explain 45 at once. The other 15 are the interesting ones. Five belong to a monitoring system that everybody had forgotten. Four are old and can be switched off. Three are mistakes in a configuration. And three nobody can explain. You follow those up first.</p>
<p>Why four weeks? Because some things happen only once a month, such as the invoice run. If you switch on after one week, then you will learn on the first of the month what was missing.</p>
''', kw=['SASE', 'SSE', 'SWG', 'CASB', 'SD-WAN', 'microsegmentation', 'east west traffic', 'lateral movement'])

K.lesson('move', 'Moving off the VPN', f'''
<h3>Rebuild while people are working</h3>
<p>A supermarket is being renovated while it stays open. First the shelf with the drinks is moved, then the one with the bread. At no point do the customers stand in front of a closed door.</p>
<p>This is how you replace a VPN. First look in its log to see which programs people really reach through it. It is usually fewer than you think, perhaps thirty, and five of them account for most of the traffic.</p>
<p>Then begin with the web programs, since these run in the browser anyway. Put the intermediary in front, let a team of volunteers try it for two weeks, then everyone. Most people will notice only that they no longer have to start the VPN, and they will be happy.</p>
<p>After that come the more difficult ones: remote access to servers, old programs with a window of their own. For these there are connectors and small programs on the laptop. For two or three very old ones there will be no solution. For them the VPN stays for the time being, but only for the eleven people who need it, with a second factor that is resistant to phishing and with access only to these programs.</p>
<p>And then comes the step that is most often forgotten: switch off the old one. As long as the old gateway is running, all its risks are still there, and you are paying for both. Set a date.</p>
{setup('Try an identity aware proxy at home', [
    ('Pick a test app', 'A small web app on a home server or a cloud VM, not reachable from the internet directly.'),
    ('Choose a service', 'For example Google IAP in front of a Cloud Run service, or a free tier of a ZTNA provider with a connector.'),
    ('Connect your identity provider', 'Use OIDC with your test identity provider and require MFA.'),
    ('Write a policy', 'Allow only your own email address, and only from a device with screen lock, if the service supports posture.'),
    ('Check', 'Open the app from another browser without signing in. You should see the sign in page, not the app.')])}
<p>If you try this at home, pay attention to the last point. Open the address in a private window. If you see the login page and not your program, then it works. And open it once with an account that is not on the list. The refusal is the test that counts.</p>
{ladder(
    '<p>A VPN lets you into the whole building. ZTNA walks you to one room.</p>',
    '<p>Identity aware proxies, per app policies.</p>',
    '<p>SSE and SASE, microsegmentation, migration plans.</p>',
    '<p>Retiring internet facing VPNs, measuring lateral movement paths.</p>')}
<p>A wrong belief: &ldquo;A VPN is insecure because it is badly encrypted.&rdquo; The encryption is excellent. The problem is not the tunnel. It is where the tunnel leads. You can build ZTNA badly too, by giving every person access to every program. Then you have a VPN with a new name.</p>
{grow('Explain the building and the room.', 'Compare reach with a stolen password.', 'Plan a VPN retirement.')}
''', kw=['VPN migration', 'identity aware proxy setup', 'connector', 'SSH', 'RDP', 'remote access'])

K.lesson('recap', 'Chapter summary', f'''
<p>A VPN puts you into the entire network, and a stolen password does the same for an attacker, as at Colonial Pipeline. The gateway itself stands openly on the internet and has gaps. ZTNA connects you through an intermediary with one single program, after checking the person and the device, and everything else stays invisible. Microsegmentation does the same between servers and turns every deviation into a message. Changing over begins with web programs, goes on with connectors, and only ends when the old VPN has been switched off.</p>
{recap([
    '<b>VPN</b>: joins you to the network. Colonial Pipeline (2021) and Ivanti (CISA ED 24-01, 2024).',
    '<b>ZTNA</b>: identity aware proxy connects you to one app after identity and device checks. BeyondCorp since 2014.',
    '<b>SSE and SASE</b> (Gartner 2019): ZTNA, SWG, CASB, plus SD-WAN.',
    '<b>Microsegmentation</b>: allow lists between workloads stop lateral movement.',
    '<b>Migration</b>: web apps first, then connectors, then shrink and retire the VPN.'],
    'Practice 2.1: the policy engine and continuous evaluation.')}
{files('Two tasks: reach after a stolen password and a segment rule.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A classic VPN connects you to', ['One app', 'The network', 'Nothing', 'Only email'], 1, 'Whole network.', 'Many systems then trust you.')
K.quiz('e', 'ZTNA connects you to', ['The whole network', 'One application at a time after checks', 'The internet', 'A printer'], 1, 'Per app.', 'Lateral movement gets hard.')
K.quiz('e', 'How did attackers get into Colonial Pipeline?', ['A USB stick', 'A legacy VPN account without MFA', 'A zero day', 'Phone call'], 1, 'Legacy VPN.', 'Its password was also in a leak.')
K.quiz('m', 'BeyondCorp was built by', ['Microsoft', 'Google', 'Amazon', 'Cisco'], 1, 'Google.', 'After Operation Aurora.')
K.quiz('m', 'An identity aware proxy decides using', ['Only IP', 'Identity, device and context for each app', 'Only time', 'Only port'], 1, 'Signals.', 'Then connects one app.')
K.quiz('m', 'SSE combines', ['VPN and email', 'ZTNA, SWG and CASB', 'DNS and DHCP', 'Firewalls only'], 1, 'Security half.', 'SASE adds SD-WAN.')
K.quiz('m', 'Microsegmentation controls', ['Users', 'Traffic between workloads inside the data centre', 'Email', 'DNS'], 1, 'East west.', 'Allow lists per flow.')
K.quiz('h', 'CISA Emergency Directive 24-01 was about', ['Passwords', 'Ivanti Connect Secure vulnerabilities', 'SolarWinds', 'Email'], 1, 'VPN gateways.', 'January 2024.')
K.quiz('h', 'Why are internet facing VPN gateways risky?', ['They are slow', 'Anyone can reach and probe them, and a flaw gives network access', 'They cost money', 'They need MFA'], 1, 'Exposed.', 'ZTNA hides apps behind a broker.')
K.quiz('h', 'Which apps are usually easiest to move first?', ['Mainframes', 'Web apps', 'Printers', 'Phones'], 1, 'Web.', 'Proxy friendly.')
K.quiz('x', 'Interview: outline a VPN to ZTNA migration.', ['Switch off the VPN tomorrow', 'Inventory apps and users, move web apps behind an identity aware proxy with device checks, add connectors for SSH and RDP, shrink VPN groups with phishing resistant MFA, then retire it and measure exposed devices', 'Buy a bigger VPN', 'Ignore'], 1, 'Phased.', 'Measure progress.')

K.calc('e', 'A VPN user can reach 50 servers. ZTNA gives them 4 apps. How many fewer?', '46', 'Subtract.', ['50 - 4.', 'Servers.', eq('46')], check=46)
K.calc('e', 'What percent of the 50 is reachable with ZTNA?', '8', '4 / 50.', ['0.08.', '&times; 100.', eq('8 percent')], check=8)
K.calc('m', '120 apps behind the VPN. 70 percent are web apps moved first. How many?', '84', 'Percent.', ['120 &times; 0.7.', 'Apps.', eq('84')], check=84)
K.calc('m', 'A microsegmentation allow list has 3 flows out of 30 possible pairs. What percent is allowed?', '10', '3 / 30.', ['0.1.', '&times; 100.', eq('10 percent')], check=10)
K.calc('h', 'BeyondCorp was first described in 2014 after attacks in 2009. Years between?', '5', 'Subtract.', ['2014 - 2009.', 'Years.', eq('5')], check=5)
K.calc('h', 'A company had 6 internet facing VPN gateways and keeps 1 for legacy use. What percent fewer?', '83', '5 / 6.', ['5 / 6 = 0.833.', '&times; 100.', eq('about 83 percent')], check=83)

K.assign('reach', 'e', 'Reach with a stolen password',
         '<p>Write <code>reach(mode, all_apps, allowed)</code>. If mode is "vpn" return sorted(all_apps). If "ztna" return sorted(allowed).</p>',
         '''
def reach(mode, all_apps, allowed):
    # your code here
    pass
''', [('reach("vpn", ["b", "a", "c"], ["a"])', ['a', 'b', 'c']), ('reach("ztna", ["b", "a", "c"], ["c", "a"])', ['a', 'c'])],
         '''
def reach(mode, all_apps, allowed):
    return sorted(all_apps) if mode == "vpn" else sorted(allowed)
''', 'One if.', '<p>The difference is the blast radius of one stolen password.</p>')
K.assign('seg', 'm', 'A segment rule',
         '<p>Write <code>blocked_flows(flows, allow)</code>. flows and allow are lists of (src, dst, port). Return the flows not in allow, in the same order.</p>',
         '''
def blocked_flows(flows, allow):
    # your code here
    pass
''', [('blocked_flows([("web", "api", 443), ("web", "db", 5432)], [("web", "api", 443)])', [('web', 'db', 5432)]), ('blocked_flows([], [])', [])],
         '''
def blocked_flows(flows, allow):
    ok = set(allow)
    return [f for f in flows if f not in ok]
''', 'A set of allowed tuples.', '<p>These are the flows a microsegmentation tool would drop and alert on.</p>')

K.must('VPN risks', 'Joins the whole network. Colonial Pipeline (May 2021, legacy VPN account without MFA). Ivanti Connect Secure (CISA ED 24-01, Jan 2024).')
K.must('ZTNA', 'Identity aware proxy or connector checks identity, device and context, then connects one app. Apps hidden from the internet. BeyondCorp since 2014.')
K.must('SSE and SASE', 'Gartner 2019. SSE = ZTNA + SWG + CASB. SASE = SSE + SD-WAN.')
K.must('Microsegmentation', 'Allow lists between workloads stop lateral movement inside data centres.')
K.must('Migration', 'Inventory, web apps first, connectors for SSH and RDP, posture checks, shrink then retire the VPN.')

T = K.topic(
    slug='zt-ztna', topic='zt-ztna', step=(1, 'Devices and access', 'zt-z1', 'Healthy devices, and reaching apps without a VPN.', 'Zero trust in practice'),
    title='Zero trust network access: from VPNs to per app access, SASE and microsegmentation', short='ZTNA', badge='1.2', minutes=45,
    lead='What is wrong with network wide VPN access (Colonial Pipeline, Ivanti), how identity aware proxies connect one app at a time, the SSE and SASE bundles, microsegmentation inside data centres, and a migration plan.',
    desc='VPN, ZTNA, zero trust network access, identity aware proxy, BeyondCorp, Colonial Pipeline, Ivanti, CISA ED 24-01, SASE, SSE, SWG, CASB, microsegmentation, lateral movement, VPN migration',
    summary='VPN risks, ZTNA, SASE and microsegmentation.',
    keywords=['ZTNA', 'VPN', 'BeyondCorp', 'SASE', 'microsegmentation'],
    recap='<p>Do not let people into the building. Walk them to the one room they need, every time.</p>',
    added='2026-12-07')
