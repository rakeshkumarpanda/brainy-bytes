# Foundations 1.2: zero trust principles. Checked against NIST SP 800-207 Zero Trust Architecture (August 2020: seven
# tenets, policy engine, policy administrator, policy enforcement point), John Kindervag's Forrester report that named
# zero trust (2010), Google's BeyondCorp papers (first published December 2014, started after Operation Aurora in
# 2009), US Executive Order 14028 (12 May 2021) and OMB memo M-22-09 (26 January 2022). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, case, std

chapter('zt-principles')
K = Kit()

K.code('lateral', r'''
# Castle and moat against zero trust: how far does one stolen laptop get?
servers = ["mail", "files", "payroll", "backups", "build"]
allowed_for_sales_laptop = {"mail", "files"}       # what the job really needs

def reach(model):
    reached = []
    for s in servers:
        if model == "castle":
            reached.append(s)                        # inside the network means trusted
        elif s in allowed_for_sales_laptop:
            reached.append(s)                        # zero trust: each request is checked
    return reached

for model in ["castle", "zero trust"]:
    r = reach(model)
    print(f"{model:10} reaches {len(r)} of {len(servers)}: {', '.join(r)}")
''')

K.lesson('what', 'Never trust, always verify', f'''
{talk('For many years, companies protected computers like a castle with a moat. Everything inside the office network was trusted, and the firewall at the edge was the moat. The problem is that once someone gets inside, through one stolen laptop or one tricked employee, they are trusted everywhere. Zero trust turns this around. No person, device or network is trusted just because of where it is. Every request to every resource is checked, using who is asking, what device they use, how risky the request looks, and how sensitive the resource is. The short motto is: never trust, always verify. It does not mean trusting nobody. It means trust is earned for each request and never assumed.')}
{wwh('Zero trust is a security model where no user, device or network location is trusted by default, and every access request is checked.',
     'Attackers who get inside one place should not be able to move everywhere. Remote work and cloud apps also removed the single network edge.',
     'Check identity, device health and context on every request, give the least access needed for one session, encrypt all traffic, watch everything and adjust.')}
{scene('a hospital', '<p>In an old hospital, anyone in a white coat could walk into any ward. In a modern one, your badge opens only the wards you work in, and only during your shift. The pharmacy needs your badge and a PIN. Cameras and logs show who went where. That is zero trust in a building.</p>')}
{viz('ztcastle')}
''', kw=['zero trust', 'never trust always verify', 'castle and moat', 'perimeter', 'implicit trust', 'lateral movement'])

K.lesson('history', 'Where zero trust came from', f'''
{talk('The phrase zero trust was made popular in 2010 by John Kindervag, an analyst at Forrester Research, who argued that networks should have no trusted inside. Google built one of the first large real examples, called BeyondCorp, after Chinese state hackers broke into Google and other companies in an attack known as Operation Aurora in 2009. Google moved its staff off the trusted office network and made every app check the user and the device instead, and it published how in a paper in December 2014. In the United States, Executive Order 14028 of May 2021 told federal agencies to move to zero trust, and the memo M-22-09 of January 2022 set the targets. NIST, the US standards agency, wrote the main definition in Special Publication 800-207 in August 2020.')}
{std([
    ['Forrester zero trust model', '2010', 'John Kindervag names the idea: no trusted inside network'],
    ['Google BeyondCorp', 'Dec 2014 paper', 'Access by user and device, not by office network'],
    ['NIST SP 800-207', 'Aug 2020', 'The standard definition, tenets and logical parts'],
    ['US Executive Order 14028', '12 May 2021', 'Federal agencies must plan a move to zero trust'],
    ['OMB M-22-09', '26 Jan 2022', 'Federal zero trust strategy with phishing resistant MFA'],
    ['CISA Zero Trust Maturity Model 2.0', 'Apr 2023', 'Five pillars and four maturity stages'],
    ['NIST SP 1800-35', 'Jun 2025', '19 example builds with 24 vendors']])}
''', kw=['Kindervag', 'Forrester', 'BeyondCorp', 'Operation Aurora', 'EO 14028', 'M-22-09', 'history of zero trust'])

