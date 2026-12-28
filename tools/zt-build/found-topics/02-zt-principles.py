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
<h3>The castle and the thief in the kitchen</h3>
<p>A castle has thick walls, a deep moat and a single bridge. At the bridge there are guards who look at everybody. Inside there is nothing of the kind. The doors to the treasury, to the armoury and to the stables are open, for only friends are inside.</p>
<p>One day a thief comes over the bridge with a basket of bread on their arm. The guards see a baker and let them pass. From this moment on the thief can go wherever they want. Nobody asks any more. The thickest wall in the world does not help, because the thief is no longer in front of it.</p>
<p>Until a few years ago nearly every company network was built like this. At the edge stood the firewall, and inside everything was trusted. The basket of bread is today an e-mail with a convincing attachment, a stolen laptop or the password of a supplier.</p>
<h3>Every door asks</h3>
<p>Now think of a modern hospital. You need a badge to get in. But the badge does not open everything. It opens the ward on which you work, and only during your shift. For the cabinet with strong medicines you need the badge and a number. If somebody loses their badge, it is blocked within a minute. And a camera records who went where.</p>
{scene('a hospital', '<p>In an old hospital, anyone in a white coat could walk into any ward. In a modern one, your badge opens only the wards you work in, and only during your shift. The pharmacy needs your badge and a PIN. Cameras and logs show who went where. That is zero trust in a building.</p>')}
<p>This is zero trust. The name sounds unfriendly, as if everyone was suspected. The meaning is a different one. A person or a device is not trusted merely because of where it is. Trust has to be earned for each access, by means of proof. The motto is: never trust, always verify.</p>
{wwh('Zero trust is a security model where no user, device or network location is trusted by default, and every access request is checked.',
     'Attackers who get inside one place should not be able to move everywhere. Remote work and cloud apps also removed the single network edge.',
     'Check identity, device health and context on every request, give the least access needed for one session, encrypt all traffic, watch everything and adjust.')}
<p>What exactly is checked? Four questions are asked with every request. Who is asking, and how well was this proved? With which device, and is it in good condition? Under what circumstances: from which place, at what time, is this usual? And how sensitive is what is being asked for? For the menu of the canteen, little is enough. For the salary list everything has to be right.</p>
<h3>How far does the thief get</h3>
{viz('ztcastle')}
<p>The animation plays through a theft. The laptop of a salesperson was stolen, together with the saved login. In the castle model the attacker tries one server after another: mail, sales files, payroll, backups, code build. The text is the same each time: the request comes from inside, so it is trusted. In the end 5 of 5 are open.</p>
<p>Pay attention to the fourth one, the backups. Criminals who encrypt data and demand money for it look for the backups first and destroy them. Only then does the victim have no other choice.</p>
<p>Now switch to zero trust with the second suggestion. Only the servers that a salesperson needs for their work answer. The theft has still happened, and mail and sales files are still in danger. But payroll, backups and code are not. With the third suggestion a passkey on the phone is demanded in addition. Then the laptop alone is worth nothing.</p>
<p>This is the honest promise of zero trust. It does not say that nothing will happen any more. It says that what happens remains small.</p>
''', kw=['zero trust', 'never trust always verify', 'castle and moat', 'perimeter', 'implicit trust', 'lateral movement'])

K.lesson('history', 'Where zero trust came from', f'''
<h3>An analyst with an uncomfortable sentence</h3>
<p>In 2010 John Kindervag worked for the research company Forrester and wrote a report with an unusual thesis. The error in our networks, he said, is the word &ldquo;trust&rdquo; itself. Networks have a trusted side and an untrusted one, and everything goes wrong because of this division. Take the word out completely. He called this zero trust.</p>
<p>At first this was only an idea on paper. The proof that it could be done came from a company that had learned it the hard way.</p>
<h3>Google closes its own inside</h3>
<p>In 2009 Google and more than twenty other companies were attacked. The attack became known as Operation Aurora, and it is attributed to groups from China. The attackers had got into the network, and inside it they found little resistance.</p>
<p>Google drew a radical conclusion. The company decided that its own office network should no longer be anything special. An employee sitting at their desk in the headquarters should have exactly the same rights as one in a café: none, as long as nothing has been proved. Every internal program was put behind a gate that looks at the person and the device. The VPN, the tunnel into the internal network, was no longer needed for most employees.</p>
<p>The project was called BeyondCorp, and in December 2014 Google described in a paper how it had been done. It took years. But from then on nobody could say that it was impossible with tens of thousands of employees.</p>
<h3>From an idea to a rule</h3>
<p>In August 2020 NIST, the American office for standards, published the document SP 800-207. It says what exactly zero trust means, and nearly everyone uses these definitions today. We will look at them in the next lesson.</p>
<p>In May 2021, after several serious attacks on American authorities, the President ordered all federal agencies to switch to zero trust. In January 2022 concrete targets followed. One of them was a sentence that changed the market: the second factor had to be of a kind that cannot be phished. A code by text message was no longer enough.</p>
{std([
    ['Forrester zero trust model', '2010', 'John Kindervag names the idea: no trusted inside network'],
    ['Google BeyondCorp', 'Dec 2014 paper', 'Access by user and device, not by office network'],
    ['NIST SP 800-207', 'Aug 2020', 'The standard definition, tenets and logical parts'],
    ['US Executive Order 14028', '12 May 2021', 'Federal agencies must plan a move to zero trust'],
    ['OMB M-22-09', '26 Jan 2022', 'Federal zero trust strategy with phishing resistant MFA'],
    ['CISA Zero Trust Maturity Model 2.0', 'Apr 2023', 'Five pillars and four maturity stages'],
    ['NIST SP 1800-35', 'Jun 2025', '19 example builds with 24 vendors']])}
