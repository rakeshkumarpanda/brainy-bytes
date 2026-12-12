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
{talk('NIST SP 800-207 describes the brain of zero trust in three parts. The policy enforcement point, or PEP, sits in front of the resource, such as a proxy, gateway or app, and lets traffic through only when told. The policy engine, or PE, makes the decision using a trust algorithm. The policy administrator, or PA, carries the decision to the PEP, for example by opening a session or giving a token. The engine reads signals from many sources: the identity system, device management, threat intelligence, activity logs, certificates and the SIEM. The animation follows one request through.')}
{viz('ztpe')}
{table(['Part', 'Job', 'Real examples'], [
    ['Policy enforcement point (PEP)', 'Lets the request through or not', 'Identity aware proxy, API gateway, app middleware'],
    ['Policy engine (PE)', 'Decides with a trust algorithm', 'Conditional Access engine, OPA or Cedar service'],
    ['Policy administrator (PA)', 'Tells the PEP, issues session or token', 'Token service, proxy controller'],
    ['Data sources', 'Signals for the decision', 'IdP, MDM, EDR, threat intel, SIEM, PKI']])}
''', kw=['policy engine', 'policy administrator', 'policy enforcement point', 'PE', 'PA', 'PEP', 'NIST SP 800-207', 'data sources', 'signals'])

K.lesson('algo', 'Trust algorithms: rules or scores', f'''
{talk('NIST describes two styles of trust algorithm. Criteria based: a list of things that must all be true, such as passkey sign in, compliant device and allowed country. Score based: signals add up to a confidence score, and each resource needs a minimum score, with more sensitive resources needing more. It also separates singular algorithms, which look at one request on its own, from contextual ones, which also look at recent history, such as ten failed pushes in five minutes. In September 2022 an attacker with a contractor’s purchased password kept sending MFA push requests until one was accepted, then found a script on a network share holding privileged credentials. A contextual engine would have flagged the burst of pushes.')}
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
{case('Uber', 'September 2022', 'A purchased contractor password, repeated MFA pushes until one was accepted, then hard coded privileged credentials on a network share.', 'Phishing resistant MFA, number matching, contextual signals such as push bursts, and no credentials in scripts.')}
''', kw=['trust algorithm', 'criteria based', 'score based', 'singular', 'contextual', 'risk score', 'Uber 2022', 'MFA fatigue', 'step up'])

K.lesson('continuous', 'Continuous evaluation', f'''
{talk('Checking only at sign in leaves a gap. If an admin disables an account or a laptop is found infected one minute after sign in, the old token may keep working for an hour. Continuous evaluation closes the gap. The OpenID Shared Signals Framework, with the CAEP and RISC profiles finalised in September 2025, lets identity providers and apps send each other events such as session revoked, credential changed or device compliance changed, almost in real time. Microsoft calls its version Continuous Access Evaluation. The program shows sessions ending when events arrive.')}
{run('caep')}
{flow('Continuous evaluation with shared signals', [
    ('Device management', 'Identity provider', 'Ana’s laptop is no longer compliant (malware found)'),
    ('Identity provider', 'Payroll app', 'CAEP event: device-compliance-change for ana'),
    ('Payroll app', 'Payroll app', 'End Ana’s session now, not when the token expires'),
    ('Ana', 'Payroll app', 'Next click asks her to sign in from a compliant device')])}
''', kw=['continuous evaluation', 'Shared Signals Framework', 'CAEP', 'RISC', 'Continuous Access Evaluation', 'session revoked', 'credential change', 'real time'])

K.lesson('build', 'Building a policy layer that lasts', f'''
{talk('Keep policies in one place, written as code, tested, and reviewed like any change. Start in report only mode, which logs what would have been blocked, before enforcing. Give every policy an owner and a reason. Log every decision with the signals used, so investigators can see why access was given. And plan for failure: decide in advance whether a PEP should fail open or closed if the engine cannot be reached, resource by resource.')}
{table(['Practice', 'Why'], [
    ['Policies as code with tests', 'Changes are reviewed and can be rolled back'],
    ['Report only first', 'See the effect before blocking real people'],
    ['Decision logs with signals', 'Investigations and audits'],
    ['Owner and reason per policy', 'Nobody fears deleting old rules'],
    ['Fail open or closed, per resource', 'Outages do not become breaches or full stops by accident']])}
{ladder(
    '<p>A guard (PEP), a judge (PE) and a messenger (PA).</p>',
    '<p>Signals, criteria and score based algorithms.</p>',
    '<p>Contextual signals, shared signals, continuous evaluation.</p>',
    '<p>Policy operations: tests, report only, decision logs, failure modes.</p>')}
{grow('Explain guard, judge and messenger.', 'Write a score based policy.', 'Run a policy platform.')}
''', kw=['report only mode', 'decision logs', 'fail open', 'fail closed', 'policy owner', 'policy testing'])

K.lesson('recap', 'Chapter summary', f'''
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