K.lesson('tenets', 'The seven tenets of NIST SP 800-207', f'''
{talk('NIST lists seven tenets, which are the basic beliefs of zero trust. You do not need to learn the exact words, but you should know the ideas. Everything is a resource, not only servers. Every connection is protected, even inside the office. Access is given per session, not forever. Decisions use a changing policy that looks at many signals. Devices are watched for health. Checks happen before every access and are strictly enforced. And the company collects data about everything to keep improving.')}
{table(['Tenet', 'In plain words', 'Example'], [
    ['1. All data and services are resources', 'A laptop, an API and a printer all need protecting', 'The office printer is on the list'],
    ['2. All communication is secured', 'Encrypt even inside the building', 'TLS between two internal services'],
    ['3. Access per session', 'Permission is for now, not forever', 'Access ends when the session ends'],
    ['4. Dynamic policy', 'Decide using many changing signals', 'Who, which device, where, when, how risky'],
    ['5. Monitor asset health', 'Know if a device is patched and safe', 'An unpatched laptop gets less access'],
    ['6. Strict checks before access', 'No request skips the check', 'Every API call carries a token that is verified'],
    ['7. Collect and improve', 'Use logs to tune policy', 'Unusual logins teach new rules']])}
{note('Zero trust is not a product you buy. It is a way of designing access, and products help with parts of it.', 'warn')}
''', kw=['seven tenets', 'NIST SP 800-207', 'per session access', 'dynamic policy', 'asset posture', 'encrypt everything'])

K.lesson('parts', 'The decision point and the enforcement point', f'''
{talk('NIST describes zero trust with a small set of parts. The policy enforcement point, called the PEP, is the gate in front of a resource, such as a proxy or an API gateway. It stops every request and asks for a decision. The policy decision point, called the PDP, makes that decision. Inside it, the policy engine looks at the signals and decides allow or deny, and the policy administrator tells the gate to open or close the connection. Signals come from many places: the identity provider, device management, threat intelligence, activity logs and data labels. The key idea is that the gate never decides alone from where the request came from.')}
{table(['Part', 'Short name', 'Job', 'Real examples'], [
    ['Policy enforcement point', 'PEP', 'Stops each request, asks, then allows or blocks', 'Identity aware proxy, API gateway, ZTNA connector'],
    ['Policy engine', 'PE', 'Decides allow, deny or step up using signals', 'Conditional Access engine, OPA'],
    ['Policy administrator', 'PA', 'Opens or closes the path, gives session tokens', 'The IdP issuing a short token'],
    ['Signal sources', '', 'Give facts to the engine', 'IdP, device management, threat feeds, SIEM, data labels']])}
{poly('decide', 'A tiny policy engine: allow, step up or deny', py=r"""
def decide(req):
    if not req["user_ok"]:
        return "deny"
    if not req["device_healthy"]:
        return "deny"
    if req["sensitivity"] == "high" and not req["phishing_resistant_mfa"]:
        return "step up"
    if req["risk"] > 70:
        return "step up"
    return "allow"

requests = [
    {"name": "Ana, managed laptop, payroll, passkey", "user_ok": True, "device_healthy": True, "sensitivity": "high", "phishing_resistant_mfa": True, "risk": 10},
    {"name": "Ana, old phone without updates", "user_ok": True, "device_healthy": False, "sensitivity": "low", "phishing_resistant_mfa": True, "risk": 10},
    {"name": "Ben, payroll with SMS code only", "user_ok": True, "device_healthy": True, "sensitivity": "high", "phishing_resistant_mfa": False, "risk": 20},
    {"name": "Ben, wiki, new country at 3 am", "user_ok": True, "device_healthy": True, "sensitivity": "low", "phishing_resistant_mfa": False, "risk": 85},
]
for r in requests:
    print(f"{decide(r):8} {r['name']}")
""", js=r"""
function decide(req) {
  if (!req.userOk) return "deny";
  if (!req.deviceHealthy) return "deny";
  if (req.sensitivity === "high" && !req.phishingResistantMfa) return "step up";
  if (req.risk > 70) return "step up";
  return "allow";
}

const requests = [
  { name: "Ana, managed laptop, payroll, passkey", userOk: true, deviceHealthy: true, sensitivity: "high", phishingResistantMfa: true, risk: 10 },
  { name: "Ana, old phone without updates", userOk: true, deviceHealthy: false, sensitivity: "low", phishingResistantMfa: true, risk: 10 },
  { name: "Ben, payroll with SMS code only", userOk: true, deviceHealthy: true, sensitivity: "high", phishingResistantMfa: false, risk: 20 },
  { name: "Ben, wiki, new country at 3 am", userOk: true, deviceHealthy: true, sensitivity: "low", phishingResistantMfa: false, risk: 85 },
];
for (const r of requests) console.log(decide(r).padEnd(8) + " " + r.name);
""", ts=r"""
type Request = { name: string; userOk: boolean; deviceHealthy: boolean; sensitivity: "low" | "high"; phishingResistantMfa: boolean; risk: number };
type Decision = "allow" | "step up" | "deny";

function decide(req: Request): Decision {
  if (!req.userOk) return "deny";
  if (!req.deviceHealthy) return "deny";
  if (req.sensitivity === "high" && !req.phishingResistantMfa) return "step up";
  if (req.risk > 70) return "step up";
  return "allow";
}

const requests: Request[] = [
  { name: "Ana, managed laptop, payroll, passkey", userOk: true, deviceHealthy: true, sensitivity: "high", phishingResistantMfa: true, risk: 10 },
  { name: "Ana, old phone without updates", userOk: true, deviceHealthy: false, sensitivity: "low", phishingResistantMfa: true, risk: 10 },
  { name: "Ben, payroll with SMS code only", userOk: true, deviceHealthy: true, sensitivity: "high", phishingResistantMfa: false, risk: 20 },
  { name: "Ben, wiki, new country at 3 am", userOk: true, deviceHealthy: true, sensitivity: "low", phishingResistantMfa: false, risk: 85 },
];
for (const r of requests) console.log(decide(r).padEnd(8) + " " + r.name);
""")}
''', kw=['policy enforcement point', 'PEP', 'policy decision point', 'PDP', 'policy engine', 'policy administrator', 'signals', 'step up'])