<p>What can be learned from this history is the length of time. Between the idea and the first complete example there were four years, and until it became a rule another seven. If somebody promises to introduce zero trust in your company within three months, you may be sceptical.</p>
''', kw=['Kindervag', 'Forrester', 'BeyondCorp', 'Operation Aurora', 'EO 14028', 'M-22-09', 'history of zero trust'])

K.lesson('tenets', 'The seven tenets of NIST SP 800-207', f'''
<h3>Seven rules of the house</h3>
<p>NIST put the idea into seven sentences, called tenets. They sound dry. Let us walk through an ordinary office with them, and they will come to life.</p>
<p>The first says that everything counts as a resource. Not only the server with the customer data, but also the laptop of the trainee, the printer in the corridor and the camera at the entrance. Why the printer? It is a small computer with a memory of its own, it is connected to the network, and hardly anyone ever updates it. For an attacker it is a comfortable place to stay.</p>
<p>The second says that all communication is protected, no matter where it takes place. In the past people encrypted data on the way to the internet and sent it openly inside the building. &ldquo;We are among ourselves here.&rdquo; But that is precisely the sentence that no longer applies.</p>
<p>The third says that access is granted for each session separately. If you were allowed to look at the salary list yesterday, this says nothing about today. It is like a cinema ticket: it is valid for this performance and not for ever.</p>
<p>The fourth says that the decision depends on changing signals. The same person with the same password is treated differently when their laptop has not been updated for six months, or when they suddenly log in from another continent.</p>
<p>The fifth demands that the condition of all devices is observed. You cannot judge what you do not know. The sixth says that the check comes before every access, without exceptions and without back doors &ldquo;just for the administrators&rdquo;. And the seventh demands that you collect what happens and learn from it.</p>
{table(['Tenet', 'In plain words', 'Example'], [
    ['1. All data and services are resources', 'A laptop, an API and a printer all need protecting', 'The office printer is on the list'],
    ['2. All communication is secured', 'Encrypt even inside the building', 'TLS between two internal services'],
    ['3. Access per session', 'Permission is for now, not forever', 'Access ends when the session ends'],
    ['4. Dynamic policy', 'Decide using many changing signals', 'Who, which device, where, when, how risky'],
    ['5. Monitor asset health', 'Know if a device is patched and safe', 'An unpatched laptop gets less access'],
    ['6. Strict checks before access', 'No request skips the check', 'Every API call carries a token that is verified'],
    ['7. Collect and improve', 'Use logs to tune policy', 'Unusual logins teach new rules']])}
