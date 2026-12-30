# Practice 2.1: the policy engine. Checked against NIST SP 800-207 (Aug 2020: policy engine, policy administrator,
# policy enforcement point, data sources such as CDM, threat intelligence, activity logs, PKI, ID management and SIEM,
# and trust algorithm types criteria based or score based, singular or contextual), the OpenID Shared Signals Framework
# with CAEP and RISC (final Sep 2025), Microsoft Entra Continuous Access Evaluation, and Uber's security update of
# September 2022 (a contractor's purchased password, repeated MFA push requests, then a network share script holding
# privileged credentials). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-policy')
K = Kit()

K.code('caep', r'''
# Continuous evaluation: a session is re-checked when a signal arrives, not only at sign in
sessions = {"s1": {"user": "ana", "app": "mail", "active": True},
            "s2": {"user": "ana", "app": "payroll", "active": True},
            "s3": {"user": "ben", "app": "mail", "active": True}}

def on_event(event):
    hit = 0
    for sid, s in sessions.items():
        if s["user"] == event["subject"] and s["active"]:
            if event["type"] in ("session-revoked", "credential-change") or (event["type"] == "device-compliance-change" and s["app"] == "payroll"):
                s["active"] = False
                hit += 1
    return hit

print("device became non compliant:", on_event({"type": "device-compliance-change", "subject": "ana"}), "session ended")
print("password reset by admin   :", on_event({"type": "credential-change", "subject": "ana"}), "session ended")
print("still active:", [sid for sid, s in sessions.items() if s["active"]])
''')

K.lesson('parts', 'The parts of a zero trust decision', f'''
<h3>The guard, the judge and the messenger</h3>
<p>In front of a courtroom stands a guard. Somebody wants to come in. The guard does not decide by themselves. They ask the judge inside. The judge looks into the files, thinks, and says: &ldquo;Yes, but only for the first hour.&rdquo; An usher brings this answer to the guard and hands over a visitor&rsquo;s badge. Now the guard opens the door.</p>
<p>Three people, three tasks. If one were to do everything, it would be quicker. But then every guard would have to know all the files, and with two hundred doors there would be two hundred different judges.</p>
<p>NIST has given these three names. The guard is the policy enforcement point, PEP. It stands in the way of every request. The judge is the policy engine, PE. It decides. The usher is the policy administrator, PA. It passes on the decision and issues the badge, for example a token.</p>
{viz('ztpe')}
<p>In the animation Ana opens the payroll while she is travelling. The guard stops the request and asks. The judge gathers the signals: logged in with a passkey, 40 points. The device is in order, 25. She is not in her usual place, 0. No strange attempts recently, 20. Together that makes 85, and the payroll demands 85. It is just enough.</p>
<p>Now take the second suggestion: the laptop is an unknown one. 25 points are missing, 60 remain, and that is too little. With the third she wants to go to the wiki with exactly the same signals. The wiki demands only 50, so she may. The same person, the same moment, two different answers, because the value of what is behind the door is different.</p>
{table(['Part', 'Job', 'Real examples'], [
    ['Policy enforcement point (PEP)', 'Lets the request through or not', 'Identity aware proxy, API gateway, app middleware'],
    ['Policy engine (PE)', 'Decides with a trust algorithm', 'Conditional Access engine, OPA or Cedar service'],
    ['Policy administrator (PA)', 'Tells the PEP, issues session or token', 'Token service, proxy controller'],
    ['Data sources', 'Signals for the decision', 'IdP, MDM, EDR, threat intel, SIEM, PKI']])}
<h3>Where the judge gets the files from</h3>
<p>A judge without files can only guess. So the most important part of the work is not the engine but what goes into it. The identity provider says who is there and how they logged in. The device management says how the laptop is doing. The logs say what is normal for this person. Lists of known dangerous addresses come from outside.</p>
<p>Before you buy an engine, go through this list and ask for each source: do we have this at all, is it correct, and how old is it? If the list of the devices is from last month, then the judge is deciding about last month.</p>
<h3>Where the guard may stand</h3>
<p>The guard can stand in different places, and each has advantages. In front of the application, as a proxy: then the application does not have to be changed, not even the one from 2009. But the proxy sees only that somebody opens a page. It does not know that on this page there are three buttons, and that one of them is dangerous.</p>
<p>Inside the application: then the guard can check every individual button. In exchange somebody has to build it in, and for a purchased program that is not possible.</p>
<p>Between the services, in a mesh: then it checks which program is speaking to which. About the person behind it, it knows only what the program tells it.</p>
<p>Most companies need two of them. A proxy in front as a rough filter, &ldquo;may Ana go into the payroll at all?&rdquo;, and inside a finer one, &ldquo;may she see this one salary?&rdquo;. It is like a hospital: at the entrance somebody asks about your appointment, and in front of the operating theatre there is one more door.</p>
''', kw=['policy engine', 'policy administrator', 'policy enforcement point', 'PE', 'PA', 'PEP', 'NIST SP 800-207', 'data sources', 'signals'])