K.lesson('assume', 'Assume breach and limit the blast radius', f'''
{talk('Zero trust has a second big idea: assume breach. Plan as if an attacker is already inside, because one day one will be. Then make sure one stolen login or one infected laptop can reach as little as possible. This reach is called the blast radius. You shrink it with least privilege, which means giving only the access a job needs, with short sessions, with splitting networks and apps into small zones, and with watching for unusual movement. The program below compares how far one stolen sales laptop gets under each model.')}
{run('lateral')}
{risk('In a flat trusted network, one stolen laptop can reach every server, including payroll and backups. Ransomware gangs rely on this to spread and to destroy backups before they ask for money.')}
{case('Target stores', 'November to December 2013',
      '<p>Attackers stole the network login of a heating and air conditioning supplier that connected to Target for billing. From that supplier connection they moved across Target’s network to the till systems in stores and stole about 40 million payment card numbers.</p>',
      'A supplier login should reach only the one billing app it needs. Segmenting by identity and checking every request would have stopped the move from billing to tills.')}
{see('ethical-hacking', 'eh-segment', 'Segmentation, firewalls and zero trust', 'The network side of shrinking the blast radius, with firewall rules and zones.')}
''', kw=['assume breach', 'blast radius', 'least privilege', 'lateral movement', 'microsegmentation', 'Target breach'])