<h3>The rule that is broken most often</h3>
<p>If you ask in companies which of the seven is the hardest, many name the sixth. Nearly everywhere there is one exception. An old machine in the factory that knows no login. A program that a former colleague wrote and that nobody dares to touch. A director who finds the second factor annoying.</p>
<p>Every one of these exceptions has a good reason. But an attacker does not look for the average door. They look for the one that is open. So write down every exception, with the name of the person responsible and a date on which it will end. An exception that has been written down is a risk that you know. One that has been forgotten is a hole.</p>
{note('Zero trust is not a product you buy. It is a way of designing access, and products help with parts of it.', 'warn')}
''', kw=['seven tenets', 'NIST SP 800-207', 'per session access', 'dynamic policy', 'asset posture', 'encrypt everything'])

K.lesson('parts', 'The decision point and the enforcement point', f'''
<h3>The bouncer and the office behind</h3>
<p>In front of a club stands a bouncer. They do not decide on their own who may come in. They have an earpiece, and at the other end somebody sits in an office with the guest list, the cameras and a telephone. The bouncer stops every guest, describes them into the microphone and waits. &ldquo;Let them in.&rdquo; &ldquo;Ask for a second document.&rdquo; &ldquo;Not today.&rdquo; Then the bouncer does what they were told.</p>
<p>NIST divides the work in just this way, and the names are worth learning, because they appear in every product description.</p>
<p>The bouncer is the policy enforcement point, PEP for short. It is a program that stands in front of the resource and through which every request must go. It stops, asks and carries out the decision. It must not be possible to walk around it.</p>
<p>The office is the policy decision point, PDP. It has two parts. The policy engine thinks: it looks at all the signals and comes to a judgement. The policy administrator acts: it passes the judgement on to the bouncer, and issues the wristband with which the guest may move around for the next hour.</p>
<p>And the guest list, the cameras and the telephone are the sources of signals. The identity provider says who this is and how well it was proved. The device management says whether the laptop is encrypted and up to date. A service for threat information says whether this address is known for attacks. The labels on the documents say how sensitive they are.</p>
{table(['Part', 'Short name', 'Job', 'Real examples'], [
    ['Policy enforcement point', 'PEP', 'Stops each request, asks, then allows or blocks', 'Identity aware proxy, API gateway, ZTNA connector'],
    ['Policy engine', 'PE', 'Decides allow, deny or step up using signals', 'Conditional Access engine, OPA'],
    ['Policy administrator', 'PA', 'Opens or closes the path, gives session tokens', 'The IdP issuing a short token'],
    ['Signal sources', '', 'Give facts to the engine', 'IdP, device management, threat feeds, SIEM, data labels']])}