K.lesson('algo', 'Trust algorithms: rules or scores', f'''
<h3>A checklist or a school report</h3>
<p>There are two ways of arriving at a decision.</p>
<p>The first is a checklist, as before the take-off of an aeroplane. Passkey: yes. Device in order: yes. Permitted country: yes. If one point is missing, one does not fly. It is easy to understand, and one can say precisely why something was refused.</p>
<p>The second is a report with marks. Each signal gives points, and in the end the sum counts. Somebody who is in an unusual place can make up for it with an especially strong login. This is more flexible, and it suits the fact that signals are seldom clear.</p>
{poly('score', 'A score based trust algorithm with per resource thresholds', py=r"""
WEIGHTS = {"passkey": 40, "compliant_device": 25, "usual_location": 15, "no_recent_failures": 20}
NEEDS = {"wiki": 50, "mail": 60, "payroll": 85}

def score(signals):
    return sum(w for k, w in WEIGHTS.items() if signals.get(k))

def decide(resource, signals):
    s = score(signals)
    return f"{resource:8} score {s:3} needs {NEEDS[resource]:3} -> {'allow' if s >= NEEDS[resource] else 'step up or deny'}"

good = {"passkey": True, "compliant_device": True, "usual_location": True, "no_recent_failures": True}
travel = {**good, "usual_location": False}
burst = {"passkey": False, "compliant_device": True, "usual_location": True, "no_recent_failures": False}
print(decide("payroll", good))
print(decide("payroll", travel))
print(decide("wiki", burst))
""", js=r"""
const WEIGHTS = { passkey: 40, compliant_device: 25, usual_location: 15, no_recent_failures: 20 };
const NEEDS = { wiki: 50, mail: 60, payroll: 85 };

function score(signals) {
  return Object.entries(WEIGHTS).reduce((t, [k, w]) => t + (signals[k] ? w : 0), 0);
}

function decide(resource, signals) {
  const s = score(signals);
  return `${resource.padEnd(8)} score ${String(s).padStart(3)} needs ${String(NEEDS[resource]).padStart(3)} -> ${s >= NEEDS[resource] ? "allow" : "step up or deny"}`;
}

const good = { passkey: true, compliant_device: true, usual_location: true, no_recent_failures: true };
const travel = { ...good, usual_location: false };
const burst = { passkey: false, compliant_device: true, usual_location: true, no_recent_failures: false };
console.log(decide("payroll", good));
console.log(decide("payroll", travel));
console.log(decide("wiki", burst));
""", ts=r"""
type Signals = Record<string, boolean>;
const WEIGHTS: Record<string, number> = { passkey: 40, compliant_device: 25, usual_location: 15, no_recent_failures: 20 };
const NEEDS: Record<string, number> = { wiki: 50, mail: 60, payroll: 85 };

function score(signals: Signals): number {
  return Object.entries(WEIGHTS).reduce((t, [k, w]) => t + (signals[k] ? w : 0), 0);
}

function decide(resource: string, signals: Signals): string {
  const s = score(signals);
  return `${resource.padEnd(8)} score ${String(s).padStart(3)} needs ${String(NEEDS[resource]).padStart(3)} -> ${s >= NEEDS[resource] ? "allow" : "step up or deny"}`;
}

const good: Signals = { passkey: true, compliant_device: true, usual_location: true, no_recent_failures: true };
const travel: Signals = { ...good, usual_location: false };
const burst: Signals = { passkey: false, compliant_device: true, usual_location: true, no_recent_failures: false };
console.log(decide("payroll", good));
console.log(decide("payroll", travel));
console.log(decide("wiki", burst));
""")}
<p>In the program all the weights are at the top. Let us calculate the three cases by hand. In the first all signals are good: 40 + 25 + 15 + 20 = 100, the payroll demands 85, allowed. In the second Ana is travelling, 15 are missing, 85 remain, just enough. The third is the interesting one: no passkey, and there were many failed attempts just now. Only 25 + 15 = 40 remain. That is not even enough for the wiki.</p>
<p>&ldquo;Step up or deny&rdquo; is a good answer here. Before you refuse somebody, give them the opportunity to prove more: &ldquo;Please put your finger on the sensor.&rdquo; For the genuine Ana that takes two seconds. For somebody with her stolen password it is the end.</p>
<h3>The weakness of points</h3>
<p>Points look exact, but somebody has thought them up. Why is a passkey worth 40 and not 45? There is no natural law for this. So two warnings. Do not let anything dangerous be compensated for: if it is known that a laptop is infected, no other mark may help. Such things belong in a checklist before the points. And try the weights out on the records of the last month before you use them: how many honest people would have been refused, and would the known attacks have been noticed?</p>
<p>In practice many use both: first a few hard conditions, then points for the rest.</p>
<h3>A single push or thirty</h3>
<p>A request can be examined by itself. Or one can look at what came before.</p>
{case('Uber', 'September 2022', 'A purchased contractor password, repeated MFA pushes until one was accepted, then hard coded privileged credentials on a network share.', 'Phishing resistant MFA, number matching, contextual signals such as push bursts, and no credentials in scripts.')}
<p>Look at this case through the eyes of an engine that sees only the individual request. Somebody confirmed a push message. Password right, second factor right, come in. Everything is in order.</p>
<p>An engine with a memory sees something else. In the past hour there were thirty requests, and twenty-nine were refused. Then suddenly a yes, at a time when this person is normally asleep. No human being would call this &ldquo;in order&rdquo;. This is called a contextual decision. Whoever has a memory sees patterns, and most attacks are visible only as a pattern.</p>
<p>Of course the memory has to be somewhere, and this costs storage and thought. Begin with two or three patterns that are really bad: many refused requests, two places that are too far apart, a new device together with a new country.</p>
''', kw=['trust algorithm', 'criteria based', 'score based', 'singular', 'contextual', 'risk score', 'Uber 2022', 'MFA fatigue', 'step up'])

