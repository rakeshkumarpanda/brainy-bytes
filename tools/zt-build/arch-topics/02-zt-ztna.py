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
{talk('A classic VPN connects your laptop to the company network. Once connected, you are inside, and many systems trust anything inside. That made sense when everything lived in one building. Today it means one stolen password can reach far more than one app. In May 2021, attackers reached Colonial Pipeline through a legacy VPN account that had no MFA, and its password had also turned up in a leak. The company shut down its pipeline, which carries fuel to the US East Coast, for days. VPN devices themselves are also a target: in January 2024 CISA ordered US agencies to act on two Ivanti Connect Secure flaws, CVE-2023-46805 and CVE-2024-21887, that were being exploited.')}
{case('Colonial Pipeline', 'May 2021, testimony June 2021', 'A legacy VPN account without MFA, with a password found in a leak, opened the network to ransomware.', 'MFA on every remote access path, remove unused accounts, and replace network wide VPN access with per app access.')}
{case('Ivanti Connect Secure', 'January 2024, CISA ED 24-01', 'Internet facing VPN gateways were exploited through two chained flaws before patches were ready.', 'Reduce internet facing appliances, patch fast, and prefer designs where apps are not reachable without identity checks.')}
''', kw=['VPN', 'castle and moat', 'flat network', 'Colonial Pipeline', 'Ivanti Connect Secure', 'CVE-2023-46805', 'CVE-2024-21887', 'CISA ED 24-01'])

K.lesson('ztna', 'Zero trust network access: one app at a time', f'''
{talk('Zero trust network access, or ZTNA, flips the model. Apps are hidden from the internet behind an identity aware proxy or connector. When you open an app, the proxy checks who you are, your device and the context, then connects you to that one app only, for that session. You never join the network as a whole, so a stolen password reaches the apps that person was allowed, not every server. Google built this for itself as BeyondCorp after the Operation Aurora attacks of 2009 and 2010, and described it from 2014. Today it is offered as Google IAP, Microsoft Entra Private Access, Cloudflare Access, Zscaler Private Access and others. The animation compares what a stolen password reaches.')}
{viz('ztzna')}
{run('reach')}
{versus('VPN', 'ZTNA', [
    ['Connects you to', 'The network', 'One application'],
    ['Decided', 'Once, at connect', 'Per request or session, with device and context'],
    ['Apps visible from the internet', 'The VPN gateway is', 'No, only the broker is'],
    ['Stolen password reaches', 'Everything routable', 'Only that person’s apps'],
    ['Lateral movement', 'Easy', 'Hard']])}
''', kw=['ZTNA', 'zero trust network access', 'identity aware proxy', 'BeyondCorp', 'Operation Aurora', 'Google IAP', 'Entra Private Access', 'Cloudflare Access', 'Zscaler Private Access', 'connector'])

K.lesson('sase', 'SASE, SSE and microsegmentation', f'''
{talk('ZTNA is often sold as part of a bigger bundle. Gartner coined SASE, secure access service edge, in 2019 for networking and security delivered from the cloud together, and SSE, security service edge, for the security half: ZTNA, a secure web gateway and a cloud access security broker. Inside data centres, microsegmentation does the same job between servers: each workload may only talk to the few others it needs, so an attacker on one server cannot wander. The program builds a tiny allow list for workloads.')}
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
{table(['Term', 'Means'], [
    ['ZTNA', 'Per app access after identity and device checks'],
    ['SWG', 'Secure web gateway: filters web traffic'],
    ['CASB', 'Cloud access security broker: controls SaaS use and data'],
    ['SSE', 'ZTNA plus SWG plus CASB from the cloud'],
    ['SASE', 'SSE plus wide area networking (SD-WAN)'],
    ['Microsegmentation', 'Allow lists between workloads inside the data centre']])}
''', kw=['SASE', 'SSE', 'SWG', 'CASB', 'SD-WAN', 'microsegmentation', 'east west traffic', 'lateral movement'])

K.lesson('move', 'Moving off the VPN', f'''
{talk('Nobody switches overnight. List the apps people reach through the VPN and who uses each. Start with web apps, which are easiest to put behind an identity aware proxy, then move SSH, RDP and thick client apps through connectors. Turn on device posture checks. Shrink the VPN to the few groups that still need it, protect it with phishing resistant MFA, and finally switch it off. Measure the number of internet facing remote access devices, which should go down.')}
{setup('Try an identity aware proxy at home', [
    ('Pick a test app', 'A small web app on a home server or a cloud VM, not reachable from the internet directly.'),
    ('Choose a service', 'For example Google IAP in front of a Cloud Run service, or a free tier of a ZTNA provider with a connector.'),
    ('Connect your identity provider', 'Use OIDC with your test identity provider and require MFA.'),
    ('Write a policy', 'Allow only your own email address, and only from a device with screen lock, if the service supports posture.'),
    ('Check', 'Open the app from another browser without signing in. You should see the sign in page, not the app.')])}
{ladder(
    '<p>A VPN lets you into the whole building. ZTNA walks you to one room.</p>',
    '<p>Identity aware proxies, per app policies.</p>',
    '<p>SSE and SASE, microsegmentation, migration plans.</p>',
    '<p>Retiring internet facing VPNs, measuring lateral movement paths.</p>')}
{grow('Explain the building and the room.', 'Compare reach with a stolen password.', 'Plan a VPN retirement.')}
''', kw=['VPN migration', 'identity aware proxy setup', 'connector', 'SSH', 'RDP', 'remote access'])

K.lesson('recap', 'Chapter summary', f'''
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