<h3>Why the two are separated</h3>
<p>You could also build the decision into each app. Then forty apps would have forty different sets of rules, written by forty teams. If a rule changes, for instance that from now on nobody may work from a certain country, forty programs have to be changed. Three will be forgotten.</p>
<p>With one office for all bouncers the rule is changed in a single place and is valid everywhere in the same second. In addition everything is recorded in one place.</p>
<p>The separation has a price, and you should know it. If the office does not answer, all doors are standing still. So it must be built twice or three times over. And you have to decide in advance what the bouncer does without an earpiece: let everyone in, or no one. For the salary list the answer is no one. For the emergency exit of a hospital it is a different one.</p>
<h3>A small decision engine</h3>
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
<p>The program has only four rules, and their order matters. First: if the login is not in order, the answer is no. Second: if the device is not healthy, no. Third: if something sensitive is requested, and no phishing resistant proof was used, then ask for a better one. Fourth: if the risk is high, ask for more proof as well.</p>
<p>Look at the four results. Ana with a managed laptop and a passkey gets to the payroll. The same Ana with an old phone without updates is refused, although she only wants something harmless. Nothing about Ana has changed, only the device in her hand.</p>
<p>Ben has a healthy laptop but only used a code by text message. For the payroll that is not enough. The answer is not &ldquo;no&rdquo; but &ldquo;step up&rdquo;: show me something better. And in the fourth case Ben wants to read the wiki, which is harmless, but at three in the morning from a new country. The risk is 85, and again he is asked for more.</p>
<p>This middle answer is the most useful thing about the entire approach. The old world knew only open and closed. &ldquo;Prove it a little better&rdquo; lets the real Ben continue within ten seconds and stops the false one.</p>
<p>What the program does not show: where does the number 85 come from? In real products it is calculated from many observations. Has this person ever been in this country? Is it possible to travel from Pune to Oslo in 40 minutes? You will find out more about this in the chapters on policy and on detecting attacks.</p>
''', kw=['policy enforcement point', 'PEP', 'policy decision point', 'PDP', 'policy engine', 'policy administrator', 'signals', 'step up'])

K.lesson('assume', 'Assume breach and limit the blast radius', f'''
<h3>The ship with many chambers</h3>
<p>A ship with one single large hull sinks if it gets a hole. That is why large ships have been divided into chambers with watertight doors for a long time. If one fills up with water, the others keep the ship afloat. The builders do not hope that there will never be a hole. They expect it.</p>
<p>Assume breach is the same thought. Plan as if somebody was already inside. This changes the questions that you ask. Not only: how do we prevent somebody from getting in? But also: if somebody took over this laptop right now, what could they do with it? How long would it take us to notice? And would we be able to go on working?</p>
<p>What can be reached from one stolen account or one infected device is called the blast radius. The aim is to make it as small as possible.</p>
{run('lateral')}
<p>In the output you see it in numbers. In the castle model the stolen laptop reaches 5 of 5 servers, with zero trust 2 of 5. The difference comes from the single line in which it is stated what a salesperson really needs. That is also the laborious part in reality. Somebody has to find out for each role what it needs.</p>
{risk('In a flat trusted network, one stolen laptop can reach every server, including payroll and backups. Ransomware gangs rely on this to spread and to destroy backups before they ask for money.')}
<h3>Four ways of making it smaller</h3>
<p>The first is least privilege. Everyone gets only the rights that their work demands. This sounds obvious, but in practice rights only ever increase. Somebody helps out in another department for two weeks, gets access, and keeps it for five years.</p>
<p>The second is short duration. A right that ends by itself after one hour cannot be forgotten. If an administrator needs special rights twice a month, then they should have them twice a month for an hour and not all the time.</p>
<p>The third is dividing. The cash registers in the shops do not need to speak to the heating. If they cannot, then nobody can get from one to the other.</p>
<p>The fourth is looking. If the account from sales suddenly tries to open the backups, this should be noticed, even if the attempt fails. Especially if it fails.</p>
<h3>A heating company and forty million cards</h3>
{case('Target stores', 'November to December 2013',
      '<p>Attackers stole the network login of a heating and air conditioning supplier that connected to Target for billing. From that supplier connection they moved across Target’s network to the till systems in stores and stole about 40 million payment card numbers.</p>',
      'A supplier login should reach only the one billing app it needs. Segmenting by identity and checking every request would have stopped the move from billing to tills.')}