K.lesson('continuous', 'Continuous evaluation', f'''
<h3>The guard who asks again</h3>
<p>A bouncer lets somebody in at nine o&rsquo;clock. At ten this person begins to break glasses. The bouncer says: &ldquo;They showed me their ticket at nine. I will check again at midnight.&rdquo; No one would employ this bouncer.</p>
<p>But a great many systems work like this. At the login everything is checked. Then there is a token for an hour. If the laptop is found to be infected five minutes later, or the account is blocked, the token goes on working for 55 minutes. In this time a program can copy a great deal.</p>
<p>Making the lifetime shorter helps up to a point. With five minutes the whole system would be busy with renewing. The better way is that somebody reports when something happens.</p>
{flow('Continuous evaluation with shared signals', [
    ('Device management', 'Identity provider', 'Ana’s laptop is no longer compliant (malware found)'),
    ('Identity provider', 'Payroll app', 'CAEP event: device-compliance-change for ana'),
    ('Payroll app', 'Payroll app', 'End Ana’s session now, not when the token expires'),
    ('Ana', 'Payroll app', 'Next click asks her to sign in from a compliant device')])}
<p>This is what the Shared Signals Framework is for. It is a common language for messages between systems, with a vocabulary for sessions (CAEP) and one for accounts (RISC). The device management notices something. It tells the identity provider. The identity provider tells all the applications that have registered. Each one ends the session at once. It is the difference between a letter once an hour and a telephone call.</p>
{run('caep')}
<p>The program has three sessions. First comes the message that Ana&rsquo;s device is no longer healthy. Only her session in the payroll is ended, because it demands a healthy device. Her e-mails continue. Then her password is reset. Now the remaining session ends as well. Ben is not affected by any of this. Notice how precise this is: it does not affect everybody, and it does not affect everything. The answer fits the event.</p>
<h3>What an application has to be able to do</h3>
<p>This only works if the application can really end a session. Try it out. Many applications write the token once into a cookie and never ask again. There the best message has no effect. If you are building something yourself, then keep a small list of the sessions that have been ended, and look in it with each request. It is short, since an entry can be deleted as soon as the token would have expired anyway.</p>
<h3>Three messages and three answers</h3>
<p>Not every message deserves the same reaction. If you treat all of them alike, then either people are constantly thrown out or nothing happens.</p>
<p>&ldquo;The session was revoked.&rdquo; Somebody has decided this on purpose, for example because of a theft. End it immediately, everywhere, without asking.</p>
<p>&ldquo;The device is no longer compliant.&rdquo; It may be an infection, or it may be an update that is three days late. So look at the thing behind the door. End the payroll. For the wiki it is enough to demand a new check at the next opportunity.</p>
<p>&ldquo;The risk of this person has risen.&rdquo; That is a suspicion and not a fact. Do not throw anybody out for a suspicion. Demand a fresh proof with the next sensitive action. If it was really Ana, then she puts her finger on the sensor and works on.</p>
<p>Write down such a table for your own applications: in the rows the messages, in the columns the applications, and in each field one word. It fits on half a page and saves a discussion at three in the morning.</p>
''', kw=['continuous evaluation', 'Shared Signals Framework', 'CAEP', 'RISC', 'Continuous Access Evaluation', 'session revoked', 'credential change', 'real time'])