K.lesson('myths', 'Common myths about zero trust', f'''
{talk('Because zero trust is popular, many products call themselves zero trust. It helps to know the common myths. Zero trust does not mean you can throw away firewalls, because network controls are still one layer. It does not mean users are treated as criminals, because good zero trust often makes logins smoother, for example with passkeys and fewer VPN steps. And it is not a one time project. It is a journey that moves step by step, which the next chapter measures with the CISA maturity model.')}
{versus('Old model against zero trust', ['Question', 'Castle and moat', 'Zero trust'], [
    ['What is trusted?', 'Anything inside the network', 'Nothing by default'],
    ['When is access checked?', 'Once, at the VPN or edge', 'On every request and during the session'],
    ['What decides?', 'Network location and IP address', 'Identity, device, context and data sensitivity'],
    ['If one laptop is stolen?', 'It can reach most things', 'It reaches only what that user needed'],
    ['Logs', 'Mostly at the edge', 'Everywhere, used to tune policy']],
    'Zero trust swaps location based trust for checked identity, device and context, request by request.')}
{ladder(
    '<p>Do not trust anything just because it is inside. Check every time.</p>',
    '<p>The seven tenets, PEP and PDP, least privilege and assume breach.</p>',
    '<p>Designing policies with identity, device and risk signals, and rolling them out without breaking work.</p>',
    '<p>Continuous evaluation, shared signals between vendors, and measuring maturity across a whole enterprise.</p>')}
{grow('Explain never trust, always verify.', 'Draw PEP and PDP for one app.', 'Plan zero trust for a company.')}
''', kw=['zero trust myths', 'not a product', 'journey', 'versus VPN'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Never trust, always verify</b>: no trust from network location. Every request is checked.',
    '<b>History</b>: Kindervag 2010, BeyondCorp paper 2014, NIST SP 800-207 Aug 2020, EO 14028 May 2021, M-22-09 Jan 2022.',
    '<b>Seven tenets</b>: resources, secure all traffic, per session, dynamic policy, monitor assets, strict checks, collect and improve.',
    '<b>Parts</b>: PEP (gate), PDP made of policy engine and policy administrator, fed by signals.',
    '<b>Assume breach</b>: shrink the blast radius with least privilege, short sessions and segmentation.'],
    'Foundations 2.1: the NIST and CISA models in practice.')}
{files('Two tasks: a policy decision and blast radius counting.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The zero trust motto is', ['Trust but verify', 'Never trust, always verify', 'Trust the network', 'Verify once'], 1, 'No default trust.', 'Trust is earned per request.')
K.quiz('e', 'In the castle and moat model, what is trusted?', ['Nothing', 'Anything inside the network', 'Only passkeys', 'Only the cloud'], 1, 'The moat is the firewall.', 'That is why one break in reaches everything.')
K.quiz('e', 'Which NIST publication defines zero trust architecture?', ['SP 800-63', 'SP 800-207', 'SP 800-53', 'SP 800-61'], 1, 'August 2020.', '800-63 is digital identity, 800-61 is incident response.')
K.quiz('e', 'Blast radius means', ['A bomb', 'How much one compromised identity or device can reach', 'Network speed', 'Password length'], 1, 'How far damage spreads.', 'Least privilege shrinks it.')
K.quiz('m', 'The PEP is', ['The part that stops each request and enforces the decision', 'A password', 'A log file', 'A device'], 0, 'Enforcement point.', 'Examples are proxies and API gateways.')
K.quiz('m', 'Google built BeyondCorp after', ['The 2017 WannaCry worm', 'Operation Aurora in 2009', 'Y2K', 'The 2013 Target breach'], 1, 'State attackers.', 'The paper came out in December 2014.')
K.quiz('m', 'Tenet 3 says access is granted', ['Forever', 'Per session', 'Per year', 'Per office'], 1, 'For now.', 'Access ends when the session ends.')
K.quiz('m', 'Why encrypt traffic inside the office?', ['It is faster', 'Zero trust secures all communication regardless of location', 'Old law', 'Printers need it'], 1, 'Tenet 2.', 'An attacker inside could read plain traffic.')
K.quiz('h', 'Is zero trust a product you can buy?', ['Yes, one box', 'No, it is a design approach that many products support', 'Only from Google', 'Only for governments'], 1, 'A way of designing.', 'Vendors sell parts of it.')
K.quiz('h', 'In the Target breach, which zero trust control would have helped most?', ['Longer passwords for shoppers', 'Limiting the supplier login to its one billing app and checking each request', 'Faster tills', 'More Wi-Fi'], 1, 'Supplier reach.', 'Segmentation by identity limits lateral movement.')
K.quiz('x', 'Interview: a CEO asks if zero trust means we can drop the VPN tomorrow. Answer.', ['Yes, at once', 'Not tomorrow. Zero trust is a staged journey: inventory apps and identities, put strong MFA and device checks in front of each app with a proxy or ZTNA, move app by app, keep monitoring, then retire the VPN when every app is covered', 'Never drop the VPN', 'Buy one product'], 1, 'A journey.', 'The roadmap chapter turns this into phases.')

K.calc('e', 'NIST SP 800-207 lists how many tenets?', '7', 'Count the table rows.', ['Resources, secure traffic, per session.', 'Dynamic policy, monitor, strict checks, collect.', eq('7 tenets')], check=7)
K.calc('e', 'BeyondCorp was published in 2014 and SP 800-207 in 2020. How many years apart?', '6', 'Subtract.', ['2020.', 'Minus 2014.', eq('6 years')], check=6)
K.calc('m', 'In the program, the castle model reaches 5 servers and zero trust reaches 2. By what percent does zero trust shrink the reach?', '60', 'Change over old.', ['Change: 5 - 2 = 3.', '3 / 5 = 0.6.', eq('60 percent')], check=60)
K.calc('m', 'A company has 120 apps. Each app gets a PEP. If 30 are done, how many are left?', '90', 'Subtract.', ['120 apps.', 'Minus 30.', eq('90 apps')], check=90)
K.calc('h', 'Target lost about 40 million card numbers. If each costs a bank 5 dollars to replace, what is the total in millions of dollars?', '200', 'Multiply.', ['40 million cards.', '&times; 5 dollars.', eq('200 million dollars')], check=200)
K.calc('h', 'A session lasts 8 hours and the policy re-checks every 15 minutes. How many checks in one session (count the first at the start)?', '33', 'Checks every 15 minutes plus the first.', ['8 hours = 480 minutes.', '480 / 15 = 32 more checks.', eq('32 + 1 = 33 checks')], check=33)

K.assign('decide', 'e', 'Write the policy decision',
         '<p>Write <code>decide(user_ok, device_ok, high, strong_mfa, risk)</code>. Return "deny" if the user or the device is not ok. Return "step up" if the resource is high sensitivity without strong MFA, or if risk is above 70. Otherwise return "allow".</p>',
         '''
def decide(user_ok, device_ok, high, strong_mfa, risk):
    # your code here
    pass
''', [('decide(True, True, True, True, 10)', 'allow'), ('decide(True, False, False, True, 0)', 'deny'), ('decide(True, True, True, False, 0)', 'step up'), ('decide(True, True, False, False, 71)', 'step up'), ('decide(False, True, False, True, 0)', 'deny')],
         '''
def decide(user_ok, device_ok, high, strong_mfa, risk):
    if not user_ok or not device_ok:
        return "deny"
    if (high and not strong_mfa) or risk > 70:
        return "step up"
    return "allow"
''', 'Deny first, then step up, then allow.', '<p>Ordering rules from strictest to most open is how real policy engines are read.</p>')
K.assign('radius', 'm', 'Measure the blast radius',
         '<p>Write <code>radius(servers, allowed, model)</code>. servers is a list, allowed is a set. For model "castle" return how many servers can be reached (all of them). For any other model return how many servers are also in allowed.</p>',
         '''
def radius(servers, allowed, model):
    # your code here
    pass
''', [('radius(["a", "b", "c"], {"a"}, "castle")', 3), ('radius(["a", "b", "c"], {"a"}, "zero trust")', 1), ('radius([], set(), "zero trust")', 0), ('radius(["a", "b"], {"a", "b", "z"}, "zt")', 2)],
         '''
def radius(servers, allowed, model):
    if model == "castle":
        return len(servers)
    return sum(1 for s in servers if s in allowed)
''', 'Count only servers in the allowed set.', '<p>Counting reach per identity is a real way to measure least privilege.</p>')

K.must('Zero trust', 'No user, device or network location is trusted by default. Every request is checked with identity, device, context and resource sensitivity. Never trust, always verify.')
K.must('History', 'Kindervag at Forrester 2010, Google BeyondCorp paper Dec 2014 after Operation Aurora 2009, NIST SP 800-207 Aug 2020, EO 14028 May 2021, OMB M-22-09 Jan 2022.')
K.must('Seven tenets', 'Everything is a resource, secure all communication, per session access, dynamic policy, monitor asset posture, strict checks before access, collect data and improve.')
K.must('PEP and PDP', 'The policy enforcement point stops each request. The policy decision point (policy engine plus policy administrator) decides, fed by IdP, device, threat and log signals.')
K.must('Assume breach', 'Plan as if an attacker is inside. Shrink the blast radius with least privilege, short sessions and segmentation. Target 2013 shows a supplier login moving to tills.')

T = K.topic(
    slug='zt-principles', topic='zt-principles', step=(1, 'Identity and zero trust', 'zt-f1', 'What identity is, and why zero trust checks every request.', 'Foundations'),
    title='Zero trust principles: never trust, always verify', short='Zero trust principles', badge='1.2', minutes=45,
    lead='Why the castle and moat model failed, where zero trust came from, the seven tenets of NIST SP 800-207, the policy decision and enforcement points, and how assuming breach shrinks the blast radius.',
    desc='zero trust, never trust always verify, castle and moat, NIST SP 800-207, seven tenets, PEP, PDP, policy engine, policy administrator, BeyondCorp, Kindervag, assume breach, blast radius, lateral movement',
    summary='The zero trust idea, its history, the NIST tenets, PEP and PDP, and assume breach.',
    keywords=['zero trust', 'NIST SP 800-207', 'PEP', 'PDP', 'assume breach'],
    recap='<p>No trust from location. A gate (PEP) asks a decision point (PDP) on every request, using identity, device and context, and the blast radius stays small.</p>',
    added='2026-12-07')