<p>Read this case with the picture of the ship in mind. The supplier&rsquo;s login was stolen. This can happen to anyone. The real error was that there were no watertight doors between the system for invoices from suppliers and the cash registers of all the shops. A login that should have been able to write invoices led to forty million card numbers.</p>
<p>Nobody at the company had decided that the heating company should have access to the cash registers. It had simply never been forbidden. This is the difference between the two ways of thinking. In the old one everything is possible that nobody has forbidden. In zero trust nothing is possible that nobody has permitted.</p>
{see('ethical-hacking', 'eh-segment', 'Segmentation, firewalls and zero trust', 'The network side of shrinking the blast radius, with firewall rules and zones.')}
''', kw=['assume breach', 'blast radius', 'least privilege', 'lateral movement', 'microsegmentation', 'Target breach'])

K.lesson('myths', 'Common myths about zero trust', f'''
<h3>The box with the label</h3>
<p>At trade fairs there are boxes with &ldquo;Zero Trust&rdquo; printed on them in large letters. You buy one, plug it in, and then you have it. This is as if somebody sold &ldquo;Health&rdquo; in a box. There are useful things in such boxes. But whether you become healthy depends on how you live.</p>
<p>The first myth is therefore that zero trust is a product. It is a way of building things, and you need several products for it, many of which you probably already own.</p>
<p>The second is that firewalls are now superfluous. No. If a bouncer stands in front of every door, you can still keep the fence around the property. It costs little and keeps away the simplest visitors. It is only no longer the only protection.</p>
<p>The third is that everything becomes more cumbersome for employees. If it is done badly, that is true. Someone who has to type in a code twenty times a day will soon press &ldquo;yes&rdquo; to everything. If it is done well, the opposite happens. With a healthy device and a passkey most of the checks run in the background, and the slow VPN is gone. People are asked only when something is unusual.</p>
<p>The fourth is that at some point you are finished. New apps are added, people change their jobs, devices become old. Zero trust is like brushing your teeth and not like a visit to the dentist.</p>
{versus('Old model against zero trust', ['Question', 'Castle and moat', 'Zero trust'], [
    ['What is trusted?', 'Anything inside the network', 'Nothing by default'],
    ['When is access checked?', 'Once, at the VPN or edge', 'On every request and during the session'],
    ['What decides?', 'Network location and IP address', 'Identity, device, context and data sensitivity'],
    ['If one laptop is stolen?', 'It can reach most things', 'It reaches only what that user needed'],
    ['Logs', 'Mostly at the edge', 'Everywhere, used to tune policy']],
    'Zero trust swaps location based trust for checked identity, device and context, request by request.')}
<h3>Where to begin on Monday</h3>
<p>If somebody asks you how to begin, the answer is smaller than most people expect. Choose the one thing whose loss would hurt the most, for example the accounts of the administrators. Give these ten people a login that cannot be phished. Take away all rights that they do not need. Switch on the recording. This takes a few weeks and brings more than a large plan with 200 pages.</p>
{ladder(
    '<p>Do not trust anything just because it is inside. Check every time.</p>',
    '<p>The seven tenets, PEP and PDP, least privilege and assume breach.</p>',
    '<p>Designing policies with identity, device and risk signals, and rolling them out without breaking work.</p>',
    '<p>Continuous evaluation, shared signals between vendors, and measuring maturity across a whole enterprise.</p>')}
{grow('Explain never trust, always verify.', 'Draw PEP and PDP for one app.', 'Plan zero trust for a company.')}
''', kw=['zero trust myths', 'not a product', 'journey', 'versus VPN'])

K.lesson('recap', 'Chapter summary', f'''
<p>In the castle model everything inside is trusted, and one stolen laptop is enough to reach everything. Zero trust checks every request by person, device, circumstances and sensitivity, wherever it comes from. The gate in front of the resource is called PEP, and the place that decides is called PDP, and between allow and deny there is the useful answer &ldquo;show me a better proof&rdquo;. Assume breach means expecting the hole in the hull and building chambers. Zero trust cannot be bought in a box and is never finished, but it can begin small.</p>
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