K.lesson('build', 'Building a policy layer that lasts', f'''
<h3>The law books of a small country</h3>
<p>If you have twenty rules, you know them by heart. With two hundred nobody knows any more why number 87 exists. Somebody wrote it in 2023 for a project that has long been finished. Nobody dares to delete it, since something could happen. So the collection grows, and at some point nobody can say any more what will happen with a particular request.</p>
{table(['Practice', 'Why'], [
    ['Policies as code with tests', 'Changes are reviewed and can be rolled back'],
    ['Report only first', 'See the effect before blocking real people'],
    ['Decision logs with signals', 'Investigations and audits'],
    ['Owner and reason per policy', 'Nobody fears deleting old rules'],
    ['Fail open or closed, per resource', 'Outages do not become breaches or full stops by accident']])}
<p>Two of the points in the table deserve a longer look.</p>
<p>Report only means that a new rule first only notes down what it would have done. After a week you look at the list. There is the director who logs in from the aeroplane every Tuesday. There is the old printer. There is the nightly job of which nobody knew. Each of them would have been a morning of excitement, and now it is a line in a list. Only when the list contains nothing surprising any more do you switch the rule on.</p>
<p>And the record of the decisions must also contain the reasons. &ldquo;Refused&rdquo; does not help anybody. &ldquo;Refused, score 60, needed 85, missing: compliant device&rdquo; helps the person on the phone, the investigator after an incident and the auditor. Six months later you will still be able to say why somebody got in on 3 March.</p>
<h3>If the judge is ill</h3>
<p>What happens if the engine does not answer? There are two possibilities. Fail closed: all doors shut. Nobody gets in who should not, and nobody else either. Fail open: all doors open. Work goes on, and an attacker who can bring down the engine has a free path.</p>
<p>Neither is always right. For the payroll and the administration take closed. For the menu of the canteen take open. In a hospital a locked door can cost a life, and there it has to be possible to get through in an emergency, with a record that is examined afterwards. The important part is that you decide this beforehand, for each thing separately, and write it down. Otherwise the program decides at three in the morning, and it will do whatever its developer happened to regard as the simplest at the time.</p>
<p>And make the engine robust. All doors depend on it now. It must run several times, in several places, and each guard should be able to remember the last answer for a short while.</p>
{ladder(
    '<p>A guard (PEP), a judge (PE) and a messenger (PA).</p>',
    '<p>Signals, criteria and score based algorithms.</p>',
    '<p>Contextual signals, shared signals, continuous evaluation.</p>',
    '<p>Policy operations: tests, report only, decision logs, failure modes.</p>')}
<p>A wrong belief: &ldquo;With an engine like this we can automate everything and do not need people any more.&rdquo; An engine carries out what somebody has thought. Whether the rules still fit the company is something that a person has to ask, best of all twice a year, with each owner of a rule.</p>
{grow('Explain guard, judge and messenger.', 'Write a score based policy.', 'Run a policy platform.')}
''', kw=['report only mode', 'decision logs', 'fail open', 'fail closed', 'policy owner', 'policy testing'])

K.lesson('recap', 'Chapter summary', f'''
<p>A decision has three parts: the PEP holds up the request, the policy engine decides, and the policy administrator passes on the result. The engine is only as good as the signals it receives. It works with a checklist or with points, and more valuable things demand more. With a memory it recognises patterns such as many refused requests, which a single look would miss. With shared signals a session ends when something happens and not only when the token expires. Rules are tested, observed first, given an owner, and for a failure it is decided in advance whether the door is open or closed.</p>
{recap([
    '<b>Parts</b> (NIST SP 800-207): PEP enforces, PE decides, PA instructs, data sources feed signals.',
    '<b>Algorithms</b>: criteria or score based, singular or contextual. Uber 2022 shows why context matters.',
    '<b>Continuous evaluation</b>: Shared Signals with CAEP and RISC (final Sep 2025) end sessions on events.',
    '<b>Operations</b>: policies as code, report only, decision logs, planned failure modes.'],
    'Practice 2.2: protecting the data itself.')}
{files('Two tasks: a criteria check and a score threshold.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The PEP', ['Decides', 'Enforces the decision in front of the resource', 'Stores passwords', 'Writes logs only'], 1, 'Guard.', 'The PE decides.')
K.quiz('e', 'The policy engine uses', ['Only passwords', 'A trust algorithm and signals', 'Random choice', 'Time only'], 1, 'Judge.', 'Signals come from many sources.')
K.quiz('e', 'Which is a signal source?', ['Device management', 'The weather', 'Office plants', 'Printer ink'], 0, 'Device health.', 'Also IdP, EDR, threat intel, SIEM.')
K.quiz('m', 'A score based algorithm', ['Uses one rule', 'Adds signal weights and compares with a threshold per resource', 'Never denies', 'Ignores signals'], 1, 'Confidence score.', 'Sensitive resources need more.')
K.quiz('m', 'A contextual algorithm also looks at', ['Nothing else', 'Recent history such as failed pushes', 'Font size', 'Screen colour'], 1, 'History.', 'Singular looks at one request.')
K.quiz('m', 'CAEP events let an app', ['Send email', 'End sessions when risk changes, not just at expiry', 'Skip sign in', 'Encrypt data'], 1, 'Continuous.', 'Final September 2025.')
K.quiz('m', 'Report only mode', ['Blocks everything', 'Logs what would be blocked without blocking', 'Deletes policies', 'Disables logging'], 1, 'Dry run.', 'Safe rollout.')
K.quiz('h', 'In the Uber 2022 incident, the MFA step was beaten by', ['A stolen phone', 'Repeated push requests until one was accepted', 'SIM swap', 'A zero day'], 1, 'Push fatigue.', 'Then a script held admin credentials.')
K.quiz('h', 'Fail closed for payroll means', ['Allow all if the engine is down', 'Deny access if the engine cannot be reached', 'Close the company', 'Restart'], 1, 'Safe default.', 'Choose per resource.')
K.quiz('h', 'Which NIST document defines PE, PA and PEP?', ['SP 800-63', 'SP 800-207', 'SP 800-53', 'FIPS 140'], 1, 'Zero trust architecture.', 'August 2020.')
K.quiz('x', 'Interview: an admin disables a user, but their token works for another 50 minutes. Fix it.', ['Shorter passwords', 'Continuous evaluation: send CAEP or CAE events so apps end sessions at once, keep access tokens short, and revoke refresh tokens', 'Ignore', 'Reboot servers'], 1, 'Events.', 'Do not wait for expiry.')

K.calc('e', 'Weights: passkey 40, device 25, location 15, history 20. All true. Score?', '100', 'Add.', ['40 + 25 + 15 + 20.', 'Score.', eq('100')], check=100)
K.calc('e', 'Location fails. Score?', '85', 'Subtract 15.', ['100 - 15.', 'Score.', eq('85')], check=85)
K.calc('m', 'Payroll needs 85. With location failing the score is 85. Allowed? 1 yes, 0 no.', '1', 'At least.', ['85 is at least 85.', 'Allowed.', eq('1')], check=1)
K.calc('m', 'No passkey and failed history. Score?', '40', '25 + 15.', ['Device 25.', 'Location 15.', eq('40')], check=40)
K.calc('h', 'A token lasts 60 minutes. Without CAEP, revocation happens at a random time. Average minutes of leftover access?', '30', 'Half.', ['Uniform over 60.', 'Average half.', eq('30 minutes')], check=30)
K.calc('h', 'An engine logs 4 million decisions a day at 300 bytes each. How many gigabytes a day? (1 GB = 1000 million bytes.)', '1.2', 'Multiply.', ['4 million &times; 300 = 1200 million bytes.', '/ 1000 million.', eq('1.2 GB')], check=1.2)

K.assign('criteria', 'e', 'A criteria based check',
         '<p>Write <code>allow(s)</code>. s is a dict of booleans. Return True only if "passkey", "compliant" and "allowed_country" are all True.</p>',
         '''
def allow(s):
    # your code here
    pass
''', [('allow({"passkey": True, "compliant": True, "allowed_country": True})', True), ('allow({"passkey": True, "compliant": False, "allowed_country": True})', False)],
         '''
def allow(s):
    return s["passkey"] and s["compliant"] and s["allowed_country"]
''', 'All must be true.', '<p>Criteria based algorithms are easy to explain to auditors.</p>')
K.assign('thresh', 'm', 'Score threshold',
         '<p>Write <code>decide(signals, weights, need)</code>. Add the weight of each signal that is True. Return "allow" if the total is at least need, "step up" if within 20 below, otherwise "deny".</p>',
         '''
def decide(signals, weights, need):
    # your code here
    pass
''', [('decide({"a": True, "b": True}, {"a": 50, "b": 40}, 85)', 'allow'), ('decide({"a": True, "b": False}, {"a": 50, "b": 40}, 60)', 'step up'), ('decide({"a": False, "b": False}, {"a": 50, "b": 40}, 60)', 'deny')],
         '''
def decide(signals, weights, need):
    total = sum(w for k, w in weights.items() if signals.get(k))
    if total >= need:
        return "allow"
    if total >= need - 20:
        return "step up"
    return "deny"
''', 'Sum, then compare.', '<p>Step up gives people a way forward instead of a hard stop.</p>')

K.must('Parts', 'NIST SP 800-207: PEP enforces, PE decides with a trust algorithm, PA instructs the PEP. Signals from IdP, MDM, EDR, threat intel, logs, PKI, SIEM.')
K.must('Algorithms', 'Criteria based or score based. Singular or contextual. Context catches patterns such as push bursts (Uber, Sep 2022).')
K.must('Continuous evaluation', 'Shared Signals Framework with CAEP and RISC (final Sep 2025), Microsoft CAE. End sessions on events, not only at expiry.')
K.must('Operations', 'Policies as code, tests, report only first, decision logs with signals, owner per policy.')
K.must('Failure modes', 'Decide fail open or closed per resource before an outage happens.')

T = K.topic(
    slug='zt-policy', topic='zt-policy', step=(2, 'Policy and data', 'zt-z2', 'The engine that decides, and protecting the data itself.', 'Zero trust in practice'),
    title='The policy engine: PEP, PE, PA, trust algorithms and continuous evaluation', short='Policy engine', badge='2.1', minutes=45,
    lead='The three parts of every zero trust decision from NIST SP 800-207, criteria and score based trust algorithms, why context matters (Uber, 2022), continuous evaluation with shared signals, and running policies safely.',
    desc='policy engine, policy administrator, policy enforcement point, NIST SP 800-207, trust algorithm, criteria based, score based, contextual, signals, Shared Signals, CAEP, RISC, Continuous Access Evaluation, Uber 2022, report only, fail closed',
    summary='PEP, PE, PA, trust algorithms and continuous evaluation.',
    keywords=['policy engine', 'PEP', 'trust algorithm', 'CAEP', 'continuous evaluation'],
    recap='<p>A guard at every door, a judge who looks at every signal, and decisions that change when the facts change.</p>',
    added='2026-12-07')
